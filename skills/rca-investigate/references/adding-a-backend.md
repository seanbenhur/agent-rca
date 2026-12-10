# Adding a backend

The coordinator does not know any backend's syntax. It knows the evidence record shape and the specialist brief. So a new backend is a new skill folder, and nothing else changes.

## Checklist for a new specialist

1. **One folder**, `rca-<backend>-<kind>/SKILL.md`, with frontmatter `name` and a `description` that says when to load it.
2. **A verification step first.** Before any query, the skill proves it can reach the backend and records what it verified and when. A skill that assumes access fails silently at the worst moment.
3. **The documented read path only.** Name the endpoints, methods or commands from the vendor's own documentation, with the date you checked them and the URL. If a parameter is uncertain, the skill says so and tells the agent to confirm it against the live schema rather than guess.
4. **A query plan tied to RCA questions**, not a feature tour. "Find the failing cohort, then read one trace in full, then compare with the healthy baseline" beats a list of every endpoint.
5. **Return `references/evidence-record.md` records.** No prose summaries as the primary output.
6. **Redaction and read-only rules** stated in the skill, not assumed.
7. **A "what this source cannot tell you" section.** Every source has a blind spot; naming it stops the coordinator from treating silence as absence.

## Candidates for the next specialists

The idea covers Braintrust, Langfuse and LangSmith. Langfuse is written. For the other two, the work is the same shape: find the documented read API, confirm it live with one cheap call, then write the query plan. Do not copy the Langfuse skill's endpoint names into another product's skill.

## What the coordinator needs from any new specialist

- the correlation keys it can match on,
- the time semantics (ingest lag, timezone),
- whether it can answer "was this failing at time T" with a query the report can cite,
- the shape of a locator a reviewer can reopen without the agent.
