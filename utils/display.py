"""Rich-based display helpers for the business meeting eval system."""

from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich import box

console = Console()

# Consistent color per persona role (used in transcript view)
_ROLE_COLORS = {
    "Business Analyst": "cyan",
    "Chief Financial Officer": "yellow",
    "VP of Marketing": "magenta",
    "VP of Operations": "orange3",
    "Chief Executive Officer": "bright_red",
    "Chief Strategy Officer": "green",
    "LLM": "blue",
}


def print_header():
    console.print()
    console.print(
        Panel.fit(
            "[bold cyan]Business Meeting LLM Evaluation System[/bold cyan]\n"
            "[dim]Compare: Plain LLM  |  Single Agent  |  Multi-Agent Crew[/dim]",
            border_style="cyan",
        )
    )
    console.print()


def print_case_study(text: str):
    console.print(Rule("[bold yellow]Case Study[/bold yellow]", style="yellow"))
    console.print(Panel(text.strip(), border_style="yellow", padding=(1, 2)))
    console.print()


def print_mode_header(mode: str, description: str):
    icons = {"llm": "🔵", "single": "🟢", "multi": "🔴"}
    icon = icons.get(mode, "⚪")
    console.print(Rule(f"[bold]{icon}  {description}[/bold]", style="bright_white"))
    console.print()


def print_result(label: str, content: str, elapsed: float, mode: str):
    color_map = {"llm": "blue", "single": "green", "multi": "red"}
    color = color_map.get(mode, "white")

    footer = f"[dim]Elapsed: {elapsed:.1f}s[/dim]"
    console.print(
        Panel(
            content.strip(),
            title=f"[bold {color}]{label}[/bold {color}]",
            subtitle=footer,
            border_style=color,
            padding=(1, 2),
        )
    )
    console.print()


def print_summary_table(results: list[dict]):
    """
    results: list of dicts with keys: mode, label, elapsed, word_count
    """
    console.print(Rule("[bold]Comparison Summary[/bold]", style="bright_white"))
    table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    table.add_column("Mode", style="bold", width=20)
    table.add_column("Elapsed (s)", justify="right", width=14)
    table.add_column("Word Count", justify="right", width=12)
    table.add_column("Agents / Personas", width=40)

    for r in results:
        table.add_row(
            r["label"],
            f"{r['elapsed']:.1f}",
            str(r["word_count"]),
            r.get("agents", "—"),
        )

    console.print(table)
    console.print()


def print_turn_live(rnd: int, role: str, output: str, context_from: list[str]):
    """Print a single agent turn immediately as it completes (live callback for multi mode)."""
    color = _ROLE_COLORS.get(role, "white")
    is_final = rnd == 2 and role == "Chief Executive Officer"

    round_tag = f"[dim]Round {rnd}[/dim]"
    title = f"[bold {color}]{role}[/bold {color}]  {round_tag}"

    if context_from:
        ctx_str = ", ".join(context_from)
        footer = f"[dim]Read context from: {ctx_str}[/dim]"
    else:
        footer = "[dim]No prior context — first speaker[/dim]"

    subtitle = "[bold]FINAL DECISION[/bold]" if is_final else footer

    console.print(
        Panel(
            output.strip(),
            title=title,
            subtitle=subtitle,
            border_style=color,
            padding=(1, 2),
        )
    )
    console.print()


def print_transcript(transcript: list[dict], mode: str):
    """Replay a saved transcript. For LLM/single: one panel. For multi: full conversation."""
    if len(transcript) == 1:
        entry = transcript[0]
        color = _ROLE_COLORS.get(entry["role"], "white")
        console.print(
            Panel(
                entry["output"].strip(),
                title=f"[bold {color}]{entry['role']}[/bold {color}]",
                border_style=color,
                padding=(1, 2),
            )
        )
    else:
        n_rounds = max(e.get("round", 1) for e in transcript)
        console.print(
            f"[dim]Meeting transcript — {len(transcript)} turns across {n_rounds} round(s)[/dim]\n"
        )
        current_round = None
        for i, entry in enumerate(transcript):
            rnd = entry.get("round", 1)
            role = entry["role"]
            color = _ROLE_COLORS.get(role, "white")
            context_from = entry.get("context_from", [])
            is_final = i == len(transcript) - 1

            if rnd != current_round:
                current_round = rnd
                console.print(
                    Rule(
                        f"[bold]Round {rnd}[/bold]",
                        style="dim",
                        align="left",
                    )
                )
                console.print()

            round_tag = f"[dim]Round {rnd}[/dim]"
            title = f"[bold {color}]{role}[/bold {color}]  {round_tag}"

            if context_from:
                ctx_str = ", ".join(context_from)
                footer = f"[dim]Read context from: {ctx_str}[/dim]"
            else:
                footer = "[dim]No prior context — first speaker[/dim]"

            subtitle = "[bold]FINAL DECISION[/bold]" if is_final else footer

            console.print(
                Panel(
                    entry["output"].strip(),
                    title=title,
                    subtitle=subtitle,
                    border_style=color,
                    padding=(1, 2),
                )
            )
            console.print()


def print_mode_elapsed(mode: str, elapsed: float):
    color_map = {"llm": "blue", "single": "green", "multi": "red"}
    color = color_map.get(mode, "white")
    console.print(f"  [{color}]⏱  Completed in {elapsed:.2f}s[/{color}]")
    console.print()


def print_saved_path(path: Path, mode: str):
    color_map = {"llm": "blue", "single": "green", "multi": "red"}
    color = color_map.get(mode, "white")
    console.print(f"  [dim]Transcript saved →[/dim] [{color}]{path}[/{color}]")
    console.print()


def print_error(message: str):
    console.print(f"[bold red]ERROR:[/bold red] {message}")
    console.print()
