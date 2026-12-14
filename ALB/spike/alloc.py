#!/usr/bin/env python3
"""SPIKE (§6.1): spread resources over several winning lines.

World: M = 4 lines run at the same time, r_i = mu_i + b_i * F + e_i. F is a common cause;
it sometimes jumps down (a shared failure). The world type sets the loadings b:
  same       - all b > 0: the lines fail together
  complement - half b > 0, half b < 0: one line's bad step is another's good step
  indep      - b = 0
  shift      - complement for the first half, same for the second half (the link changes)
Edges mu_i are random (some lines lose), drift slowly, and are not told to the engine.

All allocation methods get the same total (stakes >= 0, sum <= 1, the rest waits in cash),
the same observation history (every line's result every step), the same estimates
(exponentially weighted mean shrunk toward 0, covariance shrunk toward its diagonal), the same
rebalance timing (every R steps) and the same cost per unit of turnover.
  (1) concentrate  - the single line with the best estimated half-Kelly growth
  (2) individual   - each line sized alone (half Kelly mu_i / var_i), scaled into the total
  (3) joint        - the whole allocation at once, cash included: maximise f.mu - f'Sf
                     (half Kelly with the covariance) subject to f >= 0, sum f <= 1
  (4) joint or one - (3), but go back to (1) when (3)'s predicted edge over (1) is smaller
                     than the turnover cost of holding several lines
  oracle           - (3) with the true mu and covariance (reference)
Measured (§6.4): growth after costs (log, per step), ruin (wealth ever below 0.5), worst 5%,
difference from doing nothing, and the gap between predicted and realised growth.
Usage: python3 alloc.py [worlds per type] [steps] [seed]
       python3 alloc.py sweep [worlds per cell] [steps] [seed]   (boundary)
"""
import sys

import numpy as np

M, R, HL, N0 = 4, 5, 60.0, 30.0
COST = 0.002          # per unit of turnover
IDLE = 0.0002         # cash drag per step


def draw_world(rng, kind):
    mu = rng.normal(0.0004, 0.0015, M)
    sig_e = rng.uniform(0.008, 0.02, M)
    s = rng.uniform(0.5, 1.5)                          # strength of the common cause
    mag = s * sig_e
    if kind == "same":
        b1 = b2 = mag
    elif kind == "complement":
        sign = np.array([1, -1, 1, -1]); b1 = b2 = mag * sign
    elif kind == "indep":
        b1 = b2 = np.zeros(M)
    else:  # shift
        sign = np.array([1, -1, 1, -1]); b1, b2 = mag * sign, mag
    return dict(mu=mu, sig_e=sig_e, b1=b1, b2=b2, pj=rng.uniform(0.002, 0.01), jump=-rng.uniform(3, 6),
                drift=rng.uniform(0.00002, 0.0001))


def proj(f):
    f = np.maximum(f, 0)
    if f.sum() <= 1:
        return f
    u = np.sort(f)[::-1]; c = np.cumsum(u)
    k = np.nonzero(u - (c - 1) / (np.arange(len(u)) + 1) > 0)[0][-1]
    return np.maximum(f - (c[k] - 1) / (k + 1), 0)


def joint(mu, S):
    f = np.zeros(M)
    lr = 1.0 / (2 * np.linalg.eigvalsh(S).max() + 1e-12)
    for _ in range(300):
        f = proj(f + lr * (mu - 2 * S @ f))
    return f


def pred(f, mu, S):
    return float(f @ mu - 0.5 * f @ S @ f)


def alloc(method, mu, S):
    v = np.diag(S)
    if method == "concentrate":
        f1 = np.clip(0.5 * mu / v, 0, 1)
        g = [pred(np.eye(M)[i] * f1[i], mu, S) for i in range(M)]
        i = int(np.argmax(g)); f = np.zeros(M); f[i] = f1[i]; return f
    if method == "individual":
        f = np.clip(0.5 * mu / v, 0, None)
        return f / f.sum() if f.sum() > 1 else f
    if method == "joint":
        return joint(mu, S)
    if method == "joint_or_one":
        fj, f1 = joint(mu, S), alloc("concentrate", mu, S)
        gap = pred(fj, mu, S) - pred(f1, mu, S)
        held = (fj > 0.01).sum()
        return fj if gap * R > COST * 0.5 * max(held - 1, 0) else f1
    raise ValueError(method)


