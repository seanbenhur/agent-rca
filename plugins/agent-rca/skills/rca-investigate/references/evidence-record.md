# Evidence record

Every specialist returns records in this shape. The coordinator refuses anything else, because a claim without a locator cannot be checked by the engineer who has to act on it.

## Shape

```
claim:      one sentence, specific and falsifiable
kind:       observation | inference
source:     langfuse | db-logs | pod-logs | human | other
locator:    the thing that reopens this evidence (trace id, URL, query, log query, file:line)
at:         ISO 8601 timestamp, UTC, when the event happened (not when you queried)
window:     the time range the query covered
excerpt:    at most two lines, redacted, verbatim from the source
confidence: confirmed | probable | unverified
role:       symptom | cause | contributing | ruled-out | context
caveats:    what would make this record wrong
```

## Rules

- **`locator` is not optional.** "The logs showed errors" is not a record. "Loki query `{namespace="agents",app="support"} |= "crm_lookup"` over 13:30-14:10 UTC, 412 matching lines" is.
- **`at` is the event time, not the query time.** Timezone-ambiguous sources get their offset written next to the timestamp.
- **`confidence` is about the record, not the theory.** `confirmed`: you saw it in the source yourself. `probable`: derived from a confirmed record by one clear step, and the step is written in `caveats`. `unverified`: reported by something you could not check, or inferred from an incomplete window.
- **`kind` separates what you saw from what you think.** A specialist that writes an inference without marking it `inference` has broken the contract.
- **Redact at capture, not at report time.** Tokens, keys, cookies, email bodies, personal identifiers. Replace with `<redacted:field>`. Keep the hash if the report needs to show two values were the same.
- **Negative results are records.** "No restart in the window" is `role: ruled-out` with the query that showed it.
- **One claim per record.** If a sentence has "and" joining two findings, split it.

## Example

```
claim:      crm_lookup returned HTTP 502 for 37 consecutive runs between 13:52 and 14:04 UTC
kind:       observation
source:     langfuse
locator:    GET /api/public/v2/observations?traceId=<id>&fields=core,basic,io,usage,level
at:         2026-12-10T13:52:41Z
window:     13:40-14:10 UTC
excerpt:    ToolError: crm_lookup failed status=502 attempts=3
confidence: confirmed
role:       symptom
caveats:    single trace read in full; the 37 count comes from the level=ERROR filter, which
            does not distinguish 502 from other tool errors
```

```
claim:      no container restart in the support-agent deployment during the window
kind:       observation
source:     pod-logs
locator:    <backend query, filled once the source is known>
at:         2026-12-10T14:10:00Z
window:     13:30-14:10 UTC
excerpt:    restartCount=0 for all 3 replicas
confidence: confirmed
role:       ruled-out
caveats:    restart counts are current-value counters; a restart that completed and reset
            before the query would not appear here
```
