#!/usr/bin/env python3
"""SPIKE (D13): a real-time engine with two layers, joseki and best.

joseki - approaches that paid before (success path, 4.9); several, ranked
best   - re-read of the current position: estimate every approach's edge now from its own
         record (with recovery while rested) and from similar approaches; the top one

World: breakthrough.py (approaches wear out with use and recover when rested) plus
position changes: at random times the edges are partly re-drawn, so the joseki can go stale.

When does the engine re-read (re-simulate)?
  joseki      - never; on confirmed stagnation it moves to the next joseki (4.9 success path)
  every step  - re-read every step and follow the best (no dwell)
  periodic    - re-read every P steps
  signal      - re-read on a signal: confirmed stagnation, or a confirmed surprise (the
                results drift away from what the reading expected: one-sided CUSUM, held
                for a dwell); after a re-read, no new signal for W steps
  oracle      - knows the true edges (reference)
Recorded for the Balance: how often the best disagrees with the top joseki, and whether the
disagreement turned out right; how many bests joined the joseki.
Usage: python3 realtime.py [worlds] [steps] [seed]
"""
import sys

import numpy as np

import breakthrough as B

NA, W, D, X = B.NA, B.W, B.D, B.X
REC_GUESS = 0.015
P = 25
import os
SIZE = os.environ.get('SIZE', '0') == '1'   # stake by the reading (half Kelly, 0..1) instead of a fixed half


def draw_world(rng):
    w = B.draw_world(rng)
    w["shift"] = rng.uniform(1 / 250, 1 / 80)
    return w


class Sim(B.Sim):
    def step(self, a):
        if self.rng.random() < self.w["shift"]:
            q = self.rng.normal(0, 1, NA)
            self.w = dict(self.w, base=0.5 * self.w["base"] + 0.5 * (0.004 + 0.012 * q))
            self.shifts += 1
        return super().step(a)


class Book:
    """Own records per approach: (mean at start of a use, mean at end, step it ended)."""
    def __init__(self, F):
        self.F = F
        self.rec = {}

    def close(self, a, seg, t):
        if len(seg) >= 4:
            h = len(seg) // 2
            self.rec[a] = (float(np.mean(seg[:h])), float(np.mean(seg[h:])), t)

    def joseki(self, k=3):
        good = sorted(((v[0], a) for a, v in self.rec.items() if v[0] > 0), reverse=True)
        return [a for _, a in good[:k]]

    def read(self, t):
        """Best: estimated current edge of every approach."""
        est = np.full(NA, np.nan)
        for a, (s, e, te) in self.rec.items():
            est[a] = e + (s - e) * (1 - np.exp(-REC_GUESS * (t - te)))
        known = ~np.isnan(est)
        if known.any():
            for a in np.where(~known)[0]:
                k = np.exp(-((self.F[known] - self.F[a]) ** 2).sum(axis=1) / 2)
                est[a] = (k @ est[known]) / (k.sum() + 2) + 0.004   # untried: shrink + optimism
        else:
            est[:] = 0.004
        return est


