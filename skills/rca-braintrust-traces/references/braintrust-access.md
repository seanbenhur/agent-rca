# Braintrust access, as verified on 2026-12-10

Read from Braintrust's documentation on that date. Sources at the bottom.

## Hosts and auth

| Region | Base URL | MCP endpoint |
| --- | --- | --- |
| US | `https://api.braintrust.dev` | `https://api.braintrust.dev/mcp` |
| EU | `https://api-eu.braintrust.dev` | `https://api-eu.braintrust.dev/mcp` |
| BYOC | your data plane URL | your API URL plus `/mcp` |

Auth: `Authorization: Bearer <API key>`, created in Settings > API keys. The OpenAPI 3.1.1 spec is published at the braintrust-openapi repository on GitHub; nullable fields use the OpenAPI 3.1 form.

## Query surface

`POST /btql` runs SQL over traces, experiments and datasets and returns rows in one response.

Request fields: `query` (string or structured object), `fmt` (`json`, `jsonl`, `parquet`; default `json`), `lint_mode` (`default` or `strict`), `version` (a decimal `_xact_id` or 16-character hex version id, or `"0"` for an empty snapshot), `audit_log` (returns row history instead of rows), `tz_offset`.

Data sources are table functions: `project_traces('<id>', shape => 'traces' | 'spans' | 'summary')`, `project_logs(...)`, `experiment('<id>', shape => ...)`, `dataset(...)`. A name or an id is accepted.

Shapes: `spans` (default, one row per span), `traces` (one row per trace, and a single matching span brings its whole trace), `summary` (aggregates).

Constraints worth knowing before writing a query:

- Every `project_traces()` query needs a range filter (`created`, `_xact_id`, `_pagination_key`) or a scope to a specific `root_span_id` / `id`. Otherwise it scans the project history and is slow or times out.
- Sync queries time out after 30 seconds on Braintrust-hosted deployments. Async queries are Enterprise-only and cannot aggregate, deduplicate or sort.
- Pagination is `OFFSET '<cursor>'` with a string literal token, and requires ordering by `_pagination_key`, `_xact_id` or `created`.
- Full-text search is the `MATCH` infix operator. `INCLUDES` and `CONTAINS` are BTQL-only.
- Unsupported in SQL mode: `JOIN`, `UNION` / `INTERSECT` / `EXCEPT`, window expressions other than `COUNT(*) OVER ()`, subqueries outside `FROM`, `PIVOT` with explicit value lists.
- Two syntax styles are parsed automatically: SQL (starts with `SELECT`, `WITH`) and legacy BTQL (clause keys like `select:`). Prefer SQL.

## Raw event fetch

`POST /v1/project_logs/{project_id}/fetch` (GET form on the same path) with body fields `limit`, `cursor`, `max_xact_id`, `max_root_span_id`, `version`, returning `events[]`. Braintrust's docs point to `/btql` for anything more complex.

## Span data model

`id`, `span_id`, `root_span_id` (shared by every span in a trace), `span_parents` (empty on root, usually one parent), `span_attributes` (`type`, `name`, plus optional fields), `input`, `output` (free-form JSON), `metrics` (string to number: tokens, timing), `metadata` (string to any: model, provider), `scores` (string to number 0-1), `error`, `tags`, `context` (code location, span origin).

`input` and `output` are free-form: the backend enforces no structure, so key names depend on the instrumentation.

## MCP

Hosted, nothing to install. OAuth 2.0 with dynamic client registration, metadata at `/.well-known/oauth-authorization-server` on the same host, or an API key in the `Authorization` header. Transport is HTTP / streamable HTTP; SSE-only clients cannot connect. The server exposes read and write tools (it can author scorers and prompts, configure Topics, run evals), so an RCA must restrict itself to reads. Tools seen in the docs include `send_feedback`.

## CLI

`bt` provides `bt sql` for queries, `bt mcp` to call MCP tools from a terminal, `bt feedback` for docs feedback. Braintrust's guidance: MCP when the tool has no authenticated shell, `bt` CLI for repeatable scripted work.

## Retention

Starter keeps 14 days and Pro 30 days by default; retention policies are configurable per object type, for example `project_logs` with `retention_days: 365`. Hosted queries enforce the plan's retention window across the board, so older windows return nothing.

## Sources

- https://docs.braintrust.dev/api-reference
- https://docs.braintrust.dev/api-reference/query
- https://docs.braintrust.dev/reference/sql
- https://docs.braintrust.dev/reference/sql/query-structure
- https://docs.braintrust.dev/reference/sql/best-practices
- https://docs.braintrust.dev/api-reference/logs/fetch-project-logs-post-form
- https://docs.braintrust.dev/integrations/developer-tools/mcp
- https://docs.braintrust.dev/admin/data-management/retention
- https://docs.braintrust.dev/plans-and-limits
- https://github.com/braintrustdata/braintrust-spec (instrumentation guide, span data model)
