---
name: rca-pod-logs
description: "Collect runtime evidence during a root-cause investigation: container restarts, OOMKills, probe failures, evictions, deploy and config drift, dependency timeouts in application logs. Use when an agent incident could be host, deployment or dependency side."
---

# Pod logs for RCA

Your source is the `Pod logs` section of `.agent-rca/config.md` in the project you are investigating. Read it before the first query.

If the file or that section is missing, or it reads `none`, this investigation has no runtime evidence. Record the pod and runtime logs as not configured in the report's "could not determine" list, and continue with the sources that are available. Do not guess `kubectl`, Loki, CloudWatch or anything else, and do not run a command "to see if it works" against a production cluster.

## Step 0. Connect, and record what you ran

One cheap read that proves the path: the replica count for the workload, or one log line from the last minute. Record the exact command, the output and the time.

Stay read-only: no `exec`, no restart, no delete, no scale, no rollout.

## Step 1. Lifecycle before application logs

Most host-side incidents are visible before you read a single application line.

- Container restart counts and last termination reason.
- OOMKilled, evicted, `CrashLoopBackOff`, image pull failures.
- Readiness and liveness probe failures, and whether the probe change shipped with the release.
- Node pressure, CPU throttling.
- Image tag and digest. A mutable tag that moved is a deploy nobody called a deploy.
- Config and secret versions in use, against the previous revision.

If the workload restarted in the window, the previous container's logs are the interesting ones. Ask for them explicitly; the current container starts after the event you care about.

## Step 2. Application lines around the first failure

Anchor on the first failing timestamp from the traces, not on the loudest error. Read a window around it, filtered by the correlation key if the application logs one, and group by message fingerprint so a thousand retries read as one line with a count.

## Step 3. Compare with a healthy replica

Same deployment, same minutes, a pod that did not fail. The difference between them is usually the finding: a node, a zone, a sidecar, a config mount, a DNS path.

## Step 4. Dependency and egress signals

DNS failures, connection refused or reset to the database or a third-party API, TLS errors, timeouts with a consistent duration (a timeout, not a slowdown), 429s from a provider. Note which dependency and which status. The trace shows the same call failing from the application side, and the pair is what makes the evidence causal.

## Step 5. Volume discipline

- Bound every query by namespace, workload and time.
- Filter before you fetch. Pulling every line from a busy namespace during an incident makes the investigation the second incident.
- Never pull logs that contain request bodies or credentials without a filter. If you must, redact at capture.

## Redaction

Application logs carry user content and sometimes full request payloads. Quote the shortest fragment that carries the finding, replace values with `<redacted>`, and keep tokens, cookies and personal records out of locators.

## Limits

- It cannot tell you whether the model's answer was wrong. That is the trace.
- It cannot tell you whether a query was slow or a lock was held. That is the database.
- It cannot tell you why a dependency failed on its side. Only that it failed, with a status and a time.

## Return

Evidence records per `../rca-investigate/references/evidence-record.md`, with the exact query or command in the locator, plus which lifecycle signals you checked and which were not visible to you.
