from __future__ import annotations
import math
import numpy as np


def confidence_bounds(values):
    mean = float(np.mean(values))
    if len(values) < 2:
        return mean, float("inf"), -float("inf"), float("inf")
    se = float(np.std(values, ddof=1) / math.sqrt(len(values)))
    return mean, se, mean - 1.96 * se, mean + 1.96 * se


def active_relation_competition(
    candidates, seeds, evaluate, min_repeats=2, max_repeats=4
):
    """Body-agnostic relation coverage, competition and evidence stopping."""
    memory = {name: [] for name in candidates}
    receipts = []
    for name in candidates:
        receipts.append(
            {
                "step": len(receipts),
                "selected": name,
                "reason": "initial_relation_coverage",
                "committed_before_outcome": True,
            }
        )
        memory[name].append(float(evaluate(name, seeds[0])))
    while True:
        under_min = [
            name for name, values in memory.items() if len(values) < min_repeats
        ]
        if under_min:
            chosen = under_min[0]
            reason = "minimum_relation_repeat"
        else:
            stats = {name: confidence_bounds(values) for name, values in memory.items()}
            incumbent = min(stats, key=lambda name: stats[name][0])
            others = [name for name in stats if name != incumbent]
            separated = stats[incumbent][3] < min(stats[name][2] for name in others)
            if separated or all(
                len(values) >= max_repeats for values in memory.values()
            ):
                receipts.append(
                    {
                        "step": len(receipts),
                        "decision": "stop",
                        "incumbent": incumbent,
                        "reason": "confidence_separated" if separated else "hard_cap",
                        "committed_without_future_outcome": True,
                    }
                )
                return incumbent, memory, receipts
            survivors = [
                name
                for name in stats
                if stats[name][2] <= stats[incumbent][3]
                and len(memory[name]) < max_repeats
            ]
            if not survivors:
                # No remaining eligible probe. This is not a confidence-based win.
                receipts.append(
                    {
                        "step": len(receipts),
                        "decision": "stop",
                        "incumbent": incumbent,
                        "reason": "no_eligible_survivors",
                        "confidence_separated": False,
                        "committed_without_future_outcome": True,
                    }
                )
                return incumbent, memory, receipts
            chosen = max(
                survivors, key=lambda name: (stats[name][1], -len(memory[name]), name)
            )
            reason = "uncertain_surviving_relation"
        seed = seeds[len(memory[chosen])]
        receipts.append(
            {
                "step": len(receipts),
                "selected": chosen,
                "seed": seed,
                "reason": reason,
                "counts_before": {n: len(v) for n, v in memory.items()},
                "committed_before_outcome": True,
            }
        )
        memory[chosen].append(float(evaluate(chosen, seed)))
