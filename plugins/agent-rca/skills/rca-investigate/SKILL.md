---
name: rca-investigate
description: "Run a root-cause investigation on a production incident in an AI agent system and produce a draft RCA for an engineer to review. Use when an agent is failing, giving wrong answers, slow, expensive or erroring, and someone needs the cause rather than a patch. Coordinates trace, database-log, pod-log, failure-mode clustering, trace-sampling and report skills."
---

# RCA investigate

You own one incident from intake to a draft report. You do not fix anything. You do not post anywhere. You produce a file an engineer reads and argues with.

## Ground rules

1. **Read-only.** No writes to Langfuse, the database, the cluster, or the incident channel. If a step seems to need a write, stop and say so.
2. **Every claim carries a locator.** A trace id, a URL, a query, a log line reference, a file and line. No locator means the claim is not in the report.
3. **Observation is not inference.** "The tool call returned 500 at 14:02:11" is an observation. "The retry storm caused the timeout" is an inference. Label them differently every time.
4. **The unknown list is mandatory.** A report with no unknowns is a report where you did not look hard enough. Say which questions you could not answer and what evidence would answer them.
5. **A wrong cause costs more than no cause.** An engineer who acts on a confident wrong RCA breaks something that was working. When the evidence supports "what happened" but not "why", say that and stop.
6. **No secrets, no raw user data.** Redact keys, tokens and personal content. Quote at most one short line of user input when the exact wording is the evidence, and mark it as redacted where needed.

## The investigation

### Step 0. Intake

Fill `references/briefs.md` (incident brief). Copy it to `rca/<incident-id>/incident.md` and work in that folder.

The symptom must be observable and bounded. "The agent is bad" is not a symptom. "From 13:40 UTC, 12% of support-agent runs end with `ToolError: crm_lookup 502` and the user gets the fallback message" is. If you were given the vague version, convert it: which metric moved, for which cohort, in which window, measured how. Ask the engineer only what no source can tell you, and ask it in one message, not five.

Then check the sources. `.agent-rca/config.md` in the project holds where the database and pod logs live. If it is missing or a section reads `none`, ask for the incident details and the missing sources in the same message, once, and start the investigation on what is available.

Record the budget before you start: how many queries, how much model spend, how long. Stop at the cap and report what the cap cut off.

### Step 1. Frame before you look

Write two to five candidate causes before collecting evidence. For each:

- the mechanism in one sentence,
- the signature it predicts (what the traces or logs would look like if this were true),
- the cheapest observation that would kill it.

This exists to stop you from pattern-matching whatever the first query returns. Candidates come from the intake facts: what changed, what is new, what is shared with healthy traffic.

### Step 2. Plan the evidence

Route by symptom, then dispatch. Correlation keys first: decide which identifiers exist across all three sources (trace id, request id, session id, user id, release or image tag, pod name). A source that has no shared key is weaker evidence and must be treated as such in the report.

| Symptom | First | Then |
| --- | --- | --- |
| Wrong answer, no error | traces | traces of the healthy baseline, then retrieval/prompt version diff |
| Error rate up | traces (level=ERROR) | pod logs for the same minutes, DB logs if the error is data-side |
| Latency up, errors flat | traces (latency by span) | pod logs for CPU throttling, restarts, probe failures |
| Cost up, quality flat | traces (usage/cost by trace) | prompt version diff, step count, retry loops |
| Hard failure, 5xx at the edge | pod logs | traces for the last request before the restart |
| Data looks wrong or stale | DB logs | traces for the queries issued, migration history |

If the failing cohort is larger than about twenty traces, do not read traces one by one. Run `rca-failure-clusters` on the cohort, then `rca-mmr-sampler` on the clusters it returns, and read that set. The cluster table becomes the report's failure-mode section.

### Step 3. Dispatch a specialist

Load the specialist's `SKILL.md` and follow it. Do not improvise that backend's query syntax yourself; that is the whole reason the specialist exists. The trace specialists are `rca-langfuse-traces`, `rca-langsmith-traces` and `rca-braintrust-traces`; use the one that holds the incident's project, and record which in the report's method section.

Give each specialist the brief from `references/briefs.md`: incident id, the question, the window, the correlation keys, the budget, and what you already know so it does not repeat a dead end. One question per dispatch. "Why is it broken" is not a question; "which tool call fails first in the failing traces" is.

Each specialist returns evidence records in the shape from `references/evidence-record.md`. Reject a record with no locator or no timestamp. Do not soften a specialist's "not found"; an absence of errors in pod logs during a 502 storm is itself evidence and belongs in the report.

### Step 4. Correlate

Put everything on one clock, in UTC, and note each source's time semantics (ingest lag, timezone, clock skew). Build a timeline of first divergence from a healthy baseline: the earliest moment the failing population differs from the healthy one. Causes live near the first divergence, not near the loudest error.

Then test each candidate from Step 1 against the timeline. Four outcomes: supported, contradicted, still open, not testable with available access. Record all four.

### Step 5. Falsify

For each surviving candidate, run the cheapest query that would kill it, and record the attempt even when it comes back negative. A ruled-out cause with a locator is worth as much as a confirmed one, because it stops the next person repeating the search.

Stop the loop when a candidate survives one deliberate attempt to kill it, or when three rounds pass without new evidence. Three rounds is the cap.

### Step 6. Cluster the modes, then sample

Run `rca-failure-clusters` on the failing cohort before you read it in any depth. It returns the modes in the window, a count and a name for each, and one exemplar trace per mode. Give every cluster a verdict of its own: `primary`, `contributing`, `pre-existing`, `new` or `undetermined`. The verdicts are yours, not the clustering's, and a cluster without one is not finished.

Then run `rca-mmr-sampler` with the exemplars pinned, so no mode is dropped and the read budget inside each mode goes to what varies there. Pass both parameter records into the report: the clustering spec, core blocks, theta and cluster count, and the sampler's k, lambda, pool size and pinned ids. A reviewer needs both to reproduce the table and the sample.

### Step 7. Write and hand over

Run `rca-report`. The output is a draft with a verdict, a confidence level, the evidence index, the ruled-out list and the unknowns.

Then stop. Do not file it, do not send it, do not open a ticket. The engineer reviews, and anything that follows the review is theirs.

## When to escalate instead of finishing

- **Access missing.** A specialist cannot run at all. Report which source is unreachable and what it would have answered.
- **Evidence conflicts.** Two sources disagree on whether the failure happened, or on when. Do not average them; report both and name the check that would settle it.
- **Incident is live.** Mitigation beats cause. Say so, give the fastest safe mitigation the evidence supports, and continue the RCA after.
- **No evidence at all in a bounded search.** Report the empty result with the exact queries and windows, so the next person knows what was already covered. Empty is a finding, not a failure.

## Files

- `references/briefs.md` — incident brief and specialist brief templates.
- `references/evidence-record.md` — the record shape every specialist returns.
