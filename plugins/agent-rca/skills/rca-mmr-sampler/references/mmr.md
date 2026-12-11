# MMR, the formula and a reference implementation

## The criterion

From Carbonell and Goldstein, SIGIR 1998. Given a candidate set `R`, an already-selected set `S`, and a query or symptom `Q`:

```
MMR = argmax over Di in R\S of [ lambda * Sim1(Di, Q) - (1 - lambda) * max over Dj in S of Sim2(Di, Dj) ]
```

`Sim1` is relevance to the question, `Sim2` is redundancy against what is already picked. Greedy: pick the best, add it to `S`, recompute, repeat until `k` items are chosen.

The `lambda` in the paper is a trade-off knob between relevance and novelty. High `lambda` behaves like plain ranking; low `lambda` behaves like clustering with a relevance floor.

## Building the vector

Every feature becomes a named dimension. One-hot inside the block, unit-normalise the block, scale the block by its weight, then concatenate and unit-normalise the whole vector:

```
b     = 1 if the trace has that feature of the block else 0
block = (b / |b|) * weight(block)
v     = concat(blocks) / |concat(blocks)|
```

Similarity is the dot product. A block that agrees contributes `weight(block)^2` to the numerator and the same to the denominator, so a heavier block moves the score further than a light one. The order is the part that matters: apply the weight **before** the block normalisation and it cancels, because a block with one active feature normalises to the same unit vector whatever its weight. `references/weight-fixture.py` is the worked example that shows the difference.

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
    # one-hot the block, unit-normalise it so a block with many features cannot
    # outvote a block with two, scale it by its weight so the weight is live,
    # then unit-normalise the whole vector so cosine stays in [0, 1]
    out = []
    for block, (weight, names) in spec.items():
        b = [1.0 if (block, n) in trace["features"] else 0.0 for n in names]
        norm = math.sqrt(sum(x * x for x in b)) or 1.0
        out.extend(weight * (x / norm) for x in b)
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

- The order of the three steps is the whole method. Unit-normalise each block first, so a block with many features cannot outvote a block with two. Scale by the block weight second, so the weight is live: skip it or apply it first and a weight-3 block and a weight-1 block contribute identically. Unit-normalise the concatenation third, so cosine is a true cosine bounded by 1 and a given `lambda` means the same thing whether the spec has three blocks or six. Skip the third step and redundancy can reach the sum of the squared weights, which quietly turns high `lambda` into a redundancy penalty strong enough to reject the modal failure.
- `q` is the symptom expressed in the same feature space. If the symptom is "tool X returns 502", set that feature on `q` and leave the rest zero. Relevance then means "shares the symptom".
- Keep the raw relevance and redundancy numbers for the report; the selection table needs both.
- Ties: break deterministically (by trace id) so two runs give the same set.

## The weight is live: worked example

`references/weight-fixture.py` is a runnable fixture, standard library only. Five runs, one symptom that hits the failure-shape block, and the score of each run under the corrected vector and under the weight-first order that cancels:

```
run               weight first   corrected
R1 shape only           1.0000      1.0000
R2 cost only            0.0000      0.0000
R3 shape+cost           0.7071      0.9487
R4 shape+ctx            0.7071      0.8944
R5 config only          0.0000      0.0000
```

Two things to read from it. A run that matches the symptom's block scores 1.0 whether or not its weight is applied, because cosine is scale-invariant across whole vectors, so a shape-only run against a cost-only run proves nothing about the weighting. What does prove it is R3 against R4: both add one block to the shape block, and under the weight-first order they tie at 0.7071, while with the weight applied after the block normalisation the heavier block costs more (0.8944 against 0.9487). The script asserts the ordering and exits non-zero if the weight stops being live.

## What to log for the report

```
k, lambda, pool size, pinned ids
spec: block -> weight, feature names
per selected trace: relevance, max redundancy at selection time, what it adds
coverage: feature values present in the pool, and which the selection missed
```
