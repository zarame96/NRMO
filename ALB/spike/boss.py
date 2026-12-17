#!/usr/bin/env python3
"""SPIKE: ALB boss mode = maximise P(reach GOAL by the end), with information first.

Backward induction on a wealth grid, using the current belief (mean m, sd s) with the
belief spread folded into the return noise. Information is valued by the same tables
after a sharper belief. Growth mode = spike.ALBOptimizer (Kelly).
"""
import math
import sys
from functools import lru_cache

import numpy as np

import spike as S

WG = np.linspace(0.0, 2.0, 81)          # wealth grid
NS = 80
_rng = np.random.default_rng(11)
_Z = S._std(_rng.standard_normal(NS // 2))
_E = S._std(_rng.standard_normal(NS // 2))
_U = _rng.random(NS)


def returns(m, s):
    return m + s * _E + S.SIG * _Z + np.where(_U < S.P_CRASH, S.CRASH, 0.0)


@lru_cache(maxsize=20000)
def tables(mk, sk, n):
    """V[j][w] = P(goal) with j steps left, from wealth WG[w]; and best x per state."""
    m, s = mk / 400.0, sk / 400.0
    r = returns(m, s)
    V = (WG >= S.GOAL).astype(float)
    Vs, Xs = [V], [np.zeros_like(WG)]
    for _ in range(n):
        Wn = WG[:, None, None] * (1 + S.GRID[None, :, None] * r[None, None, :]
                                  - (1 - S.GRID[None, :, None]) * S.C_IDLE)
        val = np.interp(Wn, WG, V)
        val = np.where(Wn < S.RUIN, 0.0, val).mean(axis=2)     # (W, x)
        V = val.max(axis=1)
        V = np.where(WG < S.RUIN, 0.0, V)
        Vs.append(V)
        Xs.append(S.GRID[val.argmax(axis=1)])
    return Vs, Xs


def key(m, s):
    return int(round(m * 400)), max(1, int(round(s * 400)))


class BossEngine:
    def act(self, b, steps_left, open_, W):
        if not open_:
            return ("hold", 0.0)
        s = math.sqrt(b.v)
        Vs, Xs = tables(*key(b.m, s), steps_left)
        fight = float(np.interp(W, WG, Vs[steps_left]))
        x = float(np.interp(W, WG, Xs[steps_left]))
        if steps_left > 1:
            v_post = b.v * S.INFO_SIG ** 2 / (b.v + S.INFO_SIG ** 2)
            spread = math.sqrt(max(b.v - v_post, 0.0))
            Wi = W * (1 - S.INFO_COST - S.C_IDLE)
            info = np.mean([float(np.interp(Wi, WG, tables(*key(b.m + spread * q, math.sqrt(v_post)),
                                                           steps_left - 1)[0][steps_left - 1]))
                            for q in (-1.5, -0.5, 0.5, 1.5)])
            if info > fight + 1e-6:
                return ("info", 0.0)
        return ("invest", x)


def run(name, eng, n, seed=20261213):
    rng = np.random.default_rng(seed)
    Ws, ruin = [], 0
    for _ in range(n):
        if isinstance(eng, BossEngine):
            W, r = episode_boss(eng, rng)
        else:
            W, r, _, _ = S.episode(eng, rng)
        Ws.append(W)
        ruin += r
    Ws = np.array(Ws)
    print(f"{name:26s} goal={np.mean(Ws >= S.GOAL):.3f} ruin={ruin / n:.4f} "
          f"growth={np.mean(np.log(np.maximum(Ws, 1e-9))):+.4f} medW={np.median(Ws):.3f}")


def episode_boss(eng, rng):
    mu = rng.normal(S.WORLD["m"], S.WORLD["s"])
    deadline = int(rng.integers(3, S.K + 1))
    b, W = S.Belief(), 1.0
    for t in range(S.K):
        open_ = t < deadline
        kind, x = eng.act(b, S.K - t, open_, W)
        r = mu + S.WORLD["sig"] * rng.standard_normal() + (S.CRASH if rng.random() < S.WORLD["pc"] else 0.0)
        if kind == "invest":
            W *= 1 + x * r - (1 - x) * S.C_IDLE
        elif kind == "info":
            W *= 1 - S.INFO_COST - S.C_IDLE
            b.see_info(mu + S.INFO_SIG * rng.standard_normal())
        else:
            W *= 1 - S.C_IDLE
        b.see_return(r)
        if W < S.RUIN:
            return W, True
    return W, False


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    for world in ("base", "wrong"):
        if world == "wrong":
            S.WORLD.update({"m": -0.01, "s": 0.10, "sig": 0.22, "pc": 0.08})
        print(f"--- world={world} {S.WORLD}  episodes={n}")
        run("StrongEngine (uncapped)", S.StrongEngine(True), n)
        run("ALB growth mode (Kelly)", S.ALBOptimizer(1.0), n)
        run("ALB boss mode (P goal)", BossEngine(), n)
