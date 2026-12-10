---
name: rca-langsmith-traces
description: "Pull evidence out of LangSmith during a production root-cause investigation: failing runs, error spans, tool calls, token and cost outliers, prompt versions, feedback. Use when the RCA needs to know what the agent actually did on the failing runs, and the traces are in LangSmith."
---

# LangSmith traces for RCA

You return evidence records, not a summary. The coordinator decides what they mean.

Everything below was read from LangChain's own docs on **2026-12-10**; the detail with source URLs is in `references/langsmith-access.md`. This product moves fast and its endpoint generation changed twice in 2026 (v1 to v2, and the SmithDB migration), so re-check the live spec if a call fails structurally.

## Step 0. Establish access, and prove it

Three documented routes. Use the first your agent can actually reach:

1. **SDK.** `runs.query` (Python `langsmith>=0.10.15`, TypeScript `>=0.8.9`). It replaced `list_runs` / `read_run`, which LangSmith Cloud removes on 2027-02-15.
2. **Remote MCP.** `https://api.smith.langchain.com/mcp`, with regional hosts for EU, APAC, AWS and Azure, and `<data_plane_url>/api/mcp` for BYOC. Interactive clients use OAuth 2.1; programmatic clients send `X-Api-Key`. The server is self-describing, so read `tools/list` for names and schemas rather than assuming them. The older standalone MCP server is deprecated.
3. **REST.** `POST /api/v2/runs/query` on `https://api.smith.langchain.com`, with the `X-Api-Key` header.

Self-hosted LangSmith needs v0.16 or later for the v2 query path.

**One thing to settle before you build a plan.** The SDK reference describes this operation as "GET with body payload", while the OpenAPI block on the same documentation page declares `post /api/v2/runs/query`. Do not guess: make one cheap call both ways, record which one your deployment accepted, and use that for the rest of the investigation. Put the result in the evidence record's caveats if it differs from the docs.

Keys come from the environment or the user's vault. Never print one, and never put one in a locator.

## Step 1. Resolve the project to an id

The v2 query takes `project_ids`, and those are session ids, not names. Resolve the name first with `GET /api/v2/sessions?name=<project-name>` and read `items[0].id`. The list pages with `next_cursor`, which is null on the last page, and a cursor is only valid with the same query.

Getting this wrong returns an empty result, and an empty result read as "no errors" is the most expensive mistake in the investigation.

## Step 2. Query plan

**a. Find the failing cohort.** `POST /api/v2/runs/query` with `project_ids`, `min_start_time` and `max_start_time`, `has_error: true` or an explicit `filter`, and `selects` for the fields you want. Three behaviours will bite you if you skip them:

- **Without `min_start_time` it looks back one day only.** Always pass a window. One query can span at most 401 days.
- **Without `selects` it returns only the run `id`.** Field names are uppercase (`NAME`, `RUN_TYPE`, `STATUS`, `ERROR`, `START_TIME`, `TOTAL_TOKENS`, `TOTAL_COST`); confirm the accepted set against the live spec.
- **Filters are three different things.** `filter` matches the run itself, `trace_filter` matches its trace root, `tree_filter` requires a match anywhere in the tree, and they combine with AND. Use `tree_filter` when the symptom lives in a child span but you need the trace.

Filter syntax: v2 expressions such as `run_type:llm AND latency:>5`, dotted paths for metadata (`metadata.env:prod`), and quoted values for anything with a space. On deployments that route to the legacy backend, v2 expressions return **501** and you have to fall back to function-style filters. `ai_search` and `sem_filter` exist for semantic matching; `ai_search` needs organization consent and `Accept: text/event-stream` or the request returns 406. You almost never need either for an RCA.

**b. Read one trace in full.** A trace is a tree of runs sharing a `trace_id`, ordered by `dotted_order`. Query with `filter` on the trace id, or `ids` for specific runs, and select the fields you need. Read the tree in order; the first failing run in `dotted_order` is usually the interesting one, not the root that reports the error.

**c. Get the baseline.** The same project and run type over a healthy window before the incident, same tags or release where possible. A failure count with no baseline is not evidence.

**d. Attribute the change.** Compare `tags`, `extra`, prompt references, model names, and `session_id` between failing and healthy runs. Ask for these fields on the baseline read in the same call; it costs nothing extra.

**e. Feedback.** `GET /api/v1/feedback` lists feedback newest first and requires at least one of `run`, `key`, or `session`. Human corrections are the strongest signal for "what counts as wrong here", so if the incident is about quality rather than errors, look here before reading more traces.

## Step 3. What a run holds

`id`, `name`, `run_type` (`llm`, `chain`, `tool`, `retriever`, ...), `inputs`, `outputs`, `error`, `status` (`error`, `pending`, `success`), `start_time`, `end_time`, `trace_id` (equal to the root run's id), `parent_run_id`, `child_run_ids`, `dotted_order`, `tags`, `total_tokens` / `prompt_tokens` / `completion_tokens`, `total_cost`, `first_token_time` (streaming LLM runs only), `session_id`, `extra`, `events` for streaming.

Missing fields are findings too: a run with no `session_id` came from a code path that bypassed the usual instrumentation.

## Step 4. Sample before you read a lot

More than about ten failing traces: stop and hand the ids to `rca-mmr-sampler`. The signature features for LangSmith are `run_type` sequence, error text class, `name`, tags, token and latency bands, and session cohort.

## Retention and volume

- Each trace sits in a retention tier: **base 14 days**, **extended 180 days** on Cloud, with BYOC and self-hosted defaulting to 14 and 400 days and Enterprise able to pick 30 to 400. When the period ends the trace is deleted and cannot be recovered.
- So check the window against retention **before** promising an analysis of last month. Say which tier you are assuming and that you did not verify it.
- Rate limits return HTTP 429. For a large export use LangSmith's bulk export rather than paging the query endpoint.
- I found no documented ingest lag figure for the query API. Do not assume traces are visible immediately: produce or identify one run from the last few minutes and confirm it is there before concluding "nothing happened".

## Redaction

`inputs` and `outputs` are user data. Quote the shortest fragment the finding needs, mark the cut, and never put a token, a cookie or a full personal record into a locator.

## What this source cannot tell you

- Why the model chose what it chose.
- Anything about the host, the database or the network. An error span is the symptom; pod and DB logs hold the cause.
- Whether the run you read is representative. That is the sampler's job.
- Anything older than the retention tier, which is gone.

## Return

Evidence records per `rca-investigate/references/evidence-record.md`, plus the ids you read in full versus only counted, the exact queries with windows, and the route and HTTP method you verified in Step 0.
