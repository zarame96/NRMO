#!/usr/bin/env python3
"""Numerical checks for docs/PART7_MATH_ERRATA.md (and errata/ch_part7_math_erratum.tex).

Checks the numerical claims of the erratum for Part VII
(chapters/ch_part7_mathematical_formalisation.tex) and the duplicate in
Part V (chapters/ch33_theoretical_foundation_v4.tex).  The published values
(0.0744, eq. (40.11), "33%", "57%", "0.667 Delta", ...) are left uncorrected in
the preserved source; this script confirms that they are wrong and that the
erratum's values are right.

What a PASS means -- each check carries one of three tags:

  [arith]  only re-does arithmetic (a closed-form value, a percentage).  It
           confirms that the erratum's numbers are computed correctly, nothing
           more.  Most checks are of this kind.
  [numeric] compares two independently computed quantities (e.g. a step-by-step
           sum against a closed form, a quadrature against a formula, a grid
           search).  Evidence for an identity on the tested instances, not a proof.
  [sim]    Monte Carlo with a fixed seed and a 4-sigma tolerance; evidence that
           an identity also holds for one history-dependent policy.

No check verifies a logical argument (the E2 counterexample, the concavity in
E3-3, the dominated-convergence steps, the E8/E9 textual findings).  The
experiments of Part VII/V are not re-run: the E8 checks only recompute
percentages from the published table.

Reward readings for the two-state MDP M* of Theorem 2 (E3-2):
  reading B (primary, literal r: S x A -> R):  R is paid whenever the risky
           action is taken at s0, c_B = R/(1-p) = 16.667;
  reading A (alternative): R is paid only if risky and the agent survives,
           c_A = pR/(1-p) = 11.667.
In both readings E[return_T] = c * Omega_T(pi) for every policy.

Standard library only; runs in about a second.  Exit 0 on success, 1 on any
failure.

    python3 tools/check_part7_math.py
"""
import math
import random
import sys

# Parameters of M* in Theorem 2 (T = 10, b = 0.20, p = 0.7, R = 5)
R, P, T, B = 5.0, 0.7, 10, 0.20
C_A = P * R / (1 - P)  # 11.6667  alternative reading (reward on risky-and-survive)
C_B = R / (1 - P)      # 16.6667  primary reading (reward on every risky action)

results = []


def check(name, kind, ok, detail=""):
    results.append((name, kind, bool(ok), detail))


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol


def omega(theta, t=T):
    """Finite-horizon ruin probability of M* under stationary theta (eq. 40.9)."""
    return 1 - (1 - theta * (1 - P)) ** t


def exact_return(theta, t=T, reading="B"):
    """Exact expected return of M* for stationary theta, summed step by step.

    Step k contributes P(alive before k) * theta * (R if reading B, pR if reading A).
    Computed independently of the closed form c * Omega.
    """
    per = R if reading == "B" else P * R
    surv, tot = 1.0, 0.0
    for _ in range(t):
        tot += surv * theta * per
        surv *= 1 - (1 - P) * theta
    return tot


THETA_STAR = (1 - (1 - B) ** (1 / T)) / (1 - P)

# ---------------- E3 / Theorem 2 ----------------
check("t2_theta_star", "arith", close(THETA_STAR, 0.0735574, 1e-6), f"theta*={THETA_STAR:.7f}")
check("t2_omega_at_theta_star", "arith", close(omega(THETA_STAR), 0.2, 1e-9),
      f"Omega={omega(THETA_STAR):.9f}")
check("t2_pdf_value_wrong", "arith", abs(omega(0.0744) - 0.2) > 1e-3,
      f"Omega(0.0744)={omega(0.0744):.5f} (published text says 0.200)")
check("t2_omega_unconstrained", "arith", close(omega(1.0), 0.9717525, 1e-6), f"{omega(1.0):.7f}")

for rd, c in (("A", C_A), ("B", C_B)):
    ok, detail = True, []
    for th in (1.0, 0.5, THETA_STAR):
        lhs, rhs = exact_return(th, reading=rd), c * omega(th)
        ok &= close(lhs, rhs, 1e-9)
        detail.append(f"theta={th:.4f}: {lhs:.4f} vs c*Omega={rhs:.4f}")
    check(f"t2_return_identity_stationary_{rd}", "numeric", ok, "; ".join(detail))

check("t2_return_exact_theta1", "arith",
      close(exact_return(1.0, reading="A"), 11.3371, 1e-4)
      and close(exact_return(1.0, reading="B"), 16.1959, 1e-4),
      f"A={exact_return(1.0, reading='A'):.4f}, B={exact_return(1.0, reading='B'):.4f}")

