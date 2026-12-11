# Briefs

Two templates. The incident brief is filled once, by the coordinator. The specialist brief is passed with every dispatch.

## Incident brief

Copy to `rca/<incident-id>/incident.md`.

```
incident id:
reported by:            who, and through what
symptom:                observable, with the number
first seen:             ISO 8601 UTC, and how it was established
last known good:        ISO 8601 UTC, or "unknown"
environment:            prod / staging, region, release or image tag
scope:                  which agents, which cohort, what share of traffic
recent changes:         deploys, prompt versions, model switches, config, migrations, traffic
already ruled out:      and by whom
access available:       langfuse project + host, db log source, pod log source
budget:                 queries, spend, wall clock
deadline:               when the engineer needs the draft
```

## Specialist brief

One question per dispatch. Sent with the incident id so the specialist can write into the same folder.

```
incident id:
question:               one sentence, answerable with this specialist's sources
window:                 from / to, UTC, plus the baseline window for comparison
correlation keys:       which ids to match on (trace id, request id, session, pod, release)
what is already known:  the coordinator's current findings, so this is not repeated
what would settle it:   the observation that would answer the question either way
budget:                 queries allowed, time allowed
return:                 evidence records per references/evidence-record.md
```

## Why one question

A specialist given a broad question returns a broad summary, and a summary loses the locator. A specialist given "which tool call fails first in the failing traces" returns trace ids and step names. That is what the report can cite.
