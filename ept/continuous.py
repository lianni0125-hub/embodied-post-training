from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from scipy.stats import qmc, norm


class Model:
    def __init__(self, length=0.8, noise=0.005, interaction=0.15):
        self.length = length
        self.noise = noise
        self.interaction = interaction

    def _k(self, a, b):
        e = np.exp(-0.5 * ((a[:, None, :] - b[None, :, :]) / self.length) ** 2)
        return (e.mean(2) + self.interaction * e.prod(2)) / (1 + self.interaction)

    def fit(self, X, Y):
        self.X = np.asarray(X)
        Y = np.asarray(Y)
        self.ym = Y.mean(0)
        self.ys = np.maximum(Y.std(0), 1e-6)
        Z = (Y - self.ym) / self.ys
        K = self._k(self.X, self.X) + (self.noise**2 + 1e-9) * np.eye(len(self.X))
        self.L = np.linalg.cholesky(K)
        self.alpha = np.linalg.solve(self.L.T, np.linalg.solve(self.L, Z))
        return self

    def predict(self, X):
        X = np.atleast_2d(X)
        k = self._k(X, self.X)
        m = self.ym + (k @ self.alpha) * self.ys
        v = np.linalg.solve(self.L, k.T)
        var = np.maximum(1 - (v * v).sum(0), 1e-10)
        return m, np.sqrt(var)


def points(d, n, seed, skip=0):
    e = qmc.Halton(d=d, scramble=True, seed=seed)
    e.fast_forward(skip)
    return 2 * e.random(n) - 1


@dataclass
class Result:
    action: np.ndarray
    records: list
    receipts: list
    stopped_by_evidence: bool
    stop_reason: str


def autonomous_ept(adapter, seed=1, max_trials=30):
    d = adapter.dimension
    design = np.vstack([adapter.anchor, points(d, d + 2, seed)])
    records = []
    receipts = []
    ei_stable = 0
    plateau = 0
    cal_seed = adapter.calibration_seeds[0]

    def exe(x, why):
        nonlocal plateau
        before = min([r["score"] for r in records if r["safe"]], default=float("inf"))
        receipts.append(
            {
                "trial": len(records),
                "action": x.tolist(),
                "reason": why,
                "seed": cal_seed,
                "standard_calibration_start": True,
                "committed_before_outcome": True,
            }
        )
        r = adapter.evaluate(x, cal_seed)
        records.append(
            {
                "action": x.copy(),
                "outcome": np.asarray(r["outcome"]),
                "score": float(r["score"]),
                "safe": bool(r["safe"]),
            }
        )
        after = min([z["score"] for z in records if z["safe"]])
        improve = (
            0 if not np.isfinite(before) else (before - after) / max(abs(before), 1e-8)
        )
        plateau = plateau + 1 if why.startswith("continuous") and improve < 0.05 else 0

    for x in design:
        exe(np.asarray(x), "dimension_only_initial_design")
    minimum = 2 * d + 2
    stopped = False
    reason = "hard_cap"
    while len(records) < max_trials:
        X = np.stack([r["action"] for r in records])
        Y = np.stack([np.r_[r["outcome"], r["score"]] for r in records])
        m = Model().fit(X, Y)
        pool = points(d, 2048, seed + 71, 59 * len(records))
        pred, std = m.predict(pool)
        mu = pred[:, -1]
        sig = np.maximum(std * max(Y[:, -1].std(), 1e-6), 1e-9)
        best = min(r["score"] for r in records if r["safe"])
        z = (best - mu) / sig
        ei = (best - mu) * norm.cdf(z) + sig * norm.pdf(z)
        dist = np.sqrt(((pool[:, None, :] - X[None, :, :]) ** 2).sum(2)).min(1)
        ei = np.where(dist < 0.03, -1, ei)
        i = int(np.argmax(ei))
        rel = float(max(ei[i], 0) / max(abs(best), 1e-8))
        ei_stable = ei_stable + 1 if len(records) >= minimum and rel < 0.05 else 0
        if len(records) >= minimum and (ei_stable >= 2 or plateau >= 3):
            stopped = True
            reason = (
                "expected_improvement_exhausted"
                if ei_stable >= 2
                else "empirical_improvement_plateau"
            )
            receipts.append(
                {
                    "trial": len(records),
                    "decision": "stop",
                    "reason": reason,
                    "max_relative_expected_improvement": rel,
                    "consecutive_submaterial_trials": plateau,
                    "committed_without_future_outcome": True,
                }
            )
            break
        exe(pool[i], "continuous_expected_improvement_probe")
    b = min((r for r in records if r["safe"]), key=lambda r: r["score"])
    return Result(b["action"], records, receipts, stopped, reason)
