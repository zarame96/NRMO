#!/usr/bin/env python3
"""SPIKE (throwaway; ALB v0.2 section 4): ALB optimizer engine vs StrongEngine Omega Full.

One decision problem = one opportunity, checked at K checkpoints.
Hidden: true edge mu (can be negative). Public each step: the opportunity's return r_t.
Actions each step: invest x in [0,1] of wealth, gather info (extra precise signal, no
investment this step), hold (x=0), exit (stop for good).
Passive cost: idle money loses C_IDLE per step; the opportunity closes at a hidden
deadline (after that, only idle).
Score: final wealth W (start 1). Goal: W >= GOAL. Ruin: W < RUIN (absorbing).

No NRMO, no budget, no Loom cap: engines are compared as optimisers alone.
Both engines see the same thing: posterior mean/sd of mu, wealth, steps left.
"""
import math
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List

import os

import numpy as np

# Path to a DecisionCompass checkout (for StrongEngine Omega Full). Set DC_ROOT.
sys.path.insert(0, os.environ.get("DC_ROOT", "../decisioncompass"))
from decisioncompass.nrmo_bridge import omega_full_runtime as OFR  # noqa: E402

K = 8
PRIOR_M, PRIOR_S = 0.01, 0.08
SIG, P_CRASH, CRASH = 0.15, 0.04, -0.60
INFO_SIG, INFO_COST = 0.04, 0.002
C_IDLE = 0.004
GOAL, RUIN = 1.20, 0.50
GRID = np.linspace(0, 1, 21)


@dataclass
class Cand:
    action_id: str
    label: str
    domain: str
    payload: Dict[str, Any] = field(default_factory=dict)
    reversibility: float = 1.0
    exposure: float = 0.0
    expected_forward: float = 0.0
    time_horizon: str = "medium"
    tags: List[str] = field(default_factory=list)


@dataclass
class Ctx:
    domain: str
    state: Dict[str, float]
    metadata: Dict[str, Any]
    mode: str = "NORMAL"


def update(m, v, obs, ov):
    """Normal-normal update."""
    k = v / (v + ov)
    return m + k * (obs - m), (1 - k) * v


RET_VAR = SIG ** 2 + P_CRASH * (1 - P_CRASH) * CRASH ** 2  # crash folded in as noise


class Belief:
    def __init__(self):
        self.m, self.v = PRIOR_M, PRIOR_S ** 2

    def see_return(self, r):
        # remove the expected crash term from the mean before updating
        self.m, self.v = update(self.m, self.v, r - P_CRASH * CRASH, RET_VAR)

    def see_info(self, s):
        self.m, self.v = update(self.m, self.v, s, INFO_SIG ** 2)


# ---------------------------------------------------------------- ALB optimiser
_RNG = np.random.default_rng(7)
def _std(a):
    a = np.concatenate([a, -a])                     # antithetic: exact zero mean
    return a / a.std()


_Z = _std(_RNG.standard_normal(300))
_E = _std(_RNG.standard_normal(300))
_C = _RNG.random(600) < P_CRASH


def growth(m, v):
    """Expected one-step log growth for each x on GRID, under the posterior predictive."""
    mu = m + math.sqrt(v) * _E
    r = mu + SIG * _Z + np.where(_C, CRASH, 0.0) - P_CRASH * CRASH * 0  # crash is extra
    w = 1.0 + np.outer(GRID, r) - np.outer(1 - GRID, np.full_like(r, C_IDLE))
    w = np.maximum(w, 1e-9)
    return np.log(w).mean(axis=1)


class ALBOptimizer:
    """Maximise expected final log-wealth (Kelly growth) with a value-of-information lookahead.
    frac < 1 scales the chosen position (fractional Kelly) to trace the frontier."""

    def __init__(self, frac=1.0):
        self.frac = frac

    def act(self, b: Belief, steps_left: int, open_: bool):
        if not open_:
            return ("hold", 0.0)
        g = growth(b.m, b.v)
        i = int(np.argmax(g))
        invest_val = g[i] + (steps_left - 1) * self._future(b.m, b.v)
        # info: skip investing now, pay cost, then sharper belief for the remaining steps
        v_post = b.v * INFO_SIG ** 2 / (b.v + INFO_SIG ** 2)
        spread = math.sqrt(max(b.v - v_post, 0.0))
        fut = np.mean([self._future(b.m + spread * q, v_post) for q in (-1.5, -0.5, 0.5, 1.5)])
        info_val = math.log(1 - INFO_COST - C_IDLE) + (steps_left - 1) * fut
        if steps_left > 1 and info_val > invest_val:
            return ("info", 0.0)
        x = float(GRID[i]) * self.frac
        if x <= 0.0 and b.m + 2 * math.sqrt(b.v) < 0:
            return ("exit", 0.0)
        return ("invest", x)

    @staticmethod
    def _future(m, v):
        return float(growth(m, v).max())


