#!/usr/bin/env python3
"""SPIKE: the all-in engine, and a conductor that directs its parts.

One world with everything from 4.9-4.11 and 6.2, its type not told to the engine:
- lines (ways to play) wear out with use and recover when rested (4.9)
- the position changes at random times: line edges are partly re-drawn (4.10)
- the lines in view at the start may all lose; searching can find new ones, sliding a
  line's rule raises its edge a little, flipping redraws it (6.2, D14)
- world types: rich (a winning line is already in view), hidden, slide, futile, both
Each period the engine does one thing: bet on one line (stake sized to its reading),
search, slide, flip, or wait. It sees only the results of what it does, plus a rough
first reading of a line when it comes into view.

Parts (the same code for every engine): reading of each line (own results, recovery while
rested), stake sized to the reading (half Kelly), re-read on a signal (stagnation, surprise,
decline = rest early), and the value of search / slide / flip learned from its own tries.

Engines:
  base      - betting parts only (4.10 + rest early); never searches, slides or flips
  all-in    - every part, every period the action with the largest estimated value
              (no conductor: the parts compete each period)
  conductor - the same parts, directed. At the start of each explore movement it picks one
              line to work on and keeps sliding that line (one theme per movement) instead of
              whichever line looks best this period. It holds one movement at a time:
                exploit  - bet, size, rest early, re-read on signals
                explore  - search / slide / flip, chosen by learned value
                hold     - wait in cash; every H periods one cheap probe (a search), to
                           notice when the position has changed
              It changes movement only with dwell (at least DW periods) and hysteresis
              (enter exploit above +E_IN, leave below E_OUT), and gives explore a budget per
              visit; when exploring stops paying it goes to hold instead of guessing.
  nothing   - waits in cash
Usage: python3 conductor.py [worlds] [periods] [seed]
"""
import sys

import numpy as np

W, D = 12, 2
CS, CR, CF, IDLE = 0.002, 0.002, 0.03, 0.0002
REC_GUESS = 0.015
E_IN, E_OUT, DW, H, BUDGET = 0.004, 0.0, 8, 25, 0.06
KINDS = ["rich", "hidden", "slide", "futile", "both"]


def draw_world(rng, kind):
    sig = rng.uniform(0.02, 0.04)
    prm = dict(rich=(-0.004, 0.006, 0.5, 0.002), hidden=(-0.004, 0.008, 0.5, 0.0006),
               slide=(-0.012, 0.004, 0.5, 0.004), futile=(-0.012, 0.003, 0.5, 0.0003),
               both=(-0.008, 0.006, 0.4, 0.002))[kind]
    hid_mu, hid_sd, q, d0 = prm
    vis = list(-rng.uniform(0.001, 0.012, 3))
    if kind == "rich":
        vis[0] = rng.uniform(0.004, 0.012)
    return dict(kind=kind, sig=sig, hid_mu=hid_mu, hid_sd=hid_sd, q=q, d0=d0, ps=0.6, vis=vis,
                tau=rng.uniform(30, 90), rec=rng.uniform(0.01, 0.04), shift=rng.uniform(1 / 300, 1 / 120))


class Line:
    def __init__(self, mu, reading):
        self.mu, self.read0, self.wear, self.k = mu, reading, 0.0, 0
        self.last, self.t_last, self.n = None, None, 0


def g(e, s):
    """Expected log growth per period of a half-Kelly stake on edge e (capped at 1)."""
    if e <= 0:
        return 0.0
    x = min(0.5 * e / s ** 2, 1.0)
    return x * e - 0.5 * x * x * s * s


