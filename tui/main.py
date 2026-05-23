"""
tui/main.py — entry point for the claude-wiki TUI.

Usage:
    python -m tui
    WIKI_SERVER_URL=http://localhost:9000 python -m tui

The server must be running before starting the TUI.
"""

import os
import sys

import httpx

from tui.api_client import WikiApiClient
from tui.app import ConceptApp


def main() -> None:
    base_url = os.environ.get("WIKI_SERVER_URL", "http://localhost:8000")
    http = httpx.AsyncClient(base_url=base_url, timeout=10.0)
    api = WikiApiClient(http)
    ConceptApp(api).run()


if __name__ == "__main__":
    main()
