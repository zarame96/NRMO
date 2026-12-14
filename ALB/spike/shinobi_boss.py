#!/usr/bin/env python3
"""SPIKE: can StrongEngine's Shinobi system win the boss fight (v0.2 §4.3 world)?

World: spike.py / boss.py. One opportunity with a hidden edge, K=8 checks, a hidden deadline,
goal W >= 1.20 by the end, ruin W < 0.50. Many bosses are met one after another, so learners
carry what they learned from one boss to the next.

Engines:
  boss       - ALB boss mode (boss.py BossEngine: P(goal) by backward induction + info value)
  shinobi    - the real ShinobiEngine (DC NRMOIntegrated core/shinobi_engine.py): 4 P-cores
               (StrongEngine Omega), 8 E-cores (V71), PECoreTaskRouter, Thompson learners,
               updated each step with that step's log return (its own API: reward > 0 = success)
  shinobi-goal - the same, updated at the end of each boss with +1 (goal) / -1 (no goal) for every
               action it chose in that fight
  shinobi-alb  - the Shinobi system with ALB parts as its units: the real PECoreTaskRouter and
               ThompsonSamplingLearner classes; P-unit = ALB boss mode; E-units = ALB growth mode,
               bold play (all in while open), wait; learners rewarded by goal / no goal
Adapter (the same style as spike.py's StrongEngine adapter): R = wealth/1.5, O = 50 + edge mean,
K = certainty of the edge, X = last stake; invest/A,B,C = stake 0.3/0.6/1.0, explore = gather
info, defend / recover / hold = wait.
Usage: DC_CORE=<.../nrmo_v72_phase1/core> python3 shinobi_boss.py [bosses] [seed] [world]
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.environ["DC_CORE"])
from shinobi_engine import (CoreType, PECoreTaskRouter, ShinobiEngine,  # noqa: E402
                            ThompsonSamplingLearner)
from world_models import Action, WorldState  # noqa: E402

import boss as B  # noqa: E402
import spike as S  # noqa: E402

XS = {"A": 0.3, "B": 0.6, "C": 1.0}


def to_state(b, W, x_prev):
    sd = math.sqrt(b.v)
    return WorldState(R=min(100.0, W / 1.5 * 100), E=60.0, G=60.0,
                      O=float(np.clip(50 + b.m / 0.10 * 50, 0, 100)),
                      K=float(np.clip(100 * (1 - sd / S.PRIOR_S), 0, 100)), X=100 * x_prev)


def to_move(a):
    if a.intent == "invest":
        return ("invest", XS.get(a.strength, 0.6))
    if a.intent == "explore":
        return ("info", 0.0)
    return ("hold", 0.0)


def to_action(kind, x):
    if kind == "invest" and x > 0.15:
        return Action("invest", min(XS, key=lambda k: abs(XS[k] - x)))
    if kind == "info":
        return Action("explore", "B")
    return Action("hold", "A")


class Boss:
    def act(self, b, left, open_, W, x_prev):
        return B.BossEngine().act(b, left, open_, W)

    def step(self, r): pass

    def end(self, goal): pass


class Shinobi:
    def __init__(self, rng, goal_reward):
        self.e, self.goal_reward, self.taken = ShinobiEngine(rng=rng), goal_reward, []

    def act(self, b, left, open_, W, x_prev):
        if not open_:
            return ("hold", 0.0)
        a, _ = self.e.decide(to_state(b, W, x_prev), urgency=1 - left / S.K)
        self.last = a
        self.taken.append(a)
        return to_move(a)

    def step(self, r):
        if not self.goal_reward and getattr(self, "last", None) is not None:
            self.e.update_reward(self.last, r)
        self.last = None

    def end(self, goal):
        if self.goal_reward:
            for a in self.taken:
                self.e.update_reward(a, 1.0 if goal else -1.0)
        self.taken = []


class ShinobiALB:
    """Shinobi's router and learners, with ALB parts as the voting units."""

    def __init__(self, rng):
        self.router = PECoreTaskRouter()
        self.defl = ThompsonSamplingLearner("defensive", ["defend", "recover", "hold"], rng=np.random.default_rng(rng.integers(2**31)))
        self.race = ThompsonSamplingLearner("race", ["invest", "explore"], rng=np.random.default_rng(rng.integers(2**31)))
        self.kelly, self.taken = S.ALBOptimizer(1.0), []

    def act(self, b, left, open_, W, x_prev):
        if not open_:
            return ("hold", 0.0)
        st = to_state(b, W, x_prev)
        w = self.router.assign_weight(st, urgency=1 - left / S.K)
        units = [(CoreType.P_CORE, B.BossEngine().act(b, left, open_, W)),
                 (CoreType.E_CORE, self.kelly.act(b, left, open_)),
                 (CoreType.E_CORE, ("invest", 1.0)),
                 (CoreType.E_CORE, ("hold", 0.0))]
        n = {CoreType.P_CORE: 1, CoreType.E_CORE: 3}
        votes = {}
        for ct, (k, x) in units:
            a = to_action("hold" if k == "exit" else k, x)
            votes[(a.intent, a.strength)] = votes.get((a.intent, a.strength), 0.0) + w[ct] / n[ct]
        for rec, wt in ((self.defl.recommend(), 0.05 + st.X / 100 * 0.15),
                        (self.race.recommend(), 0.05 + st.O / 100 * 0.15)):
            if rec:
                votes[(rec.intent, rec.strength)] = votes.get((rec.intent, rec.strength), 0.0) + wt
        k = max(votes, key=votes.get)
        a = Action(k[0], k[1])
        self.taken.append(a)
        return to_move(a)

    def step(self, r): pass

    def end(self, goal):
        for a in self.taken:
            self.defl.update(a, 1.0 if goal else -1.0)
            self.race.update(a, 1.0 if goal else -1.0)
        self.taken = []


