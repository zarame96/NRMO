#!/usr/bin/env python3
"""SPIKE (NRMO #38): use Loom's sociable-number layer as ALB's "similar" index.

World: 6 hidden kinds per world. A kind is defined by HOW the state moves (drift / cycle /
noise, each with its own speed or period) and by its edge. Surface features are random and
say nothing about the kind. Before each opportunity the engine sees a sprout: SPROUT steps
of the state (R,E,G,O,K,X); then K decision steps as before.

The shape of the sprout is read with the research code's own sociable layer
(nrmo_v72_phase1/core/sociable_detection_layer.py): bucketed state signatures, canonical
orbit ids (rotation-invariant), and the cycle/orbit detector's metrics.

Memories (half-size growth engine):
  none        - naive guess every time
  surface     - narrowing kernel on the surface features (4.7 method)
  soc_slow    - narrowing kernel on the sociable shape of the sprout, matched ONCE per
                opportunity (slow: only memory across opportunities changes the belief)
  soc_step    - v3.2-style: every step re-reads the shape from the latest window and
                rebuilds the prior from the re-matched memory (no hysteresis)
  kind        - knows the kind (reference)
Usage: SOC_CORE=<path to nrmo_v72_phase1/core> python3 sociable_alb.py [worlds] [opps]
"""
import os
import sys
from types import SimpleNamespace

import numpy as np

import randworld as RW            # naive guess
import spike as S
import learn as L
import simil as SM

sys.path.insert(0, os.environ.get(
    "SOC_CORE", "../decisioncompass/NRMOIntegrated/code/python/nrmo_v72_phase1/core"))
from sociable_detection_layer import (  # noqa: E402
    SociableObservationLayer, SociableCanonicalizationLayer, SociableCycleOrbitDetector)

NK, SPROUT = 6, 8
DYN = ["drift", "drift", "cycle", "cycle", "noise", "noise"]


def draw_world(rng):
    kinds = []
    dyn = list(DYN)
    rng.shuffle(dyn)
    for i in range(NK):
        kinds.append({
            "dyn": dyn[i], "speed": rng.uniform(4, 12), "period": int(rng.integers(2, 4)),
            "amp": rng.uniform(15, 35), "jit": rng.uniform(8, 16),
            "m": rng.uniform(-0.03, 0.06), "sig": rng.uniform(0.05, 0.20),
            "pc": rng.uniform(0.0, 0.04), "crash": rng.uniform(-0.60, -0.20),
        })
    return {"kinds": kinds, "idle": rng.uniform(0.0, 0.01)}


def states(kd, n, rng):
    """State path for one opportunity: kind decides the motion, surface decides levels."""
    base = rng.uniform(25, 75, 6)          # R E G O K X levels (surface, kind-independent)
    out = []
    for t in range(n):
        v = base.copy()
        if kd["dyn"] == "drift":
            v[5] += kd["speed"] * t                      # X climbs
            v[0] -= 0.5 * kd["speed"] * t                # R falls
        elif kd["dyn"] == "cycle":
            ph = (t % kd["period"]) / max(1, kd["period"] - 1)
            v[5] += kd["amp"] * ph
            v[0] -= 0.6 * kd["amp"] * ph
        v[[0, 5]] += rng.normal(0, 2.0 if kd["dyn"] != "noise" else kd["jit"], 2)
        if kd["dyn"] == "noise":
            base[[0, 5]] = v[[0, 5]]                     # random walk
        v = np.clip(v, 0, 100)
        out.append(SimpleNamespace(R=v[0], E=v[1], G=v[2], O=v[3], K=v[4], X=v[5]))
    return out


CANON = SociableCanonicalizationLayer()


def shape(path):
    det = SociableCycleOrbitDetector()
    sigs = []
    for st in path[-SociableCycleOrbitDetector.WINDOW_SIZE:]:
        sig = SociableObservationLayer.state_signature(st)
        sigs.append(sig)
        det.update(st, 0.0, sig)
    m = det.compute_metrics()
    vec = np.array([m.drift_likelihood, m.chaotic_likelihood, m.noisy_likelihood, m.cycle_closure_score,
                    m.reversal_rate, m.directional_persistence, m.random_volatility_score,
                    m.drift_escape_score])
    orbit = CANON.canonicalize_orbit(tuple(sigs[-4:]))
    return vec, orbit


def soc_weights(mem, vec, orbit):
    if not mem:
        return np.zeros(0)
    V = np.array([c["vec"] for c in mem])
    h = max(0.05, (len(mem) + 1) ** (-1 / 3))
    w = np.exp(-((V - vec) ** 2).sum(axis=1) / (2 * h * h))
    same = np.array([c["orbit"] == orbit for c in mem])
    return np.where(same, np.maximum(w, 1.0), w)


