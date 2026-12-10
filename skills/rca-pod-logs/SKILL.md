---
name: rca-pod-logs
description: "Collect runtime evidence during a production root-cause investigation: container restarts, OOMKills, probe failures, evictions, deploy and config drift, dependency timeouts in application logs. Use when an agent incident could be host, deployment or dependency side. Requires the source adapter to be filled in first."
---

# Pod logs for RCA

## STOP. The source is not known yet.

As of 2026-12-10 the coordinator does not know which cluster, which log aggregation backend, or which access route this system uses. Fill `references/source-adapter.md` first. If it is blank when you are dispatched:

1. Return one evidence record with `confidence: unverified`, `role: context`, naming the unanswered adapter questions.
2. Do not guess `kubectl`, Loki, CloudWatch or anything else, and do not run a command "to see if it works" against a production cluster.

## Once the adapter is filled

### Step 0. Verify access, then record it

One cheap read that proves the path: the current replica count for the workload, or one log line from the last minute. Record the exact command, the output and the time. Stay read-only: no `exec`, no restart, no delete, no scale, no rollout.

### Step 1. Lifecycle before application logs

Most "the agent broke" incidents that are host-side are visible before you read a single application line.

- Container restart counts and last termination reason.
- OOMKilled, evicted, `CrashLoopBackOff`, image pull failures.
- Readiness and liveness probe failures, and whether the probe change shipped with the release.
- Node pressure, CPU throttling.
- Image tag and digest. A mutable tag that moved is a deploy that nobody called a deploy.
- Config and secret versions in use, compared with the previous revision.

If the workload restarted in the window, the previous container's logs are the interesting ones. Ask for them explicitly; the current container's logs start after the event you care about.

### Step 2. Then the application lines around the first failure

Anchor on the first failing timestamp from the traces, not on the loudest error. Read a window around it, filtered by the correlation key if the application logs one. Group by message fingerprint so a thousand retries read as one line with a count.

### Step 3. Compare with a healthy replica

Same deployment, same minutes, a pod that did not fail. The difference between them is usually the finding: a node, a zone, a sidecar, a config mount, a DNS path.

### Step 4. Dependency and egress signals

DNS resolution failures, connection refused or reset to the database or a third-party API, TLS errors, timeouts with a consistent duration (a timeout, not a slowdown), 429s from a provider. Note which dependency and which status, because the trace will show the same call failing from the application side and the pair is what makes the evidence causal.

### Step 5. Volume discipline

- Bound every query by namespace, workload and time.
- Filter before you fetch. Pulling every line from a busy namespace during an incident makes the investigation the second incident.
- Never pull logs that contain request bodies or credentials without a filter. If you must, redact at capture.

## Redaction

Application logs carry user content and sometimes full request payloads. Quote the shortest fragment that carries the finding, replace values with `<redacted>`, and never paste a token, cookie or personal record into an evidence locator.

## What this source cannot tell you

- Whether the model's answer was wrong. That is the trace.
- Whether a query was slow or a lock was held. That is the database.
- Why a dependency failed on its side. Only that it failed, with a status and a time.

## Return

Evidence records per `rca-investigate/references/evidence-record.md`, with the exact query or command in the locator, plus which lifecycle signals you checked and which you could not see.
