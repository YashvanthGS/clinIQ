"""
cliniq/app/cli.py
Interactive command-line interface for ClinIQ.
Run: python -m app.cli
"""
from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table

from app.config import settings
from app import database as db
from app.ingestion import load_vector_store
from app.agent import build_agent, query as agent_query

console = Console()


def print_response(resp) -> None:
    # Confidence badge colour
    colour = {"high": "green", "medium": "yellow", "low": "red"}.get(
        resp.confidence, "white"
    )
    badge = f"[{colour}]● {resp.confidence.upper()}[/{colour}]"

    console.print(
        Panel(
            Markdown(resp.answer),
            title=f"[bold cyan]ClinIQ Answer[/bold cyan]  {badge}",
            border_style="cyan",
        )
    )

    if resp.sources_cited:
        t = Table(title="Sources", show_header=False, box=None)
        for src in resp.sources_cited:
            t.add_row(f"[dim]{src}[/dim]")
        console.print(t)

    if resp.flagged_for_review:
        console.print(
            f"[bold red]⚠  Flagged for human review:[/bold red] {resp.flag_reason}"
        )
    console.print()


def main() -> None:
    console.print(
        Panel(
            "[bold white]ClinIQ[/bold white] – RAG-Powered Clinical Document Q&A\n"
            "[dim]Type a question, or 'exit' to quit.[/dim]",
            border_style="bright_blue",
        )
    )

    # Seed DB and load agent
    db.seed_database()
    console.print("[dim]Loading vector store …[/dim]")
    vs = load_vector_store()
    agent = build_agent(vs)
    console.print("[green]✓ Agent ready.[/green]\n")

    while True:
        try:
            question = console.input("[bold yellow]You:[/bold yellow] ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not question:
            continue
        if question.lower() in {"exit", "quit", "q"}:
            break

        with console.status("[cyan]Thinking …[/cyan]"):
            resp = agent_query(agent, question)

        print_response(resp)

    console.print("[dim]Goodbye.[/dim]")


if __name__ == "__main__":
    main()
