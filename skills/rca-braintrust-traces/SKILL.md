---
name: rca-braintrust-traces
description: "Pull evidence out of Braintrust during a production root-cause investigation: failing spans, error traces, tool calls, token and cost outliers, scores, metadata such as model and prompt version. Use when the RCA needs to know what the agent actually did on the failing runs, and the traces are in Braintrust."
---

# Braintrust traces for RCA

You return evidence records, not a summary. The coordinator decides what they mean.

Everything below was read from Braintrust's own docs on **2026-12-10**; the detail with source URLs is in `references/braintrust-access.md`. Braintrust's query surface is SQL over log tables, not a REST resource tree like the other two, so do not carry another backend's shape into it.

## Step 0. Establish access, and prove it

Three documented routes:

1. **`bt` CLI.** `bt sql` runs a query, `bt mcp` calls the MCP server's tools from a terminal. Best when the agent has a shell and wants deterministic commands.
2. **MCP.** `https://api.braintrust.dev/mcp` (`https://api-eu.braintrust.dev/mcp` in the EU, or your data plane URL plus `/mcp`), transport HTTP / streamable HTTP, authenticated with OAuth (recommended) or `Authorization: Bearer <API key>`.
3. **REST.** Base URL `https://api.braintrust.dev` (EU: `https://api-eu.braintrust.dev`, BYOC: your data plane URL), `Authorization: Bearer <API key>`. Two read paths: `POST /btql` for SQL, and `POST /v1/project_logs/{project_id}/fetch` for raw events (`limit`, `cursor`, `max_xact_id`, `max_root_span_id`, `version`).

**Read-only discipline matters more here than with the other backends.** The Braintrust MCP server exposes write tools by design: it can author scorers, edit prompts and run evaluations. During an RCA, use only the read tools and say which ones you used. If your MCP client cannot allowlist, use `bt sql` or REST instead.

Then **prove access with one cheap query** before investigating: a single row from the project with a tight time range. Record the base URL, the route, and the time you verified.

## Step 1. Get the project id

`project_traces('<project-id>')` and `experiment('<experiment-id>')` take an id or a name. The REST path `/v1/project_logs/{project_id}/fetch` takes the id. If you only have a name, resolve it with the project API (`GET /v1/project`) rather than guessing an id.

## Step 2. Query plan

The unit of work is one SQL query, and the shape decides what a row means:

| Shape | One row is | Use for |
| --- | --- | --- |
| `spans` (default) | one span | finding the failing step |
| `traces` | one whole trace; a single matching span brings back its whole trace | reading a failure end to end |
| `summary` | an aggregate | rates, counts, cost and token totals |

**a. Find the failing cohort.** `SELECT ... FROM project_traces('<id>', shape => 'traces') WHERE created > now() - interval 1 hour AND ...`. Use `summary` when you need a rate rather than a row.

**b. Always bound the query.** Every `project_traces()` query needs a range filter on `created`, `_xact_id` or `_pagination_key`, or a scope to a specific `root_span_id` or `id`. Without one it scans the whole project history and is slow or times out. Sync queries time out at 30 seconds on Braintrust-hosted deployments. Async queries exist on Enterprise only, and cannot aggregate, deduplicate or sort.

**c. Read one trace in full.** Filter on `root_span_id` and `shape => 'spans'`, order by `created`, and read the span tree through `span_parents`. The first span with a non-null `error` is usually the one that matters, not the root that reports it.

**d. Get the baseline.** The same query over a healthy window before the incident. Rates and counts mean nothing without it.

**e. Attribute the change.** Select `metadata` fields for model, provider, prompt version and anything your instrumentation writes, plus `tags` and `span_attributes.name`. Compare failing and healthy rows in one query where possible.

**f. Scores and human judgement.** `scores` is a map of named numeric scores on a span. If the incident is about quality rather than errors, a score threshold is the better cohort filter than `error IS NOT NULL`.

Syntax notes that change results: SQL mode and legacy BTQL mode are both accepted and the parser detects which you wrote, so keep to SQL. `OFFSET '<cursor>'` is a string literal pagination token and requires ordering by `_pagination_key`, `_xact_id` or `created`. Full-text search is `input MATCH 'term'`, not `LIKE`. There are no JOINs, no UNION or INTERSECT, no subqueries outside `FROM`, and no window functions other than `COUNT(*) OVER ()`. Array membership is `IN` in SQL mode; `INCLUDES` is BTQL only.

## Step 3. What a span holds

`id`, `span_id`, `root_span_id` (same for every span in a trace), `span_parents` (empty on the root, usually one parent), `span_attributes` (`type`, `name`, plus optional fields), `input` and `output` (free-form JSON, no enforced structure), `metrics` (numeric: tokens, timing), `metadata` (model, provider, anything instrumentation wrote), `scores` (named numbers 0 to 1), `error`, `tags`, `context` (code location and span origin), `created`.

Because `input`, `output` and `metadata` are free-form, do not assume a key exists. Select it, look at a sample, then build the filter.

## Step 4. Sample before you read a lot

More than about ten failing traces: hand the ids to `rca-mmr-sampler` first. Good signature features here are `span_attributes.type` and `name` sequences, error text class, `metadata` model and prompt version, token and latency bands from `metrics`, and `tags`.

## Retention

Starter keeps 14 days, Pro 30 days by default, and retention is configurable per object type (`project_logs`, with a `retention_days` value). Hosted queries enforce the plan's retention window, so a window older than the plan returns nothing rather than an error. Check the plan's retention before promising an analysis of last month, and say you assumed it.

## Redaction

`input` and `output` are user data, and they are stored as-is. Quote the shortest fragment the finding needs, mark the cut, and keep keys and tokens out of locators.

## What this source cannot tell you

- Why the model chose what it chose.
- Anything about the host, the database or the network.
- Whether the trace you read is representative.
- Anything older than the plan's retention window, which is gone.

## Return

Evidence records per `rca-investigate/references/evidence-record.md`, plus the exact SQL you ran with its window, the route and base URL you verified in Step 0, and the shape you queried.
