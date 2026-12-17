#!/usr/bin/env python3
"""SPIKE (NRMO #38, step 2): widen orbit canonicalisation and add failure faces.

Same world as sociable_alb.py, plus: during the sprout the opportunity's own returns are
visible too. Every memory uses those sprout returns in its belief the same way; memories
differ only in WHICH past opportunities they treat as similar.

Index variants:
  soc        - cycle/orbit detector metrics (sociable_alb.py "slow")
  soc_rel    - + level-invariant orbit: the state DELTAS (R and X, 5 buckets each) over the
               last 4 sprout steps, rotation-canonicalised with the research code's
               canonicalize_orbit; an exact match counts as fully similar
  soc_face   - + failure-face profile of the sprout (FailureFace names from the research
               code; state rules R<=18 / X>=80 as there; return rules adapted for ALB:
               crash-like drop -> AGGRESSIVE_DRAWDOWN, loss -> UNKNOWN, no net gain over
               the sprout -> NO_IMPROVEMENT_CYCLE)
  soc_both   - both
Usage: SOC_CORE=<.../nrmo_v72_phase1/core> python3 sociable2.py [worlds] [opps]
"""
import sys

import numpy as np

import sociable_alb as A
import spike as S
import learn as L
import simil as SM
from sociable_detection_layer import FailureFace  # noqa: E402  (path set by sociable_alb)

FACES = [FailureFace.R_CRITICAL, FailureFace.X_HIGH, FailureFace.AGGRESSIVE_DRAWDOWN,
         FailureFace.UNKNOWN, FailureFace.NO_IMPROVEMENT_CYCLE]
REL_CANON = A.SociableCanonicalizationLayer()


def rel_orbit(path):
    def b(d):
        return 0 if d <= -12 else 1 if d <= -3 else 2 if d < 3 else 3 if d < 12 else 4
    sigs = [f"dR{b(path[i].R - path[i - 1].R)}dX{b(path[i].X - path[i - 1].X)}" for i in range(1, len(path))]
    return REL_CANON.canonicalize_orbit(tuple(sigs[-4:]))


def face_profile(path, rets):
    sd = 1.4826 * np.median(np.abs(np.asarray(rets) - np.median(rets))) + 1e-6
    cnt = dict.fromkeys(FACES, 0.0)
    for st, r in zip(path, rets):
        if st.R <= 18:
            cnt[FailureFace.R_CRITICAL] += 1
        elif st.X >= 80:
            cnt[FailureFace.X_HIGH] += 1
        elif r < -max(3 * sd, 0.10):
            cnt[FailureFace.AGGRESSIVE_DRAWDOWN] += 1
        elif r < 0:
            cnt[FailureFace.UNKNOWN] += 1
    if np.sum(rets) <= 0:
        cnt[FailureFace.NO_IMPROVEMENT_CYCLE] = 1.0 * len(rets) / 2
    return np.array([cnt[f] for f in FACES]) / len(rets)


def weights(mode, mem, key):
    if not mem:
        return np.zeros(0)
    vec, rel, face = key
    use_face = mode in ("soc_face", "soc_both")
    V = np.array([np.concatenate([c["vec"], c["face"]]) if use_face else c["vec"] for c in mem])
    q = np.concatenate([vec, face]) if use_face else vec
    h = max(0.05, (len(mem) + 1) ** (-1 / 3))
    w = np.exp(-((V - q) ** 2).sum(axis=1) / (2 * h * h))
    if mode in ("soc_rel", "soc_both"):
        same = np.array([c["rel"] == rel for c in mem])
        w = np.where(same, np.maximum(w, 1.0), w)
    return w


def ret(mu, kd, rng):
    return mu + kd["sig"] * rng.standard_normal() + (kd["crash"] if rng.random() < kd["pc"] else 0.0)


