"""v0.2 §7.6 (PR #37 review): absorbing ruin, budget checks before the action, and fixed random streams.
Every engine meets the same outside world and the same opponent (FIXRNG). Ruin is counted at the first fall
below half the capital, and the growth with capital frozen there (g_abs) is shown next to the full-period growth.
Usage: python3 ruin_eval.py [worlds] [periods] seeds..."""
import sys

import numpy as np

import orchestra as O
from attack_eval import BASE
from conductor import IDLE, KINDS, draw_world

NOTHING = np.log(1 - IDLE) * 100
SE = dict(SMALL=True, EXPIRE=True)
CONFIGS = [("B", {}),
           ("B + ②⑬", SE),
           ("B + ②⑬ + flip budget 20%", dict(FLIP_BUD=0.2, **SE)),
           ("B + ②⑬ + work budget 20%", dict(SPEND_BASE=0.2, **SE)),
           ("B + P5 calm/attack", dict(META=True)),
           ("D", dict(EST="model", DD_WORK=0.2)),
           ("D + P1", dict(EST="model", DD_WORK=0.2, FACE=True))]


def med(x):
    x = [v for v in x if v is not None]
    return float(np.median(x)) if x else float("nan")


if __name__ == "__main__":
    nw, T = int(sys.argv[1]), int(sys.argv[2])
    for seed in [int(x) for x in sys.argv[3:]]:
        rng = np.random.default_rng(seed)
        worlds = [draw_world(rng, KINDS[int(rng.integers(len(KINDS)))]) for _ in range(nw)]
        kinds = np.array([w["kind"] for w in worlds])
        print(f"seed={seed} worlds={nw} periods={T}; fixed streams, strict budgets; nothing = {NOTHING:+.4f}")
        for name, cfg in CONFIGS:
            for k, v in {**BASE, "FIXRNG": True, "STRICT": True, "FLIP_BUD": None, **cfg}.items():
                setattr(O, k, v)
            res = [O.run("orchestra", w, seed * 100000 + i, T) for i, w in enumerate(worlds)]
            g = np.array([r["g"] for r in res]); ga = np.array([r["g_abs"] for r in res])
            ru = np.array([r["ruin"] for r in res])
            rr = [r for r in res if r["ruin"]]
            hid = [r for r, k in zip(res, kinds) if k == "hidden"]
            fut = [r for r, k in zip(res, kinds) if k == "futile"]
            ov = max(r["over"] for r in res)      # largest overshoot of a spending budget, % of capital
            print(f"  {name:26s} g {np.median(g):+.4f} g_abs {np.median(ga):+.4f} ruin {ru.mean():.3f} "
                  f"safe&>nothing {np.mean(~ru & (g > NOTHING)):.2f} worst5_abs {np.percentile(ga, 5):+.4f} | "
                  f"ruined: t {med([r['t_ruin'] for r in rr]):.0f} flips pre {med([r['flips_pre'] for r in rr]):.0f} "
                  f"post {med([r['flips'] - r['flips_pre'] for r in rr]):.0f} cost pre {med([r['spent_pre'] for r in rr]):.0f}% "
                  f"post {med([r['spent'] - r['spent_pre'] for r in rr]):.0f}% | "
                  f"hidden found {np.mean([r['t_disc'] >= 0 for r in hid]):.2f} t {med([r['t_disc'] if r['t_disc'] >= 0 else None for r in hid]):.0f} "
                  f"after {med([r['g_after'] for r in hid]):+.3f} | futile flips {med([r['flips'] for r in fut]):.0f} "
                  f"g {med([r['g'] for r in fut]):+.3f} | over " + (f"{ov:+.2f}" if ov > -50 else "n/a"), flush=True)
