# Complete-linkage clustering on the sampler's feature space

## The method

Same vectors as `rca-mmr-sampler`: one-hot inside the block, unit-normalise the block, scale it by its weight, concatenate, unit-normalise the whole vector. A block that agrees contributes `weight(block)^2` to the numerator of the cosine and the same to the denominator, so a difference in a heavy block costs more than a difference in a light one.

Clustering uses the **core blocks** only, built the same way from the same weights. The core blocks are the ones that describe how the run failed and under what configuration; context blocks are held out of the merge test so that a mode spanning several tenants or cost bands stays one mode.

Two traces are the same failure mode when their core cosine is at least `theta`, in the same weighted currency:

```
theta = 1 - (lightest core weight)^2 / (sum of core weights squared)
```

With the default core blocks (failure shape 3, configuration 2, execution path 2) that is `1 - 4/17 = 0.765`, and the whole rule is these four lines:

| The two traces differ in | Core cosine | Same mode |
| --- | --- | --- |
| configuration only | 0.765 | yes |
| execution path only | 0.765 | yes |
| failure shape only | 0.471 | no |
| configuration and path | 0.529 | no |

So: **one core block may differ, never two, and never the heaviest one.** Failure shape carries the highest core weight, which is why two error classes cannot share a cluster. With a single core block `theta = 1`, exact agreement. With equal weights the formula reduces to `(B - 1) / B`, the plain fraction of blocks.

Clusters start as singletons and merge greedily. The similarity of two clusters is the **minimum** pairwise similarity between their members (complete linkage), and a merge happens only while that minimum is at least `theta`:

```
S(A, C) = min over a in A, c in C of cos_core(a, c)
while max over pairs (A, C) of S(A, C) >= theta:
    merge the pair with the highest S
```

Complete linkage gives three properties the report depends on:

1. **No chaining.** Single linkage merges a trace with its nearest neighbour, so a chain of pairwise-close traces ends up in one cluster whose ends are unrelated. Under complete linkage every member is within `theta` of every other member.
2. **A defined name.** Because all members are mutually close on the core blocks, the intersection of their feature values is non-empty there, and that intersection is what names the mode.
3. **Counts that add up.** A trace belongs to exactly one cluster. There is no fuzzy membership, no overlap, no "nearest cluster" assignment for a trace that sits between two.

A trace within threshold of two clusters is the case people expect to be ambiguous. It is not: it joins a cluster only if it clears `theta` against every member of that cluster, so it either joins the one it fully fits, or it stays a singleton. It is never assigned to the nearest and never counted in two places.

## Determinism

Same input, same clusters. Four rules make that true:

1. **Canonical order.** Sort candidate ids lexicographically before anything else runs. The order the traces were fetched in never reaches the algorithm.
2. **Pair choice under a tie.** When several pairs tie at the highest similarity, merge the pair whose combined sorted member-id list is smallest, compared as a tuple of strings. `("a","z")` beats `("b","c")` because `"a" < "b"`.
3. **Cluster label.** A merged cluster is labelled with its smallest member id.
4. **Exemplar.** The medoid in the core space: the member with the highest sum of core similarities to the other members. Ties go to the lowest trace id.

Nothing else in the method is order-dependent, so those four rules are the whole tie-break story.

## Reference implementation

Python standard library only. Run it in a scratch directory; nothing to install. It takes a JSON list of traces whose `features` are the sampler's `[block, value]` pairs, a JSON spec of `block -> [weight, [feature names]]`, and the list of core blocks.

```python
import json, math, sys

def vec(trace, spec):
    out = []
    for block, (weight, names) in spec.items():
        b = [1.0 if [block, n] in trace["features"] else 0.0 for n in names]
        norm = math.sqrt(sum(x * x for x in b)) or 1.0
        out.extend(weight * (x / norm) for x in b)
    whole = math.sqrt(sum(x * x for x in out)) or 1.0
    return [x / whole for x in out]

def cos(a, b):
    return sum(x * y for x, y in zip(a, b))

def cluster(traces, spec, core):
    core_spec = {b: spec[b] for b in core}
    ids = sorted(t["id"] for t in traces)
    v = {t["id"]: vec(t, core_spec) for t in traces}
    sim = {(a, b): cos(v[a], v[b]) for i, a in enumerate(ids) for b in ids[i + 1:]}
    def s(a, b):
        return sim[(a, b)] if (a, b) in sim else sim[(b, a)]
    sq = [spec[b][0] ** 2 for b in core]
    theta = 1.0 - min(sq) / sum(sq)
    members = {i: [i] for i in ids}
    while True:
        best, best_sim = None, -1.0
        keys = sorted(members)
        for i, a in enumerate(keys):
            for c in keys[i + 1:]:
                m = min(s(x, y) for x in members[a] for y in members[c])
                if m < theta:
                    continue
                key = tuple(sorted(members[a] + members[c]))
                if m > best_sim or (m == best_sim and key < best):
                    best, best_sim = key, m
        if best is None:
            break
        merged = list(best)
        for lab in [k for k, mem in members.items() if set(mem) <= set(merged)]:
            del members[lab]
        members[merged[0]] = merged
    return members, sim, theta

def medoid(members_list, sim):
    def total(i):
        return sum(sim[(min(i, j), max(i, j))] for j in members_list if j != i)
    return min(members_list, key=lambda i: (-total(i), i))

def defining(members_list, traces, spec):
    by_id = {t["id"]: {tuple(f) for f in t["features"]} for t in traces}
    common = set.intersection(*by_id.values()) if by_id else set()
    out = []
    for block, (weight, names) in spec.items():
        sets = [{f for f in by_id[m] if f[0] == block} for m in members_list]
        inter = set.intersection(*sets) if sets else set()
        inter -= common
        for f in sorted(inter, key=lambda f: f[1]):
            out.append((weight, block, f[1]))
    out.sort(key=lambda x: (-x[0], x[2]))
    return [f"{b}={n}" for _, b, n in out[:5]]

if __name__ == "__main__":
    traces = json.load(open(sys.argv[1]))
    spec = {b: (w, ns) for b, (w, ns) in json.load(open(sys.argv[2])).items()}
    core = sys.argv[3].split(",")
    members, sim, theta = cluster(traces, spec, core)
    rows = []
    for mem in members.values():
        rows.append({
            "count": len(mem),
            "exemplar": medoid(mem, sim),
            "name": defining(mem, traces, spec) or ["cluster (no shared value)"],
        })
    rows.sort(key=lambda r: (-r["count"], r["exemplar"]))
    print(f"theta={theta:.3f} traces={len(traces)} clusters={len(rows)}")
    for n, r in enumerate(rows, 1):
        print(f"C{n}\t{r['count']}\t{r['exemplar']}\t{' · '.join(r['name'])}")
```

## What to log for the report

```
spec: block -> weight, feature names
core blocks, and any block moved into core, with the reason
core weights, theta computed from them, and whether theta was widened or tightened, and why
cohort size, cluster count, singleton count
per cluster: count, share of cohort, defining features, exemplar id, coordinator verdict
allocation: k, one exemplar per cluster, slots per cluster
```

## Checks before handing the table over

- The counts sum to the cohort size. If they do not, a trace was counted twice or dropped.
- Every cluster has exactly one exemplar, and every exemplar id appears in the cohort.
- No cluster's defining features are also true of every trace in the cohort.
- Every cluster has a verdict, including the singletons.
- Two runs over the same input produce the same table. If they do not, the tie-break rules were not applied.