def run_opportunity(mode, eng, w, rng, mem):
    k = int(rng.integers(A.NK))
    kd = w["kinds"][k]
    f = rng.uniform(0, 1, 3)
    mu = rng.normal(kd["m"], 0.01)
    path = A.states(kd, A.SPROUT + S.K, rng)
    sprout_rets = [ret(mu, kd, rng) for _ in range(A.SPROUT)]
    vec, _ = A.shape(path[:A.SPROUT])
    key = (vec, rel_orbit(path[:A.SPROUT]), face_profile(path[:A.SPROUT], sprout_rets))
    if mode == "none":
        est = dict(L.NAIVE)
    elif mode == "surface":
        est = SM.estimate(mem, SM.weights("narrowing", mem, f, k) if mem else np.zeros(0))
    elif mode == "kind":
        est = SM.estimate(mem, np.array([1.0 if c["k"] == k else 0.0 for c in mem]))
    else:
        est = SM.estimate(mem, weights(mode, mem, key))
    L.set_beliefs(est)
    b = S.Belief()
    for r in sprout_rets:                      # every memory sees the sprout returns
        b.see_return(r)
    W, exited, rs = 1.0, False, list(sprout_rets)
    first = 0.0
    for t in range(S.K):
        open_ = not exited
        kind, x = eng.act(b, S.K - t, open_)
        if t == 0:
            first = x if kind == "invest" else 0.0
        r = ret(mu, kd, rng)
        rs.append(r)
        if kind == "invest" and open_:
            W *= 1 + x * r - (1 - x) * w["idle"]
        else:
            W *= 1 - w["idle"]
            exited = exited or kind == "exit"
        b.see_return(r)
        if W < S.RUIN:
            break
    summ = SM.summary(f, k, rs)
    summ.update(vec=key[0], rel=key[1], face=key[2])
    mem.append(summ)
    pays = kd["m"] - kd["pc"] * abs(kd["crash"]) > 0
    return max(W, 1e-9), W < S.RUIN, first, pays


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    n_opp = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    eng = S.ALBOptimizer(0.5)
    modes = ["none", "surface", "soc", "soc_rel", "soc_face", "soc_both", "kind"]
    names = {"none": "no memory", "surface": "surface features", "soc": "sociable metrics (4.8)",
             "soc_rel": "+ level-invariant orbit", "soc_face": "+ failure faces",
             "soc_both": "+ both", "kind": "kind-known (reference)"}
    wrng = np.random.default_rng(3838)
    worlds = [A.draw_world(wrng) for _ in range(nw)]
    third = n_opp // 3
    rows = {m: [] for m in modes}
    st = {m: {"pay": [], "lose": []} for m in modes}
    hold_last = np.array([np.log(1 - w["idle"]) * S.K for w in worlds])
    for wi, w in enumerate(worlds):
        for mode in modes:
            rng = np.random.default_rng(38000 + wi)
            mem, g, ru = [], [], []
            for i in range(n_opp):
                W, ruined, first, pays = run_opportunity(mode, eng, w, rng, mem)
                g.append(np.log(W))
                ru.append(ruined)
                if i >= n_opp - third:
                    st[mode]["pay" if pays else "lose"].append(first)
            g = np.array(g)
            rows[mode].append((g[:third].mean(), g[-third:].mean(), np.mean(ru[-third:])))
    print(f"worlds={nw}, opportunities/world={n_opp}; sprout = {A.SPROUT} steps of state AND returns")
    print(f"{'index':28s} {'growth 1st 1/3':>14s} {'last 1/3':>9s} {'ruin last':>9s} {'beats nothing':>13s} "
          f"{'stake paying':>12s} {'stake losing':>12s}")
    for mode in modes:
        a = np.array(rows[mode])
        s = st[mode]
        print(f"{names[mode]:28s} {np.median(a[:, 0]):+14.4f} {np.median(a[:, 1]):+9.4f} {a[:, 2].mean():9.4f} "
              f"{np.mean(a[:, 1] > hold_last + 1e-9):13.2f} {np.mean(s['pay']):12.3f} {np.mean(s['lose']):12.3f}")
    print(f"{'do nothing':28s} {np.median(hold_last):+14.4f} {np.median(hold_last):+9.4f}")
    print("level-invariant orbits seen:", REL_CANON.get_stats()["canonical_orbits"])


if __name__ == "__main__":
    main()
