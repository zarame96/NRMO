#!/usr/bin/env python3
"""SPIKE (§6.2, D14): find winning lines and change the conditions of the fight.

D14 (decision-maker): change the conditions by sliding the rules, not by flipping the table.

World: repeated binary bets over T periods. A line wins with probability p and pays b per
unit staked (loses the stake otherwise); its edge is p*b - (1-p). Every line in view at the
start has a negative edge. In each period the engine does exactly one thing:
  bet     - stake half Kelly on the best line it knows (only if that line's edge is positive)
  search  - pay c_s; with probability q a new line comes into view
  slide   - pay c_r; try to move the best line's rule one small step (raise p a little:
            better preparation, a better price, a longer deadline). Steps shrink as the
            rule is pushed further; a step can fail
  flip    - pay c_f; throw the best line's rule away (its slides are lost) and draw a new
            game from this world's usual games, with twice the spread (table flip: it can
            come out much better or much worse)
  wait    - nothing (cash)
World types (not told to the engine):
  hidden  - searching can find lines with a positive edge; sliding works weakly
  slide   - searching finds only losing lines; sliding works
  futile  - nothing helps: searching finds losing lines, sliding barely moves the rule
  both    - both work moderately
Engines (same periods, same costs):
  fixed     - only the lines in view at the start (bet if positive, else wait)
  search    - searches while it has no line with edge >= E_MIN (up to S_MAX searches)
  slide     - slides the best line while its edge < E_MIN (up to S_MAX slides)
  flip      - flips the best line while its edge < E_MIN (up to S_MAX flips)
  adaptive  - each period picks bet / search / slide by the estimated gain over the
              remaining periods minus the cost, learning how well search and slide pay in
              this world; stops exploring when neither is worth its cost
  adaptive_flip - adaptive, with the flip as one more option, valued from its own flips;
              a flip that comes out worse costs the current best line
  hindsight - fixed, but given from the start every line that adaptive found in the end
              (separates the value of finding lines from the value of choosing among them)
Usage: python3 discover.py [worlds per type] [periods] [seed]
"""
import sys

import numpy as np

E_MIN, S_MAX = 0.02, 40
CS, CR, CF = 0.002, 0.002, 0.03


def g_half(p, b):
    """Expected log growth per period of a half-Kelly stake."""
    e = p * b - (1 - p)
    if e <= 0:
        return 0.0
    f = 0.5 * e / b
    return p * np.log(1 + f * b) + (1 - p) * np.log(1 - f)


def draw_world(rng, kind):
    def line(edge, r=rng):
        b = r.uniform(0.8, 1.5)
        p = float(np.clip((1 + edge) / (1 + b), 0.05, 0.95))
        return [p, b, 0]          # p, b, slide count
    vis = [line(-rng.uniform(0.01, 0.12)) for _ in range(3)]
    if kind == "hidden":
        hid_mu, q, d0 = -0.03, 0.5, 0.004
    elif kind == "slide":
        hid_mu, q, d0 = -0.10, 0.5, 0.015
    elif kind == "futile":
        hid_mu, q, d0 = -0.10, 0.5, 0.002
    else:
        hid_mu, q, d0 = -0.06, 0.4, 0.015
    hid_sd = 0.03 if kind == "futile" else 0.06
    return dict(vis=vis, hid_mu=hid_mu, hid_sd=hid_sd, q=q, d0=d0, ps=0.6, line=line)


