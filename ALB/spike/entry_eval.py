"""v0.2 §7.7 (PR #37 review 2): attack measured up to the first fall below half the capital.
Fixed random streams and strict budgets, as ruin_eval.py.
- hidden worlds: the first stake on a line whose true edge is >= E_IN, before / in the same period as / after the
  first halving, or never; growth after that entry, also with capital frozen at the first halving
- futile worlds: re-draws before the first halving and g_abs
- re-draw budgets of several sizes, paired world by world with B + ②⑬ (no extra budget)
- §7.8: the share of hidden worlds with a first entry before the first halving, by period (cumulative); growth after
  entry on the worlds where both B + ②⑬ and the other method entered before halving; 3 x 3 transitions from B + ②⑬
  between ruined / survived at or below nothing / survived above nothing
Usage: python3 entry_eval.py [worlds] [periods] seeds... [--only name,name]"""
import sys

import numpy as np

import orchestra as O
from attack_eval import BASE
from conductor import IDLE, KINDS, draw_world

NOTHING = np.log(1 - IDLE) * 100
SE = dict(SMALL=True, EXPIRE=True)
FLIPS = [0.05, 0.1, 0.2, 0.3, 0.5]
CUM_T = [25, 50, 100, 150, 200, 300, 400]
CONFIGS = ([("B", {}), ("B + ②⑬", SE)]
           + [(f"B + ②⑬ + flip {int(b * 100)}%", dict(FLIP_BUD=b, **SE)) for b in FLIPS]
           + [("B + ②⑬ + flip streak 2", dict(FLIP_K=2, **SE)),
              ("B + ②⑬ + work 20%", dict(SPEND_BASE=0.2, **SE)),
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
        for k, v in {**BASE, "FIXRNG": True, "STRICT": True, "FLIP_BUD": None, "FLIP_K": None, **cfg}.items():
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
            cum = [np.mean([entry(r) == "before" and r["t_disc"] < tt for r in hs]) for tt in CUM_T]
            extra = "      cumulative entry before halving by t=" + ",".join(map(str, CUM_T)) + ": " + " ".join(f"{c:.2f}" for c in cum)
            if base is not None and name != "B + ②⑬":
                both = [i for i in hid if entry(rs[i]) == "before" and entry(base[i]) == "before"]
                d = [after_growth(rs[i], T, True) - after_growth(base[i], T, True) for i in both]
                extra += (f" | common worlds {len(both)}: after-entry (frozen) {med(after_growth(rs[i], T, True) for i in both):+.3f}"
                          f" vs ②⑬ {med(after_growth(base[i], T, True) for i in both):+.3f}, median diff {med(d):+.3f}")
                st = lambda r: 0 if r["ruin"] else (2 if r["g_abs"] > NOTHING else 1)
                M = np.zeros((3, 3), dtype=int)
                for a, b in zip(base, rs):
                    M[st(a), st(b)] += 1
                extra += " | from ②⑬ rows ruin/<=nothing/>nothing to cols: " + " ; ".join(
                    "/".join(str(x) for x in row) for row in M)
                if name.endswith("streak 2"):
                    extra += f" | stops per run {np.mean([r['flip_offs'] for r in rs]):.1f}"
            print(extra, flush=True)