pdf_formula = 1.0 * R * T * (1 - 1.0 * (1 - P))  # eq. (40.11) at theta = 1
check("t2_pdf_return_formula_wrong", "arith",
      close(pdf_formula, 35.0, 1e-9)
      and min(abs(pdf_formula - exact_return(1.0, reading=r)) for r in "AB") > 1,
      f"published (40.11)={pdf_formula:.3f}; exact A={exact_return(1.0, reading='A'):.4f}, "
      f"B={exact_return(1.0, reading='B'):.4f}")


def history_dependent_mc(n=200000, seed=12345):
    """History-dependent policy theta_t = clip(0.05 + 0.1*(#risky so far) + 0.03 t).

    Returns, for each reading, the mean of (return - c*ruin) and its standard error.
    The identity E[return_T] = c * Omega_T(pi) says this mean is zero.
    Note: pathwise ret_B - ret_A = R * ruin and c_B - c_A = R, so the two
    differences coincide sample by sample; the B check adds no independent
    evidence beyond A (it confirms the bookkeeping of the two readings).
    """
    rng = random.Random(seed)
    sums = {"A": [0.0, 0.0], "B": [0.0, 0.0]}  # sum d, sum d^2
    ruin_tot = 0
    for _ in range(n):
        ret_a = ret_b = 0.0
        ruined, risky_cnt = 0, 0
        for t in range(1, T + 1):
            th = min(1.0, max(0.0, 0.05 + 0.1 * risky_cnt + 0.03 * t))
            if rng.random() < th:
                risky_cnt += 1
                ret_b += R  # reading B: paid on taking the risky action
                if rng.random() < 1 - P:
                    ruined = 1
                    break
                ret_a += R  # reading A: paid only on survival
        ruin_tot += ruined
        for rd, ret, c in (("A", ret_a, C_A), ("B", ret_b, C_B)):
            d = ret - c * ruined
            sums[rd][0] += d
            sums[rd][1] += d * d
    out = {}
    for rd in "AB":
        m = sums[rd][0] / n
        var = (sums[rd][1] - n * m * m) / (n - 1)
        out[rd] = (m, math.sqrt(var / n))
    return out, ruin_tot / n


mc, mc_ruin = history_dependent_mc()
for rd in "AB":
    md, se = mc[rd]
    check(f"t2_return_identity_history_mc_{rd}", "sim", abs(md) <= 4 * se,
          f"mean(ret - c*ruin)={md:.4f}, 4*se={4 * se:.4f}, Omega_hat={mc_ruin:.4f}")

check("t2_cmdp_return_at_budget", "arith",
      close(C_A * B, 2.333333, 1e-5) and close(C_B * B, 3.333333, 1e-5),
      f"c_A*b={C_A * B:.6f}, c_B*b={C_B * B:.6f}")


def lambda_star(reading, c, h=1e-7):
    """KKT multiplier dE/dtheta / dOmega/dtheta at theta*, by central differences."""
    de = (exact_return(THETA_STAR + h, reading=reading) - exact_return(THETA_STAR - h, reading=reading)) / (2 * h)
    do = (omega(THETA_STAR + h) - omega(THETA_STAR - h)) / (2 * h)
    return de / do


la, lb = lambda_star("A", C_A), lambda_star("B", C_B)
check("t2_lambda_star_equals_c", "numeric", close(la, C_A, 1e-5) and close(lb, C_B, 1e-5),
      f"lambda*_A={la:.5f} (c_A={C_A:.5f}), lambda*_B={lb:.5f} (c_B={C_B:.5f})")

# U = 0 for every policy (E1 note / E3-5): total expected reward is bounded by c_B
ok, detail = True, []
for t in (10, 100, 1000, 5000):
    e = exact_return(1.0, t, "B")
    ok &= close(e, C_B * omega(1.0, t), 1e-7) and e <= C_B + 1e-12
    detail.append(f"T={t}: {e:.6f}")
grid_max = max(exact_return(th / 20, 5000, "B") for th in range(1, 21))
ok &= grid_max <= C_B + 1e-9 and exact_return(1.0, 5000, "B") / 5000 < 4e-3
check("t2_total_reward_bounded_B", "numeric", ok,
      "; ".join(detail) + f"; max over theta grid at T=5000: {grid_max:.6f} <= c_B={C_B:.6f}")

# E3-6 boundary b = Omega(1,T): theta* = 1 and P = b still
b_edge = omega(1.0)
th_edge = (1 - (1 - b_edge) ** (1 / T)) / (1 - P)
check("t2_boundary_b_eq_omega1", "arith",
      close(th_edge, 1.0, 1e-9) and close(min(b_edge, omega(1.0)), b_edge, 1e-15)
      and close(omega(th_edge), b_edge, 1e-12),
      f"b=Omega(1,T)={b_edge:.7f}: theta*={th_edge:.9f}, P={omega(th_edge):.7f}=b")

