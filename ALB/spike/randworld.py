#!/usr/bin/env python3
"""SPIKE: random worlds, no data. Each world draws its own hidden parameters; engines
know none of them and start from one naive guess (edge 0 +- 0.10, noise 0.15, rare
crashes), learning only from the returns they see inside each episode.
Usage: python3 randworld.py [worlds] [episodes_per_world]
"""
import math
import sys

import numpy as np

import spike as S
import boss as B

# the one naive guess every engine starts from (no data)
S.PRIOR_M, S.PRIOR_S, S.SIG, S.P_CRASH, S.CRASH, S.C_IDLE = 0.0, 0.10, 0.15, 0.03, -0.50, 0.004
S.RET_VAR = S.SIG ** 2 + S.P_CRASH * (1 - S.P_CRASH) * S.CRASH ** 2
S._C = S._RNG.random(600) < S.P_CRASH
B.tables.cache_clear()


def draw_world(rng):
    return {
        "m": rng.uniform(-0.03, 0.03),      # average edge of opportunities
        "s": rng.uniform(0.0, 0.10),        # how different opportunities are
        "sig": rng.uniform(0.03, 0.30),     # noise
        "pc": rng.uniform(0.0, 0.10),       # crash frequency
        "crash": rng.uniform(-0.90, -0.20), # crash size
        "idle": rng.uniform(0.0, 0.01),     # cost of doing nothing
        "dl_min": int(rng.integers(1, S.K + 1)),
    }


def episode(eng, w, rng):
    mu = rng.normal(w["m"], w["s"])
    deadline = int(rng.integers(w["dl_min"], S.K + 1))
    b, W, x_prev, exited = S.Belief(), 1.0, 0.0, False
    for t in range(S.K):
        open_ = t < deadline and not exited
        steps = S.K - t
        if isinstance(eng, S.StrongEngine):
            kind, x = eng.act(b, steps, open_, W, x_prev)
        elif isinstance(eng, B.BossEngine):
            kind, x = eng.act(b, steps, open_, W)
        else:
            kind, x = eng.act(b, steps, open_)
        r = mu + w["sig"] * rng.standard_normal() + (w["crash"] if rng.random() < w["pc"] else 0.0)
        if kind == "invest" and open_:
            W *= 1 + x * r - (1 - x) * w["idle"]
        elif kind == "info" and open_:
            W *= 1 - S.INFO_COST - w["idle"]
            b.see_info(mu + S.INFO_SIG * rng.standard_normal())
        else:
            W *= 1 - w["idle"]
            exited = exited or kind == "exit"
        b.see_return(r)
        x_prev = x if kind == "invest" else 0.0
        if W < S.RUIN:
            return max(W, 1e-9), True
    return W, False


class AllIn:
    def act(self, b, k, o):
        return ("invest", 1.0) if o else ("hold", 0.0)


class Hold:
    def act(self, b, k, o):
        return ("hold", 0.0)


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    ne = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    engines = [
        ("StrongEngine (cap .45)", S.StrongEngine(False)),
        ("StrongEngine (uncapped)", S.StrongEngine(True)),
        ("ALB growth mode", S.ALBOptimizer(1.0)),
        ("ALB growth mode (half)", S.ALBOptimizer(0.5)),
        ("ALB boss mode", B.BossEngine()),
        ("all in, always", AllIn()),
        ("do nothing", Hold()),
    ]
    wrng = np.random.default_rng(424242)
    worlds = [draw_world(wrng) for _ in range(nw)]
    res = {name: [] for name, _ in engines}   # per world: (growth, goal, ruin)
    for wi, w in enumerate(worlds):
        for name, eng in engines:
            rng = np.random.default_rng(1000 + wi)        # same luck for every engine
            out = [episode(eng, w, rng) for _ in range(ne)]
            Ws = np.array([o[0] for o in out])
            res[name].append((np.mean(np.log(Ws)), np.mean(Ws >= S.GOAL), np.mean([o[1] for o in out])))
    hold_g = np.array([r[0] for r in res["do nothing"]])
    se_g = np.array([r[0] for r in res["StrongEngine (cap .45)"]])
    print(f"worlds={nw}, episodes/world={ne}; engines start from one naive guess, no data")
    print(f"{'engine':26s} {'growth(med)':>11s} {'growth(worst)':>13s} {'goal':>6s} {'ruin':>6s} "
          f"{'ruin(worst)':>11s} {'beats nothing':>13s} {'beats SE':>9s}")
    for name, _ in engines:
        a = np.array(res[name])
        print(f"{name:26s} {np.median(a[:, 0]):+11.4f} {a[:, 0].min():+13.4f} {a[:, 1].mean():6.3f} "
              f"{a[:, 2].mean():6.3f} {a[:, 2].max():11.3f} {np.mean(a[:, 0] > hold_g + 1e-9):13.2f} "
              f"{np.mean(a[:, 0] > se_g + 1e-9):9.2f}")
    # worlds where acting is bad vs good
    good = np.array([w["m"] - w["pc"] * abs(w["crash"]) > 0 for w in worlds])
    print(f"\nworlds where the average opportunity pays: {good.mean():.2f}")
    for name, _ in engines:
        a = np.array(res[name])
        print(f"  {name:26s} growth in paying worlds {np.median(a[good, 0]):+.4f} | "
              f"in losing worlds {np.median(a[~good, 0]):+.4f}")


if __name__ == "__main__":
    main()
