#!/usr/bin/env python3
"""Worked example: the block weight is live in the similarity.

Run it with the standard library only:

    python3 weight-fixture.py

It prints the score of each run against a symptom that hits the failure-shape
block, under the corrected vector and under the old one, and then asserts the
ordering the corrected vector produces. The old column is kept so the defect
stays visible: it ties a run that adds a weight-1 block with one that adds a
weight-1.5 block, which is what "the weight does nothing" looks like.

Corrected vector: one-hot the block, unit-normalise the block, scale it by the
block weight, concatenate, unit-normalise the whole vector.
"""

import math

SPEC = {
    "shape": (3.0, ["err_502", "err_timeout", "err_none"]),
    "config": (2.0, ["prompt_v7", "prompt_v6"]),
    "path": (2.0, ["gen_tool_gen", "gen_retriever_gen"]),
    "ctx": (1.5, ["hit_0", "hit_10"]),
    "cost": (1.0, ["cost_low", "cost_high"]),
}

RUNS = {
    "R1 shape only": {("shape", "err_502")},
    "R2 cost only": {("cost", "cost_high")},
    "R3 shape+cost": {("shape", "err_502"), ("cost", "cost_high")},
    "R4 shape+ctx": {("shape", "err_502"), ("ctx", "hit_0")},
    "R5 config only": {("config", "prompt_v7")},
}

SYMPTOM = {("shape", "err_502")}


def vec(features, spec):
    out = []
    for block, (weight, names) in spec.items():
        b = [1.0 if (block, n) in features else 0.0 for n in names]
        norm = math.sqrt(sum(x * x for x in b)) or 1.0
        out.extend(weight * (x / norm) for x in b)
    whole = math.sqrt(sum(x * x for x in out)) or 1.0
    return [x / whole for x in out]


def vec_weight_first(features, spec):
    """The defect: the weight is applied before the block normalisation."""
    out = []
    for block, (weight, names) in spec.items():
        b = [weight if (block, n) in features else 0.0 for n in names]
        norm = math.sqrt(sum(x * x for x in b)) or 1.0
        out.extend(x / norm for x in b)
    whole = math.sqrt(sum(x * x for x in out)) or 1.0
    return [x / whole for x in out]


def cos(a, b):
    return sum(x * y for x, y in zip(a, b))


def main():
    q = vec(SYMPTOM, SPEC)
    q_old = vec_weight_first(SYMPTOM, SPEC)
    scores = {}
    print(f"{'run':<16}{'weight first':>14}{'corrected':>12}")
    for name, features in RUNS.items():
        before = cos(vec_weight_first(features, SPEC), q_old)
        after = cos(vec(features, SPEC), q)
        scores[name] = after
        print(f"{name:<16}{before:>14.4f}{after:>12.4f}")

    assert abs(scores["R1 shape only"] - 1.0) < 1e-9
    assert scores["R1 shape only"] > scores["R3 shape+cost"] > scores["R4 shape+ctx"]
    assert scores["R4 shape+ctx"] > scores["R2 cost only"]
    assert scores["R1 shape only"] > scores["R2 cost only"]
    # the weight is live: adding a heavier block costs more than a lighter one
    assert scores["R3 shape+cost"] > scores["R4 shape+ctx"]
    print("\nall assertions passed")


if __name__ == "__main__":
    main()
