#!/usr/bin/env python3
"""v7.4 proposal: numerical experiment for lifetime risk budgets (money domain).

Not normative. Compares, with one exposure -> ruin-probability table built from
general statistics (docs/V7_4_LIFETIME_BUDGET_PROPOSAL.md section 6b):

  F  current rule: each decision's ruin probability <= EPS (no lifetime bound)
  A  ledger: lifetime total T, per decision <= min(EPS, T - used); after that, zero
  B  shrinking: k-th risky decision <= EPS / k^2
  C  proposal: lifetime total T allotted equally per year, savings capped at 1 year

Ruin (money): the loss, as a fraction of total assets, exceeds what can be rebuilt
in the remaining working years (recovery capacity R(age)).

Deterministic (fixed seed). Usage: python3 tools/sim_v74_budget.py [--lives N]
"""
import argparse
import random

# --- exposure -> loss table (annual, per position; crude general values) -----------------
# (probability per year, loss as fraction of the position). Sources in the proposal 6b.
CLASSES = {
    "cash":     [],                                   # deposits, insured
    "index":    [(0.03, 0.50), (0.01, 0.80)],         # broad equity: -50% about 3/100 yrs; -80% (Nikkei 1989-2009, US 1929-32)
    "single":   [(0.10, 0.50), (0.015, 0.90)],        # single stock: ~40% suffer a permanent -70%+ over 1980-2014 (~1.5%/yr)
    "leverage": [(0.15, 1.00)],                       # ~3x margin on a single stock: a ~33% drop wipes the position
    "crypto":   [(0.25, 0.80)],                       # -75..-85% drawdowns about every 4 years
}
GRID = [i / 20 for i in range(21)]                    # exposure 0.00 .. 1.00

EPS = 0.01                 # current per-decision bound used for F / A / B
T = 0.028                  # money lifetime total: 0.07%/yr x 40 working years (proposal 6a)
AGE0, AGE1, RETIRE = 30, 70, 65


def recovery_capacity(age):
    """Fraction of total assets that can be rebuilt before retirement (1.0 at 30, 0 at 65+).
    Crude: proportional to remaining working years. After retirement a small floor (pension
    / spending cuts) keeps it above zero."""
    return max(0.05, (RETIRE - age) / (RETIRE - AGE0))


def ruin_prob(cls, x, age):
    """Annual probability that exposure x in cls causes an unrecoverable loss."""
    r = recovery_capacity(age)
    return sum(p for p, loss in CLASSES[cls] if x * loss > r)


def max_allowed(cls, age, allowance):
    best = 0.0
    for x in GRID:
        if ruin_prob(cls, x, age) <= allowance + 1e-15:
            best = x
    return best


def desire(rng):
    cls = rng.choices(["index", "single", "leverage", "crypto"], [0.50, 0.25, 0.15, 0.10])[0]
    return cls, rng.choice([0.3, 0.5, 0.7, 1.0])


def life(policy, rng):
    used, k, bank = 0.0, 0, 0.0
    ruined, fwd, years, safe_only = False, 0.0, 0, 0
    yearly = T / (AGE1 - AGE0)
    for age in range(AGE0, AGE1):
        cls, want = desire(rng)
        if policy == "F":
            allow = EPS
        elif policy == "A":
            allow = max(0.0, min(EPS, T - used))
        elif policy == "B":
            allow = EPS / (k + 1) ** 2
        else:  # C
            bank = min(bank + yearly, 2 * yearly)     # this year's share + at most 1 year saved
            allow = bank
        x = min(want, max_allowed(cls, age, allow))
        p = ruin_prob(cls, x, age)
        if p > 0:
            k += 1
        used += p
        if policy == "C":
            bank -= p
        if x < want and max_allowed(cls, age, 0.0) >= x:
            safe_only += 1                            # cut down to a size with no ruin risk
        fwd += x / want
        years += 1
        if rng.random() < p:
            ruined = True
            break
    return ruined, fwd / years, safe_only / years


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lives", type=int, default=20000)
    a = ap.parse_args()
    print("exposure -> annual ruin probability (money), examples")
    for age in (30, 50, 60):
        r = recovery_capacity(age)
        row = [f"age {age} (R={r:.2f})"]
        for cls in ("index", "single", "leverage", "crypto"):
            cap = max_allowed(cls, age, 0.0)
            row.append(f"{cls}: no-ruin up to {cap:.2f}")
        print("  " + "; ".join(row))
    print()
    print(f"policy  lifetime_ruin  mean_forward  share_of_years_cut_to_no-ruin_size   (lives={a.lives}, T={T}, EPS={EPS})")
    for pol in ("F", "A", "B", "C"):
        rng = random.Random(20261210)
        rs = [life(pol, rng) for _ in range(a.lives)]
        ruin = sum(r[0] for r in rs) / len(rs)
        fwd = sum(r[1] for r in rs) / len(rs)
        cut = sum(r[2] for r in rs) / len(rs)
        print(f"  {pol}     {ruin:8.4f}       {fwd:8.3f}       {cut:8.3f}")


if __name__ == "__main__":
    main()
