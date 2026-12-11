---
name: rca-db-logs
description: "Collect database-side evidence during a root-cause investigation: query errors, deadlocks, lock waits, connection-pool saturation, slow statements, failed migrations. Use when an agent incident could be data-side, or when trace errors point at the database."
---

# DB logs for RCA

Your source is the `Database logs` section of `.agent-rca/config.md` in the project you are investigating. Read it before the first query.

If the file or that section is missing, or it reads `none`, this investigation has no database evidence. Record the database as not configured in the report's "could not determine" list, and continue with the sources that are available. Do not guess a backend, a table name or a query language, and do not run a query "just to see": a heavy query against production during an incident is a second incident.

## Step 0. Connect, and record what you ran

Run the cheapest read the configured source allows: the engine version string, a row count, one log line from the last minute. Record the exact command and its output in the investigation folder.

Stay read-only. No DDL, no DML, no `EXPLAIN ANALYZE` against production traffic unless your configured source says it is allowed, and no transaction that holds locks.

## Step 1. Two windows, one clock

Take the incident window from the brief and a healthy window of comparable length and traffic volume before it, both UTC. Everything below compares the two. A count with no baseline is not evidence.

## Step 2. The five questions

Ask them in order and stop when the brief's question is answered.

1. **Did error volume change?** Error-class counts per minute, incident against baseline. If the rate did not move, the database is probably not the cause, and that is worth saying plainly.
2. **Which statements fail?** Normalise literals out of failing statement text so identical queries group together. Rank by count and by newness: a fingerprint that appears only in the incident window outranks a frequent old one.
3. **Is it waiting rather than failing?** Lock waits, deadlocks, long-running transactions, idle-in-transaction sessions. A latency symptom with no errors usually lands here.
4. **Is the connection layer saturated?** Pool exhaustion, connection refused, too many clients, authentication failures. The application side shows timeouts and the database shows refusals; the pair is the finding.
5. **Did the schema or the data change?** Migrations, DDL, index drops, bulk writes, backfills, retention jobs, statistics changes, near the first divergence. Correlate by timestamp, not by suspicion.

## Step 3. Correlate with the traces

Only if your source carries a request or trace id into the database, through a statement comment, an application name or a session attribute. Without a shared key the database evidence is circumstantial, and the report has to label it that way. Timing alone does not establish a causal link in a busy window.

## Step 4. Volume discipline

- Always bound by time and always `LIMIT`.
- Aggregate in the store when it can aggregate; do not pull raw rows to count them.
- Never select personal data columns to check something. If the finding needs a value, take a hash or a length.
- Watch for a query that scans a large table. A slow query you wrote during an incident is an incident.

## Redaction

Statement text can carry user data in literals. Normalise before quoting (`WHERE email = <redacted>`), and never paste a statement that carries a token, a card number or a personal identifier.

## Limits

- It cannot tell you what the user saw. That is the trace.
- It cannot tell you whether the process was alive. That is the pod logs.
- It cannot separate a slow query that caused the load from one that was a symptom of it.

## Return

Evidence records per `../rca-investigate/references/evidence-record.md`, with the exact query, its window and its row count in the locator, plus which of the five questions you could and could not answer.
