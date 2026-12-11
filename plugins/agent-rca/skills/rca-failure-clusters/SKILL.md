---
name: rca-failure-clusters
description: "Group the failing traces in an incident window into failure modes, name each mode by the features that define it, count it, and pick one exemplar trace per mode. Use before sampling or writing anything, so the investigation covers every mode in the window instead of following the first trace that looked interesting."
---

# Failure-mode clustering

## Why this exists

A failing cohort is rarely one failure. It is usually two or three failure modes with different causes, one of them growing. Read ten traces at random and you will describe the mode you happened to hit, then write a report that explains a third of the incident.

Cluster first. Then the investigation has a list of modes, a size for each, and one trace to read for each, and the report opens with the shape of the window rather than a story about one trace.

The feature space is the one `rca-mmr-sampler` uses. Same blocks, same weights, same bucketing, same cosine. Do not build a second one: one spec, written down once, used by both.

## Step 1. Build the signature, once

If `rca-mmr-sampler` has already run, reuse its spec verbatim and say so. Otherwise write the spec from `../rca-mmr-sampler/SKILL.md` Step 1 before clustering anything.

Buckets, not raw numbers. A field with a distinct value for every trace destroys the grouping exactly as it destroys sampling.

One check before you use the spec: for each block, count how many distinct values it takes across the cohort. A block with a distinct value in more than 80% of traces is noise, and it will shatter the cohort into singletons. Bucket it coarser or drop it, and say which.

## Step 2. Split the blocks into core and context

Clustering runs on the **core blocks** only. A failure mode is how the run failed and under what configuration, not which tenant it happened to.

- **Core, by default:** failure shape, configuration. Those two blocks carry the error class, the failing step, retries, the prompt version, the model and the release. Add execution path if your spec has it as its own block.
- **Context:** cohort, tenant, language, cost, latency, token counts. These vary inside a mode. A mode that spans three tenants is one mode, and the report should say it spans three tenants.

Move a block from context to core when the symptom or a candidate cause predicts a difference there. "Only enterprise tenants are affected" puts cohort in core. "Latency tripled" puts latency in core. Whatever you move, write it down with the reason, because it changes the grouping.

The formula below uses the **core** weights, so a block moved into core changes the threshold.

## Step 3. Set the threshold

Two traces are the same failure mode when their core cosine is at least `theta`. The cosine is the weighted one from the sampler, where a block that agrees contributes its squared weight, so the threshold is computed from the weights rather than counted in blocks:

```
theta = 1 - (lightest core weight)^2 / (sum of core weights squared)
```

With the default core blocks, failure shape 3, configuration 2, execution path 2, that is `1 - 4/17 = 0.765`:

| The two traces differ in | Core cosine | Same mode |
| --- | --- | --- |
| configuration only | 0.765 | yes |
| execution path only | 0.765 | yes |
| failure shape only | 0.471 | no |
| configuration and path | 0.529 | no |

The rule in words: **one core block may differ, never two, and never the heaviest one.** Failure shape carries the highest core weight, which is why two error classes never share a cluster, and it is what makes a cluster's defining features the intersection of its members. One core block gives `theta = 1`. Equal weights reduce the formula to `(B - 1) / B`.

Lower `theta` by the lightest core block's share, which is the same thing as letting one more block differ, only when the cohort returns one cluster holding more than 80% of the traces, and record that you lowered it. Tighten only when more than 60% of traces come back as singletons and the Step 1 noise check came back clean. Never change `theta` after looking at which traces landed where.

## Step 4. Cluster

Complete-linkage agglomerative clustering on the same cosine, computed over the core blocks. Start with every trace as its own cluster. Repeatedly merge the pair of clusters with the highest similarity, where the similarity of two clusters is the **minimum** similarity over all member pairs. Stop when the best remaining pair falls below `theta`.

Complete linkage, not single, because it cannot chain: with single linkage a run of traces each slightly similar to the next collapses into one cluster whose ends share nothing, and the cluster's name means nothing. Complete linkage also makes the guarantee the naming step depends on: every pair of traces inside a cluster is at least `theta` similar on the core blocks.

Deterministic by construction, given the input set:

- Sort the candidate trace ids lexicographically before starting. Listing order never changes the result.
- Among all pairs tied at the highest similarity, merge the pair whose combined sorted member ids are lexicographically smallest. Compare the member-id lists as tuples of strings.
- After a merge, the merged cluster takes the smallest member id as its label. Labels are for reference only.

What happens when a trace is within threshold of two clusters: it does not get a vote. With complete linkage a trace joins a cluster only if it is within `theta` of **every** member, so a trace sitting between two modes either joins the one it fully fits, or stays a singleton. It is never split, never assigned to the nearest, and never counted twice. That is the property that makes the counts add up to the cohort.

## Step 5. Name each cluster by its defining features

