# expand-data

Adds new concepts and relationships to the claude-wiki concept graph on a topic provided by the user.

## When invoked

The user may pass the topic as an argument (e.g. `/expand-data databases`) or say nothing, in which case you must ask them for the topic before proceeding.

## Steps

1. **Get the topic.** If the user supplied it as an argument, use it. Otherwise ask: "What topic would you like to expand the concept graph with?"

2. **Read the current graph.** Call the API to understand what already exists:
   - `curl -s http://localhost:8000/concepts` — all concept IDs and descriptions
   - `curl -s http://localhost:8000/relationships` — all relationships

   Use `WIKI_SERVER_URL` env var as the base URL if set, otherwise default to `http://localhost:8000`.

3. **Design new concepts.** Generate 6–10 new concepts related to the topic that do not duplicate existing ones. For each concept decide:
   - `id`: lowercase hyphen-separated slug, e.g. `relational-database`
   - `description`: one clear, informative sentence
   - `notes`: (optional) 2–4 sentences of markdown detail; leave empty string if not needed

4. **Design relationships.** For each new concept, identify at least one relationship to an existing concept or another new concept. Use the correct type:
   - `broader` — the target is a more general concept
   - `narrower` — the target is a more specific concept
   - `related` — concepts are associated but neither contains the other
   - `type` — the source is a kind/category of the target
   - `instance` — the source is a specific example of the target

5. **Add the concepts.** For each new concept POST to the API:
   ```
   curl -s -X POST http://localhost:8000/concepts \
     -H "Content-Type: application/json" \
     -d '{"id": "<id>", "description": "<description>", "notes": "<notes>"}'
   ```
   Check each response. If a concept already exists (409), skip it and note that it was skipped.

6. **Add the relationships.** For each relationship POST to the API:
   ```
   curl -s -X POST http://localhost:8000/relationships \
     -H "Content-Type: application/json" \
     -d '{"from_id": "<from>", "to_id": "<to>", "type": "<type>"}'
   ```
   If a relationship already exists (409), skip it silently.

7. **Report.** Tell the user:
   - How many concepts were added (and which ones were skipped as duplicates)
   - How many relationships were added
   - A brief summary of how the new concepts fit into the graph

## Notes

- Concept IDs must match the pattern `^[a-z][a-z0-9-]*$` (lowercase, hyphens only, starts with a letter).
- Do not add a concept whose ID already exists in the graph — check step 2 carefully.
- Prefer depth over breadth: a focused set of well-connected concepts is better than many isolated ones.
- If the API is unreachable, tell the user to start the server with `uv run uvicorn server.main:app --reload`.
