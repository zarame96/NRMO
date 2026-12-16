"""Paired diagnostics. Run python3 pure_eval.py 80 400 71."""
import sys
import numpy as np
import orchestra as O
from entry_eval import BASE, SE, NOTHING, KINDS, draw_world


def compare(n, T, seed):
    rng = np.random.default_rng(seed)
    worlds = [draw_world(rng, KINDS[int(rng.integers(len(KINDS)))]) for _ in range(n)]
    for k, v in {**BASE, **SE, "FIXRNG": True, "STRICT": True, "FLIP_BUD": None, "FLIP_K": None}.items():
        setattr(O, k, v)
    for mode, goal in [("orchestra", None), ("pure_attack", None), ("pure_attack", 1.2)]:
        rows = [O.run(mode, w, seed * 100000 + i, T, goal=goal) for i,w in enumerate(worlds)]
        print(seed, T, mode, goal, "median g_abs %", round(float(np.median([r["g_abs"] for r in rows])), 5),
              "ruin", sum(bool(r["ruin"]) for r in rows),
              "safe>idle", sum(not r["ruin"] and r["g_abs"] > NOTHING for r in rows),
              "safe>=1.2", sum(not r["ruin"] and r["lw_end"] >= np.log(1.2) for r in rows),
              "median flips pre", np.median([r["flips_pre"] for r in rows]), flush=True)


if __name__ == "__main__":
    compare(*map(int, sys.argv[1:]))
