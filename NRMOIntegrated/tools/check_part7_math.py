#!/usr/bin/env python3
"""Numerical checks for docs/PART7_MATH_ERRATA.md.

Verifies the numerical claims made in the erratum for Part VII
(chapters/ch_part7_mathematical_formalisation.tex) and the duplicate in
Part V (chapters/ch33_theoretical_foundation_v4.tex).

The values printed in the published text (0.0744, the (40.11) return formula,
the "33%" figure, ...) are intentionally left uncorrected in the source; this
script checks that those published values are indeed wrong and that the
corrected values in the erratum are right.

Standard library only.  Exit 0 on success, 1 on any failure.

    python3 tools/check_part7_math.py
"""
import math
import random
import sys

# Parameters of the two-state MDP M* in Theorem 2 (T = 10, b = 0.20, p = 0.7, R = 5)
R, P, T, B = 5.0, 0.7, 10, 0.20
C = P * R / (1 - P)  # pR/(1-p) = 11.6667


def omega(theta, t=T):
    """Finite-horizon ruin probability of M* under stationary theta (eq. 40.9)."""
    return 1 - (1 - theta * (1 - P)) ** t


def exact_return(theta, t=T):
    """Exact expected return of M* for stationary theta (reward R on risky-and-survive)."""
    return sum((1 - (1 - P) * theta) ** (k - 1) * theta * P * R for k in range(1, t + 1))


THETA_STAR = (1 - (1 - B) ** (1 / T)) / (1 - P)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol


# ---------------- Theorem 2 ----------------
check("t2_theta_star", close(THETA_STAR, 0.0735574, 1e-6), f"theta*={THETA_STAR:.7f}")
check("t2_omega_at_theta_star", close(omega(THETA_STAR), 0.2, 1e-9),
      f"Omega={omega(THETA_STAR):.9f}")
check("t2_pdf_value_wrong", abs(omega(0.0744) - 0.2) > 1e-3,
      f"Omega(0.0744)={omega(0.0744):.5f} (published text says 0.200)")
check("t2_omega_unconstrained", close(omega(1.0), 0.9717525, 1e-6), f"{omega(1.0):.7f}")

ok = True
detail = []
for th in (1.0, 0.5, THETA_STAR):
    lhs, rhs = exact_return(th), C * omega(th)
    ok &= close(lhs, rhs, 1e-9)
    detail.append(f"theta={th:.4f}: {lhs:.4f} vs c*Omega={rhs:.4f}")
check("t2_return_identity_stationary", ok, "; ".join(detail))

pdf_formula = 1.0 * R * T * (1 - 1.0 * (1 - P))  # eq. (40.11) at theta=1
check("t2_pdf_return_formula_wrong",
      close(pdf_formula, 35.0, 1e-9) and close(exact_return(1.0), 11.3371, 1e-4)
      and abs(pdf_formula - exact_return(1.0)) > 1,
      f"published (40.11)={pdf_formula:.3f}, exact={exact_return(1.0):.4f}")


def nonstationary_mc(n=200000, seed=12345):
    """History-dependent policy: theta_t = clip(0.05 + 0.1 * (#risky so far) + 0.03 t)."""
    rng = random.Random(seed)
    tot_ret, tot_ruin = [], []
    for _ in range(n):
        alive, ret, risky_cnt = True, 0.0, 0
        for t in range(1, T + 1):
            th = min(1.0, max(0.0, 0.05 + 0.1 * risky_cnt + 0.03 * t))
            if rng.random() < th:
                risky_cnt += 1
                if rng.random() < 1 - P:
                    alive = False
                    break
                ret += R
        tot_ret.append(ret)
        tot_ruin.append(0.0 if alive else 1.0)
    mean_r = sum(tot_ret) / n
    mean_q = sum(tot_ruin) / n
    # Standard error of (ret - C*ruin), which has mean zero if the identity holds
    diffs = [r - C * q for r, q in zip(tot_ret, tot_ruin)]
    md = sum(diffs) / n
    sd = math.sqrt(sum((d - md) ** 2 for d in diffs) / (n - 1))
    return mean_r, mean_q, md, sd / math.sqrt(n)


mr, mq, md, se = nonstationary_mc()
check("t2_return_identity_nonstationary_mc", abs(md) <= 4 * se,
      f"E[ret]={mr:.4f}, c*Omega={C * mq:.4f}, diff={md:.4f}, 4*se={4 * se:.4f}")
check("t2_cmdp_return_at_budget", close(C * B, 2.333333, 1e-5), f"c*b={C * B:.6f}")

