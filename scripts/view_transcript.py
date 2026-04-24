"""
View saved transcript files.

Usage:
  python scripts/view_transcript.py                        # list all saved transcripts
  python scripts/view_transcript.py transcripts/foo.json   # view a specific file
  python scripts/view_transcript.py --latest               # view the most recent transcript
  python scripts/view_transcript.py --latest --mode multi  # most recent multi-agent run
"""

import sys
from pathlib import Path

# Add the project root to sys.path so that `utils` is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse

from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich import box

from utils import transcript as transcript_store
from utils.display import console, print_transcript


def list_all(transcripts_dir: Path):
    files = transcript_store.list_transcripts(transcripts_dir)
    if not files:
        console.print(f"[yellow]No transcripts found in {transcripts_dir}/[/yellow]")
        return

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    table.add_column("#", justify="right", width=4)
    table.add_column("File", width=48)
    table.add_column("Mode", width=10)
    table.add_column("Model", width=22)
    table.add_column("Elapsed (s)", justify="right", width=12)
    table.add_column("Words", justify="right", width=8)
    table.add_column("Timestamp", width=20)

    for i, f in enumerate(files, 1):
        data = transcript_store.load(f)
        display_name = f"{f.parent.name}/{f.name}"
        table.add_row(
            str(i),
            display_name,
            data.get("mode", "?"),
            data.get("model", "?"),
            str(data.get("elapsed_seconds", "?")),
            str(data.get("word_count", "?")),
            data.get("timestamp", "?")[:19],
        )

    console.print()
    console.print(Rule("[bold]Saved Transcripts[/bold]", style="cyan"))
    console.print(table)
    console.print(
        f"\n[dim]View a run: python scripts/view_transcript.py transcripts/<filename>.json[/dim]\n"
    )


def show(path: Path):
    data = transcript_store.load(path)
    transcript = data["transcript"]

    console.print()
    console.print(
        Panel.fit(
            f"[bold]{data['mode_label']}[/bold]\n"
            f"[dim]{data['timestamp'][:19]}  |  model: {data['model']}  |  "
            f"{data['elapsed_seconds']}s  |  {data['word_count']} words  |  "
            f"{len(transcript)} turns[/dim]",
            border_style="cyan",
        )
    )
    console.print()

    console.print(Rule("[bold yellow]Case Study[/bold yellow]", style="yellow"))
    console.print(Panel(data["case_study"].strip(), border_style="yellow", padding=(1, 2)))
    console.print()

    console.print(Rule("[bold]Transcript[/bold]", style="bright_white"))
    console.print()
    print_transcript(transcript, data["mode"])


def main():
    parser = argparse.ArgumentParser(description="View saved transcript files")
    parser.add_argument(
        "file",
        nargs="?",
        help="Path to a specific transcript JSON file",
    )
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Open the most recently saved transcript",
    )
    parser.add_argument(
        "--mode",
        choices=["llm", "single", "multi"],
        help="Filter --latest by mode",
    )
    parser.add_argument(
        "--transcripts-dir",
        default="transcripts",
        metavar="DIR",
    )
    args = parser.parse_args()

    transcripts_dir = Path(args.transcripts_dir)

    if args.file:
        show(Path(args.file))
    elif args.latest:
        files = transcript_store.list_transcripts(transcripts_dir)
        if args.mode:
            files = [f for f in files if f.stem.endswith(f"_{args.mode}")]
        if not files:
            console.print("[yellow]No matching transcripts found.[/yellow]")
            sys.exit(1)
        show(files[0])
    else:
        list_all(transcripts_dir)


if __name__ == "__main__":
    main()
