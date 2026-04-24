"""
Export a transcript JSON to a formatted plain-text file.

Usage:
  python scripts/export_txt.py                        # export most recent transcript
  python scripts/export_txt.py transcripts/foo.json   # specific file
  python scripts/export_txt.py --latest --mode multi  # most recent multi-agent run
  python scripts/export_txt.py --out my_run.txt       # custom output filename
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils import transcript as transcript_store

WIDTH = 80


def rule(char="─", label=""):
    if label:
        pad = (WIDTH - len(label) - 2) // 2
        return f"{'─' * pad} {label} {'─' * (WIDTH - pad - len(label) - 2)}"
    return char * WIDTH


def format_transcript(data: dict) -> str:
    lines = []

    # ── Header ──────────────────────────────────────────────────────────────
    lines += [
        rule("═"),
        data.get("mode_label", data.get("mode", "Transcript")).center(WIDTH),
        rule("═"),
        "",
        f"  Model     : {data.get('model', '?')}",
        f"  Timestamp : {data.get('timestamp', '')[:19]}",
        f"  Elapsed   : {data.get('elapsed_seconds', '?')}s",
        f"  Words     : {data.get('word_count', '?')}",
        f"  Turns     : {len(data.get('transcript', []))}",
        f"  Personas  : {data.get('personas', '—')}",
        "",
    ]

    # ── Case Study ───────────────────────────────────────────────────────────
    lines += [
        rule(label="CASE STUDY"),
        "",
        data.get("case_study", "").strip(),
        "",
    ]

    # ── Transcript ───────────────────────────────────────────────────────────
    lines += [
        rule(label="TRANSCRIPT"),
        "",
    ]

    transcript = data.get("transcript", [])
    current_round = None

    for i, turn in enumerate(transcript):
        rnd = turn.get("round")
        role = turn.get("role", "Unknown")
        output = turn.get("output", "").strip()
        context_from = turn.get("context_from", [])

        # Round divider
        if rnd is not None and rnd != current_round:
            current_round = rnd
            lines += [rule("─", f"Round {rnd}"), ""]

        # Speaker header
        round_tag = f"  [Round {rnd}]" if rnd is not None else ""
        lines.append(f"[ {role}{round_tag} ]")

        if context_from:
            lines.append(f"  Context from: {', '.join(context_from)}")
        elif i == 0:
            lines.append("  Context from: none — first speaker")

        lines.append("")

        # Body — wrap long lines at WIDTH chars
        for paragraph in output.split("\n"):
            if not paragraph.strip():
                lines.append("")
                continue
            # Simple word-wrap
            words = paragraph.split()
            current_line = []
            current_len = 0
            for word in words:
                if current_len + len(word) + (1 if current_line else 0) > WIDTH:
                    lines.append(" ".join(current_line))
                    current_line = [word]
                    current_len = len(word)
                else:
                    current_line.append(word)
                    current_len += len(word) + (1 if len(current_line) > 1 else 0)
            if current_line:
                lines.append(" ".join(current_line))

        lines += ["", rule("·"), ""]

    # ── Final Output ─────────────────────────────────────────────────────────
    # Only show separately if it differs from the last transcript turn
    final = data.get("final_output", "").strip()
    last_turn_output = transcript[-1].get("output", "").strip() if transcript else ""
    if final and final != last_turn_output:
        lines += [
            rule(label="FINAL OUTPUT"),
            "",
            final,
            "",
        ]

    lines += [rule("═"), f"  Generated {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", rule("═")]

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Export a transcript JSON to formatted text")
    parser.add_argument("file", nargs="?", help="Path to a transcript JSON file")
    parser.add_argument("--latest", action="store_true", help="Use the most recent transcript")
    parser.add_argument("--mode", choices=["llm", "single", "multi"],
                        help="Filter --latest by mode")
    parser.add_argument("--transcripts-dir", default="transcripts", metavar="DIR")
    parser.add_argument("--out", metavar="FILE", help="Output .txt filename")
    args = parser.parse_args()

    transcripts_dir = Path(args.transcripts_dir)

    if args.file:
        src = Path(args.file)
    elif args.latest:
        files = transcript_store.list_transcripts(transcripts_dir)
        if args.mode:
            files = [f for f in files if f.stem.endswith(f"_{args.mode}")]
        if not files:
            print("No matching transcripts found.")
            sys.exit(1)
        src = files[0]
    else:
        files = transcript_store.list_transcripts(transcripts_dir)
        if not files:
            print(f"No transcripts found in {transcripts_dir}/")
            sys.exit(1)
        src = files[0]

    data = transcript_store.load(src)
    text = format_transcript(data)

    out_path = Path(args.out) if args.out else Path(src.stem + ".txt")
    out_path.write_text(text, encoding="utf-8")
    print(f"Saved → {out_path}")


if __name__ == "__main__":
    main()
