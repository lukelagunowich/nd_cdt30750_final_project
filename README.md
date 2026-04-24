# Business Meeting LLM Evaluation System

A Gen AI final project that runs a business case study through three different LLM configurations and compares the quality and depth of their strategic analysis.

## Overview

The system evaluates the same case study input across three modes:

| Mode | Description | Personas |
|------|-------------|----------|
| **Plain LLM** | Direct Anthropic API call, no agent framework | Raw model output |
| **Single Agent** | One CrewAI agent | Chief Strategy Officer |
| **Multi-Agent** | Five CrewAI agents in sequential meeting flow | Analyst → CFO → VP Marketing → VP Operations → CEO |

Each run saves a structured JSON transcript to `./transcripts/<case_study>/`. Transcripts can be viewed in the terminal or rendered as an animated chat visualization in the browser.

## Setup

**Prerequisites:** Python 3.12.9 via pyenv (required — system Python 3.14 breaks `tiktoken`).

```bash
# Confirm correct Python version
python --version   # should be 3.12.x

# Create and activate virtualenv
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=your_key_here
```

## Usage

### Run evaluations

```bash
# Run all three modes on the sample case study
python scripts/main.py

# Run a single mode
python scripts/main.py --mode llm
python scripts/main.py --mode single
python scripts/main.py --mode multi

# Use a custom case study file
python scripts/main.py --case-file case_studies/globaPharm.txt

# Pass case study text inline
python scripts/main.py --case-text "Your case study here..."

# Override the model
python scripts/main.py --model claude-opus-4-7

# Skip saving transcripts
python scripts/main.py --no-save

# Change transcript output directory
python scripts/main.py --transcripts-dir ./my_runs
```

### View transcripts

```bash
# Print the most recent transcript to the terminal
python scripts/view_transcript.py

# Print a specific file
python scripts/view_transcript.py transcripts/globaPharm/20260423_000623_multi.json
```

### Animated chat visualization

Generates a self-contained HTML file — no server required, just open in a browser.

```bash
# Visualize the most recent transcript
python scripts/visualize.py

# Visualize a specific file
python scripts/visualize.py transcripts/globaPharm/20260423_000623_multi.json

# Most recent multi-agent run, auto-open in browser
python scripts/visualize.py --latest --mode multi --open

# Custom output path
python scripts/visualize.py --out my_animation.html
```

Animations are saved to `./animations/<case_study>/`.

### Export to text

```bash
python scripts/export_txt.py
```

## Project Structure

```
.
├── case_studies/         # Plain-text business case study inputs
├── modes/
│   ├── llm_baseline.py   # Plain LLM mode (direct Anthropic SDK)
│   ├── single_agent.py   # Single CrewAI agent
│   └── multi_agent.py    # Multi-agent CrewAI crew
├── scripts/
│   ├── main.py           # Main entry point
│   ├── view_transcript.py
│   ├── visualize.py      # Animated HTML chat generator
│   └── export_txt.py
├── utils/
│   ├── display.py        # Rich terminal output
│   └── transcript.py     # JSON transcript save/load
├── transcripts/          # Saved run outputs (gitignored)
└── animations/           # Generated HTML visualizations (gitignored)
```

## Stack

- Python 3.12.9
- [CrewAI](https://github.com/crewAIInc/crewAI) 1.14.2+
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) 0.40.0+
- [Rich](https://github.com/Textualize/rich) — terminal formatting
- Default model: `claude-sonnet-4-6` (override via `--model` or `MODEL` env var)


## AI Use Notification
This project was created using Claude Code as an exercise for the project.