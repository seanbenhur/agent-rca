# agentRCA sources

Copy this to `.agent-rca/config.md` in the project you investigate from, and fill in the sources you have. Set a section to `none` if you do not have that source; the investigation runs on the ones you do have and lists the rest among the questions it could not answer.

## Database logs

- engine and version: Postgres 16
- where the logs live: in-database views and the `postgresql.log` file on the primary
- how to read them: `psql` with the `rca_readonly` role, connection string in `PGURL`
- read-only identity: `rca_readonly`, SELECT only
- retention: 30 days
- time semantics: UTC, no ingest lag
- correlation: the app sets `application_name` to the request id
- statement text: yes, literals included
- personal data columns: `users.email`, `users.phone`

## Pod logs

- orchestrator: Kubernetes
- cluster and namespace: `prod-eu`, namespace `agents`
- workloads: `support-agent`, `router`
- log backend: Loki
- how to read it: `GET /loki/api/v1/query_range` at `LOKI_URL`, bearer token in `LOKI_TOKEN`
- retention: 14 days
- time semantics: UTC, about 30 seconds of ingest lag
- correlation: the application logs `trace_id` as a structured field
- previous container logs: available with the container's previous instance
- deploy history: Argo CD, image digests in the `deploy` repo
