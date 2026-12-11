# Database log source

The value of `db_logs_source` in the plugin configuration. It has to answer these, because the skill cannot work without them and must not invent them:

```
engine and version:          e.g. Postgres 16, MySQL 8, Aurora, something else
where logs live:             in-database views, a log store (which), a file, a vendor console
access method:               CLI, HTTP API, SQL connection, UI only
read-only credentials:       which identity, and what it is allowed to read
retention:                   how far back queries can go
time semantics:              UTC or local, ingest lag, known clock skew
correlation fields:          does anything carry a request id, trace id or app name into the DB
statement text available:    yes or no, and whether literals are included
permitted query types:       reads only, EXPLAIN allowed, anything off-limits
personal data columns:       which columns in this schema hold it
```

## Why each line matters

- **Engine and version** decides which catalog views exist. A view name remembered from another engine returns an error at best, a wrong answer at worst.
- **Where logs live** decides whether this is a SQL problem or a log-search problem. They have nothing in common except the word "logs".
- **Access method** is sometimes a UI only, which changes what can honestly be claimed. A screenshot read by a person is not a locator anyone can rerun.
- **Retention** bounds the investigation. If the incident is older than retention, say so before the engineer waits for an answer.
- **Time semantics** decides whether two sources can be lined up at all.
- **Correlation fields** decide whether database evidence is causal or circumstantial.
- **Permitted query types** is a safety boundary.

## First action against any configured source

One cheap read that proves the path works: the engine version, or a single log line from the last minute. Record the command and its output. If it fails, the source description or the credentials are wrong, and that is worth reporting rather than working around.

## If the source is a log aggregator

Then the queries belong to the aggregator's API. `../../rca-pod-logs/references/source-adapter.md` records the Loki query endpoints, which the same store would use with a different selector. CloudWatch, Datadog, Elastic and Splunk each have their own read path; read that product's documentation when you connect it, run one cheap probe, and write the working command into the configuration.
