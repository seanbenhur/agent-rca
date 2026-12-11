# Draft RCA template

Copy this. Keep the headings. Delete a heading only if you can say why in the Method section.

```
# Draft RCA: <one line naming the failure>

Status: DRAFT for review by <name>. Not filed, not sent.
Incident: <id>   Window: <from> to <to> UTC   Written: <date> by <agent>

## Verdict

<One paragraph: what caused it, by what mechanism, and how sure we are.
If the evidence shows what failed but not why, say that in the first sentence.>

Confidence: confirmed | probable | unconfirmed
What would overturn this: <the single observation that would>

## Impact

<What broke, for whom, how many, over what window. With the number and its baseline.>

## Failure modes in the window

<The cohort grouped by signature. Shares add to 100%. Every mode has a verdict.
Modes with no reader are named here and again under Could not determine.>

| Cluster | Defining features | Traces | Share | Exemplar | Verdict | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | <feature · feature · feature> | <n> | <x>% | `<trace id>` | primary | [E4] |
| C2 | <feature · feature · feature> | <n> | <x>% | `<trace id>` | pre-existing | [E9] |

## Timeline (UTC)

| Time | Event | Evidence |
| --- | --- | --- |
| 13:38:02 | <first divergence from baseline> | [E1] |
| 13:52:41 | <first user-visible failure> | [E2] |

## Causal chain

1. <link> [E4]
2. <link> (inference from [E4] and [E5])
3. <link> [E6]

## Ruled out

| Candidate | Why it is out | Evidence |
| --- | --- | --- |
| <candidate from the framing step> | <the observation that killed it> | [E7] |

## Could not determine

- **<question>** — open because <reason>. Would be settled by <specific observation>.
- **<question>** — open because <reason>. Would be settled by <specific observation>.

## Options

| Option | Effect | Risk | Effort |
| --- | --- | --- | --- |
| <change> | <what it would fix> | <what it could break> | <hours / days> |

## How to verify the fix

<The metric, the window, and the comparison that would show it worked.
Plus the metric that would show the failure only moved.>

## Evidence index

| # | Claim | Source | Locator | At (UTC) | Confidence |
| --- | --- | --- | --- | --- | --- |
| E1 | <claim> | langfuse | <trace id or URL> | 2026-12-10T13:38:02Z | confirmed |
| E2 | <claim> | pod-logs | <query> | 2026-12-10T13:52:41Z | confirmed |

## Method and limits

Sources used: <...>   Windows covered: <...>   Not covered: <...>
Clustering: <spec blocks, core blocks, theta, cohort size, cluster count, singleton count>
Sampling: <k, lambda, pool size, pinned ids, or "all traces read">
Access missing: <...>
```