Naming uses the **full** spec, core and context. For each cluster, for each block, take the intersection of the feature values across all members.

- A value in the intersection is a **defining feature** of that block.
- Remove values that appear in every trace of the cohort. `environment=prod` defines nothing.
- A block whose intersection is empty contributes no name, because its members differ there. Context blocks usually drop out this way, which is the correct result: the mode does not depend on them.

Order the defining features by block weight descending, then by feature name ascending, and join at most five with ` · `. If a cluster has no defining feature after the cohort-wide subtraction, name it `cluster-<n>` and say in the table that the mode differs from the rest only by combination, not by a shared value.

Name the mode, not the trace. `crm_lookup 502 · step=lookup_customer · retry=2 · prompt=support-v7` is a failure mode. `trace abc123` is not.

## Step 6. Pick one exemplar per cluster

The exemplar is the cluster's medoid in the core space: the member with the highest sum of similarities to the other members, computed on the core blocks. Ties go to the lowest trace id. Central to how it failed is what a reader wants to open first; which tenant it was is not.

Every cluster gets exactly one exemplar. Clusters are then ordered by member count descending, ties by exemplar id ascending, and numbered `C1`, `C2`, ... in that order.

## Step 7. Hand the clusters to the sampler

Clustering replaces the between-mode half of the sampling problem. Sampling covers the within-mode half. Run `rca-mmr-sampler` like this:

1. **One exemplar per cluster is mandatory.** These ids enter the read set first and are never dropped, whatever the budget.
2. Allocate the remaining slots `k - C` across clusters in proportion to member count, using largest remainder, ties going to the larger cluster then to the lower exemplar id.
3. Inside each cluster, run MMR on the **full** spec with the symptom as the query, over the members not yet chosen, at `lambda = 0.6`. With one member of the mode already pinned, the remaining slots should show what varies inside it, so relevance and novelty sit closer to even than they do in a flat sample. This is also where the context blocks earn their place: they are what makes two traces of the same mode different reads.
4. If `C > k`, the budget cannot cover every mode. Take the exemplars of the `k` largest clusters, and list the modes that got no reader in the report's unknowns with their counts. A mode with no reader is not a mode you may describe.

A cluster of one is a mode with one trace. It still gets an exemplar, and it is often the most interesting row in the table.

## Step 8. Record what a reviewer needs

In the report's method section:

```
spec: block -> weight, feature names
core blocks, and any block moved into core with the reason
core weights, theta computed from them, and whether theta was lowered or raised and why
cohort size, cluster count, singleton count
exemplars: C1 -> trace id, C2 -> trace id, ...
allocation: k, slots per cluster
```

## Output: the cluster table

This goes into the report as its own section, before the timeline and before any causal chain. Columns:

| Cluster | Defining features | Traces | Share | Exemplar | Coordinator verdict | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | crm_lookup 502 · retry=2 · prompt=support-v7 | 214 | 74.3% | `trace_9f2a` | primary | [E4] |
| C2 | crm_lookup 502 · retry=0 · prompt=support-v6 | 38 | 13.2% | `trace_7c1b` | pre-existing | [E9] |

Verdicts, one per cluster, assigned by the coordinator and never left blank:

- `primary` — this mode is the incident; its first appearance matches the first divergence.
- `contributing` — it makes the primary mode worse or hides it.
- `pre-existing` — it fails in the baseline window too at a similar rate. Not the incident, and saying so stops someone fixing it instead.
- `new` — absent from the baseline and caused by a recent change, but not the main symptom.
- `undetermined` — evidence is not enough to place it. Name the observation that would.

The reader should be able to stop after this table and know what is wrong in the window. If the table cannot support that, the clustering is not finished.

## When the clustering is telling you something

- **One giant cluster and a few singletons.** The core blocks are missing the field that actually differs. Add prompt version, retrieval index hash, model snapshot or release to core, and rerun before widening `theta`.
- **All singletons.** A noisy block, or a core block that is unique per trace. Run the Step 1 noise check first.
- **Clusters that split by tenant or language after you moved cohort into core.** Real, and usually not the cause. Note it, and compare the failure mechanism across those clusters rather than treating each as its own incident.
- **A cluster whose members agree on everything except one context block.** That is a context-sensitive mode: move that block into core, rerun, and see whether it separates. If it does, it is a mode. If it does not, it is variation inside a mode and belongs in the report as such.
- **A small cluster with a distinct error class.** Size is not importance. It gets an exemplar like every other mode, and it goes in the ruled-out list or the causal chain with evidence, not in a footnote.
- **Under twenty traces.** Cluster by hand with the same threshold and the same medoid rule, and say you did.

## Implementation

Arithmetic over a few hundred rows, no dependencies, no runtime. `references/clustering.md` has the method as a formula, a standard-library reference implementation, and the tie-break rules in code. An agent with a shell can run it in a scratch directory; for fewer than about twenty traces the table can be built by hand.
