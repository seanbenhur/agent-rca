# Pod and runtime log source

The value of `pod_logs_source` in the plugin configuration. It has to answer these:

```
orchestrator:              Kubernetes, ECS, bare VMs, something else
cluster / region / account: which one, and which environments are separate
namespaces and workloads:   the ones the agent runs in, by name
log backend:                Loki, CloudWatch, Elastic, Datadog, vendor console, direct files
access method:              CLI, HTTP API, UI only
read-only credentials:      which identity and what it can read
retention:                  how far back
time semantics:             UTC or local, ingest lag
correlation fields:         does the application log the trace id, request id or session id
previous-container logs:    available, and how
deploy history:             where releases and image digests are recorded
```

## Loki

If the backend is Grafana Loki, its HTTP API documents the query endpoints `GET /loki/api/v1/query` (instant) and `GET /loki/api/v1/query_range` (range), with `GET /loki/api/v1/labels`, `GET /loki/api/v1/label/<name>/values` and `GET /loki/api/v1/series` for discovery. Queries must be valid LogQL. Loki's own docs note that authorization is not part of the Loki API and has to be handled in front of it, so the credential path depends on the deployment.

Discover labels and values before writing a selector. A selector built from a guessed label name returns empty, and an empty result read as "no errors" is the most expensive mistake in the investigation.

Source: https://grafana.com/docs/loki/latest/reference/loki-http-api/

## Kubernetes CLI

`kubectl logs` reads a container's logs and has a `--previous` flag for the last terminated instance. Flags and behaviour vary by cluster version, so check `kubectl logs --help` on the cluster you are reading and record the version alongside the command.

## First action against any configured source

One cheap read that proves the path: the replica count for the workload, or one line from the last minute. Record the command and output. If it fails, the source description or the credentials are wrong, and that is worth reporting rather than working around.

## Other backends

CloudWatch Logs Insights, Elastic, Datadog, Splunk and vendor consoles each have their own query language and auth. Read that product's documentation when you connect it, run one cheap probe, and write the working command into the configuration. The shape of the investigation does not change; the syntax does.