def run(engine, w, seed, T, start=None):
    rng = np.random.default_rng(seed)
    wrng = np.random.default_rng(seed + 1)          # world draws shared across engines
    lines = [list(x) for x in (start if start is not None else w["vis"])]
    lw, low, spent, n_s, n_r, n_f = 0.0, 0.0, 0.0, 0, 0, 0
    t_first = None
    found_s, gain_r, found_f = [], [], []            # adaptive's experience
    for t in range(T):
        edges = [p * b - (1 - p) for p, b, _ in lines]
        i = int(np.argmax(edges)); e = edges[i]
        if t_first is None and e > 0:
            t_first = t
        act = "bet" if e > 0 else "wait"
        if engine == "search" and e < E_MIN and n_s < S_MAX:
            act = "search"
        elif engine == "slide" and e < E_MIN and n_r < S_MAX:
            act = "slide"
        elif engine == "flip" and e < E_MIN and n_f < S_MAX:
            act = "flip"
        elif engine in ("adaptive", "adaptive_flip"):
            left = T - t
            g_now = g_half(*lines[i][:2])
            # one more search: chance it finds a line better than the best (from experience,
            # Jeffreys prior) x the extra growth over the remaining periods, minus its cost and
            # the bet given up this period
            better = [x for x in found_s if x > e + 0.01]
            p_s = (len(better) + 0.5) / (len(found_s) + 1)
            G_s = (np.mean([g_half((1 + x) / 2.1, 1.1) for x in better]) if better else g_half(1.04 / 2.1, 1.1)) - g_now
            vs = p_s * max(G_s, 0) * left - CS - g_now
            p, b, k = lines[i]
            ok = [x for x in gain_r if x > 0]
            p_r = (len(ok) + 0.5) / (len(gain_r) + 1)
            step = np.mean(ok[-5:]) if ok else 0.01
            vr = p_r * (g_half(min(p + step, 0.95), b) - g_now) * left - CR - g_now
            opts = [("bet" if e > 0 else "wait", 0.0), ("search", vs), ("slide", vr)]
            if engine == "adaptive_flip":
                # flip: chance the new game beats the current best, from this engine's own flips
                # (Jeffreys); if it comes out worse, the current best line is lost
                fb = [x for x in found_f if x > e + 0.01]
                p_f = (len(fb) + 0.5) / (len(found_f) + 1)
                G_f = (np.mean([g_half((1 + x) / 2.1, 1.1) for x in fb]) if fb else g_half(1.04 / 2.1, 1.1)) - g_now
                g_2nd = g_half(*lines[int(np.argsort(edges)[-2])][:2]) if len(edges) > 1 else 0.0
                vf = p_f * max(G_f, 0) * left - (1 - p_f) * (g_now - g_2nd) * left - CF - g_now
                opts.append(("flip", vf))
            act = max(opts, key=lambda z: z[1])[0]
        if act == "bet":
            p, b, _ = lines[i]
            f = 0.5 * e / b
            win = rng.random() < p
            lw += np.log(1 + f * b) if win else np.log(1 - f)
        elif act == "search":
            lw += np.log(1 - CS); spent += CS; n_s += 1
            if wrng.random() < w["q"]:
                x = wrng.normal(w["hid_mu"], w["hid_sd"])
                lines.append(w["line"](x, wrng)); found_s.append(x)
            else:
                found_s.append(-1.0)            # nothing found
        elif act == "slide":
            lw += np.log(1 - CR); spent += CR; n_r += 1
            p, b, k = lines[i]
            step = w["d0"] * 0.85 ** k if wrng.random() < w["ps"] else 0.0
            lines[i] = [min(p + step, 0.95), b, k + 1]
            gain_r.append(step)
        elif act == "flip":
            lw += np.log(1 - CF); spent += CF; n_f += 1
            # a new game drawn from this world's usual games, with a wider spread; slides are lost
            x = wrng.normal(w["hid_mu"], 2 * w["hid_sd"])
            lines[i] = w["line"](x, wrng); found_f.append(x)
        low = min(low, lw)
    return dict(g=lw / T * 100, ruin=low < np.log(0.5), first=t_first if t_first is not None else T,
                spent=spent * 100, lines=lines, explored=n_s + n_r + n_f)


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 62
    rng = np.random.default_rng(seed)
    engines = ["fixed", "search", "slide", "flip", "adaptive", "adaptive_flip", "hindsight"]
    print(f"worlds/type={nw}, periods={T}, seed={seed}")
    for kind in ["hidden", "slide", "futile", "both"]:
        worlds = [draw_world(rng, kind) for _ in range(nw)]
        print(f"\n[{kind}]")
        print(f"{'engine':10s} {'growth x100':>11s} {'worst 5%':>9s} {'ruin':>6s} {'first edge>0':>12s} "
              f"{'cost spent %':>12s} {'beats fixed':>11s}")
        res = {}
        for eng in engines:
            out = []
            for i, w in enumerate(worlds):
                if eng == "hindsight":
                    out.append(run("fixed", w, seed * 100000 + i, T, start=res["adaptive"][i]["lines"]))
                else:
                    out.append(run(eng, w, seed * 100000 + i, T))
            res[eng] = out
            g = np.array([o["g"] for o in out]); base = np.array([o["g"] for o in res["fixed"]])
            print(f"{eng:10s} {np.median(g):+11.4f} {np.percentile(g, 5):+9.4f} {np.mean([o['ruin'] for o in out]):6.3f} "
                  f"{np.median([o['first'] for o in out]):12.0f} {np.median([o['spent'] for o in out]):12.2f} "
                  f"{np.mean(g > base + 1e-12):11.2f}")


if __name__ == "__main__":
    main()