def run(policy, w, seed, T):
    rng = np.random.default_rng(seed)
    sim = Sim(dict(w), rng)
    sim.shifts = 0
    book = Book(w["F"])
    a = int(rng.integers(NA))
    lw, rs, seg, switches = 0.0, [], [], 0
    stuck, cool, cusum, expect = 0, W, 0.0, None
    dis, dis_right, joined = 0, 0, 0
    best_tags = {}

    def move(b, t):
        nonlocal a, seg, lw, switches, stuck, cool, cusum, expect
        if b == a:
            return
        book.close(a, seg, t)
        a, seg = b, []
        lw += np.log(1 - w["cost"]); switches += 1
        stuck, cool, cusum, expect = 0, W, 0.0, None

    for t in range(T):
        if policy == "oracle":
            m = sim.mu(); b = int(np.argmax(m))
            if b != a and m[b] - m[a] > w["cost"] / W:
                move(b, t)
        reread = policy == "every" or (policy == "periodic" and t % P == 0 and t > 0)
        x = X
        if SIZE:
            if policy == "oracle":
                m = sim.mu()[a]; v = w["sig"] ** 2 + w["amp"] ** 2 / 2
            else:
                n = len(seg); m = (np.sum(seg[-W:]) + (expect if expect is not None else 0.0) * 4) / (min(n, W) + 4)
                v = (np.var(seg[-W:]) if n > 2 else w["sig"] ** 2) + 1e-6
            x = float(np.clip(0.5 * m / v, 0.0, 1.0))
        if x == 0.0 and SIZE and policy != "oracle" and len(seg) >= 4:
            x = 0.05                                           # keep a toe in to keep reading
        r = sim.step(a)
        lw += np.log(1 + x * r - (1 - x) * sim.w["idle"])
        rs.append(r); seg.append(r)
        if policy in ("joseki", "signal"):
            cool -= 1
            if expect is not None:
                cusum = max(0.0, cusum + (expect - r) - 0.5 * w["sig"] / np.sqrt(W))
            if cool <= 0:
                stuck = stuck + 1 if np.sum(rs[-W:]) <= 0 else 0
                surprised = cusum > 2 * w["sig"]
                cool = W // D
                if stuck >= D or (policy == "signal" and surprised):
                    reread = True
        if not reread:
            continue
        if policy == "joseki":
            book.close(a, seg, t)
            js = [j for j in book.joseki(NA) if j != a]
            move(js[0] if js else B.pick_random(a, [], rng), t)
            continue
        tmp = list(seg)
        book.close(a, tmp, t)
        est = book.read(t)
        best = int(np.argmax(est))
        js = book.joseki()
        if js and best != js[0]:
            dis += 1
            if sim.mu()[best] > sim.mu()[js[0]]:
                dis_right += 1
        if best != a and est[best] - est[a] > w["cost"] / W:
            best_tags[best] = t
            move(best, t)
        expect = est[a]
        if policy == "signal":
            stuck, cool, cusum = 0, W, 0.0
    book.close(a, seg, T)
    joined = sum(1 for j in book.joseki(NA) if j in best_tags)
    return dict(g=lw / T * 100, sw=switches / T * 100, dis=dis, right=dis_right, joined=joined, shifts=sim.shifts)


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1313
    pols = ["joseki", "every", "periodic", "signal", "oracle"]
    names = {"joseki": "joseki only (4.9)", "every": "re-read every step", "periodic": f"re-read every {P} steps",
             "signal": "re-read on signal", "oracle": "knows true edges (reference)"}
    rng = np.random.default_rng(seed)
    out = {p: [] for p in pols}
    for i in range(nw):
        w = draw_world(rng)
        for p in pols:
            out[p].append(run(p, w, seed * 100000 + i, T))
    jg = np.array([o["g"] for o in out["joseki"]])
    print(f"worlds={nw}, steps={T}, seed={seed}; growth per step x100 (median)")
    print(f"{'policy':32s} {'growth':>8s} {'worst 5%':>9s} {'beats joseki':>12s} {'changes/100':>11s} "
          f"{'disagree/run':>12s} {'best right':>10s} {'joined':>7s}")
    for p in pols:
        g = np.array([o["g"] for o in out[p]])
        dis = sum(o["dis"] for o in out[p]); right = sum(o["right"] for o in out[p])
        print(f"{names[p]:32s} {np.median(g):+8.3f} {np.percentile(g, 5):+9.3f} {np.mean(g > jg + 1e-9):12.2f} "
              f"{np.median([o['sw'] for o in out[p]]):11.2f} {dis / nw:12.2f} "
              f"{(right / dis if dis else float('nan')):10.2f} {np.mean([o['joined'] for o in out[p]]):7.2f}")
    print("position changes per run:", np.mean([o["shifts"] for o in out["joseki"]]))


if __name__ == "__main__":
    main()