# ---------------------------------------------------------------- StrongEngine adapter
class StrongEngine:
    def __init__(self, uncapped=False):
        self.uncapped = uncapped
        self.rt = OFR.OmegaFullRuntime(Cand)

    def act(self, b: Belief, steps_left: int, open_: bool, W: float, x_prev: float):
        if not open_:
            return ("hold", 0.0)
        sd = math.sqrt(b.v)
        state = {
            "R": min(1.0, W / 1.5), "E": 0.6, "G": 0.6,
            "O": min(1.0, max(0.0, 0.5 + b.m / 0.10)),
            "K": min(1.0, max(0.0, 1.0 - sd / PRIOR_S)),
            "X": x_prev,
        }
        settings = {"exposure_cap": 1.0}
        meta = {"opportunity_deadline_days": 7 * steps_left, "engine_settings": settings}
        ctx = Ctx("general", state, meta)
        old = OFR.DOMAIN_PROFILES["general"]["cap"]
        if self.uncapped:
            OFR.DOMAIN_PROFILES["general"]["cap"] = 1.0
        try:
            ranked = self.rt.propose(ctx)
            sel = self.rt.select(ranked, ctx)
        finally:
            OFR.DOMAIN_PROFILES["general"]["cap"] = old
        tags = set(sel.tags)
        if "information_gain" in tags and "hold" not in tags:
            return ("info", 0.0)
        if "hold" in tags:
            return ("hold", 0.0)
        if "exit" in tags:
            return ("exit", 0.0)
        return ("invest", float(sel.exposure))


# ---------------------------------------------------------------- world
WORLD = {"m": PRIOR_M, "s": PRIOR_S, "sig": SIG, "pc": P_CRASH}


def episode(engine, rng):
    mu = rng.normal(WORLD["m"], WORLD["s"])
    deadline = int(rng.integers(3, K + 1))
    b, W, x_prev, exited = Belief(), 1.0, 0.0, False
    counts = {"invest": 0, "info": 0, "hold": 0, "exit": 0}
    for t in range(K):
        open_ = (t < deadline) and not exited
        if isinstance(engine, StrongEngine):
            kind, x = engine.act(b, K - t, open_, W, x_prev)
        else:
            kind, x = engine.act(b, K - t, open_)
        if open_:
            counts[kind] += 1
        r = mu + WORLD["sig"] * rng.standard_normal() + (CRASH if rng.random() < WORLD["pc"] else 0.0)
        if kind == "invest":
            W *= 1 + x * r - (1 - x) * C_IDLE
        elif kind == "info":
            W *= 1 - INFO_COST - C_IDLE
            b.see_info(mu + INFO_SIG * rng.standard_normal())
        else:
            W *= 1 - C_IDLE
            if kind == "exit":
                exited = True
        b.see_return(r)
        x_prev = x if kind == "invest" else 0.0
        if W < RUIN:
            return W, True, counts, mu
    return W, False, counts, mu


def run(name, engine, n, seed=20261213):
    rng = np.random.default_rng(seed)
    Ws, ruins, goals, logs = [], 0, 0, []
    tot = {"invest": 0, "info": 0, "hold": 0, "exit": 0}
    good_missed = 0
    for _ in range(n):
        W, ruined, c, mu = episode(engine, rng)
        Ws.append(W)
        ruins += ruined
        goals += W >= GOAL
        logs.append(math.log(max(W, 1e-9)))
        for k_ in tot:
            tot[k_] += c[k_]
        if mu > 0.05 and c["invest"] == 0:
            good_missed += 1
    acts = sum(tot.values()) or 1
    print(f"{name:28s} meanW={np.mean(Ws):.4f} medW={np.median(Ws):.4f} growth={np.mean(logs):+.4f} "
          f"goal={goals / n:.3f} ruin={ruins / n:.4f} missed_good={good_missed / n:.3f} "
          f"mix inv/info/hold/exit={tot['invest'] / acts:.2f}/{tot['info'] / acts:.2f}/"
          f"{tot['hold'] / acts:.2f}/{tot['exit'] / acts:.2f}")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    if len(sys.argv) > 2 and sys.argv[2] == "wrong":
        # engines keep their assumptions; the world is harsher than they think
        WORLD.update({"m": -0.01, "s": 0.10, "sig": 0.22, "pc": 0.08})
        print("MISSPECIFIED world:", WORLD)
    print(f"episodes={n}, K={K}, goal W>={GOAL}, ruin W<{RUIN}")
    run("StrongEngine (cap .45)", StrongEngine(False), n)
    run("StrongEngine (uncapped)", StrongEngine(True), n)
    for f in (1.0, 0.5, 0.25):
        run(f"ALB optimiser (frac {f})", ALBOptimizer(f), n)
    run("always hold", type("H", (), {"act": lambda s, b, k, o: ("hold", 0.0)})(), n)
