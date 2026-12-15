"""v0.2 §7.7 (PR #37 review 2): attack measured up to the first fall below half the capital.
Fixed random streams and strict budgets, as ruin_eval.py.
- hidden worlds: the first stake on a line whose true edge is >= E_IN, before / in the same period as / after the
  first halving, or never; growth after that entry, also with capital frozen at the first halving
- futile worlds: re-draws before the first halving and g_abs
- re-draw budgets of several sizes, paired world by world with B + ②⑬ (no extra budget)
Usage: python3 entry_eval.py [worlds] [periods] seeds... [--only name,name]"""
import sys

import numpy as np

import orchestra as O
from attack_eval import BASE
from conductor import IDLE, KINDS, draw_world

NOTHING = np.log(1 - IDLE) * 100
SE = dict(SMALL=True, EXPIRE=True)
FLIPS = [0.05, 0.1, 0.2, 0.3, 0.5]
CONFIGS = ([("B", {}), ("B + ②⑬", SE)]
           + [(f"B + ②⑬ + flip {int(b * 100)}%", dict(FLIP_BUD=b, **SE)) for b in FLIPS]
           + [("B + ②⑬ + work 20%", dict(SPEND_BASE=0.2, **SE)),
              ("B + P5", dict(META=True)),
              ("D", dict(EST="model", DD_WORK=0.2)),
              ("D + P1", dict(EST="model", DD_WORK=0.2, FACE=True))])


def entry(r):
    if r["t_disc"] < 0:
        return "never"
    if r["t_ruin"] < 0 or r["t_disc"] < r["t_ruin"]:
        return "before"
    return "same" if r["t_disc"] == r["t_ruin"] else "after"


def after_growth(r, T, frozen):
    end = r["lw_ruin"] if (frozen and r["t_ruin"] >= 0) else r["lw_end"]
    return (end - r["lw_disc"]) / max(T - r["t_disc"], 1) * 100


def med(x):
    x = list(x)
    return float(np.median(x)) if x else float("nan")


def run_all(worlds, seed, T, configs):
    out = {}
    for name, cfg in configs:
        for k, v in {**BASE, "FIXRNG": True, "STRICT": True, "FLIP_BUD": None, **cfg}.items():
            setattr(O, k, v)
        out[name] = [O.run("orchestra", w, seed * 100000 + i, T) for i, w in enumerate(worlds)]
    return out


if __name__ == "__main__":
    nw, T = int(sys.argv[1]), int(sys.argv[2])
    only = None
    args = sys.argv[3:]
    if "--only" in args:
        only = args[args.index("--only") + 1].split(",")
        args = args[:args.index("--only")]
    configs = [c for c in CONFIGS if only is None or c[0] in only]
    for seed in [int(x) for x in args]:
        rng = np.random.default_rng(seed)
        worlds = [draw_world(rng, KINDS[int(rng.integers(len(KINDS)))]) for _ in range(nw)]
        kinds = np.array([w["kind"] for w in worlds])
        res = run_all(worlds, seed, T, configs)
        hid, fut = np.where(kinds == "hidden")[0], np.where(kinds == "futile")[0]
        print(f"seed={seed} worlds={nw} periods={T} hidden={len(hid)} futile={len(fut)}; nothing = {NOTHING:+.4f}")
        base = res.get("B + ②⑬")
        for name, _ in configs:
            rs = res[name]
            ga = np.array([r["g_abs"] for r in rs]); ru = np.array([r["ruin"] for r in rs])
            beat = ~ru & (ga > NOTHING)
            hs = [rs[i] for i in hid]
            cat = {c: sum(entry(r) == c for r in hs) for c in ("before", "same", "after", "never")}
            pre = [r for r in hs if entry(r) == "before"]
            line = (f"  {name:20s} g_abs {np.median(ga):+.4f} ruin {ru.mean():.3f} safe>nothing {beat.mean():.3f} | "
                    f"hidden entry before/same/after/never {cat['before']}/{cat['same']}/{cat['after']}/{cat['never']} "
                    f"after-entry (before) {med(after_growth(r, T, False) for r in pre):+.3f} "
                    f"frozen {med(after_growth(r, T, True) for r in pre):+.3f} | "
                    f"futile flips_pre {med(rs[i]['flips_pre'] for i in fut):.0f} g_abs {med(rs[i]['g_abs'] for i in fut):+.3f} "
                    f"ruin {np.mean([rs[i]['ruin'] for i in fut]):.2f}")
            if base is not None and name != "B + ②⑬":
                bru = np.array([r["ruin"] for r in base])
                bbeat = ~bru & (np.array([r["g_abs"] for r in base]) > NOTHING)
                line += (f" | vs ②⑬: ruin avoided {int(np.sum(bru & ~ru))} new {int(np.sum(~bru & ru))}, "
                         f">nothing gained {int(np.sum(~bbeat & beat))} lost {int(np.sum(bbeat & ~beat))}")
            print(line, flush=True)