def posterior(prior_m, prior_v, rets):
    m, v = prior_m, prior_v
    for r in rets:
        m, v = S.update(m, v, r - S.P_CRASH * S.CRASH, S.RET_VAR)
    return m, v


def run_opportunity(mode, eng, w, rng, mem):
    k = int(rng.integers(NK))
    kd = w["kinds"][k]
    f = rng.uniform(0, 1, 3)                       # surface features, unrelated to kind
    mu = rng.normal(kd["m"], 0.01)
    path = states(kd, SPROUT + S.K, rng)
    vec, orbit = shape(path[:SPROUT])
    if mode == "none":
        est = dict(L.NAIVE)
    elif mode == "surface":
        est = SM.estimate(mem, SM.weights("narrowing", mem, f, k) if mem else np.zeros(0))
    elif mode == "kind":
        est = SM.estimate(mem, np.array([1.0 if c["k"] == k else 0.0 for c in mem]))
    else:
        est = SM.estimate(mem, soc_weights(mem, vec, orbit))
    L.set_beliefs(est)
    b = S.Belief()
    W, exited, rs, switches, last_m = 1.0, False, [], 0, est["m"]
    for t in range(S.K):
        if mode == "soc_step" and t > 0:
            v2, o2 = shape(path[: SPROUT + t])
            est2 = SM.estimate(mem, soc_weights(mem, v2, o2))
            if abs(est2["m"] - last_m) > 0.005:
                switches += 1
            last_m = est2["m"]
            L.set_beliefs(est2)
            b.m, b.v = posterior(est2["m"], est2["s"] ** 2, rs)
        open_ = not exited
        kind, x = eng.act(b, S.K - t, open_)
        if t == 0:
            first = x if kind == "invest" else 0.0
        r = mu + kd["sig"] * rng.standard_normal() + (kd["crash"] if rng.random() < kd["pc"] else 0.0)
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
    summ.update(vec=vec, orbit=orbit)
    mem.append(summ)
    pays = kd["m"] - kd["pc"] * abs(kd["crash"]) > 0
    return max(W, 1e-9), W < S.RUIN, first, pays, switches


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    n_opp = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    eng = S.ALBOptimizer(0.5)
    modes = ["none", "surface", "soc_slow", "soc_step", "kind"]
    names = {"none": "no memory", "surface": "surface features (4.7)", "soc_slow": "sociable, slow (once)",
             "soc_step": "sociable, every step (v3.2)", "kind": "kind-known (reference)"}
    wrng = np.random.default_rng(3838)
    worlds = [draw_world(wrng) for _ in range(nw)]
    third = n_opp // 3
    rows = {m: [] for m in modes}
    st = {m: {"pay": [], "lose": [], "sw": []} for m in modes}
    hold_last = []
    for wi, w in enumerate(worlds):
        # do nothing: only the idle cost
        hold_last.append(np.log(1 - w["idle"]) * S.K)
        for mode in modes:
            rng = np.random.default_rng(38000 + wi)
            mem, g, ru = [], [], []
            for i in range(n_opp):
                W, ruined, first, pays, sw = run_opportunity(mode, eng, w, rng, mem)
                g.append(np.log(W))
                ru.append(ruined)
                if i >= n_opp - third:
                    st[mode]["pay" if pays else "lose"].append(first)
                    st[mode]["sw"].append(sw)
            g, ru = np.array(g), np.array(ru)
            rows[mode].append((g[:third].mean(), g[-third:].mean(), ru[-third:].mean()))
    hold_last = np.array(hold_last)
    print(f"worlds={nw}, opportunities/world={n_opp}; kind = motion (drift/cycle/noise) + edge; "
          f"surface features carry no information; sprout={SPROUT} steps")
    print(f"{'memory':30s} {'growth 1st 1/3':>14s} {'last 1/3':>9s} {'ruin last':>9s} {'beats nothing':>13s} "
          f"{'stake paying':>12s} {'stake losing':>12s} {'switches/opp':>12s}")
    for mode in modes:
        a = np.array(rows[mode])
        s = st[mode]
        print(f"{names[mode]:30s} {np.median(a[:, 0]):+14.4f} {np.median(a[:, 1]):+9.4f} {a[:, 2].mean():9.4f} "
              f"{np.mean(a[:, 1] > hold_last + 1e-9):13.2f} {np.mean(s['pay']):12.3f} {np.mean(s['lose']):12.3f} "
              f"{np.mean(s['sw']):12.2f}")
    print(f"{'do nothing':30s} {np.median(hold_last):+14.4f} {np.median(hold_last):+9.4f}")
    print("canonical orbits seen:", CANON.get_stats()["canonical_orbits"])


if __name__ == "__main__":
    main()
