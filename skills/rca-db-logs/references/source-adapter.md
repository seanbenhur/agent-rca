# Source adapter: database logs

**Status: UNFILLED as of 2026-12-10.** Until this is filled, the skill is blocked by design.

## Fill this in

```
engine and version:          e.g. Postgres 16 / MySQL 8 / Aurora / something else
where logs live:             in-database views, a log store (which), a file, a vendor console
access method:               CLI, HTTP API, SQL connection, UI only
read-only credentials:       which identity, and what it is allowed to read
retention:                   how far back queries can go
time semantics:              UTC or local, ingest lag, clock skew known
correlation fields:          does anything carry request id / trace id / app name into the DB?
statement text available:    yes/no, and whether literals are included
permitted query types:       reads only? EXPLAIN allowed? anything off-limits?
redaction rules:             which columns are personal data in this schema
```

## Why each field matters

- **Engine and version** decides which catalog views exist. Guessing an object name from memory is how a skill produces a confident wrong answer.
- **Where logs live** decides whether this is a SQL problem or a log-search problem. They have nothing in common except the word "logs".
- **Access method** is often a UI only, which changes what the agent can honestly claim. A UI screenshot read by a human is not a reproducible locator.
- **Retention** bounds the investigation. If the incident is older than retention, say so before the engineer waits for an answer.
- **Time semantics** decides whether two sources can be lined up at all.
- **Correlation fields** decide whether database evidence is causal or merely circumstantial.
- **Permitted query types** is a safety boundary, not a formality.

## How to fill it

Ask the engineer who runs the database, in one message, with the list above. Do not infer any field from the application's config unless the config is the authority for it, and then say which file you read.

## Verification probe

Once filled, the first action is one cheap read that proves the path works: the engine version string, or a single log line from the last minute. Record the exact command and its output in the investigation folder. If the probe fails, the adapter is wrong or the credentials are, and both are worth reporting rather than working around.

## If the backend turns out to be a log aggregator

Then this skill is the wrong shape and the queries belong with the aggregator's own API. `rca-pod-logs/references/source-adapter.md` records the query endpoints for Loki, verified from Grafana's docs; a database log store on the same backend would use the same query path with a different selector. Anything else (CloudWatch, Datadog, Elastic, Splunk) needs its own documented read path checked at the time, not copied from here.
