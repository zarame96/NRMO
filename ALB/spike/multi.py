#!/usr/bin/env python3
"""SPIKE (D13 follow-up): run several joseki at once, and rest an approach before it wears out.

World: realtime.py (approaches wear out with use, recover when rested, the position changes
at random times). Results of approaches used at the same time share the cycle term, so they
are partly correlated; the noise is independent. Only an approach with a stake wears; a slot
with no stake still sees its approach's result (watching without using).

Engine: the real-time engine of 4.10 with the stake sized to the reading (half Kelly).
  slots k     - how many approaches run at the same time (each slot holds a different one)
  rest early  - besides stagnation and surprise, a third signal: the approach has started to
                decline (the second half of its current run is clearly below the first half).
                The re-read then compares it, worn as it is, with rested alternatives
Usage: python3 multi.py [worlds] [steps] [seed]
"""
import sys

import numpy as np

import breakthrough as B
import realtime as RT

NA, W, D = B.NA, B.W, B.D


class Sim(RT.Sim):
    def step_many(self, acts, staked=None):
        if self.rng.random() < self.w["shift"]:
            q = self.rng.normal(0, 1, NA)
            self.w = dict(self.w, base=0.5 * self.w["base"] + 0.5 * (0.004 + 0.012 * q))
            self.shifts += 1
        w = self.w
        m = self.mu()
        cyc = w["amp"] * np.sin(2 * np.pi * self.t / w["per"])
        r = {a: m[a] + cyc + w["sig"] * self.rng.standard_normal() for a in acts}
        used = np.zeros(NA, bool)
        used[list(acts if staked is None else staked)] = True   # only approaches with a stake wear
        self.wear[used] += 1
        self.wear[~used] *= 1 - w["rec"]
        self.t += 1
        return r


class Slot:
    def __init__(self, a):
        self.a, self.seg = a, []
        self.stuck, self.cool, self.cusum, self.expect = 0, W, 0.0, None


def run(k, rest, w, seed, T, oracle=False):
    rng = np.random.default_rng(seed)
    sim = Sim(dict(w), rng)
    sim.shifts = 0
    book = RT.Book(w["F"])
    slots = [Slot(int(a)) for a in rng.choice(NA, k, replace=False)]
    lw, switches = 0.0, 0
    for t in range(T):
        if oracle:
            m = sim.mu()
            for s in slots:
                others = {o.a for o in slots if o is not s}
                cand = [b for b in np.argsort(-m) if b not in others]
                b = int(cand[0])
                if b != s.a and m[b] - m[s.a] > w["cost"] / W:
                    s.a, s.seg = b, []
                    lw += np.log(1 - w["cost"] / k); switches += 1
        # stakes
        xs = []
        for s in slots:
            if oracle:
                m_, v = sim.mu()[s.a], w["sig"] ** 2 + w["amp"] ** 2 / 2
            else:
                n = len(s.seg)
                m_ = (np.sum(s.seg[-W:]) + (s.expect if s.expect is not None else 0.0) * 4) / (min(n, W) + 4)
                v = (np.var(s.seg[-W:]) if n > 2 else w["sig"] ** 2) + 1e-6
            x = float(np.clip(0.5 * m_ / v, 0.0, 1.0))
            if x == 0.0 and not oracle and len(s.seg) >= 4:
                x = 0.05
            xs.append(x)
        tot = sum(xs)
        if tot > 1:
            xs = [x / tot for x in xs]
        r = sim.step_many([s.a for s in slots], [s.a for x, s in zip(xs, slots) if x > 0.01])
        gain = sum(x * r[s.a] for x, s in zip(xs, slots))
        lw += np.log(1 + gain - (1 - sum(xs)) * sim.w["idle"])
        if oracle:
            continue
        for s in slots:
            rr = r[s.a]
            s.seg.append(rr)
            s.cool -= 1
            if s.expect is not None:
                s.cusum = max(0.0, s.cusum + (s.expect - rr) - 0.5 * w["sig"] / np.sqrt(W))
            if s.cool > 0:
                continue
            s.cool = W // D
            s.stuck = s.stuck + 1 if np.sum(s.seg[-W:]) <= 0 else 0
            surprised = s.cusum > 2 * w["sig"]
            declining = False
            if rest and len(s.seg) >= W:
                h = len(s.seg) // 2
                first, second = np.mean(s.seg[:h]), np.mean(s.seg[h:])
                declining = first - second > 1.5 * w["sig"] / np.sqrt(h)
            if not (s.stuck >= D or surprised or declining):
                continue
            book.close(s.a, list(s.seg), t)
            est = book.read(t)
            others = {o.a for o in slots if o is not s}
            for o in others:
                est[o] = -np.inf
            b = int(np.argmax(est))
            if b != s.a and est[b] - est[s.a] > w["cost"] / W:
                s.a, s.seg = b, []
                lw += np.log(1 - w["cost"] / k); switches += 1
            s.expect = est[s.a]
            s.stuck, s.cool, s.cusum = 0, W, 0.0
    return lw / T * 100, switches / T * 100


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1313
    cfg = [("1 slot (4.10, sized)", 1, False, False), ("1 slot + rest early", 1, True, False),
           ("2 slots", 2, False, False), ("2 slots + rest early", 2, True, False),
           ("3 slots", 3, False, False), ("3 slots + rest early", 3, True, False),
           ("knows true edges, 1 slot", 1, False, True), ("knows true edges, 3 slots", 3, False, True)]
    rng = np.random.default_rng(seed)
    worlds = [RT.draw_world(rng) for _ in range(nw)]
    res = {c[0]: [run(c[1], c[2], w, seed * 100000 + i, T, c[3]) for i, w in enumerate(worlds)] for c in cfg}
    base = np.array([g for g, _ in res[cfg[0][0]]])
    print(f"worlds={nw}, steps={T}, seed={seed}; growth per step x100")
    print(f"{'engine':28s} {'median':>8s} {'worst 5%':>9s} {'share > 0':>9s} {'beats 1 slot':>12s} {'changes/100':>11s}")
    for c in cfg:
        g = np.array([x for x, _ in res[c[0]]]); s = np.array([x for _, x in res[c[0]]])
        print(f"{c[0]:28s} {np.median(g):+8.3f} {np.percentile(g, 5):+9.3f} {np.mean(g > 0):9.2f} "
              f"{np.mean(g > base + 1e-9):12.2f} {np.median(s):11.2f}")


if __name__ == "__main__":
    main()
