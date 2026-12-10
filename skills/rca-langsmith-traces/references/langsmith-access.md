# LangSmith access, as verified on 2026-12-10

Read from LangChain's documentation on that date. LangSmith changed its API generation twice in 2026 (v1 to v2 endpoints, and the SmithDB migration), so treat this as a starting point to confirm, not a fixed contract.

## Hosts and auth

- Cloud: `https://api.smith.langchain.com`. Regional: `eu.api.smith.langchain.com`, `apac.api.smith.langchain.com`, `aws.api.smith.langchain.com`, `azure.api.smith.langchain.com`.
- BYOC data plane: `https://<data_plane_url>/api/mcp` for MCP; API host per data plane.
- Self-hosted: `/api/mcp` on the instance, v0.16 or later for the v2 query path.
- Auth: `X-Api-Key: <LangSmith API key>`.

## The query operation

`POST /api/v2/runs/query` in the OpenAPI block. The SDK method (`query_v2` / `runs.query`) is described as "GET with body payload". Confirm which your deployment accepts with one call before relying on either.

Parameters seen in the SDK signature: `ai_search`, `cursor`, `filter`, `has_error`, `ids`, `include_subtree_usage`, `is_root`, `max_feedback_modified_at`, `max_start_time`, `min_feedback_modified_at`, `min_start_time`, `page_size`, `project_ids`, `reference_dataset_id`, `selects`, `sem_filter`, `trace_filter`, `tree_filter`.

Documented behaviours:

- Without `min_start_time`, the query looks back 1 day.
- One query spans at most 401 days.
- Without `selects`, only the run `id` is returned. `selects` uses uppercase field names.
- `project_ids` takes session ids. Resolve a name with `GET /api/v2/sessions?name=<name>` and read `items[0].id`. The list pages with `next_cursor`, null on the last page, and a cursor is only valid with the same query.
- `filter`, `trace_filter` and `tree_filter` combine with AND. `tree_filter` matches any run in the trace tree.
- v2 filter expressions (`run_type:llm AND latency:>5`, `metadata.env:prod`, quoted values for spaces or colons) return **501** on deployments routed to the legacy backend; those need function-style filters.
- `ai_search` requires organization consent and `Accept: text/event-stream` (406 otherwise), and cannot combine with `sem_filter` or explicit filters.
- `runs.query` replaces `list_runs` / `read_run`; Cloud removes the old methods on 2027-02-15, self-hosted in v0.19.

## Other reads

- Projects / experiments list: `GET /api/v2/sessions`, cursor-paged with `next_cursor`. The v1 `GET /api/v1/sessions` is deprecated with removal scheduled 2027-07-01.
- Feedback: `GET /api/v1/feedback`, newest first, requires at least one of `run`, `key`, `session`.

## Run (span) fields

`id`, `name`, `inputs`, `run_type`, `start_time`, `end_time`, `extra`, `error`, `outputs`, `events`, `tags`, `trace_id`, `dotted_order`, `status`, `child_run_ids`, `direct_child_run_ids`, `parent_run_ids`, `parent_run_id`, `feedback_stats`, `reference_example_id`, `total_tokens`, `prompt_tokens`, `completion_tokens`, `total_cost`, `prompt_cost`, `completion_cost`, `first_token_time`, `session_id`, `in_dataset`, `serialized`, `app_path`.

`dotted_order` is the hierarchical ordering key: `<run_start_time>Z<run_uuid>.<child_start_time>Z<child_uuid>`. `trace_id` equals the root run's id.

## Retention

| Hosting | Base | Extended default | Enterprise options |
| --- | --- | --- | --- |
| Cloud | 14 days | 180 days | 30 to 180 days |
| BYOC | 14 days | 400 days | 30 to 400 days |
| Self-hosted | 14 days (Helm default) | 400 days (Helm default) | configurable |

At the end of the period the trace is no longer accessible in the UI or the API, and user data is deleted shortly after; metadata may be kept for analytics and billing. Deleted traces cannot be recovered. The tier belongs to an agent environment, not to the agent, and a new environment inherits the workspace default.

## MCP

Remote MCP at `https://api.smith.langchain.com/mcp` (plus regional and BYOC variants), OAuth 2.1 with dynamic client registration for interactive clients, `X-Api-Key` for programmatic ones. Tools are discovered through `tools/list`; the documented set covers conversation history, prompts, runs and traces, datasets, experiments and billing. The standalone MCP server documented earlier is deprecated and remains the supported path only for self-hosted deployments before v0.16.

## Volume

Bulk Data Export is the documented route for large volumes, with retries and partitioned parallelism. The query endpoint rate-limits with 429.

## Sources

- https://docs.langchain.com/langsmith/smith-api/runs/query-runs
- https://docs.langchain.com/langsmith/export-traces
- https://docs.langchain.com/langsmith/run-data-format
- https://docs.langchain.com/langsmith/usage-and-billing
- https://docs.langchain.com/langsmith/langsmith-mcp-server
- https://docs.langchain.com/langsmith/smith-api/sessions/list-tracing-projects
- https://docs.langchain.com/langsmith/smith-api/feedback/read-feedbacks
- https://reference.langchain.com/python/langsmith/_openapi_client/resources/runs/RunsResource/query_v2
