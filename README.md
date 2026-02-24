# PDF Analyzer

Batch PDF analysis using the Claude API with native PDF support. Reads PDF files, sends them directly to Claude (no text extraction libraries needed), and saves structured Markdown summaries.

## Table of Contents

- [How It Works](#how-it-works)
- [Requirements](#requirements)
- [Usage](#usage)
- [Arguments](#arguments)
- [Supported Models](#supported-models)
- [Limits](#limits)
- [Example Output](#example-output)
- [Customization](#customization)
- [License](#license)

## How It Works

1. Reads PDF files from an input folder
2. Sends each PDF to Claude using the [native document API](https://docs.anthropic.com/en/docs/build-with-claude/pdf-support) — Claude sees both text and visual elements (charts, tables, diagrams)
3. Claude produces a detailed Markdown summary
4. Saves each summary as a `.md` file in the output folder

No `PyPDF2`, no `pdfplumber`, no text extraction step. Claude processes the raw PDF directly, including images and visual layouts.

## Requirements

- Python 3.10+
- Anthropic API key ([console.anthropic.com](https://console.anthropic.com/))

```bash
pip install -r requirements.txt
```

## Usage

### Analyze all PDFs in a folder

```bash
export ANTHROPIC_API_KEY=sk-ant-...
python analyze.py --input docs/ --output summaries/
```

### Analyze a single file

```bash
python analyze.py --file report.pdf
```

### Choose a different model

```bash
python analyze.py --model claude-haiku-4-5 --input docs/
```

## Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `--input` | `.` (current dir) | Folder containing PDF files |
| `--output` | `./analyzed` | Folder for Markdown output |
| `--model` | `claude-sonnet-4-6` | Claude model ID |
| `--file` | — | Analyze a single PDF instead of a folder |

## Supported Models

| Model | Speed | Best For |
|-------|-------|----------|
| `claude-sonnet-4-6` | Fast | General analysis (default) |
| `claude-opus-4-6` | Moderate | Complex documents, detailed analysis |
| `claude-haiku-4-5` | Fastest | Quick summaries, high volume |

## Limits

- Max 32 MB per PDF (API limit)
- Max 100 pages per PDF
- Files exceeding 30 MB are automatically skipped with a warning

## Example Output

```
Found 3 PDF file(s)
Model: claude-sonnet-4-6
Output: analyzed/
--------------------------------------------------

[1/3] quarterly-report.pdf
  Reading (2,450 KB)...
  Sending to claude-sonnet-4-6...
  Tokens: 45,230 in / 3,120 out
  Saved: analyzed/quarterly-report.md

[2/3] api-spec.pdf
  Reading (890 KB)...
  Sending to claude-sonnet-4-6...
  Tokens: 18,400 in / 4,580 out
  Saved: analyzed/api-spec.md

[3/3] research-paper.pdf
  Reading (1,200 KB)...
  Sending to claude-sonnet-4-6...
  Tokens: 28,100 in / 2,890 out
  Saved: analyzed/research-paper.md

==================================================
Done. Processed 3/3 files.
Total output: 31,200 characters
```

## Customization

Edit the `SYSTEM_PROMPT` variable in `analyze.py` to change how Claude analyzes documents. For example, you could instruct it to focus on financial data, extract specific fields, or output in a different format.

## License

MIT
