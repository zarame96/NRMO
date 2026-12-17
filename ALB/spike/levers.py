import math, sys
import numpy as np
import spike as S

class Oracle:
    """Knows the true edge (ceiling of this world)."""
    def act(self, b, k, o):
        if not o: return ("hold", 0.0)
        g = S.growth(self.mu, 0.0); i = int(np.argmax(g))
        return ("invest", float(S.GRID[i]))

def episode_oracle(rng):
    o = Oracle(); mu = rng.normal(S.WORLD["m"], S.WORLD["s"]); o.mu = mu
    # re-run the world with this mu
    deadline = int(rng.integers(3, S.K + 1)); W = 1.0
    for t in range(S.K):
        kind, x = o.act(None, S.K - t, t < deadline)
        r = mu + S.WORLD["sig"] * rng.standard_normal() + (S.CRASH if rng.random() < S.WORLD["pc"] else 0.0)
        W *= 1 + x * r - (1 - x) * S.C_IDLE if kind == "invest" else 1 - S.C_IDLE
        if W < S.RUIN: return W
    return W

def growth_of(Ws): return float(np.mean(np.log(np.maximum(Ws, 1e-9))))

n = 2000
rng = np.random.default_rng(1)
print("oracle (knows true edge)   growth", round(growth_of([episode_oracle(rng) for _ in range(n)]), 4))
eng = S.ALBOptimizer(1.0)
for N in (1, 3, 10):
    rng = np.random.default_rng(2)
    tot = []
    for _ in range(n // N if N > 1 else n):
        tot.append(np.mean([S.episode(eng, rng)[0] for _ in range(N)]))
    tot = np.array(tot)
    print(f"ALB, {N:2d} independent opportunities at once  growth {growth_of(tot):+.4f}  ruin(W<0.5) {np.mean(tot<0.5):.4f}  goal {np.mean(tot>=1.2):.3f}")
for f in (1.5, 2.0):
    rng = np.random.default_rng(2); e = S.ALBOptimizer(f)
    Ws = np.array([S.episode(e, rng)[0] for _ in range(n)])
    print(f"ALB bet x{f} (over-Kelly, capped at 100%)  growth {growth_of(Ws):+.4f} ruin {np.mean(Ws<0.5):.4f}")
