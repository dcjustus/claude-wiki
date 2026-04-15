#!/usr/bin/env python3
"""Concept Graph TUI — browse concepts and follow relationships."""

import json
from collections import defaultdict
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.reactive import reactive
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Markdown, Static

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
CONCEPTS_DIR = BASE_DIR / "concepts"

REL_COLORS = {
    "broader":  "yellow",
    "narrower": "green",
    "related":  "cyan",
    "type":     "magenta",
    "instance": "blue",
}


# ---------------------------------------------------------------------------
# Data layer
# ---------------------------------------------------------------------------

class ConceptGraph:
    def __init__(self):
        self.concepts: dict[str, dict] = {}
        self.outgoing: dict[str, list[dict]] = defaultdict(list)
        self.incoming: dict[str, list[dict]] = defaultdict(list)
        self._load()

    def _load(self) -> None:
        cf = DATA_DIR / "concepts.jsonl"
        rf = DATA_DIR / "relationships.jsonl"
        if cf.exists():
            with open(cf, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        obj = json.loads(line)
                        self.concepts[obj["id"]] = obj
        if rf.exists():
            with open(rf, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        rel = json.loads(line)
                        self.outgoing[rel["from"]].append(rel)
                        self.incoming[rel["to"]].append(rel)

    def sorted_names(self) -> list[str]:
        return sorted(self.concepts)

    def get_notes(self, name: str) -> str:
        md_file = CONCEPTS_DIR / f"{name}.md"
        if md_file.exists():
            return md_file.read_text(encoding="utf-8")
        concept = self.concepts.get(name, {})
        return f"# {name}\n\n{concept.get('description', '_No description._')}\n"


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

APP_CSS = """
Screen {
    background: $surface;
}

#layout {
    layout: horizontal;
    height: 1fr;
}

/* ── Left panel ── */

#left {
    width: 28;
    border-right: solid $primary-darken-2;
    layout: vertical;
    height: 1fr;
}

#search {
    height: 3;
}

#concept-list {
    height: 1fr;
}

/* ── Right panel ── */

#right {
    width: 1fr;
    layout: vertical;
    height: 1fr;
}

#detail-header {
    height: auto;
    min-height: 4;
    padding: 1 2;
    background: $panel;
    border-bottom: solid $primary-darken-2;
}

#rel-title {
    height: 1;
    padding: 0 2;
    background: $primary-darken-3;
    color: $text-muted;
}

#rel-list {
    height: auto;
    max-height: 16;
    border-bottom: solid $primary-darken-2;
}

#notes-scroll {
    height: 1fr;
    padding: 0 1;
}

/* Dim non-navigable separator rows */
.rel-sep > Label {
    color: $text-muted;
    background: $surface-darken-1;
    padding: 0 2;
}

.rel-sep:hover > Label {
    background: $surface-darken-1;
}
"""


class ConceptApp(App):
    TITLE = "Concept Graph"
    SUB_TITLE = "↑↓ navigate  Enter/click follow  ← back  / search  q quit"
    CSS = APP_CSS

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("/", "focus_search", "Search"),
        Binding("escape", "focus_list", "List"),
        Binding("backspace,left", "go_back", "Back"),
        Binding("tab", "focus_rels", "Rels"),
    ]

    current: reactive[str] = reactive("", init=False)

    def __init__(self, graph: ConceptGraph) -> None:
        super().__init__()
        self.graph = graph
        self._history: list[str] = []

    # ── Layout ────────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="layout"):
            with Vertical(id="left"):
                yield Input(placeholder="Filter concepts…", id="search")
                yield ListView(id="concept-list")
            with Vertical(id="right"):
                yield Static("", id="detail-header", markup=True)
                yield Static(" Relationships", id="rel-title")
                yield ListView(id="rel-list")
                with ScrollableContainer(id="notes-scroll"):
                    yield Markdown("", id="notes")
        yield Footer()

    def on_mount(self) -> None:
        self._fill_concept_list()
        names = self.graph.sorted_names()
        if names:
            self.show_concept(names[0])
        self.query_one("#concept-list", ListView).focus()

    # ── Concept list ──────────────────────────────────────────────────────

    def _fill_concept_list(self, query: str = "") -> None:
        lv = self.query_one("#concept-list", ListView)
        lv.clear()
        q = query.lower()
        for name in self.graph.sorted_names():
            if q in name.lower():
                lv.append(ListItem(Label(name), name=name))

    def _sync_list_cursor(self, name: str) -> None:
        lv = self.query_one("#concept-list", ListView)
        for i, item in enumerate(lv.query(ListItem)):
            if item.name == name:
                lv.index = i
                return

    # ── Detail panel ──────────────────────────────────────────────────────

    def show_concept(self, name: str, add_history: bool = True) -> None:
        if name not in self.graph.concepts:
            return
        if add_history and self.current and self.current != name:
            self._history.append(self.current)
        self.current = name

        concept = self.graph.concepts[name]
        desc = concept.get("description", "")

        # Header
        self.query_one("#detail-header", Static).update(
            f"[bold]{name}[/bold]\n\n[dim]{desc}[/dim]"
        )

        # Relationships
        rl = self.query_one("#rel-list", ListView)
        rl.clear()

        out = sorted(self.graph.outgoing.get(name, []), key=lambda r: (r["type"], r["to"]))
        inc = sorted(self.graph.incoming.get(name, []), key=lambda r: (r["type"], r["from"]))

        def _color(rel_type: str) -> str:
            return REL_COLORS.get(rel_type, "white")

        if out:
            rl.append(ListItem(Label("[dim] ── outgoing ──[/dim]"), name="", classes="rel-sep"))
            for r in out:
                c = _color(r["type"])
                rl.append(ListItem(
                    Label(f"  [{c}]{r['type']:<12}[/{c}] → {r['to']}"),
                    name=f"goto:{r['to']}",
                ))

        if inc:
            rl.append(ListItem(Label("[dim] ── incoming ──[/dim]"), name="", classes="rel-sep"))
            for r in inc:
                c = _color(r["type"])
                rl.append(ListItem(
                    Label(f"  [{c}]{r['type']:<12}[/{c}] ← {r['from']}"),
                    name=f"goto:{r['from']}",
                ))

        if not out and not inc:
            rl.append(ListItem(Label("[dim]  (no relationships)[/dim]"), name=""))

        # Markdown notes
        self.query_one("#notes", Markdown).update(self.graph.get_notes(name))

        # Sync list cursor (clear filter if needed so the concept is visible)
        search = self.query_one("#search", Input)
        if search.value and search.value.lower() not in name.lower():
            search.value = ""
            self._fill_concept_list()
        self._sync_list_cursor(name)

    # ── Events ────────────────────────────────────────────────────────────

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        name = event.item.name or ""
        if event.list_view.id == "concept-list":
            if name:
                self.show_concept(name)
        elif event.list_view.id == "rel-list":
            if name.startswith("goto:"):
                target = name[5:]
                self.show_concept(target)
                self.query_one("#concept-list", ListView).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search":
            self._fill_concept_list(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search":
            self.query_one("#concept-list", ListView).focus()

    # ── Actions ───────────────────────────────────────────────────────────

    def action_focus_search(self) -> None:
        self.query_one("#search", Input).focus()

    def action_focus_list(self) -> None:
        self.query_one("#concept-list", ListView).focus()

    def action_focus_rels(self) -> None:
        self.query_one("#rel-list", ListView).focus()

    def action_go_back(self) -> None:
        if self._history:
            prev = self._history.pop()
            self.show_concept(prev, add_history=False)

    def action_quit(self) -> None:
        self.exit()


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    graph = ConceptGraph()
    if not graph.concepts:
        print("No concepts found. Make sure data/concepts.jsonl exists.")
        raise SystemExit(1)
    ConceptApp(graph).run()
