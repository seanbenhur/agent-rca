---
name: rca-mmr-sampler
description: "Choose a small, diverse set of traces to read during a root-cause investigation, using maximal marginal relevance so the set covers different failure modes instead of near-duplicates. Use when the failing cohort is larger than about ten traces, or when the symptom spans cohorts, prompt versions or tools. Runs after rca-failure-clusters, on the modes it returns."
---

# MMR trace sampler

## Why this exists

Five hundred failing traces are usually one failure repeated five hundred times. Reading ten of them teaches you the same thing ten times, and it feels like coverage. MMR picks traces that are relevant to the symptom but unlike each other, so ten traces show you ten things.

Method: Carbonell and Goldstein, *The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries*, SIGIR 1998. The formula and a reference implementation are in `references/mmr.md`.

## Step 1. Define the signature before you look at the traces

This is the step that decides whether the sample is useful. A trace's signature is a flat set of named features. Pull them from the trace metadata, not from the model's output text.

A workable starting set for an agent system:

| Block | Features | Weight |
| --- | --- | --- |
| Failure shape | error class, status code, failing step name, retry count bucket, whether the run ended in fallback | 3 |
| Configuration | prompt name and version, model, model parameters, release, environment | 2 |
| Execution path | ordered step-type sequence (e.g. `GENERATION,TOOL,RETRIEVER,GENERATION`), tool names used, step count bucket | 2 |
| Context | retrieval hit count bucket, context-length bucket, whether retrieval returned empty | 1.5 |
| Cohort | user cohort or plan, tenant, session depth bucket, input language | 1 |
| Cost and latency | latency bucket (p50/p90/p99 band), token bucket, total cost bucket | 1 |

Buckets, not raw numbers: raw latency makes every trace unique and destroys the diversity signal. Three to five bands is enough.

Include the field that can differ silently even when everything else matches: prompt version, retrieval index or doc-set hash, model snapshot. That is where the cause usually hides, and a signature that omits it will hand you ten traces that agree.

Write the signature spec down before sampling. It goes into the report.

## Step 2. Pin what must not be dropped

Before the algorithm runs, remove from the candidate pool and mark as mandatory:

- the trace the reporter named or linked,
- the exemplar of every failure-mode cluster from `rca-failure-clusters`, one per mode,
- the longest and the shortest run.

Diversity is not a substitute for representativeness. MMR on its own will happily skip the one trace that shows the rare second bug, and it cannot know that a mode exists at all. That is what the clustering is for.

## Step 3. Run MMR on the rest

Greedy selection. Each round pick the trace that maximises

```
lambda * similarity(trace, symptom) - (1 - lambda) * max similarity(trace, already selected)
```

- `lambda` = relevance weight. Defaults: **0.7** when the symptom is precise ("tool X returns 502"), **0.5** when it is directional ("answers are worse since Tuesday"), **0.3** for exploration when the symptom is a vague complaint. **0.6** inside a cluster, as above.
- `k` = how many the engineer will actually read. Default 10, hard ceiling 20. More than that and nobody reads them.
- If `k` is greater than or equal to the pool size, skip the algorithm and take everything. Say you did.

Similarity is cosine over the block vectors, built in this order: one-hot the block, unit-normalise the block so a block with many features cannot outvote a block with two, scale it by the block weight so the weight is live, then unit-normalise the whole vector. Get the order wrong and the weights cancel: a single-feature block normalises to the same unit vector whatever its weight. Token-set Jaccard on a normalised input-intent string can be added as a tie-breaker; it must not dominate the structural blocks.

## Step 4. Record the parameters

`k`, `lambda`, the signature spec with weights, the pool size, the pinned ids, and the seed if anything random is involved. Without these the selection cannot be reviewed, and a reviewer who cannot reproduce the sample cannot trust the report.

## Step 5. Report the selection, not just the list

For each chosen trace: its id, why it was relevant to the symptom, its maximum similarity to the traces already chosen (the diversity justification), and one line on what it adds that the others do not.

Then a coverage line: which error classes, tools, prompt versions, models and cohorts the set touches, and which ones exist in the pool but are not covered. A reader should be able to see the shape of the cohort from the table.

## Where the clustering fits

`rca-failure-clusters` runs before this skill and hands over the modes: a count, a name and one exemplar each. Sampling then covers what varies inside a mode, which is the part MMR is good at. The handoff is:

1. one exemplar per cluster pinned, always,
2. the remaining slots `k - C` split across clusters by member count, largest remainder, ties to the larger cluster then the lower exemplar id,
3. MMR run inside each cluster over the members not yet chosen, on the full spec, at `lambda = 0.6`.

`lambda` drops to 0.6 here because between-mode diversity is already guaranteed by the pinning, so the only trade left is relevance against redundancy inside one mode. A flat MMR run over an unclustered pool is the fallback when the cohort is under twenty traces, and then the Step 3 defaults apply.

## Failure modes worth checking before you hand it over

- **False diversity.** Features that are noise (a random id, a timestamp, free-text input) make everything look different and the sample look diverse. Check that no block has near-unique values for every trace.
- **Missing block.** If the real difference lives in a field you did not encode, MMR cannot see it. If the sample comes back homogeneous in every block, add the block you left out and rerun.
- **Lambda too high.** If the chosen set contains two traces that differ only in their ids, relevance is drowning diversity. Drop `lambda` by 0.2 and rerun before you read anything.
- **Too small a pool.** Under about twenty candidates, judgement beats arithmetic. Read them all.
- **Sampling away a modal failure.** Every cluster's exemplar is pinned before MMR runs, as in Step 2. If a mode exists in the cohort and no trace from it was read, the clustering was skipped.

## Implementation

This is arithmetic over a few hundred rows. It needs nothing installed and no runtime: an agent with a shell can do it in a scratch script, or by hand for fewer than about fifteen candidates. The reference file carries the algorithm and a short runnable example. The skill is the method; the code is disposable.