# ---------------- E4 / Theorem 3 ----------------
lam = 3.0
gap = 1 / lam - math.exp(-lam) / (1 - math.exp(-lam))
check("t3_gap_exact_lambda3", "arith", close(gap, 0.2809376, 1e-6), f"gap={gap:.7f} (published text: 0.333)")

# Unnormalised form used by the implementation (R1-FIX ch34):
#   eps_max(B) = floor + Delta * (1 - exp(-k B));  f(1) = floor + Delta*(1 - exp(-k)) < eps_global
gap_un = (1 - math.exp(-lam)) / lam
check("t3_gap_unnormalized_lambda3", "arith",
      close(gap_un, 0.3166, 2e-4) and close(1 - math.exp(-lam), 0.9502, 1e-4),
      f"gap={gap_un:.4f} (31.7%), f(1)={1 - math.exp(-lam):.4f}*Delta < Delta")

# Remark: int f_3 (above the floor, Delta=1) -- Part V prints 0.667 Delta
int3_norm, int3_un = 1 - gap, 1 - gap_un
check("t3_remark_int_f3", "arith",
      close(int3_norm, 0.7191, 1e-4) and close(int3_un, 0.6833, 1e-4)
      and abs(int3_norm - 2 / 3) > 0.01 and abs(int3_un - 2 / 3) > 0.01,
      f"int f_3 - floor = {int3_norm:.4f} Delta (normalised), {int3_un:.4f} Delta (unnormalised); "
      f"published 0.667")


def mean_un(k):
    """Mean allowance above the floor, unnormalised f_k, Delta=1: 1 - (1-e^{-k})/k."""
    return 1 + math.expm1(-k) / k


def mean_no(k):
    """Mean allowance above the floor, normalised f_k, Delta=1: 1/(1-e^{-k}) - 1/k."""
    return 1 / (-math.expm1(-k)) - 1 / k


ks = [0.01 * i for i in range(1, 3000)]
mono_un = all(mean_un(b) > mean_un(a) for a, b in zip(ks, ks[1:]))
mono_no = all(mean_no(b) > mean_no(a) for a, b in zip(ks, ks[1:]))
check("t3_mean_allowance_monotone_in_kappa", "numeric", mono_un and mono_no,
      "grid kappa=0.01..29.99: int f_kappa strictly increasing for both forms")

k0 = 1e-6
check("t3_prop3prime_kappa_to_0", "arith",
      close(mean_un(k0), 0.0, 1e-5) and close(mean_no(k0), 0.5, 1e-5),
      f"kappa=1e-6: unnormalised {mean_un(k0):.7f} (-> floor), normalised {mean_no(k0):.7f} (-> floor + Delta/2)")


def f_lam_int(l, n=200000):
    """Trapezoidal integral of normalised f_lambda on [0,1], Delta=1, eps_floor=0."""
    h = 1.0 / n
    s = 0.0
    for i in range(n + 1):
        x = i * h
        v = (1 - math.exp(-l * x)) / (1 - math.exp(-l))
        s += v * (0.5 if i in (0, n) else 1.0)
    return s * h


i100 = f_lam_int(100.0)
check("t3_sup_not_inf", "numeric", close(i100, 0.99, 1e-4),
      f"int f_100={i100:.6f} -> eps_global (a supremum, not an infimum)")


def trap(f, n=100000):
    h = 1.0 / n
    return h * (0.5 * (f(0) + f(1)) + sum(f(i * h) for i in range(1, n)))


ok, detail = True, []
for k in (2, 5, 20):
    got = trap(lambda x, k=k: 1 - (1 - x) ** k)
    want = 1 - 1 / (k + 1)
    ok &= close(got, want, 1e-6)
    detail.append(f"k={k}: {got:.6f} vs {want:.6f}")
check("t3_poly_family", "numeric", ok, "; ".join(detail))

# Abstract T3 "sup-norm near-optimality": sup_x |f* - f_lambda| = Delta for every lambda
grid = [10 ** (-9 + 9 * i / 2000) for i in range(2001)] + [i / 1000 for i in range(1, 1001)]
ok, detail = True, []
for l in (3.0, 30.0, 300.0):
    sup_gap = max(abs(1.0 - (-math.expm1(-l * x)) / (-math.expm1(-l))) for x in grid)
    l1_gap = 1 / l - math.exp(-l) / (-math.expm1(-l))
    ok &= sup_gap > 1 - 1e-6 and l1_gap < 1 / l + 1e-12
    detail.append(f"lambda={l:g}: sup={sup_gap:.7f}, L1={l1_gap:.5f}")
check("t3_supnorm_gap_is_delta", "numeric", ok, "; ".join(detail))

# ---------------- E5 / Theorem 4 ----------------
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
check("t4_cvar_bernoulli", "numeric", ok_eq, "; ".join(detail))
check("t4_cvar_ge_p", "arith", ok_ge, "instance of CVaR >= mean on the same grid")

