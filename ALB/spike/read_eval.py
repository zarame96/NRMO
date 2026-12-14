"""Held-out check of the readings in orchestra.py (v0.2 §7.2). Usage: python3 read_eval.py [worlds] [periods] seeds..."""
import sys

import numpy as np

import orchestra as O
from conductor import KINDS, draw_world

CONFIGS = [
    ("A: old fixes off", dict(EST="runs", PLANFIX=False, SEENFIX=False, DD_WORK=1.0)),
    ("B: runs + fixes", dict(EST="runs", PLANFIX=True, SEENFIX=True, DD_WORK=1.0)),
    ("C: wear model", dict(EST="model", PLANFIX=True, SEENFIX=True, DD_WORK=1.0)),
    ("D: wear model + dd20", dict(EST="model", PLANFIX=True, SEENFIX=True, DD_WORK=0.2)),
    ("E: perfect (ceiling)", dict(EST="oracle", PLANFIX=True, SEENFIX=True, DD_WORK=1.0)),
]
nw, T = int(sys.argv[1]), int(sys.argv[2])
for seed in [int(x) for x in sys.argv[3:]]:
    rng = np.random.default_rng(seed)
    worlds = [draw_world(rng, KINDS[int(rng.integers(len(KINDS)))]) for _ in range(nw)]
    kinds = np.array([w["kind"] for w in worlds])
    print(f"seed={seed} worlds={nw} periods={T} (orchestra only; growth per period x100)")
    for name, cfg in CONFIGS:
        for k, v in cfg.items():
            setattr(O, k, v)
        res = [O.run("orchestra", w, seed * 100000 + i, T) for i, w in enumerate(worlds)]
        gg = np.array([r["g"] for r in res])
        print(f"  {name:22s} median {np.median(gg):+.4f} share>0 {np.mean(gg > 0):.2f} worst5 {np.percentile(gg, 5):+.4f} "
              f"ruin {np.mean([r['ruin'] for r in res]):.3f} cost {np.median([r['spent'] for r in res]):5.1f} "
              + " ".join(f"{k} {np.median(gg[kinds == k]):+.3f}" for k in KINDS))
