#!/usr/bin/env python3
"""SPIKE: out-of-sample test on real data the engines were not built for.

World: Ken French 49 industry portfolios, value-weighted monthly returns, and the
1-month T-bill (RF). Engines estimate their beliefs from 1926-07..1969-12 only, and are
tested on 1970-01 onward. One episode = one industry, a random start month, K=8 monthly
checkpoints: invest x (rest earns RF), hold (all RF), or exit (all RF for good).
No "info" action (real data has no private signal).
Usage: python3 real.py <dir with 49_Industry_Portfolios.csv and F-F_Research_Data_Factors.csv> [episodes]
"""
import csv
import math
import os
import sys

import numpy as np

import spike as S
import boss as B


def load(d):
    ind, names = {}, None
    with open(os.path.join(d, "49_Industry_Portfolios.csv"), newline="") as f:
        rows = list(csv.reader(f))
    i = next(k for k, r in enumerate(rows) if r and "Average Value Weighted Returns -- Monthly" in r[0])
    names = [c.strip() for c in rows[i + 1][1:]]
    for r in rows[i + 2:]:
        if not r or not r[0].strip().isdigit() or len(r[0].strip()) != 6:
            break
        ind[int(r[0])] = [float(x) for x in r[1:]]
    rf = {}
    with open(os.path.join(d, "F-F_Research_Data_Factors.csv"), newline="") as f:
        for r in csv.reader(f):
            if r and r[0].strip().isdigit() and len(r[0].strip()) == 6:
                rf[int(r[0])] = float(r[4]) / 100
    months = sorted(m for m in ind if m in rf)
    R = np.array([ind[m] for m in months]) / 100.0
    R[R <= -0.999] = np.nan                        # -99.99 / -999 = missing (float-safe)
    RF = np.array([rf[m] for m in months])
    return np.array(months), names, R, RF


def calibrate(R, RF, K):
    """Engine beliefs from the training period only (excess returns)."""
    X = R - RF[:, None]
    v = X[~np.isnan(X)]
    crash_thr = -0.20
    pc = float(np.mean(v < crash_thr))
    crash = float(np.mean(v[v < crash_thr]))
    body = v[v >= crash_thr]
    sig = float(np.std(body))
    m0 = float(np.mean(v))
    # spread of the true edge: variance of K-month means minus sampling noise
    means = []
    for j in range(X.shape[1]):
        col = X[:, j]
        for t in range(0, len(col) - K, K):
            w = col[t:t + K]
            if not np.isnan(w).any():
                means.append(w.mean())
    sd_mu = math.sqrt(max(np.var(means) - np.var(v) / K, 1e-6))
    # engines model r = mu + noise + crash, so mu is the mean without the crash term
    return {"m": m0 - pc * crash, "s": sd_mu, "sig": sig, "pc": pc, "crash": crash}


def configure(p):
    S.PRIOR_M, S.PRIOR_S, S.SIG, S.P_CRASH, S.CRASH = p["m"], p["s"], p["sig"], p["pc"], p["crash"]
    S.RET_VAR = S.SIG ** 2 + S.P_CRASH * (1 - S.P_CRASH) * S.CRASH ** 2
    S._C = S._RNG.random(600) < S.P_CRASH
    S.C_IDLE = 0.0
    S.INFO_SIG = 1e3                               # no information action in real data
    B.tables.cache_clear()


def episode(eng, X, RFt, rng, K):
    while True:
        j = int(rng.integers(X.shape[1]))
        t0 = int(rng.integers(len(RFt) - K))
        w = X[t0:t0 + K, j]
        if not np.isnan(w).any():
            break
    b, W, x_prev, exited = S.Belief(), 1.0, 0.0, False
    for t in range(K):
        steps = K - t
        if exited:
            kind, x = "hold", 0.0
        elif isinstance(eng, S.StrongEngine):
            kind, x = eng.act(b, steps, True, W, x_prev)
        elif isinstance(eng, B.BossEngine):
            kind, x = eng.act(b, steps, True, W)
        else:
            kind, x = eng.act(b, steps, True)
        if kind == "info":
            kind = "hold"
        ex, rf = w[t], RFt[t0 + t]
        if kind == "invest":
            W *= 1 + rf + x * ex
        else:
            W *= 1 + rf
            exited = exited or kind == "exit"
        b.see_return(ex)
        x_prev = x if kind == "invest" else 0.0
        if W < S.RUIN:
            return W, True
    return W, False


class AllIn:
    def act(self, b, k, o):
        return ("invest", 1.0)


class Cash:
    def act(self, b, k, o):
        return ("hold", 0.0)


def main():
    d = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    months, names, R, RF = load(d)
    tr = months <= 196912
    te = months >= 197001
    K = S.K
    p = calibrate(R[tr], RF[tr], K)
    print(f"industries={len(names)} train={months[tr][0]}..{months[tr][-1]} test={months[te][0]}..{months[te][-1]}")
    print("engine beliefs from training only:", {k: round(v, 4) for k, v in p.items()})
    configure(p)
    X = R[te] - RF[te][:, None]
    RFt = RF[te]
    engines = [
        ("StrongEngine (cap .45)", S.StrongEngine(False)),
        ("StrongEngine (uncapped)", S.StrongEngine(True)),
        ("ALB growth mode (Kelly)", S.ALBOptimizer(1.0)),
        ("ALB growth mode (half)", S.ALBOptimizer(0.5)),
        ("ALB boss mode (P goal)", B.BossEngine()),
        ("all in, always", AllIn()),
        ("cash only", Cash()),
    ]
    print(f"episodes={n}, K={K} months, goal W>={S.GOAL}, ruin W<{S.RUIN}, big loss W<0.8")
    for name, eng in engines:
        rng = np.random.default_rng(20261213)
        res = [episode(eng, X, RFt, rng, K) for _ in range(n)]
        Ws = np.array([r[0] for r in res])
        g = np.mean(np.log(np.maximum(Ws, 1e-9)))
        print(f"{name:26s} goal={np.mean(Ws >= S.GOAL):.3f} ruin={np.mean([r[1] for r in res]):.4f} "
              f"bigloss={np.mean(Ws < 0.8):.3f} growth/8mo={g:+.4f} (annual {math.expm1(g * 12 / K):+.3f})")


if __name__ == "__main__":
    main()