# ---------------- Theorem 3 ----------------
lam = 3.0
gap = 1 / lam - math.exp(-lam) / (1 - math.exp(-lam))
check("t3_gap_exact_lambda3", close(gap, 0.2809376, 1e-6), f"gap={gap:.7f} (published text: 0.333)")


# Unnormalised form used by the implementation (R1-FIX ch34):
#   eps_max(B) = floor + Delta * (1 - exp(-k B));  f(1) = floor + Delta*(1 - exp(-k)) < eps_global
gap_un = (1 - math.exp(-lam)) / lam
check("t3_gap_unnormalized_lambda3", close(gap_un, 0.3166, 2e-4) and close(1 - math.exp(-lam), 0.9502, 1e-4),
      f"gap={gap_un:.4f} (31.7%), f(1)={1 - math.exp(-lam):.4f}*Delta < Delta")
ks = [0.01 * i for i in range(1, 3000)]
mono_un = all((1 - (1 - math.exp(-b)) / b) > (1 - (1 - math.exp(-a)) / a) for a, b in zip(ks, ks[1:]))
mono_no = all((1 / (1 - math.exp(-b)) - 1 / b) > (1 / (1 - math.exp(-a)) - 1 / a) for a, b in zip(ks, ks[1:]))
check("t3_mean_allowance_monotone_in_kappa", mono_un and mono_no,
      "mean allowed risk (int f_kappa) is strictly increasing in kappa for both forms")


def f_lam_int(l, n=200000):
    """Numerical integral of f_lambda on [0,1], Delta=1, eps_floor=0."""
    h = 1.0 / n
    s = 0.0
    for i in range(n + 1):
        x = i * h
        v = (1 - math.exp(-l * x)) / (1 - math.exp(-l))
        s += v * (0.5 if i in (0, n) else 1.0)
    return s * h


i100 = f_lam_int(100.0)
check("t3_sup_not_inf", close(i100, 0.99, 1e-4), f"int f_100={i100:.6f} -> eps_global (a sup, not inf)")


def trap(f, n=100000):
    h = 1.0 / n
    return h * (0.5 * (f(0) + f(1)) + sum(f(i * h) for i in range(1, n)))


ok, detail = True, []
for k in (2, 5, 20):
    got = trap(lambda x, k=k: 1 - (1 - x) ** k)
    want = 1 - 1 / (k + 1)
    ok &= close(got, want, 1e-6)
    detail.append(f"k={k}: {got:.6f} vs {want:.6f}")
check("t3_poly_family", ok, "; ".join(detail))


# ---------------- Theorem 4 ----------------
def cvar_upper_tail(pmf, alpha):
    """CVaR_alpha of a discrete variable: mean of the upper (1-alpha) tail.  pmf: [(value, prob)]."""
    pts = sorted(pmf, reverse=True)
    remaining, acc = 1 - alpha, 0.0
    for v, pr in pts:
        take = min(pr, remaining)
        acc += v * take
        remaining -= take
        if remaining <= 1e-15:
            break
    return acc / (1 - alpha)


ok_eq, ok_ge, detail = True, True, []
for pz in (0.05, 0.3):
    for a in (0.5, 0.8, 0.95):
        direct = cvar_upper_tail([(1.0, pz), (0.0, 1 - pz)], a)
        formula = min(1.0, pz / (1 - a))
        ok_eq &= close(direct, formula, 1e-9)
        ok_ge &= direct >= pz - 1e-12
        detail.append(f"P={pz},a={a}: {direct:.4f}")
check("t4_cvar_bernoulli", ok_eq, "; ".join(detail))
check("t4_cvar_ge_p", ok_ge)

# ---------------- E6: horizon mismatch ----------------
h = THETA_STAR * (1 - P)
check("e6_positive_hazard_ruin", 1 - (1 - h) ** 10000 > 0.999999,
      f"hazard={h:.6f}, P(ruin by 1e4)={1 - (1 - h) ** 10000:.9f}")

prod, ssum = 1.0, 0.0
for t in range(1, 100001):
    e = 0.01 / t ** 2
    prod *= 1 - e
    ssum += e
check("e6_summable_budget", prod >= 1 - ssum and prod > 0.98,
      f"prod={prod:.6f} >= 1-sum={1 - ssum:.6f}")

# ---------------- report ----------------
failed = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f"  [{detail}]" if detail else ""))
print("-" * 60)
if failed:
    print(f"{len(failed)} CHECK(S) FAILED")
    sys.exit(1)
print("ALL CHECKS PASSED")
