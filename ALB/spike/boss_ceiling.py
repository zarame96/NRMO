"""Ceiling for the boss fight: ALB boss mode told the true edge (perfect reading). Usage: python3 boss_ceiling.py n seed world"""
import sys

import numpy as np

import boss as B
import spike as S


class Known:
    def __init__(self, mu):
        self.m, self.v = mu, (1 / 400) ** 2

    def see_return(self, r): pass

    def see_info(self, s): pass


n, seed, world = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
if world == "wrong":
    S.WORLD.update({"m": -0.01, "s": 0.10, "sig": 0.22, "pc": 0.08})
rng = np.random.default_rng(seed)
eng = B.BossEngine()
g, ru, mus = [], [], []
for _ in range(n):
    mu = rng.normal(S.WORLD["m"], S.WORLD["s"])
    deadline = int(rng.integers(3, S.K + 1))
    b, W = Known(mu), 1.0
    dead = False
    for t in range(S.K):
        open_ = t < deadline
        kind, x = eng.act(b, S.K - t, open_, W)
        r = mu + S.WORLD["sig"] * rng.standard_normal() + (S.CRASH if rng.random() < S.WORLD["pc"] else 0.0)
        if kind == "invest":
            W *= 1 + x * r - (1 - x) * S.C_IDLE
        else:
            W *= 1 - S.C_IDLE
        if W < S.RUIN:
            dead = True
            break
    g.append(W >= S.GOAL); ru.append(dead); mus.append(mu)
g, ru, mus = np.array(g), np.array(ru), np.array(mus)
print(f"ceiling world={world} seed={seed}: goal {g.mean():.3f} ruin {ru.mean():.3f} goal when edge>0 {g[mus > 0].mean():.3f} / edge<0 {g[mus < 0].mean():.3f}")
