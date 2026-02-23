#!/usr/bin/env python3
"""
PDF Analyzer — Batch PDF analysis with Claude API.

Reads PDF files from an input folder, sends each one to Claude
using the native PDF document API, and saves structured Markdown
summaries to an output folder.

Usage:
    python analyze.py                           # analyze all PDFs in current dir
    python analyze.py --input docs/             # custom input folder
    python analyze.py --input docs/ --output summaries/
    python analyze.py --model claude-sonnet-4-6 # choose model
    python analyze.py --file report.pdf         # analyze a single file
"""

import os
import sys
import base64
import time
import argparse
from pathlib import Path

try:
    import anthropic
except ImportError:
    print("Error: 'anthropic' package is required.")
    print("Install it with: pip install anthropic")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 16000
DELAY_BETWEEN_FILES = 2  # seconds, to avoid rate limits

SYSTEM_PROMPT = """You are a technical document analyst. Your job is to read PDF
documents and produce detailed, well-structured Markdown summaries.

Requirements:
- Preserve all technical details, specifications, numbers, and data
- Structure the output with clear Markdown headers (##, ###)
- Use bullet points, tables, and code blocks where appropriate
- Do not omit any relevant information
- Be technically precise
- Write in English

Output structure:
1. Document overview (type, purpose, scope)
2. Key information organized by topic
3. Technical specifications (if any)
4. Important findings or conclusions
5. Notable details that might be easy to miss"""


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

def load_pdf_as_base64(pdf_path: str) -> str:
    """Read a PDF file and return its base64-encoded content."""
    with open(pdf_path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


def analyze_pdf(client: anthropic.Anthropic, pdf_data: str, filename: str,
                model: str) -> str | None:
    """Send a PDF to Claude and return the Markdown analysis."""
    print(f"  Sending to {model}...")

    try:
        response = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": pdf_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": (
                                f"Analyze this document ({filename}) and produce "
                                "a detailed Markdown summary following the structure "
                                "described in your instructions."
                            ),
                        },
                    ],
                }
            ],
        )

        # Extract text from response
        result = ""
        for block in response.content:
            if block.type == "text":
                result += block.text

        tokens_in = response.usage.input_tokens
        tokens_out = response.usage.output_tokens
        print(f"  Tokens: {tokens_in:,} in / {tokens_out:,} out")

        return result

    except anthropic.APIError as e:
        print(f"  API error: {e}")
        return None
    except Exception as e:
        print(f"  Unexpected error: {e}")
        return None


def save_markdown(content: str, output_path: Path) -> None:
    """Write Markdown content to a file."""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Batch PDF analysis with Claude API"
    )
    parser.add_argument(
        "--input", type=str, default=".",
        help="Folder containing PDF files (default: current directory)"
    )
    parser.add_argument(
        "--output", type=str, default="analyzed",
        help="Folder for Markdown output (default: ./analyzed)"
    )
    parser.add_argument(
        "--model", type=str, default=DEFAULT_MODEL,
        help=f"Claude model to use (default: {DEFAULT_MODEL})"
    )
    parser.add_argument(
        "--file", type=str, default=None,
        help="Analyze a single PDF file instead of a folder"
    )
    args = parser.parse_args()

    # Resolve API key
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        print("=" * 50)
        print("ANTHROPIC_API_KEY not found in environment.")
        print("Set it with: export ANTHROPIC_API_KEY=sk-ant-...")
        print("=" * 50)
        api_key = input("Or enter your API key now: ").strip()

    if not api_key:
        print("Error: API key is required.")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    # Collect PDF files
    if args.file:
        pdf_path = Path(args.file)
        if not pdf_path.exists():
            print(f"Error: File not found: {args.file}")
            sys.exit(1)
        pdf_files = [pdf_path]
    else:
        input_dir = Path(args.input)
        if not input_dir.is_dir():
            print(f"Error: Input directory not found: {args.input}")
            sys.exit(1)
        pdf_files = sorted(input_dir.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found.")
        sys.exit(0)

    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Found {len(pdf_files)} PDF file(s)")
    print(f"Model: {args.model}")
    print(f"Output: {output_dir}/")
    print("-" * 50)

    # Process each PDF
    results = []
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"\n[{i}/{len(pdf_files)}] {pdf_file.name}")

        # Check file size (API limit is 32 MB per request)
        file_size = pdf_file.stat().st_size
        if file_size > 30 * 1024 * 1024:  # 30 MB safety margin
            print(f"  Skipping: file too large ({file_size / 1024 / 1024:.1f} MB, max 32 MB)")
            continue

        # Load and encode
        print(f"  Reading ({file_size / 1024:.0f} KB)...")
        pdf_data = load_pdf_as_base64(str(pdf_file))

        # Analyze
        markdown = analyze_pdf(client, pdf_data, pdf_file.name, args.model)

        if markdown:
            # Save output
            out_file = output_dir / f"{pdf_file.stem}.md"
            save_markdown(markdown, out_file)
            print(f"  Saved: {out_file}")

            results.append({
                "input": pdf_file.name,
                "output": out_file.name,
                "size_kb": file_size / 1024,
                "output_chars": len(markdown),
            })
        else:
            print(f"  Failed to analyze {pdf_file.name}")

        # Rate limit delay
        if i < len(pdf_files):
            time.sleep(DELAY_BETWEEN_FILES)

    # Summary
    print("\n" + "=" * 50)
    print(f"Done. Processed {len(results)}/{len(pdf_files)} files.")
    if results:
        total_chars = sum(r["output_chars"] for r in results)
        print(f"Total output: {total_chars:,} characters")
        print(f"\nOutput files in {output_dir}/:")
        for r in results:
            print(f"  {r['input']} -> {r['output']}")


if __name__ == "__main__":
    main()
