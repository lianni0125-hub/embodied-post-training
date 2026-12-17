"""Synthetic five-profile fixture. No simulator or physical claim."""

import json
from ept.policy import run, recall


def observe(phase, profile):
    # A toy measurement function. No success labels go into the policy.
    x = {"arm": [0.43, 0.38, 0.08, 0.33, 0.52][profile], "tilt": 0.10}
    print(phase, profile, x)
    return x


if __name__ == "__main__":
    result, _ = run("human", 4, 12, observe)
    if "store" in result:
        saved = json.dumps(result["store"])
        print("frozen", saved)
        print("new request", recall("human", [json.loads(saved)], 0, observe))
    else:
        print(result)
