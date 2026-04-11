"""Click CLI interface for the Clean Code Bot.

Defines the ``optimize`` command that accepts a source file, sends it
through the SOLID Chain of Thought pipeline, and writes all artefacts
into a per-file output folder.

In ``--verbose`` mode the user walks through each SOLID analysis step
interactively and can choose to continue, skip ahead, or cancel.
"""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule
from rich.syntax import Syntax

from config import settings
from app.services.code_optimizer import optimize
from app.services.input_sanitizer import validate_and_sanitise
from app.services.output_writer import write_output_folder
from app.services.response_parser import split_into_steps


console = Console()

_STEP_LABELS: dict[int, str] = {
    1: "Understand the code",
    2: "Single Responsibility (SRP)",
    3: "Open/Closed (OCP)",
    4: "Liskov Substitution (LSP)",
    5: "Interface Segregation (ISP)",
    6: "Dependency Inversion (DIP)",
    7: "Refactored code",
}


@click.group()
@click.version_option(version="0.1.0", prog_name="clean-code-bot")
def cli() -> None:
    """Clean Code Bot -- SOLID principle optimizer powered by Groq."""


@cli.command()
@click.argument("file", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--output", "-o",
    type=click.Path(file_okay=False),
    default=None,
    help="Destination folder for results.  "
         "Defaults to examples/<filename>/.",
)
@click.option(
    "--model", "-m",
    default=None,
    help=f"Groq model to use (default: {settings.DEFAULT_MODEL}).",
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    default=False,
    help="Walk through each SOLID step interactively.  "
         "At each step you can [n]ext, [s]kip to end, or [c]ancel.",
)
def optimize_cmd(file: str, output: str | None, model: str | None, verbose: bool) -> None:
    """Analyse FILE for SOLID violations and write an optimised version.

    FILE is the path to a source code file (any language supported).

    Results are written into a folder containing the original file,
    the optimised ``-solid`` file, and an ``ANALYSIS.md`` report.

    \b
    Examples:
        python main.py optimize examples/order_processing.py
        python main.py optimize app.js --output out/app
        python main.py optimize src/main.java --verbose
    """
    settings.validate()

    source_path = Path(file)
    source_code = source_path.read_text(encoding="utf-8")

    report = validate_and_sanitise(source_code, file)

    if not report.is_valid:
        for err in report.errors:
            console.print(f"[bold red]Error:[/bold red] {err}")
        raise SystemExit(1)

    for warning in report.warnings:
        console.print(f"[bold yellow]Warning:[/bold yellow] {warning}")

    console.print(
        Panel(
            f"[bold]Analysing[/bold] {source_path.name} "
            f"with model [cyan]{model or settings.DEFAULT_MODEL}[/cyan]",
            title="Clean Code Bot",
            border_style="blue",
        )
    )

    with console.status("[bold green]Thinking step-by-step…"):
        result = optimize(
            report.sanitised_code,
            source_path.name,
            model=model,
            stream=False,
        )

    if verbose:
        cancelled = _interactive_walk(result.full_response)
        if cancelled:
            console.print("\n[bold red]Cancelled.[/bold red] No files were written.")
            raise SystemExit(0)

    output_dir = Path(output) if output else None
    folder, solid_name, analysis_name = write_output_folder(file, result, output_dir=output_dir)

    console.print()
    console.print(f"[bold green]✔[/bold green] Output written to [cyan]{folder}/[/cyan]")
    console.print(f"  ├── {source_path.name}  [dim](original)[/dim]")
    console.print(f"  ├── {solid_name}  [dim](optimised)[/dim]")
    console.print(f"  └── {analysis_name}  [dim](SOLID report)[/dim]")

    lang = source_path.suffix.lstrip(".")
    syntax = Syntax(result.optimised_code, lang or "python", theme="monokai", line_numbers=True)
    console.print()
    console.print(Panel(syntax, title=solid_name, border_style="green"))


def _interactive_walk(full_response: str) -> bool:
    """Present each COT step and let the user navigate interactively.

    Args:
        full_response: The raw LLM reply to split and display.

    Returns:
        ``True`` if the user chose to cancel, ``False`` otherwise.
    """
    steps = split_into_steps(full_response)

    if not steps:
        console.print()
        console.print(Markdown(full_response))
        return False

    total = len(steps)

    for i, step in enumerate(steps):
        label = _STEP_LABELS.get(step.number, step.title)
        _print_step(step, label, total)

        if i < total - 1:
            action = _prompt_action(step.number, total)
            if action == "cancel":
                return True
            if action == "skip":
                _show_remaining_steps(steps[i + 1:], total)
                break

    return False


def _prompt_action(current: int, total: int) -> str:
    """Ask the user what to do after viewing a step.

    Args:
        current: The step number just displayed.
        total: Total number of steps.

    Returns:
        One of ``"next"``, ``"skip"``, or ``"cancel"``.
    """
    while True:
        console.print()
        choice = console.input(
            "[bold cyan]>[/bold cyan] "
            "[bold]\\[n][/bold]ext step  "
            "[bold]\\[s][/bold]kip to end  "
            "[bold]\\[c][/bold]ancel refactoring  "
            f"[dim]({current}/{total})[/dim]: "
        ).strip().lower()

        if choice in ("n", "next", ""):
            return "next"
        if choice in ("s", "skip"):
            return "skip"
        if choice in ("c", "cancel"):
            return "cancel"

        console.print("[dim]Please press n, s, or c.[/dim]")


def _print_step(step, label: str, total: int) -> None:
    """Render a single analysis step to the console.

    Uses Rich Markdown rendering outside of a Panel so that fenced code
    blocks inside the LLM response are displayed correctly.

    Args:
        step: The ``AnalysisStep`` to render.
        label: Human-friendly label for the step.
        total: Total number of steps (for the header).
    """
    console.print()
    console.print(Rule(
        f"[bold yellow]Step {step.number}/{total} — {label}[/bold yellow]",
        style="yellow",
    ))
    console.print()
    console.print(Markdown(step.body))


def _show_remaining_steps(steps: list, total: int) -> None:
    """Display all remaining steps at once without pausing.

    Args:
        steps: The remaining ``AnalysisStep`` objects to display.
        total: Total number of steps (for header numbering).
    """
    for step in steps:
        label = _STEP_LABELS.get(step.number, step.title)
        _print_step(step, label, total)
