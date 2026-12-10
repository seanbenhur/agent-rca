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

## The three tracing backends, as built

`rca-langfuse-traces`, `rca-langsmith-traces` and `rca-braintrust-traces` were written independently against each vendor's own documentation, and they do not share a query shape. That is the point: Langfuse reads observations grouped by trace, LangSmith queries a run tree through one filter endpoint, Braintrust runs SQL over log tables with three result shapes. Copying one product's endpoints into another's skill is how a specialist produces confident nonsense.

Adding the second and third did not change the coordinator or the evidence record, which is the check that this structure works. A fourth backend, or a second log source, follows the same checklist.

## What the coordinator needs from any new specialist

- the correlation keys it can match on,
- the time semantics (ingest lag, timezone),
- whether it can answer "was this failing at time T" with a query the report can cite,
- the shape of a locator a reviewer can reopen without the agent.
