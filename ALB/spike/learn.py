#!/usr/bin/env python3
"""SPIKE: learn the world from earlier, similar opportunities (no foreknowledge).

Same random worlds as randworld.py. Each world is lived as a sequence of opportunities.
A learning engine starts from the naive guess and, every UPDATE opportunities, re-estimates
the world (edge mean/spread, noise, crash frequency/size) from the returns it has seen in
earlier opportunities, shrunk toward the naive guess while evidence is thin. Wider beliefs
shrink the stake by themselves (the growth objective integrates over the belief).
Usage: python3 learn.py [worlds] [opportunities_per_world]
"""
import sys

import numpy as np

import randworld as RW            # sets the naive guess
import spike as S

NAIVE = dict(m=0.0, s=0.10, sig=0.15, pc=0.03, crash=-0.50)
N0 = 5            # weight of the naive guess, in opportunities
UPDATE = 10


def set_beliefs(p):
    S.PRIOR_M, S.PRIOR_S, S.SIG, S.P_CRASH, S.CRASH = p["m"], p["s"], p["sig"], p["pc"], p["crash"]
    S.RET_VAR = S.SIG ** 2 + S.P_CRASH * (1 - S.P_CRASH) * S.CRASH ** 2
    S._C = S._RNG.random(600) < S.P_CRASH


def estimate(history):
    """history: list of arrays of returns seen in earlier opportunities."""
    n = len(history)
    if n == 0:
        return dict(NAIVE)
    resid, means = [], []
    for r in history:
        med = np.median(r)
        resid.append(r - med)
        means.append(med)
    resid = np.concatenate(resid)
    sig = 1.4826 * np.median(np.abs(resid))                 # robust to crashes
    crashes = resid[resid < -max(3 * sig, 0.10)]
    pc = (len(crashes) + NAIVE["pc"] * N0 * S.K) / (len(resid) + N0 * S.K)
    crash = (crashes.sum() + NAIVE["crash"] * 1.0) / (len(crashes) + 1.0)
    means = np.array(means)
    m = (means.sum() + NAIVE["m"] * N0) / (n + N0)
    s2 = max(np.var(means) - sig ** 2 * 1.57 / S.K, 0.0) if n > 1 else NAIVE["s"] ** 2
    s = np.sqrt((s2 * n + NAIVE["s"] ** 2 * N0) / (n + N0))
    w = n / (n + N0)
    sig = w * sig + (1 - w) * NAIVE["sig"]
    q = lambda v, k: round(v / k) * k                       # coarse, for stability
    return dict(m=q(m, 0.0025), s=max(q(s, 0.0025), 0.0025), sig=max(q(sig, 0.005), 0.01),
                pc=q(pc, 0.0025), crash=q(crash, 0.025))


def episode(eng, w, rng, seen):
    mu = rng.normal(w["m"], w["s"])
    deadline = int(rng.integers(w["dl_min"], S.K + 1))
    b, W, exited, rs = S.Belief(), 1.0, False, []
    for t in range(S.K):
        open_ = t < deadline and not exited
        kind, x = eng.act(b, S.K - t, open_)
        r = mu + w["sig"] * rng.standard_normal() + (w["crash"] if rng.random() < w["pc"] else 0.0)
        rs.append(r)
        if kind == "invest" and open_:
            W *= 1 + x * r - (1 - x) * w["idle"]
        elif kind == "info" and open_:
            W *= 1 - S.INFO_COST - w["idle"]
            b.see_info(mu + S.INFO_SIG * rng.standard_normal())
        else:
            W *= 1 - w["idle"]
            exited = exited or kind == "exit"
        b.see_return(r)
        if W < S.RUIN:
            seen.append(np.array(rs))
            return max(W, 1e-9), True
    seen.append(np.array(rs))
    return W, False


def live(eng, w, n_opp, learn, seed):
    rng = np.random.default_rng(seed)
    seen, out = [], []
    for i in range(n_opp):
        if learn and i % UPDATE == 0:
            set_beliefs(estimate(seen))
        elif not learn and i == 0:
            set_beliefs(NAIVE)
        out.append(episode(eng, w, rng, seen))
    return out


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    n_opp = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    wrng = np.random.default_rng(424242)
    worlds = [RW.draw_world(wrng) for _ in range(nw)]
    variants = [
        ("growth, no learning", S.ALBOptimizer(1.0), False),
        ("growth half, no learning", S.ALBOptimizer(0.5), False),
        ("growth, learns from earlier", S.ALBOptimizer(1.0), True),
        ("growth half, learns", S.ALBOptimizer(0.5), True),
        ("do nothing", RW.Hold(), False),
    ]
    q = n_opp // 5
    res = {}
    for name, eng, learn in variants:
        rows = []
        for wi, w in enumerate(worlds):
            out = live(eng, w, n_opp, learn, 5000 + wi)
            g = np.log([o[0] for o in out])
            ru = np.array([o[1] for o in out])
            rows.append((g[:q].mean(), g[-q:].mean(), g.mean(), ru.mean(), ru[:q].mean(), ru[-q:].mean()))
        res[name] = np.array(rows)
    hold = res["do nothing"]
    print(f"worlds={nw}, opportunities per world={n_opp} (first/last fifth = {q}); start from naive guess")
    print(f"{'engine':30s} {'growth first':>12s} {'growth last':>11s} {'all':>8s} {'worst':>8s} "
          f"{'ruin first':>10s} {'ruin last':>9s} {'beats nothing (last)':>20s}")
    for name, _, _ in variants:
        a = res[name]
        print(f"{name:30s} {np.median(a[:, 0]):+12.4f} {np.median(a[:, 1]):+11.4f} {np.median(a[:, 2]):+8.4f} "
              f"{a[:, 2].min():+8.4f} {a[:, 4].mean():10.4f} {a[:, 5].mean():9.4f} "
              f"{np.mean(a[:, 1] > hold[:, 1] + 1e-9):20.2f}")
    good = np.array([w["m"] - w["pc"] * abs(w["crash"]) > 0 for w in worlds])
    print(f"\npaying worlds: {good.sum()} / {nw}")
    for name, _, _ in variants:
        a = res[name]
        print(f"  {name:30s} last-fifth growth: paying {np.median(a[good, 1]):+.4f} | losing {np.median(a[~good, 1]):+.4f}")


if __name__ == "__main__":
    main()
