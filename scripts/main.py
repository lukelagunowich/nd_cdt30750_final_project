"""
Business Meeting LLM Evaluation System
---------------------------------------
Runs a provided case study through three configurations and compares outputs:

  1. Plain LLM      — direct Anthropic API call, no agent abstraction
  2. Single Agent   — one CrewAI agent (Chief Strategy Officer persona)
  3. Multi-Agent    — five CrewAI personas in a sequential meeting flow

Transcripts are saved automatically to ./transcripts/<case_study>/<timestamp>_<mode>.json.
Use `python scripts/view_transcript.py` to inspect saved runs.

Usage:
  python scripts/main.py                                   # run all modes on sample case
  python scripts/main.py --mode llm                        # run only plain LLM
  python scripts/main.py --mode single                     # run only single agent
  python scripts/main.py --mode multi                      # run only multi-agent
  python scripts/main.py --case-file path/to/case.txt      # use a custom case study file
  python scripts/main.py --case-text "your case study..."  # pass case study inline
  python scripts/main.py --model claude-opus-4-7           # override the model
  python scripts/main.py --no-save                         # skip saving transcripts
  python scripts/main.py --transcripts-dir ./my_runs       # change output directory
"""

import sys
from pathlib import Path

# Add the project root to sys.path so that `modes` and `utils` are importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse
import os
import time

from dotenv import load_dotenv

load_dotenv()

from utils.display import (
    console,
    print_header,
    print_case_study,
    print_mode_header,
    print_mode_elapsed,
    print_transcript,
    print_turn_live,
    print_saved_path,
    print_summary_table,
    print_error,
)
from utils import transcript as transcript_store

DEFAULT_CASE_FILE = Path(__file__).resolve().parent.parent / "case_studies" / "sample_case.txt"
DEFAULT_MODEL = os.getenv("MODEL", "claude-sonnet-4-6")

MODES = {
    "llm": {
        "label": "Plain LLM (Direct API)",
        "description": "Mode 1 — Plain LLM: Direct Anthropic API, no agent framework",
        "agents": "None (raw model call)",
    },
    "single": {
        "label": "Single Agent (CrewAI)",
        "description": "Mode 2 — Single Agent: Chief Strategy Officer persona via CrewAI",
        "agents": "Chief Strategy Officer",
    },
    "multi": {
        "label": "Multi-Agent Crew (CrewAI)",
        "description": "Mode 3 — Multi-Agent Crew: 5 personas in sequential meeting flow",
        "agents": "Analyst → CFO → VP Marketing → VP Operations → CEO",
    },
}


def load_case_study(args) -> tuple[str, str]:
    """Return (case_study_text, case_study_name)."""
    if args.case_text:
        return args.case_text.strip(), "custom"
    path = Path(args.case_file) if args.case_file else DEFAULT_CASE_FILE
    if not path.exists():
        print_error(f"Case study file not found: {path}")
        sys.exit(1)
    return path.read_text().strip(), path.stem


def run_mode(
    mode_key: str,
    case_study: str,
    case_study_name: str,
    model: str,
    save: bool,
    transcripts_dir: Path,
) -> dict:
    meta = MODES[mode_key]
    print_mode_header(mode_key, meta["description"])

    start = time.time()
    try:
        if mode_key == "llm":
            from modes import llm_baseline
            run_data = llm_baseline.run(case_study, model)
        elif mode_key == "single":
            from modes import single_agent
            run_data = single_agent.run(case_study, model)
        elif mode_key == "multi":
            from modes import multi_agent
            def _on_turn(rnd, role, output, context_from):
                print_turn_live(rnd, role, output, context_from)
            run_data = multi_agent.run(case_study, model, on_turn=_on_turn)
        else:
            raise ValueError(f"Unknown mode: {mode_key}")
    except Exception as exc:
        elapsed = time.time() - start
        print_error(f"[{meta['label']}] {exc}")
        return {
            "mode": mode_key,
            "label": meta["label"],
            "elapsed": elapsed,
            "word_count": 0,
            "agents": meta["agents"],
            "final_output": f"ERROR: {exc}",
            "transcript": [],
            "error": True,
        }

    elapsed = time.time() - start
    word_count = len(run_data["final_output"].split())

    # For LLM/single modes, print now (multi already printed live via callback)
    if mode_key != "multi":
        print_transcript(run_data["transcript"], mode_key)

    print_mode_elapsed(mode_key, elapsed)

    result = {
        "mode": mode_key,
        "label": meta["label"],
        "model": model,
        "elapsed": elapsed,
        "word_count": word_count,
        "agents": meta["agents"],
        "case_study_name": case_study_name,
        "case_study": case_study,
        "final_output": run_data["final_output"],
        "transcript": run_data["transcript"],
        "error": False,
    }

    if save:
        saved_path = transcript_store.save(result, transcripts_dir)
        print_saved_path(saved_path, mode_key)

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Business Meeting LLM Evaluation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--mode",
        choices=["all", "llm", "single", "multi"],
        default="all",
        help="Which mode(s) to run (default: all)",
    )
    parser.add_argument(
        "--case-file",
        metavar="PATH",
        help="Path to a plain-text case study file",
    )
    parser.add_argument(
        "--case-text",
        metavar="TEXT",
        help="Case study text passed directly as a string",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Anthropic model ID to use (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Skip saving transcripts to disk",
    )
    parser.add_argument(
        "--transcripts-dir",
        default="transcripts",
        metavar="DIR",
        help="Directory to save transcript JSON files (default: ./transcripts)",
    )
    args = parser.parse_args()

    if not os.getenv("ANTHROPIC_API_KEY"):
        print_error(
            "ANTHROPIC_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )
        sys.exit(1)

    print_header()

    case_study, case_study_name = load_case_study(args)
    print_case_study(case_study)

    save = not args.no_save
    transcripts_dir = Path(args.transcripts_dir)
    console.print(f"[dim]Model: {args.model}[/dim]")
    if save:
        console.print(f"[dim]Transcripts: {transcripts_dir}/[/dim]")
    console.print()

    modes_to_run = ["llm", "single", "multi"] if args.mode == "all" else [args.mode]

    results = []
    for mode_key in modes_to_run:
        result = run_mode(mode_key, case_study, case_study_name, args.model, save, transcripts_dir)
        results.append(result)

    if len(results) > 1:
        print_summary_table(results)


if __name__ == "__main__":
    main()
