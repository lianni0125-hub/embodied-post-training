"""Paper policies. The caller supplies observations, never judge state."""

import hashlib
import json
import math
import numpy as np
from scipy.special import ndtr
from . import continuous, discrete


def require(ok):
    if not ok:
        raise ValueError("invalid observation")


def digest(x):
    return hashlib.sha256(
        json.dumps(x, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


lo = np.array([0.9, 0, 0.01, 0.245, -0.015])
hi = np.array([2.0, 0.07, 0.05, 0.29, 0.015])
neutral = np.array([1.4, 0.035, 0.025, 0.27, 0])


def score(b, x):
    keys = {
        "human": {"arm", "tilt"},
        "dog": {"estimate", "side", "tilt"},
        "panda": {"error", "gap", "travel"},
    }[b]
    require(
        set(x) == keys
        and all(type(y) in (int, float) and math.isfinite(y) for y in x.values())
    )
    if b == "human":
        return max(x["arm"] / 0.25, x["tilt"] / 0.5)
    if b == "panda":
        return max(
            x["error"] / 21, 70 / max(0.001, x["travel"]), 12 / max(0.001, x["gap"])
        )
    return max(0.0, 2 - x["estimate"] / 0.055, abs(x["side"]) / 0.095, x["tilt"] / 0.80)


def mode(b, x):
    parts = {
        "human": lambda: [x["arm"] / 0.25, x["tilt"] / 0.5],
        "dog": lambda: [
            2 - x["estimate"] / 0.055,
            abs(x["side"]) / 0.095,
            x["tilt"] / 0.8,
        ],
        "panda": lambda: [
            x["error"] / 21,
            70 / max(0.001, x["travel"]),
            12 / max(0.001, x["gap"]),
        ],
    }[b]()
    return [i for i, y in enumerate(parts) if y >= 1]


def run(body, method, policy_seed, observe):
    """Return a decision and a proposal log. The callback receives phase and action."""
    b, m = body, method
    if m not in range(5):
        raise ValueError("unknown method")
    events = []

    def send(event):
        events.append(event)
        return event, events

    h = b == "human"
    rng = np.random.default_rng(policy_seed)
    anchor = np.array([-1.0]) if b == "panda" else 2 * (neutral - lo) / (hi - lo) - 1
    fixed = (
        np.array([-1 + 6 / 7])
        if b == "panda"
        else 2 * (np.array([1.4, 0.065, 0.025, 0.27, 0]) - lo) / (hi - lo) - 1
    )

    def decode(a):
        if h:
            return int(a)
        return np.round(
            1 + 3.5 * (1 + a) if b == "panda" else lo + (a + 1) * 0.5 * (hi - lo), 10
        ).tolist()

    default = 0 if h else decode(anchor)
    hist = []
    obs = []

    def ask(phase, a):
        send(dict(phase=phase, action=a))
        x = observe(phase, a)
        loss = score(b, x)
        obs.append(x)
        hist.append([phase, a, loss])
        return loss

    def finish(a, why, entry=None):
        return send(dict(done=True, action=a, stop=why, entry=entry))

    if m == 0:
        return finish(default, "base")
    if m == 1:
        return finish(1 if h else decode(fixed), "fixed")
    if m == 4:
        for _ in range(2):
            if ask("trigger", default) < 1:
                return finish(default, "proxy_met")
        signature = sorted(set(mode(b, obs[0])) & set(mode(b, obs[1])))
        if not signature:
            return finish(default, "inconsistent_failure")
        if h:
            a, _, log = discrete.active_relation_competition(
                list(range(5)),
                list(range(3)),
                lambda a, i: ask("search", a),
                max_repeats=3,
            )
            why = log[-1]["reason"]
            ok = why == "confidence_separated"
        else:

            class Port:
                dimension = len(anchor)
                calibration_seeds = [0]

                def evaluate(self, x, i):
                    loss = ask("search", decode(x))
                    return dict(score=loss, outcome=[loss], safe=True)

            p = Port()
            p.anchor = anchor
            r = continuous.autonomous_ept(p, seed=policy_seed, max_trials=18)
            a = decode(r.action)
            why = r.stop_reason
            ok = r.stopped_by_evidence
        if not ok:
            return finish(default, why)
        if not any(y == a and z < 1 for phase, y, z in hist if phase == "search"):
            return finish(default, "no_proxy_evidence")
        lock = digest([a, hist])
        send(dict(lock=lock, action=a, reason=why))
        for _ in range(2):
            if ask("verify", a) >= 1:
                return finish(default, "confirmation_failed")
        entry = dict(scope=b, bin=signature, action=a, lock=lock)
        return send(dict(store=entry, action=a))
    if h:
        means = {k: [] for k in range(5)}
        if m == 2:
            for _ in range(4):
                for k in rng.permutation(5).tolist():
                    means[k].append(ask("search", k))
        else:
            active = list(range(5))
            for n in [2, 2, 4]:
                for _ in range(n):
                    for k in active:
                        means[k].append(ask("search", k))
                active = sorted(active, key=lambda k: np.mean(means[k]))[
                    : (len(active) + 1) // 2
                ]
            return finish(active[0], "successive_halving")
        return finish(min(means, key=lambda k: np.mean(means[k])), "balanced_random")
    X = []
    Y = []
    for t in range(24):
        x = rng.uniform(-1, 1, len(anchor))
        if m == 3 and t >= len(anchor) + 3:
            Z = rng.uniform(-1, 1, (1024, len(anchor)))

            def K(a, c):
                return np.exp(
                    -((np.asarray(a)[:, None] - np.asarray(c)[None, :]) ** 2).sum(2)
                    / 1.28
                )

            L = np.linalg.cholesky(K(X, X) + np.eye(t) * 1e-5)
            V = np.linalg.solve(L, K(X, Z))
            mu = V.T @ np.linalg.solve(L, (Y - np.mean(Y)) / max(np.std(Y), 1e-6))
            sd = np.sqrt(np.maximum(1 - (V**2).sum(0), 1e-10))
            z = ((min(Y) - np.mean(Y)) / max(np.std(Y), 1e-6) - mu) / sd
            x = Z[
                np.argmax(sd * (z * ndtr(z) + np.exp(-z * z / 2) / np.sqrt(2 * np.pi)))
            ]
        X.append(x)
        Y.append(ask("search", decode(x)))
    return finish(decode(X[int(np.argmin(Y))]), "fixed_budget")


def recall(body, entries, default, observe):
    """Check the default first and challenge a uniquely matched record."""
    x = observe("recall", default)
    loss = score(body, x)
    hits = [
        e
        for e in entries
        if e["scope"] == body and e["bin"] and set(e["bin"]).issubset(mode(body, x))
    ]
    if loss < 1:
        return default, "already_ok"
    if len(hits) > 1:
        return default, "conflict"
    if not hits:
        return default, "no_match"
    a = hits[0]["action"]
    if score(body, observe("recheck", a)) < 1:
        return a, "reuse"
    return default, "recheck_failed"
