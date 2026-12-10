# Source adapter: pod and runtime logs

**Status: UNFILLED as of 2026-12-10.** Until this is filled, the skill is blocked by design.

## Fill this in

```
orchestrator:              Kubernetes? ECS? bare VMs? something else
cluster / region / account: which one, and which environments are separate
namespaces and workloads:   the ones the agent runs in, by name
log backend:                Loki, CloudWatch, Elastic, Datadog, vendor console, direct files
access method:              CLI, HTTP API, UI only
read-only credentials:      which identity and what it can read
retention:                  how far back
time semantics:             UTC or local, ingest lag
correlation fields:         does the application log the trace id, request id or session id?
previous-container logs:    available? how?
deploy history:             where release and image digests are recorded
```

## Verified anchor: Loki

If the backend turns out to be Grafana Loki, its HTTP API is documented at `https://grafana.com/docs/loki/latest/reference/loki-http-api/` (checked 2026-12-10). The query endpoints are `GET /loki/api/v1/query` (instant) and `GET /loki/api/v1/query_range` (range), with `GET /loki/api/v1/labels`, `GET /loki/api/v1/label/<name>/values` and `GET /loki/api/v1/series` for discovery. Queries must be valid LogQL. Loki's own docs note that authorization is not part of the Loki API and has to be handled in front of it, so the credential path depends on your deployment and cannot be assumed from the endpoint.

Discover labels and values before writing a selector. A selector built from a guessed label name returns empty, and an empty result read as "no errors" is the most expensive mistake in this whole investigation.

## Verified anchor: Kubernetes CLI

`kubectl logs` reads a container's logs and has a `--previous` flag for the last terminated instance, but flags and behaviour vary by cluster version. Check `kubectl logs --help` on the actual cluster before using a flag, and record the version you checked. Do not copy flags from a blog post into a production investigation.

## Verification probe

One cheap read that proves the path: replica count for the workload, or one line from the last minute. Record the exact command and output. If it fails, the adapter or the credentials are wrong; report that rather than working around it.

## What to do if it is something else

CloudWatch Logs Insights, Elastic, Datadog, Splunk and a vendor console each have their own query language and their own auth. Read that product's documentation at the time, run one cheap probe, write the verified command into this adapter, and only then investigate. The shape of the investigation does not change; the syntax does, and syntax from memory is how an agent produces a confident wrong answer.
