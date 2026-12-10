---
name: rca-langfuse-traces
description: "Pull evidence out of Langfuse during a production root-cause investigation: failing traces, error observations, tool-call failures, prompt versions, latency and cost. Use when the RCA needs to know what the agent actually did on the failing runs, and the traces are in Langfuse."
---

# Langfuse traces for RCA

You return evidence records, not a summary. The coordinator decides what they mean.

All endpoint and parameter details below were read from Langfuse's own docs and API reference on **2026-12-10**. Details are in `references/langfuse-access.md` with the source URLs. Langfuse's API changes; re-check the reference if a call fails in a way that looks like a schema mismatch rather than a data problem.

## Step 0. Establish access, and prove it

Three documented routes. Pick the first one your agent can actually use:

1. **Langfuse Agent Skill + CLI.** Langfuse recommends this for agents that can run bash. Skill repo: `github.com/langfuse/skills`. If it is installed, use it for querying and do not re-derive the API here.
2. **Langfuse MCP server.** `https://<langfuse-host>/api/public/mcp`, transport `streamableHttp`, `Authorization: Bearer <secret key>`. The server is self-describing: list its tools and read their schemas before calling anything. Do not assume tool names; the set changes.
3. **Public REST API.** `https://<langfuse-host>/api/public`, `Authorization: Bearer sk-lf-...` with a `langfuse-project-id: <project id>` header. Langfuse also documents Basic auth with the project id as username and the secret key as password; use whichever your client already speaks.

Hosts: `cloud.langfuse.com` (EU), `us.cloud.langfuse.com`, `jp.cloud.langfuse.com`, `hipaa.cloud.langfuse.com`, or your own domain when self-hosted. A self-hosted instance serves its own spec at `/api/openapi.yaml` and a reference at `/api/docs` on v4.36.0 and later.

Then **verify with one cheap call** before any investigation query: fetch the project, or list one prompt. Record the route, host and project you verified, and the time. If it fails, stop and report the failure; do not fall through to guessing an endpoint.

Keys come from the environment or the user's vault. Never print a secret key, never write it into a report, a file name, or a query string that ends up in a locator.

## Step 1. Know the read path

- **Real-time:** `GET /api/public/v2/observations` and `GET /api/public/v2/metrics`. Langfuse states these (with OpenTelemetry ingest) are the only real-time read path; **other public API read endpoints can lag by about 10 minutes.** If you are investigating the last ten minutes, say so in the caveats instead of reporting "no errors".
- **There is no separate traces read endpoint any more.** `GET /traces` is deprecated: you get traces by grouping `/v2/observations` on `traceId` and summing `totalCost` per trace. Sessions are `/v2/observations` filtered by `sessionId`. Scores are `GET /api/public/v3/scores`.
- Self-hosted v3 does not have Observations v2; it uses the legacy endpoints. Check the version before assuming v2 works.

## Step 2. Query plan

Do these in order and stop as soon as the question in the brief is answered.

**a. Find the failing cohort.** `/v2/observations` with the incident window, `level=ERROR` (or `level=WARNING` when the symptom is degraded rather than broken), and a `type` filter when you know it (`TOOL`, `GENERATION`, `RETRIEVER`, `AGENT`, `CHAIN`, ...). Take `fields=core,basic,metrics,trace_context` for this pass; it is cheap and tells you which traces to read.

**b. Read one trace in full.** With a `traceId` from (a), request the whole trace with the field groups you need: `core,basic,time,io,metadata,model,usage,prompt,metrics,trace_context`. This is the record the report will cite. Note the step order, the first failing step, the retries, and the final error message.

**c. Get the baseline.** The same `name` or `type` over a healthy window before the incident, same environment and release where possible. A failure rate is meaningless without the rate it replaced.

**d. Attribute the change.** From the same observations, compare `promptName` and `promptVersion`, `model` and `modelParameters`, `release`, `version`, and `environment` between failing and healthy traces. This is where most "it started failing on Tuesday" answers live, and it costs no extra call if you ask for the `prompt`, `model` and `trace_context` field groups on the baseline read too.

**e. Quantify.** When the report needs a number rather than an example ("error rate by hour", "p95 latency by prompt version"), use `/v2/metrics` with its JSON query body (view, metrics, dimensions, filters, fromTimestamp, toTimestamp). A number from metrics plus one trace read in full is a stronger pair than either alone.

## Step 3. What to extract per trace

Trace id, session id, user id (hashed if the report will show it), environment, release, prompt name and version, model and parameters, each step with type and name, tool arguments reduced to their identifying fields, tool error text, retry count, latency per step, total cost, and the final error. Missing values are worth recording as missing: an absent prompt version usually means the code path bypassed the prompt registry, which is itself a finding.

## Step 4. Sample before you read a lot

If the failing cohort is larger than about ten traces, stop and hand the candidate ids to `rca-mmr-sampler`. Reading fifteen near-identical traces produces one finding and a false sense of coverage.

## Pagination and limits, precisely

- `limit` max 1000, default 50. A page can come back with fewer items, even zero, while `meta.cursor` is still present: keep requesting pages until `meta.cursor` is absent. Do not treat an empty page as the end.
- Requests without a lower start-time bound may only search from 2020-01-01. Always pass `fromStartTime`.
- `metadata` values are truncated at 200 characters unless you name the keys in `expandMetadata`.
- `parseIoAsJson` is deprecated and returns 400 if set to true. Input and output come back as raw strings.
- A condition in the structured `filter` parameter replaces the query parameter for the same field. Mixing the two silently changes your window; prefer one style per query.

## Redaction

Trace input and output are user data. Do not copy them into evidence records beyond the identifying fragment the finding needs, and mark the cut (`<redacted:prompt tail>`). Never put an API key, auth header, cookie or full PII record in a locator, because locators get pasted into tickets and chat.

## What this source cannot tell you

- Why the model chose what it chose. Langfuse records what was sent and returned, not reasoning.
- Anything about the host, the database, or the network. A 502 in a tool span is the symptom; pod and DB logs hold the cause.
- Anything in the last ten minutes on the non-real-time endpoints.
- Whether a trace is representative. That is the sampler's job.

## Return

Evidence records per `rca-investigate/references/evidence-record.md`, plus:

- the ids you read in full and the ids you only counted,
- the exact queries with windows, so a reviewer can rerun them,
- the route you verified in Step 0 and when.
