"""
cli/main.py — command-line interface for claude-wiki.

Run with:
    python -m cli --help
    python -m cli list
    python -m cli get python
    python -m cli add algorithm "A step-by-step procedure for solving a problem"
    python -m cli delete python

The server URL is read from the WIKI_SERVER_URL environment variable,
defaulting to http://localhost:8000. The server must be running before
using the CLI.

All commands communicate with the REST API using httpx — they never touch
the database directly. This is what makes the CLI a proper "client" in the
client-server architecture.
"""

import os
import sys

import httpx
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="wiki",
    help="Command-line client for the claude-wiki concept graph.",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)


def _base_url() -> str:
    return os.environ.get("WIKI_SERVER_URL", "http://localhost:8000")


def _client() -> httpx.Client:
    return httpx.Client(base_url=_base_url(), timeout=10.0)


def _handle_connection_error() -> None:
    err_console.print(
        f"[red]Cannot reach server at {_base_url()}[/red]\n"
        "Make sure the server is running:  uvicorn server.main:app"
    )
    raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# Concepts
# ---------------------------------------------------------------------------

@app.command()
def list():
    """List all concepts alphabetically."""
    try:
        with _client() as http:
            resp = http.get("/concepts")
    except httpx.ConnectError:
        _handle_connection_error()

    concepts = resp.json()
    if not concepts:
        console.print("No concepts found.")
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("ID")
    table.add_column("Description")
    for c in concepts:
        table.add_row(c["id"], c["description"])
    console.print(table)


@app.command()
def get(concept_id: str = typer.Argument(..., help="Concept ID (slug)")):
    """Show full details for a concept including its notes."""
    try:
        with _client() as http:
            resp = http.get(f"/concepts/{concept_id}")
    except httpx.ConnectError:
        _handle_connection_error()

    if resp.status_code == 404:
        err_console.print(f"[red]Concept '{concept_id}' not found.[/red]")
        raise typer.Exit(code=1)

    c = resp.json()
    console.print(f"[bold]{c['id']}[/bold]")
    console.print(f"[dim]{c['description']}[/dim]")
    if c["notes"]:
        console.print()
        console.print(c["notes"])

    try:
        with _client() as http:
            rels_resp = http.get(f"/concepts/{concept_id}/relationships")
    except httpx.ConnectError:
        _handle_connection_error()

    if rels_resp.status_code == 200:
        rels = rels_resp.json()
        all_rels = rels["outgoing"] + rels["incoming"]
        if all_rels:
            console.print()
            console.print("[bold]Relationships:[/bold]")
            for r in rels["outgoing"]:
                console.print(f"  {r['type']:10} → {r['to_id']}")
            for r in rels["incoming"]:
                console.print(f"  {r['type']:10} ← {r['from_id']}")


@app.command()
def add(
    concept_id: str = typer.Argument(..., help="Concept ID (lowercase-hyphen slug)"),
    description: str = typer.Argument(..., help="One-sentence description"),
    notes: str = typer.Option("", help="Extended Markdown notes"),
):
    """Add a new concept to the graph."""
    try:
        with _client() as http:
            resp = http.post(
                "/concepts",
                json={"id": concept_id, "description": description, "notes": notes},
            )
    except httpx.ConnectError:
        _handle_connection_error()

    if resp.status_code == 422:
        err_console.print(f"[red]Validation error:[/red] {resp.json()['detail']}")
        raise typer.Exit(code=1)
    if resp.status_code == 409:
        err_console.print(f"[red]Concept '{concept_id}' already exists.[/red]")
        raise typer.Exit(code=1)

    console.print(f"[green]Created:[/green] {concept_id}")


@app.command()
def delete(
    concept_id: str = typer.Argument(..., help="Concept ID to delete"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
):
    """Delete a concept and all its relationships."""
    if not yes:
        confirmed = typer.confirm(f"Delete '{concept_id}' and all its relationships?")
        if not confirmed:
            raise typer.Abort()

    try:
        with _client() as http:
            resp = http.delete(f"/concepts/{concept_id}")
    except httpx.ConnectError:
        _handle_connection_error()

    if resp.status_code == 404:
        err_console.print(f"[red]Concept '{concept_id}' not found.[/red]")
        raise typer.Exit(code=1)

    console.print(f"[green]Deleted:[/green] {concept_id}")


@app.command()
def link(
    from_id: str = typer.Argument(..., help="Source concept ID"),
    to_id: str = typer.Argument(..., help="Target concept ID"),
    rel_type: str = typer.Argument(..., help="Relationship type: broader/narrower/related/type/instance"),
):
    """Add a directed relationship between two concepts."""
    try:
        with _client() as http:
            resp = http.post(
                "/relationships",
                json={"from_id": from_id, "to_id": to_id, "type": rel_type},
            )
    except httpx.ConnectError:
        _handle_connection_error()

    if resp.status_code == 404:
        err_console.print(f"[red]One or both concepts not found.[/red]")
        raise typer.Exit(code=1)
    if resp.status_code == 409:
        err_console.print("[red]That relationship already exists.[/red]")
        raise typer.Exit(code=1)
    if resp.status_code == 422:
        err_console.print(f"[red]Invalid relationship type '{rel_type}'.[/red]")
        raise typer.Exit(code=1)

    console.print(f"[green]Linked:[/green] {from_id} --{rel_type}--> {to_id}")


if __name__ == "__main__":
    app()
