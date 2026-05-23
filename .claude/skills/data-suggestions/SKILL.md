# data-suggestions

Examines the current claude-wiki concept graph and suggests new topics that would complement and enrich it.

## When invoked

Run immediately — no user input is required. If the user passes an optional focus area as an argument (e.g. `/data-suggestions math`), bias suggestions toward that area.

## Steps

1. **Read the current graph.** Fetch from the API:
   - `curl -s http://localhost:8000/concepts` — all concept IDs and descriptions
   - `curl -s http://localhost:8000/relationships` — all relationships

   Use `WIKI_SERVER_URL` env var as the base URL if set, otherwise default to `http://localhost:8000`.

2. **Analyse the graph structure.** Identify:
   - What broad domains are already represented (e.g. programming, biology, mathematics)?
   - Which concepts have few or no relationships (isolated nodes)?
   - Which domains feel shallow — present but with only 1–2 concepts?
   - What neighbouring topics are implied by existing concepts but not yet present?

3. **Generate suggestions.** Produce 5–8 topic suggestions. For each suggestion include:
   - **Topic name** — a clear label for the new area (e.g. "Data Structures")
   - **Why it fits** — one sentence explaining how it connects to existing concepts
   - **Example concepts to add** — 4–6 concrete concept IDs and one-line descriptions that would make up this topic
   - **Relationship hooks** — which existing concepts the new ones would link to, and with what relationship type

4. **Present the suggestions** in a clean, readable format. Group them loosely from most to least connected to the existing graph (most connected = easiest to integrate, add first).

5. **Optionally rank** by asking the user if they'd like to act on any suggestion immediately — if yes, tell them to run `/expand-data <topic>`.

## Notes

- Do not suggest topics that are already well-represented in the graph.
- Prefer topics that would add at least 3–4 relationships to existing concepts, not isolated clusters.
- If the graph is empty or the API is unreachable, tell the user to run `uv run migrate.py` and `uv run uvicorn server.main:app --reload` first.
