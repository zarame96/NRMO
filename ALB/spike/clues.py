#!/usr/bin/env python3
"""SPIKE (#38, B): clues other than the sprout's shape.

4.8.1 left a gap: two kinds with the same motion but different payoffs cannot be told apart
by the sprout's shape or its failure faces. Three other clues, each added to the sociable
metrics index (4.8):
  long   - watch longer before acting: a sprout of 16 steps instead of 8
  chain  - the chain of results: opportunities of a kind may come in runs (the world's run
           persistence rho is random, 0 to 0.8, and not told). Recent records weigh more
           (half-life 8 opportunities)
  tag    - a context label (who brings it, which channel): equals the kind with probability
           p (random per world, 0.2 to 0.9, not told), otherwise a random label.
           Records with the same label weigh 3 times more
Usage: SOC_CORE=<.../nrmo_v72_phase1/core> python3 clues.py [worlds] [opps]
"""
import sys

import numpy as np

import sociable_alb as A
import sociable2 as S2
import spike as S
import learn as L
import simil as SM

HALF = 8.0


def weights(mode, mem, key, tag, i):
    w = S2.weights("soc", mem, key)
    if not len(w):
        return w
    if "chain" in mode:
        age = i - np.array([c["i"] for c in mem])
        w = w * 0.5 ** (age / HALF)
    if "tag" in mode:
        w = w * np.where(np.array([c["tag"] for c in mem]) == tag, 3.0, 1.0)
    return w


def run_opportunity(mode, eng, w, rng, mem, prev_k, i):
    k = prev_k if (prev_k is not None and rng.random() < w["rho"]) else int(rng.integers(A.NK))
    kd = w["kinds"][k]
    tag = k if rng.random() < w["p"] else int(rng.integers(A.NK))
    mu = rng.normal(kd["m"], 0.01)
    sp = 16 if ("long" in mode or mode == "all") else A.SPROUT
    path = A.states(kd, sp + S.K, rng)
    sprout_rets = [S2.ret(mu, kd, rng) for _ in range(sp)]
    vec, _ = A.shape(path[:sp])
    key = (vec, S2.rel_orbit(path[:sp]), S2.face_profile(path[:sp], sprout_rets))
    if mode == "kind":
        wts = np.array([1.0 if c["k"] == k else 0.0 for c in mem])
    else:
        m = "chain tag" if mode == "all" else mode
        wts = weights(m, mem, key, tag, i)
    est = SM.estimate(mem, wts) if mem else dict(L.NAIVE)
    L.set_beliefs(est)
    b = S.Belief()
    for r in sprout_rets:
        b.see_return(r)
    W, exited, rs = 1.0, False, list(sprout_rets)
    for t in range(S.K):
        open_ = not exited
        kind, x = eng.act(b, S.K - t, open_)
        r = S2.ret(mu, kd, rng)
        rs.append(r)
        if kind == "invest" and open_:
            W *= 1 + x * r - (1 - x) * w["idle"]
        else:
            W *= 1 - w["idle"]
            exited = exited or kind == "exit"
        b.see_return(r)
        if W < S.RUIN:
            break
    summ = SM.summary(0, k, rs)
    summ.update(vec=key[0], rel=key[1], face=key[2], tag=tag, i=i)
    mem.append(summ)
    return max(W, 1e-9), k


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    n_opp = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    eng = S.ALBOptimizer(0.5)
    modes = ["soc", "long", "chain", "tag", "all", "kind"]
    names = {"soc": "sociable metrics (4.8)", "long": "+ watch longer (16 steps)", "chain": "+ chain of results",
             "tag": "+ context label", "all": "+ all three", "kind": "kind-known (reference)"}
    wrng = np.random.default_rng(3939)
    worlds = []
    for _ in range(nw):
        w = A.draw_world(wrng)
        w["rho"] = wrng.uniform(0, 0.8)
        w["p"] = wrng.uniform(0.2, 0.9)
        worlds.append(w)
    third = n_opp // 3
    last = {m: [] for m in modes}
    for wi, w in enumerate(worlds):
        for mode in modes:
            rng = np.random.default_rng(39000 + wi)
            mem, g, pk = [], [], None
            for i in range(n_opp):
                Wv, pk = run_opportunity(mode, eng, w, rng, mem, pk, i)
                g.append(np.log(Wv))
            last[mode].append(np.mean(g[-third:]))
    rho = np.array([w["rho"] for w in worlds]); p = np.array([w["p"] for w in worlds])
    hold = np.array([np.log(1 - w["idle"]) * S.K for w in worlds])
    print(f"worlds={nw}, opportunities/world={n_opp}; growth per opportunity, last third (median)")
    print(f"{'clue':28s} {'all':>8s} {'rho<.3':>8s} {'rho>.5':>8s} {'p<.45':>8s} {'p>.65':>8s} {'beats soc':>9s}")
    base = np.array(last["soc"])
    for mode in modes:
        a = np.array(last[mode])
        print(f"{names[mode]:28s} {np.median(a):+8.4f} {np.median(a[rho < .3]):+8.4f} {np.median(a[rho > .5]):+8.4f} "
              f"{np.median(a[p < .45]):+8.4f} {np.median(a[p > .65]):+8.4f} {np.mean(a > base + 1e-9):9.2f}")
    print(f"{'do nothing':28s} {np.median(hold):+8.4f}")


if __name__ == "__main__":
    main()
