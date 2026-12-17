"""Run the policies against recorded observations and verify requested actions."""

import json
from pathlib import Path
from collections import Counter
import numpy as np
from ept.policy import run, recall


class Missing(Exception):
    pass


def verify(row, verbose=False):
    events = iter(row["events"])

    def check(a, b):
        np.testing.assert_allclose(a, b, atol=1e-8, rtol=0)

    def observe(phase, action):
        event = next(events)
        if event.get("phase") != phase:
            raise ValueError((phase, event))
        check(action, event["action"])
        if verbose:
            print(phase, action)
        if "obs" not in event:
            raise Missing
        return event["obs"]

    b = row["body"]
    try:
        result, log = run(b, row["method"], row["seed"], observe)
        if "store" in result:
            check(result["action"], next(events)["store"])
            if verbose:
                print("stored", result["store"])
            action, why = recall(b, [result["store"]], log[0]["action"], observe)
            if verbose:
                print("restart", why)
        else:
            action = result["action"]
        check(action, next(events)["final"])
        status = "complete"
    except Missing:
        status = "missing"
    if next(events, None) is not None:
        raise ValueError("unused feedback")
    return status


if __name__ == "__main__":
    counts = Counter()
    for line in (
        Path(__file__)
        .with_name("data")
        .joinpath("traces.jsonl")
        .read_text()
        .splitlines()
    ):
        row = json.loads(line)
        try:
            counts[verify(row)] += 1
        except Exception as e:
            counts["diverged"] += 1
            if counts["diverged"] < 4:
                print(
                    row["body"], row["method"], row["block"], row["band"], str(e)[:160]
                )
    print(counts)
    if counts != Counter(complete=438, missing=12):
        raise SystemExit(1)
