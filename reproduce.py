"""Recompute descriptive panels and paired main-study inference."""

import csv
from pathlib import Path
from itertools import product
import numpy as np

DATA = Path(__file__).resolve().parent / "data"


def load(name):
    with (DATA / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def panel(name, n, key, fields, mean=False):
    rows = load(name)
    if len(rows) != n:
        raise ValueError(name)
    print("\n", name, key, "n", fields)
    for k in sorted({x[key] for x in rows}):
        a = [x for x in rows if x[key] == k]
        print(
            k,
            len(a),
            *[
                round(sum(float(x[j]) for x in a) / (len(a) if mean else 1), 6)
                for j in fields.split()
            ],
        )
    return rows


def main():
    r = panel("main", 450, "method", "win calls invalid stored")
    ids = {(int(x["block"]), x["body"], x["band"], int(x["method"])) for x in r}
    if ids != set(product(range(10), ["panda", "human", "dog"], "RBU", range(5))):
        raise ValueError("unpaired matrix")
    for body in ["panda", "dog", "human"]:
        print(body, "R B U (wins, missing) by method")
        for m in range(5):
            print(
                m,
                *[
                    tuple(
                        sum(
                            int(x[k])
                            for x in r
                            if (x["body"], x["band"], x["method"]) == (body, b, str(m))
                        )
                        for k in ("win", "invalid")
                    )
                    for b in "RBU"
                ],
            )
    w = np.zeros((5, 10), int)
    for x in r:
        w[int(x["method"]), int(x["block"])] += int(x["win"])
    diff = w[4] - w[[0, 2, 3]]
    draw = np.random.default_rng(41005).integers(10, size=(20000, 10))
    signs = np.array(list(product([-1, 1], repeat=10)))
    p = (abs(diff @ signs.T) >= abs(diff.sum(1))[:, None]).mean(1)
    order = np.argsort(p)
    adj = np.empty_like(p)
    adj[order] = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(3, 0, -1)))
    print("EPT minus comparator, pp [95% block percentile interval], Holm p")
    for m, d, h in zip([0, 2, 3], diff, adj):
        interval = np.percentile(d[draw].sum(1) * 100 / 90, [2.5, 97.5])
        print(m, round(d.sum() * 100 / 90, 2), interval.round(2), round(h, 5))
    panel("ablations", 120, "m", "win cost miss")
    panel("retrieval", 135, "band", "reuse reject base learned win")
    panel("solvers", 20, "task", "continuous continuous_calls EPTbo nEPTbo", True)
    panel("confirmation", 40, "mode", "store wrong win cost")
    panel("sequence", 150, "mode", "win cost")
    rr = panel("library", 90, "mode", "win cost old strict")
    print(
        "prior acquisition per memory strategy",
        sum({x["i"]: int(x["train"]) for x in rr}.values()),
    )
    panel("transfer", 30, "mode", "win search calls guard")


if __name__ == "__main__":
    main()