def run(method, w, seed, T):
    rng = np.random.default_rng(seed)
    mu = w["mu"].copy()
    lam = 0.5 ** (1 / HL)
    m_hat = np.zeros(M); C = np.diag(w["sig_e"] ** 2) * 4; n_eff = 0.0
    f = np.zeros(M); lw, low, preds, reals = 0.0, 0.0, [], []
    for t in range(T):
        b = w["b1"] if t < T // 2 else w["b2"]
        if method == "oracle" or (t % R == 0 and t >= 20):
            if method == "oracle":
                Strue = np.outer(b, b) * (1 + w["pj"] * w["jump"] ** 2) + np.diag(w["sig_e"] ** 2)
                mtrue = mu + b * w["pj"] * w["jump"]
                new = joint(mtrue, Strue) if t % R == 0 else f
            else:
                shrink = n_eff / (n_eff + N0)
                mh = m_hat * shrink
                Sh = 0.7 * C + 0.3 * np.diag(np.diag(C))
                new = alloc(method, mh, Sh)
                preds.append(pred(new, mh, Sh))
            lw += np.log(1 - COST * np.abs(new - f).sum())
            f = new
        F = rng.standard_normal() + (w["jump"] if rng.random() < w["pj"] else 0.0)
        r = mu + b * F + w["sig_e"] * rng.standard_normal(M)
        g = np.log(max(1 + f @ r - (1 - f.sum()) * IDLE, 1e-9))
        lw += g; low = min(low, lw); reals.append(g)
        mu += w["drift"] * rng.standard_normal(M)
        d = r - m_hat
        m_hat = m_hat + (1 - lam) * d
        C = lam * C + (1 - lam) * np.outer(d, d)
        n_eff = lam * n_eff + 1
    gap = (np.mean(preds) - np.mean(reals[20:])) * 100 if preds else 0.0
    return lw / T * 100, low < np.log(0.5), gap, f


def sweep(nw, T, seed):
    """Boundary: how the gain of (3) joint over (1) concentrate moves with the link between
    lines (rho of the common cause: negative = complement, positive = same cause) and with
    how many lines have a real edge."""
    rng = np.random.default_rng(seed)
    print(f"boundary sweep: worlds/cell={nw}, steps={T}, seed={seed}")
    print("median of [(3) joint - (1) concentrate] growth x100; in brackets the same with true mu, cov")
    links = [-0.6, -0.3, 0.0, 0.3, 0.6, 0.9]
    for vol in (1.0, 3.0):
      print(f"\nnoise x{vol:g} (x1: the total cap often binds; x3: it rarely does)")
      print(f"{'lines with edge':>16s} " + " ".join(f"{('rho=%+.1f' % r):>17s}" for r in links))
      for npos in (1, 2, 4):
          row = []
          for rho in links:
              d_est, d_or = [], []
              for i in range(nw):
                  w = draw_world(rng, "indep"); w["sig_e"] = w["sig_e"] * vol
                  mu = np.full(M, -0.0005); mu[:npos] = rng.uniform(0.0008, 0.002, npos); w["mu"] = mu
                  a = np.sqrt(abs(rho) / (1 - abs(rho))) * w["sig_e"]
                  sign = np.ones(M) if rho >= 0 else np.array([1, -1, 1, -1])
                  w["b1"] = w["b2"] = a * sign
                  sd = seed * 100000 + i
                  c, j = run("concentrate", w, sd, T)[0], run("joint", w, sd, T)[0]
                  d_est.append(j - c)
                  # true-parameter version of both
                  Strue = np.outer(w["b1"], w["b1"]) * (1 + w["pj"] * w["jump"] ** 2) + np.diag(w["sig_e"] ** 2)
                  mt = mu + w["b1"] * w["pj"] * w["jump"]
                  d_or.append(pred(joint(mt, Strue), mt, Strue) * 100 - pred(alloc("concentrate", mt, Strue), mt, Strue) * 100)
              row.append(f"{np.median(d_est):+.4f} [{np.median(d_or):+.4f}]")
          print(f"{npos:>16d} " + " ".join(f"{x:>17s}" for x in row))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "sweep":
        sweep(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
        return
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 600
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 61
    kinds = ["same", "complement", "indep", "shift"]
    methods = ["concentrate", "individual", "joint", "joint_or_one", "oracle"]
    rng = np.random.default_rng(seed)
    print(f"worlds/type={nw}, steps={T}, seed={seed}; growth per step x100 after costs")
    hold = np.log(1 - IDLE) * 100
    for kind in kinds:
        worlds = [draw_world(rng, kind) for _ in range(nw)]
        print(f"\n[{kind}]  do nothing {hold:+.4f}")
        print(f"{'method':14s} {'median':>8s} {'worst 5%':>9s} {'ruin':>6s} {'beats (1)':>9s} {'pred-real':>9s}")
        base = None
        for m in methods:
            out = [run(m, w, seed * 100000 + i, T) for i, w in enumerate(worlds)]
            g = np.array([o[0] for o in out])
            if base is None:
                base = g
            print(f"{m:14s} {np.median(g):+8.4f} {np.percentile(g, 5):+9.4f} {np.mean([o[1] for o in out]):6.3f} "
                  f"{np.mean(g > base + 1e-12):9.2f} {np.median([o[2] for o in out]):+9.4f}")


if __name__ == "__main__":
    main()
