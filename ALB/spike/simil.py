#!/usr/bin/env python3
"""SPIKE: find similar sprouts and narrow to one thread; and a last boss on day one.

Part 1. Worlds mix 6 kinds of opportunity. Each opportunity shows 3 features (its kind is
hidden). Engines keep only a small summary per past opportunity (features + a few
numbers) and build their belief for the new one from past summaries:
  pooled     - every past opportunity counts the same
  narrowing  - similarity weights exp(-d^2 / 2h^2), h starts at 1 (everything counts)
               and shrinks as cases accumulate: h = max(0.05, (n+1)^(-1/3))
  kind-known - only past opportunities of the same kind (reference upper bound)
  no memory  - naive guess every time
All use the growth objective at half size (the most robust in 4.5/4.6).

Part 2. Last boss on day one: the first opportunity in a fresh world is a boss fight
(goal by the end). Boss engine with (a) the naive guess, (b) an outside view built from
other people's records (one opportunity each from many other worlds).
Usage: python3 simil.py [worlds] [opps] [boss_worlds]
"""
import sys

import numpy as np

import randworld as RW            # sets the naive guess
import spike as S
import boss as B
import learn as L

NK, NF = 6, 3


import os
MIXED = os.environ.get("WORLD", "harsh") == "mixed"   # mixed: clearly paying kinds exist


def draw_world(rng):
    kinds = []
    for _ in range(NK):
        if MIXED:
            kinds.append({
                "c": rng.uniform(0, 1, NF), "m": rng.uniform(-0.03, 0.06), "sig": rng.uniform(0.05, 0.20),
                "pc": rng.uniform(0.0, 0.04), "crash": rng.uniform(-0.60, -0.20),
            })
            continue
        kinds.append({
            "c": rng.uniform(0, 1, NF), "m": rng.uniform(-0.03, 0.03), "sig": rng.uniform(0.05, 0.25),
            "pc": rng.uniform(0.0, 0.08), "crash": rng.uniform(-0.80, -0.20),
        })
    return {"kinds": kinds, "idle": rng.uniform(0.0, 0.01)}


def draw_opp(w, rng):
    k = int(rng.integers(NK))
    kd = w["kinds"][k]
    f = np.clip(kd["c"] + rng.normal(0, 0.05, NF), 0, 1)
    return k, f, rng.normal(kd["m"], 0.01), kd


def summary(f, k, rs):
    rs = np.asarray(rs)
    med = float(np.median(rs))
    res = rs - med
    sig = 1.4826 * float(np.median(np.abs(res))) if len(rs) > 1 else S.SIG
    thr = -max(3 * sig, 0.10)
    cr = res[res < thr]
    return {"f": f, "k": k, "med": med, "sig": sig, "n": len(rs), "nc": len(cr), "cs": float(cr.sum())}


def estimate(mem, wts):
    N0 = L.N0
    nv = L.NAIVE
    if not mem or wts.sum() < 1e-9:
        return dict(nv)
    w = wts / 1.0
    neff = w.sum()
    med = np.array([c["med"] for c in mem])
    sig = np.array([c["sig"] for c in mem])
    n = np.array([c["n"] for c in mem])
    nc = np.array([c["nc"] for c in mem])
    cs = np.array([c["cs"] for c in mem])
    m = (np.sum(w * med) + nv["m"] * N0) / (neff + N0)
    sg = (np.sum(w * sig) + nv["sig"] * N0) / (neff + N0)
    var_med = np.sum(w * (med - np.sum(w * med) / neff) ** 2) / neff if neff > 1 else nv["s"] ** 2
    s2 = max(var_med - sg ** 2 * 1.57 / S.K, 0.0)
    s = np.sqrt((s2 * neff + nv["s"] ** 2 * N0) / (neff + N0))
    pc = (np.sum(w * nc) + nv["pc"] * N0 * S.K) / (np.sum(w * n) + N0 * S.K)
    crash = (np.sum(w * cs) + nv["crash"]) / (np.sum(w * nc) + 1.0)
    return dict(m=m, s=max(s, 0.0025), sig=max(sg, 0.01), pc=pc, crash=min(crash, -0.05))


def weights(mode, mem, f, k):
    if not mem or mode == "none":
        return np.zeros(len(mem))
    if mode == "pooled":
        return np.ones(len(mem))
    if mode == "kind":
        return np.array([1.0 if c["k"] == k else 0.0 for c in mem])
    F = np.array([c["f"] for c in mem])
    h = max(0.05, (len(mem) + 1) ** (-1 / 3))
    d2 = ((F - f) ** 2).sum(axis=1)
    return np.exp(-d2 / (2 * h * h))