def run(engine, w, seed, T):
    rng = np.random.default_rng(seed)
    wr = np.random.default_rng(seed + 7)
    rd = lambda mu: mu + 0.004 * wr.standard_normal()      # rough first reading
    lines = [Line(m, rd(m)) for m in w["vis"]]
    lw, low, spent = 0.0, 0.0, 0.0
    cur, seg, rs = None, [], []
    stuck, cool, cusum, expect = 0, W, 0.0, None
    tries = dict(search=[], slide=[], flip=[])             # learned value of each move
    mode, since, budget = "explore", 0, BUDGET
    s_hat, sq, ns = 0.03, 0.0, 0
    modes_used = 0
    tgt = None                                             # conductor: the line it works on
    rest_wait, e_at_explore = 2 * H, None                  # conductor: back-off after fruitless exploring

    def mu_now(L):
        return L.mu - 0.01 * (1 - np.exp(-L.wear / w["tau"]))

    def est(L, t):
        if L.last is None:
            return L.read0
        return L.last + (L.read0 - L.last) * (1 - np.exp(-REC_GUESS * (t - L.t_last)))

    def close(t):
        nonlocal seg
        if cur is not None and len(seg) >= 3:
            h = max(len(seg) // 2, 1)
            cur.last, cur.t_last = float(np.mean(seg[h:])), t
        seg = []

    for t in range(T):
        if rng.random() < w["shift"]:
            for L in lines:
                L.mu = 0.5 * L.mu + 0.5 * wr.normal(w["hid_mu"] + 0.004, w["hid_sd"] + 0.004)
        if engine == "nothing":
            lw += np.log(1 - IDLE); continue
        ests = [est(L, t) if L is not cur else (np.mean(seg[-W:]) * len(seg[-W:]) + est(L, t) * 4) / (len(seg[-W:]) + 4)
                for L in lines]
        bi = int(np.argmax(ests)); e = ests[bi]
        left = T - t
        g_now = g(e, s_hat)

        def value(move):
            # search and flip both bring in an ordinary line of this world, so they share
            # their evidence (a flip has the wider spread); slide learns from its own steps
            if move in ("search", "flip"):
                # chance that a new ordinary line beats the best: fit the spread of the lines
                # seen so far (in view at the start and found since); a flip has twice the spread
                seen = [L.read0 for L in lines] + [x for x in tries["search"] + tries["flip"] if x > -0.5]
                m, sd = np.mean(seen), max(np.std(seen), 0.002) * (2 if move == "flip" else 1)
                thr = e + 0.002
                zz = (thr - m) / sd
                p = 0.5 * float(np.exp(-0.5 * zz * zz) / (1 + abs(zz))) if zz > 0 else 0.5   # tail, rough
                if move == "search":
                    tried = tries["search"]
                    p *= (sum(1 for x in tried if x > -0.5) + 1) / (len(tried) + 2)    # chance of finding one
                G = g(max(m + sd, thr + 0.002), s_hat) - g_now
                if move == "search":
                    return p * max(G, 0) * left - CS - g_now
                alt = sorted(ests)[-2] if len(ests) > 1 else 0.0
                return p * max(G, 0) * left - (1 - p) * (g_now - g(alt, s_hat)) * left - CF - g_now
            hist = tries["slide"]
            e_s = e
            if engine == "conductor" and tgt is not None:
                e_s = ests[lines.index(tgt)]
            ok = [x for x in hist if x > 0]
            p = (len(ok) + 0.5) / (len(hist) + 1)
            step = np.mean(ok[-5:]) if ok else 0.002
            # plan: as many slides as it takes to reach +E_IN (at most 25); value the plan
            n = 1 if e_s >= E_IN else int(min(25, np.ceil((E_IN - e_s) / max(p * step, 1e-5))))
            gain = g(e_s + n * p * step, s_hat) - g_now
            return gain * max(left - n, 0) - n * (CR + g_now)

        act = "wait"
        if engine == "base":
            act = "bet" if e > 0 else "wait"
        elif engine == "all-in":
            opts = [("bet" if e > 0 else "wait", g_now if e > 0 else 0.0)]
            opts += [(m, value(m) + (g_now if e > 0 else 0.0)) for m in ("search", "slide", "flip")]
            act = max(opts, key=lambda z: z[1])[0]
        else:  # conductor
            since += 1
            vals = {m: value(m) for m in ("search", "slide", "flip")}
            best_move = max(vals, key=vals.get)
            new = mode
            if since >= DW:
                if mode == "exploit" and (e < E_OUT or stuck >= D):
                    new = "explore"
                elif mode == "explore" and e > E_IN and vals[best_move] < g_now * 0.5 * left:
                    new = "exploit"
                elif mode == "explore" and (vals[best_move] <= 0 or budget <= 0):
                    new = "exploit" if e > E_IN else "hold"
                elif mode == "hold" and e > E_IN:
                    new = "exploit"
                elif mode == "hold" and since >= rest_wait and vals[best_move] > 0:
                    new = "explore"          # try again after resting, with a fresh budget
            if new != mode:
                if mode == "explore" and new == "hold":
                    rest_wait = rest_wait * 2 if (e_at_explore is not None and e <= e_at_explore + 0.001) else 2 * H
                if new == "explore":
                    e_at_explore = e
                mode, since, modes_used = new, 0, modes_used + 1
                if new == "explore":
                    budget = BUDGET
                    tgt = lines[bi]                    # one theme per movement
            if mode == "exploit":
                act = "bet" if e > 0 else "wait"
            elif mode == "explore":
                act = best_move if vals[best_move] > 0 and budget > 0 else ("bet" if e > 0 else "wait")
            else:
                act = "search" if t % H == 0 else "wait"
                if act == "search" and since >= DW:
                    pass
        if t == T - 1 and act in ("search", "flip", "slide"):
            act = "bet" if e > 0 else "wait"
        # --- carry out
        if act == "bet":
            L = lines[bi]
            if L is not cur:
                close(t); cur = L; stuck, cool, cusum, expect = 0, W, 0.0, e
            x = float(np.clip(0.5 * e / s_hat ** 2, 0.0, 1.0))
            r = mu_now(L) + w["sig"] * rng.standard_normal()
            L.wear += 1
            lw += np.log(max(1 + x * r - (1 - x) * IDLE, 1e-9))
            seg.append(r); rs.append(r); L.n += 1
            ns += 1; sq += r * r
            s_hat = float(np.sqrt(max(sq / ns - (np.mean(rs[-50:]) ** 2), 1e-4))) if ns > 10 else s_hat
            # signals: stagnation / surprise / decline -> re-read by closing the run
            cool -= 1
            cusum = max(0.0, cusum + (expect - r) - 0.5 * s_hat / np.sqrt(W))
            if cool <= 0:
                cool = W // D
                stuck = stuck + 1 if np.sum(seg[-W:]) <= 0 else 0
                h = len(seg) // 2
                decline = len(seg) >= W and np.mean(seg[:h]) - np.mean(seg[h:]) > 1.5 * s_hat / np.sqrt(h)
                if stuck >= D or cusum > 2 * s_hat or decline:
                    close(t); cur = None; cusum = 0.0
        else:
            if act == "wait":
                lw += np.log(1 - IDLE)
            elif act == "search":
                lw += np.log(1 - CS); spent += CS; budget -= CS
                if wr.random() < w["q"]:
                    m = wr.normal(w["hid_mu"], w["hid_sd"]); L = Line(m, rd(m)); lines.append(L)
                    tries["search"].append(L.read0)
                else:
                    tries["search"].append(-1.0)
            elif act == "slide":
                lw += np.log(1 - CR); spent += CR; budget -= CR
                L = tgt if (engine == "conductor" and tgt is not None) else lines[bi]
                step = w["d0"] * 0.85 ** L.k if wr.random() < w["ps"] else 0.0
                L.mu += step; L.k += 1; L.read0 += step
                if step > 0:
                    L.last = None          # the rule changed: results under the old rule no longer apply
                tries["slide"].append(step)
            elif act == "flip":
                lw += np.log(1 - CF); spent += CF; budget -= CF
                L = lines[bi]
                m = wr.normal(w["hid_mu"], 2 * w["hid_sd"])
                if L is cur:
                    close(t); cur = None
                L.mu, L.read0, L.last, L.k, L.wear = m, rd(m), None, 0, 0.0
                tries["flip"].append(L.read0)
            for L in lines:                                  # rested lines recover
                if L is not cur:
                    L.wear *= 1 - w["rec"]
        if act == "bet":
            for L in lines:
                if L is not lines[bi]:
                    L.wear *= 1 - w["rec"]
        low = min(low, lw)
    return dict(g=lw / T * 100, ruin=low < np.log(0.5), spent=spent * 100, modes=modes_used)


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 71
    rng = np.random.default_rng(seed)
    worlds = [draw_world(rng, KINDS[int(rng.integers(len(KINDS)))]) for _ in range(nw)]
    engines = ["nothing", "base", "all-in", "conductor"]
    res = {e: [run(e, w, seed * 100000 + i, T) for i, w in enumerate(worlds)] for e in engines}
    kinds = np.array([w["kind"] for w in worlds])
    print(f"worlds={nw} (types mixed, not told), periods={T}, seed={seed}; growth per period x100")
    print(f"{'engine':10s} {'median':>8s} {'share>0':>8s} {'worst 5%':>9s} {'ruin':>6s} {'cost %':>7s} "
          + " ".join(f"{k:>8s}" for k in KINDS))
    for e in engines:
        gg = np.array([o["g"] for o in res[e]])
        print(f"{e:10s} {np.median(gg):+8.4f} {np.mean(gg > 0):8.2f} {np.percentile(gg, 5):+9.4f} "
              f"{np.mean([o['ruin'] for o in res[e]]):6.3f} {np.median([o['spent'] for o in res[e]]):7.2f} "
              + " ".join(f"{np.median(gg[kinds == k]):+8.4f}" for k in KINDS))
    a = np.array([o["g"] for o in res["all-in"]]); c = np.array([o["g"] for o in res["conductor"]])
    print(f"conductor beats all-in in {np.mean(c > a + 1e-12):.2f} of worlds; "
          f"movement changes per run (median) {np.median([o['modes'] for o in res['conductor']]):.0f}")


if __name__ == "__main__":
    main()