def fight(eng, rng):
    mu = rng.normal(S.WORLD["m"], S.WORLD["s"])
    deadline = int(rng.integers(3, S.K + 1))
    b, W, x_prev = S.Belief(), 1.0, 0.0
    for t in range(S.K):
        open_ = t < deadline
        kind, x = eng.act(b, S.K - t, open_, W, x_prev)
        r = mu + S.WORLD["sig"] * rng.standard_normal() + (S.CRASH if rng.random() < S.WORLD["pc"] else 0.0)
        W0 = W
        if kind == "invest":
            W *= 1 + x * r - (1 - x) * S.C_IDLE
        elif kind == "info":
            W *= 1 - S.INFO_COST - S.C_IDLE
            b.see_info(mu + S.INFO_SIG * rng.standard_normal())
        else:
            W *= 1 - S.C_IDLE
        b.see_return(r)
        eng.step(math.log(max(W, 1e-9) / W0))
        x_prev = x if kind == "invest" else 0.0
        if W < S.RUIN:
            eng.end(False)
            return W, True, mu
    eng.end(W >= S.GOAL)
    return W, False, mu


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261213
    world = sys.argv[3] if len(sys.argv) > 3 else "base"
    if world == "wrong":
        S.WORLD.update({"m": -0.01, "s": 0.10, "sig": 0.22, "pc": 0.08})
    print(f"--- world={world} {S.WORLD} bosses={n} seed={seed}")
    for name in ["boss", "shinobi", "shinobi-goal", "shinobi-alb"]:
        rng = np.random.default_rng(seed)
        er = np.random.default_rng(seed + 1)
        eng = {"boss": lambda: Boss(), "shinobi": lambda: Shinobi(er, False),
               "shinobi-goal": lambda: Shinobi(er, True), "shinobi-alb": lambda: ShinobiALB(er)}[name]()
        out = [fight(eng, rng) for _ in range(n)]
        W = np.array([o[0] for o in out]); ru = np.array([o[1] for o in out]); mu = np.array([o[2] for o in out])
        g = W >= S.GOAL
        late = slice(2 * n // 3, n)
        print(f"{name:13s} goal {g.mean():.3f} (last third {g[late].mean():.3f})  ruin {ru.mean():.3f}  "
              f"goal when edge>0 {g[mu > 0].mean():.3f} / edge<0 {g[mu < 0].mean():.3f}")


if __name__ == "__main__":
    main()