def play(eng, mu, kd, idle, rng, boss=False):
    b, W, exited, rs = S.Belief(), 1.0, False, []
    for t in range(S.K):
        open_ = not exited
        if boss:
            kind, x = eng.act(b, S.K - t, open_, W)
        else:
            kind, x = eng.act(b, S.K - t, open_)
        r = mu + kd["sig"] * rng.standard_normal() + (kd["crash"] if rng.random() < kd["pc"] else 0.0)
        rs.append(r)
        if kind == "invest" and open_:
            W *= 1 + x * r - (1 - x) * idle
        elif kind == "info" and open_:
            W *= 1 - S.INFO_COST - idle
            b.see_info(mu + S.INFO_SIG * rng.standard_normal())
        else:
            W *= 1 - idle
            exited = exited or kind == "exit"
        b.see_return(r)
        if W < S.RUIN:
            return max(W, 1e-9), True, rs, x
    return W, False, rs, x


def part1(nw, n_opp):
    eng = S.ALBOptimizer(0.5)
    hold = RW.Hold()
    modes = ["none", "pooled", "narrowing", "kind"]
    names = {"none": "no memory", "pooled": "pooled (everything)", "narrowing": "narrowing (wide -> one thread)",
             "kind": "kind-known (reference)"}
    wrng = np.random.default_rng(777)
    worlds = [draw_world(wrng) for _ in range(nw)]
    third = n_opp // 3
    rows = {m: [] for m in modes + ["nothing"]}
    stake = {m: {"pay": [], "lose": []} for m in modes}
    for wi, w in enumerate(worlds):
        for mode in modes + ["nothing"]:
            rng = np.random.default_rng(9000 + wi)
            mem, g, ru = [], [], []
            for i in range(n_opp):
                k, f, mu, kd = draw_opp(w, rng)
                if mode == "nothing":
                    W, ruined, rs, _ = play(hold, mu, kd, w["idle"], rng)
                else:
                    L.set_beliefs(estimate(mem, weights(mode, mem, f, k)))
                    W, ruined, rs, x = play(eng, mu, kd, w["idle"], rng)
                    if i >= n_opp - third:
                        pays = kd["m"] - kd["pc"] * abs(kd["crash"]) > 0
                        b0 = S.Belief()
                        first = eng.act(b0, S.K, True)
                        stake[mode]["pay" if pays else "lose"].append(first[1] if first[0] == "invest" else 0.0)
                    mem.append(summary(f, k, rs))
                g.append(np.log(W))
                ru.append(ruined)
            g, ru = np.array(g), np.array(ru)
            rows[mode].append((g[:third].mean(), g[-third:].mean(), ru[-third:].mean()))
    hold_last = np.array(rows["nothing"])[:, 1]
    print(f"PART 1: worlds={nw}, opportunities/world={n_opp}, {NK} hidden kinds, {NF} features; half-size growth engine")
    print(f"{'memory':32s} {'growth first 1/3':>16s} {'last 1/3':>9s} {'ruin last':>9s} {'beats nothing':>13s} "
          f"{'1st stake: paying kind':>22s} {'losing kind':>11s}")
    for mode in modes + ["nothing"]:
        a = np.array(rows[mode])
        st = stake.get(mode)
        sp = f"{np.mean(st['pay']):22.3f} {np.mean(st['lose']):11.3f}" if st else ""
        print(f"{names.get(mode, 'do nothing'):32s} {np.median(a[:, 0]):+16.4f} {np.median(a[:, 1]):+9.4f} "
              f"{a[:, 2].mean():9.4f} {np.mean(a[:, 1] > hold_last + 1e-9):13.2f} {sp}")
    print("memory size: one summary = 3 features + 6 numbers per opportunity")


def part2(nb):
    beng = B.BossEngine()
    # outside view: one opportunity each from many other people's worlds
    orng = np.random.default_rng(31337)
    others = []
    for _ in range(400):
        w = draw_world(orng)
        k, f, mu, kd = draw_opp(w, orng)
        _, _, rs, _ = play(RW.Hold(), mu, kd, w["idle"], orng)
        others.append(summary(f, k, rs))
    outside = estimate(others, np.ones(len(others)))
    q = lambda v, s_: round(v / s_) * s_
    outside = {k: q(v, 0.0025) for k, v in outside.items()}
    print(f"\nPART 2: last boss on day one, {nb} fresh worlds; outside view from 400 other people's records:")
    print("  ", {k: round(v, 4) for k, v in outside.items()})
    for label, belief in (("naive guess", dict(L.NAIVE)), ("outside view (base rates)", outside)):
        L.set_beliefs(belief)
        B.tables.cache_clear()
        rng = np.random.default_rng(4242)
        res = []
        for _ in range(nb):
            w = draw_world(rng)
            k, f, mu, kd = draw_opp(w, rng)
            W, ruined, _, _ = play(beng, mu, kd, w["idle"], rng, boss=True)
            res.append((W >= S.GOAL, ruined))
        a = np.array(res, dtype=float)
        print(f"  boss engine, {label:26s} goal={a[:, 0].mean():.3f} ruin={a[:, 1].mean():.3f}")


if __name__ == "__main__":
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    n_opp = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    nb = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
    part1(nw, n_opp)
    part2(nb)
