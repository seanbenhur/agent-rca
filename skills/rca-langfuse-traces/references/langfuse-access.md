# Langfuse access, as verified on 2026-12-10

Everything here was read from Langfuse's own documentation on that date. Sources at the bottom. Langfuse ships changes often; when a call fails in a way that looks structural, re-read the reference before changing the query.

## Hosts

| Region | Public API base | MCP endpoint |
| --- | --- | --- |
| Cloud EU | `https://cloud.langfuse.com/api/public` | `https://cloud.langfuse.com/api/public/mcp` |
| Cloud US | `https://us.cloud.langfuse.com/api/public` | `https://us.cloud.langfuse.com/api/public/mcp` |
| Cloud Japan | `https://jp.cloud.langfuse.com/api/public` | `https://jp.cloud.langfuse.com/api/public/mcp` |
| HIPAA US | `https://hipaa.cloud.langfuse.com/api/public` | `https://hipaa.cloud.langfuse.com/api/public/mcp` |
| Self-hosted | `https://<your-domain>/api/public` | `https://<your-domain>/api/public/mcp` |

Self-hosted serves its own OpenAPI spec at `/api/openapi.yaml` and a reference at `/api/docs` from v4.36.0. Reverse proxies and internal hostnames need the public `Host` header preserved or `LANGFUSE_MCP_ALLOWED_HOSTS` set, otherwise MCP returns 403.

## Auth

- Public API quickstart: `Authorization: Bearer sk-lf-...` plus `langfuse-project-id: <project id>`.
- API reference: Basic auth, username = project id, password = secret key.
- MCP: `Authorization: Bearer <secret key>`, transport `streamableHttp`. A project key works inside its project; an organization key works across the organization, and then project-scoped tools need a `projectId` argument, which the `listProjects` tool returns.

## Observations v2 — `GET /api/public/v2/observations`

The main read path. Cursor pagination, selective fields.

Field groups: `core` (always: id, traceId, startTime, endTime, projectId, parentObservationId, type), `basic` (name, level, statusMessage, version, environment, bookmarked, public, userId, sessionId, isRootObservation), `time`, `io` (input, output), `metadata` (truncated at 200 chars unless expanded), `model`, `usage` (usageDetails, costDetails, totalCost), `prompt` (promptId, promptName, promptVersion), `metrics` (latency, timeToFirstToken), `trace_context` (tags, release, traceName). Default when `fields` is omitted: `core,basic`.

Query parameters: `fields`, `expandMetadata`, `limit` (max 1000, default 50), `cursor`, `name`, `userId`, `sessionId`, `type`, `traceId`, `level`, `parentObservationId`, `isRootObservation`, `environment` (repeatable), `fromStartTime`, `toStartTime`, `version`, `filter` (JSON array of conditions; replaces same-field query params).

Types seen in the docs: `GENERATION`, `SPAN`, `EVENT`, `AGENT`, `TOOL`, `CHAIN`, `RETRIEVER`, `EVALUATOR`, `EMBEDDING`, `GUARDRAIL`. Levels: `DEBUG`, `DEFAULT`, `WARNING`, `ERROR`.

Behaviour worth knowing: a page may contain zero items while `meta.cursor` is present, so paginate on the cursor, not on emptiness. Without a lower start-time bound a request may only search from 2020-01-01. `parseIoAsJson=true` returns 400; input and output are raw strings.

## Other reads

- Traces: deprecated `GET /traces` and `GET /traces/{id}` map to `/v2/observations` grouped by `traceId`, summing `totalCost` per trace.
- Sessions: deprecated `GET /sessions` maps to `/v2/observations` filtered by `sessionId`.
- Scores: `GET /api/public/v3/scores` (`/v2/scores` is deprecated).
- Metrics v2: `GET /api/public/v2/metrics` with a JSON query carrying `view`, `metrics`, `dimensions`, `filters`, `fromTimestamp`, `toTimestamp`.
- Legacy on self-hosted v3: the v1 endpoints under the `legacy` SDK namespace.

## Freshness

The API reference states the only real-time path is OpenTelemetry ingest plus Observations v2 and Metrics v2; other public API read endpoints can delay data by about ten minutes.

## MCP

Self-describing; introspect tools rather than assuming names. Tool names seen in the reference include `getPrompt`, `getPromptUnresolved`, `listPrompts`, `listProjects`. Both read and write tools are available by default, so if you only want reads, use a client-side allowlist. That matters during an RCA: you should not be able to write a prompt or a score by accident.

## Recommended route

Langfuse recommends the Langfuse Agent Skill with the CLI for agents that can run bash (`github.com/langfuse/skills`, installable with `npx skills add langfuse/skills --skill "langfuse"`), and MCP for agents that cannot run shell commands. The MCP server also bundles the skills for clients that support MCP skills.

## Sources

- https://langfuse.com/docs/api-and-data-platform/features/public-api
- https://api.reference.langfuse.com/
- https://raw.githubusercontent.com/langfuse/langfuse/main/fern/apis/server/definition/observations.yml
- https://langfuse.com/faq/all/deprecated-api-migration
- https://langfuse.com/docs/api-and-data-platform/features/mcp-server
- https://mcp.reference.langfuse.com/
- https://langfuse.com/agents
