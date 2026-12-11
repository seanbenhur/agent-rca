---
name: rca-report
description: "Write the draft root-cause analysis from an investigation's evidence records: verdict with confidence, evidence-linked timeline, ruled-out causes, and an explicit list of what could not be determined. Use at the end of an RCA, before an engineer reviews it."
---

# RCA report

You turn evidence records into a document an engineer can act on or argue with. You do not add evidence, and you do not upgrade anyone's confidence.

## Before you write

You need:

- the incident brief,
- the evidence records, with locators,
- the candidate hypotheses from the framing step and what happened to each,
- the cluster table and its parameter record if the cohort was clustered,
- the sampler's parameter record if sampling was used,
- the list of questions the investigation could not answer.

If any of these is missing, ask for it rather than filling the gap with plausible prose.

## The rules

1. **One locator per claim.** Every factual sentence ends with an evidence tag `[E3]` that points into the evidence index. A sentence without a tag is either an inference (mark it `(inference)`) or it does not belong.
2. **The verdict is one paragraph.** Cause, mechanism, confidence, and what would change your mind. No hedging paragraphs, no "several factors may have contributed" unless the evidence actually shows several.
3. **Confidence is a word with a definition**, not a number with three decimals: `confirmed` (direct evidence of the mechanism), `probable` (evidence supports it and the alternatives were tested and failed), `unconfirmed` (the best of several weak candidates).
4. **Ruled-out causes get a reason and a locator.** This is half the value of the report: it stops the next person repeating the search.
5. **The unknown section is mandatory and specific.** Not "more investigation is needed" but "we could not tell whether the retry storm started before or after the 502s, because the pod logs for that replica were rotated out; the application log with the retry counter at 13:47 would settle it".
6. **Separate what from why.** If the evidence shows what failed but not why, say that in the verdict's first sentence and stop guessing. A report that admits this is more useful than one that invents a mechanism.
7. **Nothing leaves the document.** No tickets, no messages, no comments on traces. The file is a draft for a named reviewer.

## Structure

Follow `references/report-template.md`. The order matters: verdict first, because the engineer is reading this at 2am and needs the answer before the appendix.

1. **Verdict** — the paragraph, plus confidence and the one thing that would overturn it.
2. **Impact** — what broke, for whom, how much, over what window, with the number that proves it.
3. **Failure modes in the window** — the cluster table, before any story about one incident: count, defining features, exemplar trace id and the coordinator's verdict for each mode, with the shares adding to 100% and the modes that got no reader named. A reader who stops here should know what is wrong in the window.
4. **Timeline** — one clock, UTC, first divergence marked, each row evidence-tagged.
5. **Causal chain** — the mechanism as a short numbered chain, each link tagged. If a link has no evidence, it is a hypothesis and gets labelled.
6. **Ruled out** — candidate, why, locator.
7. **Could not determine** — the questions, why they are open, and the specific observation that would close each one.
8. **Options** — what could be changed, with the risk and the effort, as options and not instructions. You are not the person who decides.
9. **How to verify the fix** — the metric and window that would show it worked, and the one that would show it only moved the failure.
10. **Evidence index** — every locator, numbered, in one place, so a reviewer can reopen any of them without you.
11. **Method and limits** — sources used, windows covered, the clustering parameters, what was sampled, what access was missing, the sampler's parameters.

## Writing

- Short sentences. Past tense for what happened, present tense for what the evidence shows.
- Numbers with units and windows. "12% of runs" is not evidence; "12.4% of 1,431 runs between 13:40 and 14:10 UTC, against 0.3% in the prior hour" is.
- Quote at most one short fragment from a log or trace per finding, redacted.
- No adjectives that carry a judgement the evidence does not: "catastrophic", "obvious", "clearly". If it is clear, the evidence says so.
- Name the thing the same way every time. If it is a tool call, it stays a tool call; not a step, then a function, then an action.
- Mark every inference with `(inference)` and give the observation it rests on.

## Self-check before handover

- Does every sentence in the verdict have a tag or an `(inference)` marker?
- Is the unknown list non-empty, and does each entry name the observation that would close it?
- Does each ruled-out cause have a locator?
- Are the windows and the timezone stated once, unambiguously?
- Does the failure-mode table stand on its own, with every cluster carrying a count, defining features, an exemplar and a verdict?
- Is the sampling described, with k and lambda, and does the report say the sample is a sample?
- Would an engineer who was not in the investigation be able to reopen the top three pieces of evidence using only this document?
- Is it labelled DRAFT with a named reviewer?

If any answer is no, fix it before handing over.
