"""
tui/app.py — Textual TUI for claude-wiki.

This is the same two-pane interface as the original tui.py, but all data
access goes through WikiApiClient instead of reading files directly.

Because Textual already runs an asyncio event loop, httpx async calls
integrate naturally — the UI never blocks while waiting for the server.
"""

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.reactive import reactive
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Markdown, Static

from tui.api_client import WikiApiClient

REL_COLORS = {
    "broader":  "yellow",
    "narrower": "green",
    "related":  "cyan",
    "type":     "magenta",
    "instance": "blue",
}

APP_CSS = """
Screen {
    background: $surface;
}

#layout {
    layout: horizontal;
    height: 1fr;
}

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

    def __init__(self, api: WikiApiClient) -> None:
        super().__init__()
        self.api = api
        self._all_names: list[str] = []
        self._history: list[str] = []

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

    async def on_mount(self) -> None:
        self._all_names = await self.api.sorted_names()
        self._fill_concept_list()
        if self._all_names:
            await self.show_concept(self._all_names[0])
        self.query_one("#concept-list", ListView).focus()

    def _fill_concept_list(self, query: str = "") -> None:
        lv = self.query_one("#concept-list", ListView)
        lv.clear()
        q = query.lower()
        for name in self._all_names:
            if q in name.lower():
                lv.append(ListItem(Label(name), name=name))

    def _sync_list_cursor(self, name: str) -> None:
        lv = self.query_one("#concept-list", ListView)
        for i, item in enumerate(lv.query(ListItem)):
            if item.name == name:
                lv.index = i
                return

    async def show_concept(self, name: str, add_history: bool = True) -> None:
        concept = await self.api.get_concept(name)
        if concept is None:
            return

        if add_history and self.current and self.current != name:
            self._history.append(self.current)
        self.current = name

        self.query_one("#detail-header", Static).update(
            f"[bold]{concept.id}[/bold]\n\n[dim]{concept.description}[/dim]"
        )

        rl = self.query_one("#rel-list", ListView)
        rl.clear()

        rels = await self.api.get_relationships(name)
        if rels:
            out = sorted(rels.outgoing, key=lambda r: (r.type, r.to_id))
            inc = sorted(rels.incoming, key=lambda r: (r.type, r.from_id))

            def _color(rel_type: str) -> str:
                return REL_COLORS.get(str(rel_type), "white")

            if out:
                rl.append(ListItem(Label("[dim] ── outgoing ──[/dim]"), name="", classes="rel-sep"))
                for r in out:
                    c = _color(r.type)
                    rl.append(ListItem(
                        Label(f"  [{c}]{str(r.type.value):<12}[/{c}] → {r.to_id}"),
                        name=f"goto:{r.to_id}",
                    ))

            if inc:
                rl.append(ListItem(Label("[dim] ── incoming ──[/dim]"), name="", classes="rel-sep"))
                for r in inc:
                    c = _color(r.type)
                    rl.append(ListItem(
                        Label(f"  [{c}]{str(r.type.value):<12}[/{c}] ← {r.from_id}"),
                        name=f"goto:{r.from_id}",
                    ))

            if not out and not inc:
                rl.append(ListItem(Label("[dim]  (no relationships)[/dim]"), name=""))

        notes = concept.notes or f"# {concept.id}\n\n{concept.description}\n"
        self.query_one("#notes", Markdown).update(notes)

        search = self.query_one("#search", Input)
        if search.value and search.value.lower() not in name.lower():
            search.value = ""
            self._fill_concept_list()
        self._sync_list_cursor(name)

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        name = event.item.name or ""
        if event.list_view.id == "concept-list":
            if name:
                await self.show_concept(name)
        elif event.list_view.id == "rel-list":
            if name.startswith("goto:"):
                target = name[5:]
                await self.show_concept(target)
                self.query_one("#concept-list", ListView).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search":
            self._fill_concept_list(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search":
            self.query_one("#concept-list", ListView).focus()

    def action_focus_search(self) -> None:
        self.query_one("#search", Input).focus()

    def action_focus_list(self) -> None:
        self.query_one("#concept-list", ListView).focus()

    def action_focus_rels(self) -> None:
        self.query_one("#rel-list", ListView).focus()

    async def action_go_back(self) -> None:
        if self._history:
            prev = self._history.pop()
            await self.show_concept(prev, add_history=False)

    def action_quit(self) -> None:
        self.exit()
