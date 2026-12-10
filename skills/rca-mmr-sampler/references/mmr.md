# MMR, the formula and a reference implementation

## The criterion

From Carbonell and Goldstein, SIGIR 1998. Given a candidate set `R`, an already-selected set `S`, and a query or symptom `Q`:

```
MMR = argmax over Di in R\S of [ lambda * Sim1(Di, Q) - (1 - lambda) * max over Dj in S of Sim2(Di, Dj) ]
```

`Sim1` is relevance to the question, `Sim2` is redundancy against what is already picked. Greedy: pick the best, add it to `S`, recompute, repeat until `k` items are chosen.

The `lambda` in the paper is a trade-off knob between relevance and novelty. High `lambda` behaves like plain ranking; low `lambda` behaves like clustering with a relevance floor.

## Building the vector

Every feature becomes a named dimension. Weighted one-hot:

```
score(block, value) = weight(block) if trace has value else 0
```

Then normalise each block to unit length so blocks are comparable, and concatenate. Similarity is the dot product of the normalised vectors, which is a weighted cosine.

Bucketing matters. Convert continuous values to bands first:

```
latency:  <1s, 1-3s, 3-10s, >10s
steps:    1-3, 4-8, 9-20, >20
tokens:   <2k, 2k-8k, 8k-32k, >32k
```

Without bucketing every trace is orthogonal to every other and MMR degenerates to ranking.

## Reference implementation

Python standard library only. Run it in a scratch directory; nothing to install.

```python
import math

def vec(trace, spec):
    # spec: {block: (weight, [feature names in this block])}
    # each block is normalised to unit length, then the whole vector is too,
    # so cosine stays in [0, 1] whatever the number of blocks
    out = []
    for block, (weight, names) in spec.items():
        b = [weight if (block, n) in trace["features"] else 0.0 for n in names]
        norm = math.sqrt(sum(x * x for x in b)) or 1.0
        out.extend(x / norm for x in b)
    whole = math.sqrt(sum(x * x for x in out)) or 1.0
    return [x / whole for x in out]

def cos(a, b):
    return sum(x * y for x, y in zip(a, b))

def mmr(pool, q, k, lam, spec):
    vecs = {t["id"]: vec(t, spec) for t in pool}
    qv = vec(q, spec)
    selected, remaining = [], list(vecs)
    while remaining and len(selected) < k:
        best, best_score = None, -1e9
        for tid in remaining:
            rel = cos(vecs[tid], qv)
            red = max((cos(vecs[tid], vecs[s]) for s in selected), default=0.0)
            score = lam * rel - (1 - lam) * red
            if score > best_score:
                best, best_score = tid, score
        selected.append(best)
        remaining.remove(best)
    return selected
```

Notes that matter more than the code:

- The two normalisations matter. Block-normalise so a block with many features cannot outvote a block with two; then normalise the concatenation to unit length so cosine is a true cosine bounded by 1 and a given `lambda` means the same thing whether the spec has three blocks or six. Skip the second step and redundancy can reach the number of blocks, which quietly turns high `lambda` into a redundancy penalty strong enough to reject the modal failure. Block weights still shape the result after the second step, because they set each block's share of the direction, but a heavily weighted block can no longer run away with the score.
- `q` is the symptom expressed in the same feature space. If the symptom is "tool X returns 502", set that feature on `q` and leave the rest zero. Relevance then means "shares the symptom".
- Keep the raw relevance and redundancy numbers for the report; the selection table needs both.
- Ties: break deterministically (by trace id) so two runs give the same set.

## What to log for the report

```
k, lambda, pool size, pinned ids
spec: block -> weight, feature names
per selected trace: relevance, max redundancy at selection time, what it adds
coverage: feature values present in the pool, and which the selection missed
```
