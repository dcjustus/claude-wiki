"""
gui/app.py — desktop GUI client for claude-wiki using customtkinter.

Connects to the REST API server (WIKI_SERVER_URL, default http://localhost:8000).
Run with: uv run python -m gui
"""

import os
import threading
import tkinter as tk

import customtkinter as ctk
import httpx

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

API_BASE = os.environ.get("WIKI_SERVER_URL", "http://localhost:8000")
SIDEBAR_W = 260


def _client() -> httpx.Client:
    return httpx.Client(base_url=API_BASE, timeout=8.0)


class ConceptApp:
    def run(self) -> None:
        self.root = ctk.CTk()
        self.root.title("claude-wiki")
        self.root.geometry("1000x660")
        self.root.minsize(700, 480)

        self._all_concepts: list[dict] = []
        self._selected: str | None = None

        self._build_ui()
        self._load_concepts()
        self.root.mainloop()

    # ------------------------------------------------------------------ layout

    def _build_ui(self) -> None:
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # ---- sidebar ----
        sidebar = ctk.CTkFrame(self.root, width=SIDEBAR_W, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_rowconfigure(2, weight=1)
        sidebar.grid_propagate(False)

        ctk.CTkLabel(sidebar, text="claude-wiki", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="#89b4fa").grid(row=0, column=0, padx=16, pady=(18, 6), sticky="w")

        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", self._on_search)
        search = ctk.CTkEntry(sidebar, placeholder_text="Search concepts…",
                              textvariable=self._search_var)
        search.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="ew")
        sidebar.grid_columnconfigure(0, weight=1)

        self._listbox = tk.Listbox(
            sidebar,
            bg="#1e1e2e", fg="#cdd6f4",
            selectbackground="#313244", selectforeground="#89b4fa",
            relief="flat", bd=0, highlightthickness=0,
            font=("Cascadia Code", 11),
            activestyle="none",
        )
        self._listbox.grid(row=2, column=0, sticky="nsew", padx=(6, 0), pady=(0, 6))
        self._listbox.bind("<<ListboxSelect>>", self._on_select)

        scrollbar = ctk.CTkScrollbar(sidebar, command=self._listbox.yview)
        scrollbar.grid(row=2, column=1, sticky="ns", pady=(0, 6))
        self._listbox.configure(yscrollcommand=scrollbar.set)

        refresh_btn = ctk.CTkButton(sidebar, text="↺  Refresh", width=SIDEBAR_W - 20,
                                    command=self._load_concepts)
        refresh_btn.grid(row=3, column=0, columnspan=2, padx=10, pady=(0, 12))

        # ---- detail panel ----
        detail = ctk.CTkFrame(self.root, corner_radius=0, fg_color="transparent")
        detail.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        detail.grid_rowconfigure(1, weight=1)
        detail.grid_columnconfigure(0, weight=1)

        # title + description
        header = ctk.CTkFrame(detail, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 0))
        header.grid_columnconfigure(0, weight=1)

        self._title_label = ctk.CTkLabel(
            header, text="Select a concept", anchor="w",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        self._title_label.grid(row=0, column=0, sticky="ew")

        self._desc_label = ctk.CTkLabel(
            header, text="", anchor="w", wraplength=640,
            text_color="#6c7086", font=ctk.CTkFont(size=13),
        )
        self._desc_label.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        # scrollable body (relationships + notes)
        self._body = ctk.CTkScrollableFrame(detail, fg_color="transparent")
        self._body.grid(row=1, column=0, sticky="nsew", padx=24, pady=12)
        self._body.grid_columnconfigure(0, weight=1)

        # ---- status bar ----
        self._status_var = tk.StringVar(value="Connecting…")
        status_bar = ctk.CTkLabel(self.root, textvariable=self._status_var,
                                  anchor="w", text_color="#6c7086",
                                  font=ctk.CTkFont(size=11))
        status_bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 6))

    # ------------------------------------------------------------------ data

    def _load_concepts(self) -> None:
        self._status("Loading…")
        threading.Thread(target=self._fetch_concepts, daemon=True).start()

    def _fetch_concepts(self) -> None:
        try:
            with _client() as http:
                resp = http.get("/concepts")
            resp.raise_for_status()
            concepts = resp.json()
            self.root.after(0, self._populate_list, concepts)
        except httpx.ConnectError:
            self.root.after(0, self._status,
                            f"Cannot reach server at {API_BASE} — is it running?")
        except Exception as exc:
            self.root.after(0, self._status, f"Error: {exc}")

    def _populate_list(self, concepts: list[dict]) -> None:
        self._all_concepts = sorted(concepts, key=lambda c: c["id"])
        self._render_list(self._all_concepts)
        count = len(concepts)
        self._status(f"{count} concept{'s' if count != 1 else ''} loaded from {API_BASE}")

    def _render_list(self, concepts: list[dict]) -> None:
        self._listbox.delete(0, tk.END)
        for c in concepts:
            self._listbox.insert(tk.END, f"  {c['id']}")

    def _on_search(self, *_) -> None:
        q = self._search_var.get().lower()
        filtered = [c for c in self._all_concepts if q in c["id"].lower()
                    or q in c.get("description", "").lower()]
        self._render_list(filtered)

    def _on_select(self, _event) -> None:
        sel = self._listbox.curselection()
        if not sel:
            return
        text = self._listbox.get(sel[0]).strip()
        if text != self._selected:
            self._selected = text
            threading.Thread(target=self._fetch_detail, args=(text,), daemon=True).start()

    def _fetch_detail(self, concept_id: str) -> None:
        try:
            with _client() as http:
                concept = http.get(f"/concepts/{concept_id}").json()
                rels = http.get(f"/concepts/{concept_id}/relationships").json()
            self.root.after(0, self._render_detail, concept, rels)
        except Exception as exc:
            self.root.after(0, self._status, f"Error loading {concept_id}: {exc}")

    # ------------------------------------------------------------------ rendering

    def _render_detail(self, concept: dict, rels: dict) -> None:
        self._title_label.configure(text=concept["id"])
        self._desc_label.configure(text=concept.get("description", ""))

        for widget in self._body.winfo_children():
            widget.destroy()

        row = 0
        outgoing = rels.get("outgoing", [])
        incoming = rels.get("incoming", [])

        if outgoing or incoming:
            self._section(self._body, "Relationships", row); row += 1
            for r in outgoing:
                self._rel_row(self._body, row, r["type"], "→", r["to_id"]); row += 1
            for r in incoming:
                self._rel_row(self._body, row, r["type"], "←", r["from_id"]); row += 1

        notes = concept.get("notes", "").strip()
        if notes:
            self._section(self._body, "Notes", row); row += 1
            notes_box = ctk.CTkTextbox(
                self._body, wrap="word", height=min(300, 20 + notes.count("\n") * 18 + 40),
                fg_color="#313244", font=ctk.CTkFont(family="Cascadia Code", size=12),
                border_width=0,
            )
            notes_box.grid(row=row, column=0, sticky="ew", pady=(0, 8)); row += 1
            notes_box.insert("0.0", notes)
            notes_box.configure(state="disabled")

    def _section(self, parent: ctk.CTkScrollableFrame, title: str, row: int) -> None:
        ctk.CTkLabel(
            parent, text=title.upper(), anchor="w",
            text_color="#6c7086", font=ctk.CTkFont(size=11, weight="bold"),
        ).grid(row=row, column=0, sticky="ew", pady=(16, 4))

    _TYPE_COLORS = {
        "broader": "#f9e2af", "narrower": "#a6e3a1",
        "related": "#89dceb", "type": "#cba6f7", "instance": "#89b4fa",
    }

    def _rel_row(self, parent: ctk.CTkScrollableFrame, row: int,
                 rel_type: str, arrow: str, target: str) -> None:
        frame = ctk.CTkFrame(parent, fg_color="#313244", corner_radius=6)
        frame.grid(row=row, column=0, sticky="ew", pady=2)
        frame.grid_columnconfigure(2, weight=1)

        color = self._TYPE_COLORS.get(rel_type, "#cdd6f4")
        ctk.CTkLabel(frame, text=rel_type, width=72, anchor="center",
                     text_color=color, font=ctk.CTkFont(size=12)).grid(
            row=0, column=0, padx=(8, 4), pady=4)

        ctk.CTkLabel(frame, text=arrow, text_color="#6c7086",
                     font=ctk.CTkFont(size=12)).grid(row=0, column=1, padx=4)

        link = ctk.CTkLabel(frame, text=target, anchor="w",
                            text_color="#89b4fa", font=ctk.CTkFont(size=12),
                            cursor="hand2")
        link.grid(row=0, column=2, padx=(4, 8), pady=4, sticky="w")
        link.bind("<Button-1>", lambda _e, cid=target: self._navigate(cid))

    def _navigate(self, concept_id: str) -> None:
        for i in range(self._listbox.size()):
            if self._listbox.get(i).strip() == concept_id:
                self._listbox.selection_clear(0, tk.END)
                self._listbox.selection_set(i)
                self._listbox.see(i)
                self._selected = concept_id
                threading.Thread(target=self._fetch_detail, args=(concept_id,), daemon=True).start()
                return

    def _status(self, msg: str) -> None:
        self._status_var.set(msg)
