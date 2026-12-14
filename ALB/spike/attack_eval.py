"""Attack parts from StrongEngine / MaxForwardEngine (v0.2 §7.4) and from the peripheral mechanisms (§7.5)
in the orchestra, one at a time and together.
Usage: python3 attack_eval.py [worlds] [periods] seeds... [name filters...]"""
import sys

import numpy as np

import orchestra as O
from conductor import KINDS, draw_world

PARTS = ["SMALL", "LADDER", "STOP2", "WOLF", "EXPIRE", "PASSIVE", "RACE", "TS"]
LABEL = {"SMALL": "② small reversible", "LADDER": "⑫ ladder", "STOP2": "⑤ two failures stop", "WOLF": "⑰ wolf deep read",
         "EXPIRE": "⑬ expiring hold", "PASSIVE": "⑩⑭㉑ passive check", "RACE": "⑳㉓ race", "TS": "㉒ Thompson"}
PERIPH = ["FACE", "VENTURE", "OVERREST", "CTXW", "META", "WINDOW", "ABIAS", "REPEAT", "GAPBOOST"]
BASE = dict(EST="runs", PLANFIX=True, SEENFIX=True, DD_WORK=1.0, SPEND_BASE=1.0, SPEND_GAIN=0.5, SWITCH=0.002,
            **{p: False for p in PARTS + PERIPH})
CONFIGS = [("B: runs + fixes (§7.2)", {})] + [(f"B + {LABEL[p]}", {p: True}) for p in PARTS]
CONFIGS += [("B + all parts", {p: True for p in PARTS}),
            ("B + ②⑬", dict(SMALL=True, EXPIRE=True)),
            ("B + house 20%", dict(SPEND_BASE=0.2)),
            ("C: wear model (§7.2)", dict(EST="model")),
            ("C + ②⑬ + house 20%", dict(EST="model", SMALL=True, EXPIRE=True, SPEND_BASE=0.2)),
            ("D: C + dd20 (§7.2)", dict(EST="model", DD_WORK=0.2)),
            ("D + ⑬", dict(EST="model", DD_WORK=0.2, EXPIRE=True))]
SE = dict(SMALL=True, EXPIRE=True)
CONFIGS += [("B + P1 near miss", dict(FACE=True)),
            ("B + P2 venture gate ②⑬", dict(VENTURE=True, **SE)),
            ("B + P3 no over-rest", dict(OVERREST=True)),
            ("B + P4 context weights", dict(CTXW=True)),
            ("B + P5 meta calm/attack", dict(META=True)),
            ("B + P6 window gate ②⑬", dict(WINDOW=True, **SE)),
            ("B + P8 switch 0.001", dict(SWITCH=0.001)),
            ("B + P9 active bias", dict(ABIAS=True)),
            ("B + P10 repeat", dict(REPEAT=True)),
            ("B + P11 gap boost", dict(GAPBOOST=True)),
            ("B + P all", dict(FACE=True, VENTURE=True, OVERREST=True, CTXW=True, META=True, WINDOW=True,
                               ABIAS=True, REPEAT=True, GAPBOOST=True, SWITCH=0.001)),
            ("B + P1 + P2 ②⑬", dict(FACE=True, VENTURE=True, **SE)),
            ("C + P1 near miss", dict(EST="model", FACE=True)),
            ("D + P1 near miss", dict(EST="model", DD_WORK=0.2, FACE=True))]
if __name__ == "__main__":
    nw, T = int(sys.argv[1]), int(sys.argv[2])
    only = None
    seeds = [int(x) for x in sys.argv[3:] if x.isdigit()]
    names = [x for x in sys.argv[3:] if not x.isdigit()]
    for seed in seeds:
        rng = np.random.default_rng(seed)
        worlds = [draw_world(rng, KINDS[int(rng.integers(len(KINDS)))]) for _ in range(nw)]
        kinds = np.array([w["kind"] for w in worlds])
        print(f"seed={seed} worlds={nw} periods={T} (orchestra only; growth per period x100; nothing = -0.0200)")
        for name, cfg in CONFIGS:
            if names and not any(n in name for n in names):
                continue
            for k, v in {**BASE, **cfg}.items():
                setattr(O, k, v)
            res = [O.run("orchestra", w, seed * 100000 + i, T) for i, w in enumerate(worlds)]
            gg = np.array([r["g"] for r in res])
            print(f"  {name:28s} median {np.median(gg):+.4f} share>0 {np.mean(gg > 0):.2f} worst5 {np.percentile(gg, 5):+.4f} "
                  f"ruin {np.mean([r['ruin'] for r in res]):.3f} cost {np.median([r['spent'] for r in res]):5.1f} "
                  f"face {np.mean([r['faces'] for r in res]):.1f} meta {np.mean([r['metas'] for r in res]):.1f} "
                  f"gap {np.mean([r['gaps'] for r in res]):.1f} "
                  + " ".join(f"{k} {np.median(gg[kinds == k]):+.3f}" for k in KINDS), flush=True)
