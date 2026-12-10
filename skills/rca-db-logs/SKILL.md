---
name: rca-db-logs
description: "Collect database-side evidence during a production root-cause investigation: query errors, deadlocks, lock waits, connection-pool saturation, slow statements, failed migrations. Use when an agent incident could be data-side, or when trace errors point at the database. Requires the source adapter to be filled in first."
---

# DB logs for RCA

## STOP. The source is not known yet.

As of 2026-12-10 the coordinator does not know where this system's database logs live. Fill `references/source-adapter.md` before running a single query. If it is still blank when you are dispatched:

1. Return one evidence record with `confidence: unverified`, `role: context`, and a claim naming the exact questions from the adapter that are unanswered.
2. Do not guess a backend, a table name, a log store or a query language.
3. Do not query "just to see". A query against the wrong store, or a heavy one against production, is worse than a blocked investigation.

A skill that invents `SELECT ... FROM pg_stat_activity` against a system that might be MySQL, or a LogQL query against CloudWatch, produces confident nonsense. The placeholder exists to prevent exactly that.

## Once the adapter is filled

### Step 0. Verify access, then record it

Run the cheapest read the adapter describes (a row count, a version string, one log line). Record what you verified, when, and the exact command. If it fails, stop and report the failure with its error text.

Stay read-only. No DDL, no DML, no `EXPLAIN ANALYZE` on production traffic unless the adapter explicitly permits it, no transaction that holds locks.

### Step 1. Establish the window and the baseline

Two windows, both UTC: the incident window from the brief, and a healthy window of comparable length and traffic volume before it. Everything below is a comparison between the two. A count with no baseline is not evidence.

### Step 2. The five questions worth asking

Ask them in this order and stop when the brief's question is answered.

1. **Did error volume change?** Error-class counts per minute, incident versus baseline. If the rate did not move, the database is probably not the cause and you should say so plainly.
2. **Which statements fail?** Normalise literals out of failing statement text so identical queries group together. Rank by count and by newness (a fingerprint that appears only in the incident window outranks a frequent old one).
3. **Is it waiting rather than failing?** Lock waits, deadlocks, long-running transactions, idle-in-transaction sessions. A latency symptom with no errors usually lands here.
4. **Is the connection layer saturated?** Pool exhaustion, connection refused, too many clients, authentication failures. This shows up in the application logs as timeouts and in the database as refusals, and the pair is the finding.
5. **Did the schema or the data change?** Migrations, DDL, index drops, bulk writes, backfills, retention jobs, statistics changes, near the first divergence. Correlate by timestamp, not by suspicion.

### Step 3. Correlate with the traces

Only if the adapter confirms it exists: a field that carries the request or trace id into the database (a statement comment, an application name, a session attribute). Without a shared key, the database evidence is circumstantial and must be labelled that way. Do not claim a causal link from timing alone when the incident window is busy.

### Step 4. Volume discipline

- Always bound by time and always `LIMIT`.
- Aggregate in the store when it can aggregate; do not pull raw rows to count them in the agent.
- Never select personal data columns to "check". If the finding needs a value, take a hash or a length.
- Watch for a query that scans a large table: a slow query you wrote during an incident is an incident.

## Redaction

Statement text can contain user data in literals. Normalise literals before quoting (`WHERE email = <redacted>`), and never paste a full statement that carries a token, a card number, or a personal identifier.

## What this source cannot tell you

- What the user saw. That is the trace.
- Whether the process was alive. That is the pod logs.
- Whether a slow query was the cause or a symptom of load elsewhere.

## Return

Evidence records per `rca-investigate/references/evidence-record.md`, with the exact query, its window and its row count in the locator, plus which of the five questions you could and could not answer.