ok, detail = True, []
for pz in (0.25, 0.5):
    a = 1 - pz
    direct = cvar_upper_tail([(1.0, pz), (0.0, 1 - pz)], a)
    ok &= close(direct, 1.0, 1e-12) and close(min(1.0, pz / (1 - a)), 1.0, 1e-12)
    detail.append(f"P={pz}, alpha=1-P: direct={direct:.6f}, formula={min(1.0, pz / (1 - a)):.6f}")
check("t4_cvar_boundary_alpha_eq_1_minus_p", "numeric", ok, "; ".join(detail))

# ---------------- E6: horizon mismatch ----------------
h = THETA_STAR * (1 - P)
check("e6_positive_hazard_ruin", "arith", 1 - (1 - h) ** 10000 > 0.999999,
      f"hazard={h:.6f}, P(ruin by 1e4)={1 - (1 - h) ** 10000:.9f}")

prod, ssum = 1.0, 0.0
for t in range(1, 100001):
    e = 0.01 / t ** 2
    prod *= 1 - e
    ssum += e
check("e6_summable_budget", "arith", prod >= 1 - ssum and prod > 0.98,
      f"one instance: prod={prod:.6f} >= 1-sum={1 - ssum:.6f}")

# ---------------- E8: experiments (recomputed from the published table only) ----------------
RUIN = {"D1": {"NRMO": .106, "CPO": .248, "RCPO": .118, "Lagr": .278},
        "D2": {"NRMO": .193, "CPO": .467, "RCPO": .250, "Lagr": .550}}
PROFIT = {"NRMO": 17548, "CPO": 16306, "RCPO": 17176, "Lagr": 16469}
SERVICE = {"NRMO": .997, "CPO": .998, "RCPO": .995, "Lagr": .976}


def red(dom, base):
    return 100 * (1 - RUIN[dom]["NRMO"] / RUIN[dom][base])


want = {"D1": {"Lagr": 61.9, "CPO": 57.3, "RCPO": 10.2}, "D2": {"Lagr": 64.9, "CPO": 58.7, "RCPO": 22.8}}
for dom in ("D1", "D2"):
    got = {b: red(dom, b) for b in ("Lagr", "CPO", "RCPO")}
    check(f"exp_{dom.lower()}_ruin_reduction", "arith",
          all(close(got[b], want[dom][b], 0.05) for b in got),
          ", ".join(f"vs {b} {got[b]:.1f}%" for b in got))

check("exp_d1_57pct_is_cpo_not_lagrangian", "arith",
      round(red("D1", "CPO")) == 57 and round(red("D1", "Lagr")) == 62,
      f"published '57% vs Lagrangian': vs Lagr={red('D1', 'Lagr'):.1f}%, vs CPO={red('D1', 'CPO'):.1f}%")

gains = {b: 100 * (PROFIT["NRMO"] / PROFIT[b] - 1) for b in ("CPO", "Lagr", "RCPO")}
check("exp_d3_profit_gain", "arith",
      close(gains["CPO"], 7.6, 0.05) and close(gains["Lagr"], 6.6, 0.05) and close(gains["RCPO"], 2.2, 0.05)
      and SERVICE["NRMO"] < SERVICE["CPO"],
      ", ".join(f"vs {b} +{g:.1f}%" for b, g in gains.items()) + "; service NRMO .997 < CPO .998")

noise = {"NRMO": .04, "CPO": .12, "RCPO": .09, "Lagr": .16}  # order NRMO/CPO/RCPO/Lagr assumed
check("exp_d1_noise_rank_equals_ruin_rank", "arith",
      sorted(noise, key=noise.get) == sorted(RUIN["D1"], key=RUIN["D1"].get),
      "under the assumed order, ascending noise = ascending ruin: "
      + "<".join(sorted(RUIN["D1"], key=RUIN["D1"].get)))

se = math.sqrt(.106 * .894 / 500)
check("exp_d1_ruin_vs_eps_within_noise", "arith", close(se, 0.014, 5e-4) and .106 - .10 < 2 * se,
      f"0.106 - 0.10 = 0.006 < 2*SE = {2 * se:.4f}")

# ---------------- report ----------------
failed = [r for r in results if not r[2]]
for name, kind, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}: [{kind}] {name}" + (f"  [{detail}]" if detail else ""))
print("-" * 60)
counts = {k: sum(1 for r in results if r[1] == k) for k in ("arith", "numeric", "sim")}
print(f"{len(results)} checks: {counts['arith']} arith, {counts['numeric']} numeric, {counts['sim']} sim")
if failed:
    print(f"{len(failed)} CHECK(S) FAILED")
    sys.exit(1)
print("ALL CHECKS PASSED")
