#!/usr/bin/env python3
"""SPIKE (NRMO #38, D12): a cycle with no improvement needs a breakthrough.

"Doing the same thing keeps giving the same result. You have to change." (decision-maker)

World (random each time, not told to the engine): 8 approaches (ways of doing things).
- An approach wears out with use (others copy it, the easy gains are taken) and recovers
  slowly when rested. Results also swing in a cycle, so wearing out looks like going round
  without getting anywhere.
- Each approach has 3 visible features. In some worlds they relate to how good it is,
  in others not at all (the link strength is random).
- Changing approach costs something once.

Policies:
  stay        - never change ("keep doing the same thing")
  hunt        - change the moment a step loses (per-step reaction, like Loom v3.2)
  stagnation  - change when the last W steps show no improvement, held for D checks in a
                row, then wait W steps before looking again (dwell + hysteresis, as Part XIV
                requires); the next approach is picked at random
  + success   - same trigger; the next approach is picked from the success path: approaches
                whose features resemble past successes are preferred, and an approach that
                did well before and has rested is a candidate again (SuccessfulPatternBooster)
  oracle      - knows the true edges; changes when the best beats the current one by more
                than the change cost spread over W steps (reference)
Usage: python3 breakthrough.py [worlds] [steps] [seed]
"""
import sys

import numpy as np

NA, NF = 8, 3
W, D = 12, 2          # stagnation window, consecutive checks
X = 0.5               # stake


def draw_world(rng):
    F = rng.normal(0, 1, (NA, NF))
    beta = rng.normal(0, 1, NF)
    link = rng.uniform(0, 1)
    q = link * (F @ beta) / np.sqrt(NF) + np.sqrt(1 - link ** 2) * rng.normal(0, 1, NA)
    base = 0.004 + 0.012 * q                               # per-step edge when fresh
    return dict(F=F, base=base, link=link, tau=rng.uniform(20, 80), rec=rng.uniform(0.005, 0.03),
                amp=rng.uniform(0.0, 0.03), per=rng.integers(6, 16), sig=rng.uniform(0.02, 0.05),
                cost=rng.uniform(0.005, 0.03), idle=0.001)


class Sim:
    def __init__(self, w, rng):
        self.w, self.rng = w, rng
        self.wear = np.zeros(NA)
        self.t = 0

    def mu(self):
        return self.w["base"] - 0.02 * (1 - np.exp(-self.wear / self.w["tau"]))  # wears below zero

    def step(self, a):
        w = self.w
        m = self.mu()[a]
        r = m + w["amp"] * np.sin(2 * np.pi * self.t / w["per"]) + w["sig"] * self.rng.standard_normal()
        self.wear[a] += 1
        rest = np.arange(NA) != a
        self.wear[rest] *= 1 - w["rec"]
        self.t += 1
        return r


def pick_random(cur, hist, rng):
    return int(rng.choice([a for a in range(NA) if a != cur]))


def pick_success(cur, hist, F, rng):
    """Success path: score each approach by kernel-weighted past results of similar
    approaches (its own record counts most); untried ones get an optimistic bonus."""
    if not hist:
        return pick_random(cur, hist, rng)
    A = np.array([h[0] for h in hist]); R = np.array([h[1] for h in hist])
    sc = np.empty(NA)
    for a in range(NA):
        d2 = ((F[A] - F[a]) ** 2).sum(axis=1)
        k = np.exp(-d2 / 2.0)
        k[A == a] *= 3
        n = k.sum()
        sc[a] = (k @ R + 0.0 * 2) / (n + 2) + 0.004 / np.sqrt(1 + (A == a).sum())
    sc[cur] = -np.inf
    return int(np.argmax(sc + 1e-9 * rng.standard_normal(NA)))


def run(policy, w, seed, T):
    rng = np.random.default_rng(seed)
    sim = Sim(w, rng)
    a = int(rng.integers(NA))
    lw, rs, hist, switches = 0.0, [], [], 0
    stuck, cool, seg = 0, W, []
    for t in range(T):
        if policy == "oracle":
            m = sim.mu(); b = int(np.argmax(m))
            if b != a and m[b] - m[a] > w["cost"] / W:
                a = b; lw += np.log(1 - w["cost"]); switches += 1
        r = sim.step(a)
        lw += np.log(1 + X * r - (1 - X) * w["idle"])
        rs.append(r); seg.append(r)
        change = False
        if policy == "hunt":
            change = r < 0
        elif policy in ("stagnation", "success"):
            cool -= 1
            if cool <= 0:
                stuck = stuck + 1 if np.sum(rs[-W:]) <= 0 else 0
                cool = W // D
                change = stuck >= D
        if change:
            hist.append((a, float(np.mean(seg[-W:]))))
            a = pick_success(a, hist, w["F"], rng) if policy == "success" else pick_random(a, hist, rng)
            lw += np.log(1 - w["cost"]); switches += 1
            stuck, cool, seg = 0, W, []
    return lw / T, switches / T * 100


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    pols = ["stay", "hunt", "stagnation", "success", "oracle"]
    names = {"stay": "keep doing the same", "hunt": "change on every loss", "stagnation": "change on stagnation (random next)",
             "success": "change on stagnation + success path", "oracle": "knows true edges (reference)"}
    rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 1212)
    res = {p: [] for p in pols}
    links = []
    for i in range(nw):
        w = draw_world(rng)
        links.append(w["link"])
        for p in pols:
            res[p].append(run(p, w, 5000 + i, T))
    links = np.array(links)
    stay = np.array([g for g, _ in res["stay"]])
    print(f"worlds={nw}, steps={T}; growth per step (x100), median")
    print(f"{'policy':38s} {'growth':>8s} {'worst 5%':>9s} {'beats stay':>10s} {'changes/100':>11s} "
          f"{'growth link<.3':>14s} {'link>.7':>8s}")
    for p in pols:
        g = np.array([x for x, _ in res[p]]) * 100
        s = np.array([x for _, x in res[p]])
        print(f"{names[p]:38s} {np.median(g):+8.3f} {np.percentile(g, 5):+9.3f} {np.mean(g > stay * 100 + 1e-9):10.2f} "
              f"{np.median(s):11.2f} {np.median(g[links < .3]):+14.3f} {np.median(g[links > .7]):+8.3f}")


if __name__ == "__main__":
    main()
