#!/usr/bin/env python3
"""SPIKE: an orchestrator that runs ALB's parts side by side, each with its own role.

Same world as conductor.py (types rich / hidden / slide / futile / both, wear and recovery,
position shifts, search / slide / flip). One change to the rules, the same for every engine:
each period there are two resources, used at the same time
  - capital: a stake on one line (half Kelly on its reading), or cash
  - one work action: search, slide a line, flip a line (not the line being played), or none
So money can stay on the best line while another line is being developed.

Engines:
  nothing   - cash, no work
  base      - capital only (betting parts, rest early, signals)
  all-in    - capital on the best reading; the work action with the largest estimated value
              each period (no orchestration: the theme can change every period)
  conductor - conductor.py's serial conductor: one movement at a time, so while it explores
              it does not bet, and while it bets it does not work (uses one resource a period)
  orchestra - the orchestrator. Roles run at the same time:
                player    - capital on the best line; moves only with hysteresis
                developer - one theme line, slid until it beats the player's line or the plan
                            stops paying (kept for the whole job: no switching every period)
                scout     - searches while finding pays
                renewer   - flips a dead line (not the one being played)
              Each period it gives the work action to the role whose job is worth most,
              keeps a job until it ends (commitment), gives each job a budget, and after a
              fruitless job lets the work slot rest with doubling back-off (one cheap probe
              every H periods), so a futile world costs little.
Variants tried on seed 71 (module switches, off in the final run): SHRINK (stake on the reading
minus its standard error), ROT (rotate between developed lines to rest them), EST="bayes" (first
reading as prior + discounted results), RISK (cut stakes in drawdown). None helped; see v0.2 §7.1.
Reading work (v0.2 §7.2, compared by read_eval.py): READ="sprt", REF, DECLINE, WE/KP (stop signals),
PLANFIX (keep growing the line in play), SEENFIX (value search/flip from first readings),
EST="model" with DOUBT (wear-aware reading), XCAP, DD_WORK (no new work in drawdown),
EST="oracle" (true edges: the ceiling, diagnostic only). TRACE / STATS are diagnostics.
Attack parts from StrongEngine / MaxForwardEngine (v0.2 §7.4, compared by attack_eval.py): SMALL, LADDER,
STOP2, WOLF, EXPIRE, PASSIVE, RACE, TS, and the work-spending budget SPEND_BASE / SPEND_GAIN.
Usage: python3 orchestra.py [worlds] [periods] [seed]
"""
import sys

import numpy as np

from conductor import (BUDGET, CF, CR, CS, D, DW, E_IN, E_OUT, H, IDLE, KINDS, REC_GUESS, W,
                       Line, draw_world, g)
from conductor import run as run_serial

SWITCH = 0.002    # player moves to another line only if its reading is this much better
TRACE = None
READ = "signals"    # 'signals' = conductor.py's stop signals (stagnation / surprise vs first reading / decline);
                  # 'sprt' = one evidence test: has the line at least a small edge (E_IN) or none? (see v0.2 §7.2)
H_STOP = 6.0      # sprt: stop when the log evidence for "no edge" over "edge E_IN" passes this
WE, KP = W, 4      # sprt: the reading of the line in play uses its last WE results, with the first reading worth KP results
REF = "entry"     # signals: surprise measured against the first reading at entry ('entry') or at most E_IN ('floor')
DECLINE = True    # signals: the decline signal on or off
A_W, TAU_HAT, REC_HAT = 0.01, 60.0, 0.025   # model reading: the shape of wear (4.9) with average speeds; the
                                            # engine does not know each world's own speeds
DOUBT = 0.2       # model reading: on a surprise or decline signal, the first reading's weight is multiplied by this
DD_WORK = 1.0     # orchestra: no new work job while capital is down more than this from its peak
XCAP = 1.0        # orchestra: the largest share of capital on one line
# --- attack parts taken from StrongEngine / MaxForwardEngine (v0.2 §7.4); all off by default, orchestra only
SMALL = False     # ② Small Reversible Attack: when the reading is below 0 but within SMALL_K standard errors, stake XP
SMALL_K, XP, PROBE_MAX = 1.0, 0.1, 20   # at most PROBE_MAX small stakes per line per rule
LADDER = False    # ⑫ staged ladder: stake x 0.25 (probe) -> gate 1 (G1 results, mean > 0) -> x 0.6 -> gate 2 (G2) -> x 1
G1, G2 = 10, 30
STOP2 = False     # ⑤ stop conditions: two failed attempts on a line (a run stopped by a signal with a losing mean) -> ban it BAN periods
BAN = 50
WOLF = False      # ⑰ Wolf deep read: when the line in play reads above WOLF_E, read it over WE_W results instead of W
WOLF_E, WE_W = 0.008, 40
EXPIRE = False    # ⑬ expiring hold: the work slot rests at most EXP periods, then a probe (PROBE_N small stakes on the best line)
EXP, PROBE_N = 50, 5
PASSIVE = False   # ⑩⑭㉑ passive-ruin check: IDLE_MAX periods with no stake and no work, and no drawdown -> probe and a new job
IDLE_MAX = 20
RACE = False      # ⑳㉓ opportunity expansion / race: no drawdown (< 5%) and the reading above E_IN -> 0.75 Kelly instead of 0.5
SPEND_BASE, SPEND_GAIN = 1.0, 0.5   # orchestra: work spending allowed up to SPEND_BASE of capital + SPEND_GAIN of the gains so far (1.0 = off)
TS = False        # ㉒ Thompson: success chances of slide and search drawn from their Beta posteriors when jobs are valued
SEENFIX = True    # orchestra/all-in: value search and flip from first readings, not from grown lines
PLANFIX = True    # orchestra: keep growing a line that became the one in play until it reaches +E_IN
STATS = None      # diagnostics: stops by signal, and whether the line truly still had an edge
SHRINK = 0.0      # stake on the reading minus SHRINK standard errors (uncertainty in the reading)
ROT_GAP = 0.004
ROT = None        # orchestra: after ROT periods on one line, rotate to a rested line that reads nearly as well
EST = "runs"      # reading: 'runs' = conductor.py's (last half of the latest run); 'bayes' = first reading as prior +
                  # discounted results; 'model' = the same with the engine's own wear estimate (v0.2 §7.2); 'oracle' = diagnostic
DECAY = 0.995     # bayes: weight of a past result falls by this factor each period (wear, recovery, shifts)
RISK = False      # orchestra: risk officer, stake x 1 / 0.5 / 0.25 as the drawdown passes 10% / 20%
WAKE = True       # orchestra: a surprise or decline signal (the position may have changed) ends the rest
# --- attack elements of the peripheral mechanisms (v0.2 §7.5); all off by default
FACE = False      # P1 near-success (sociable FailureFace): a surprise/decline stop while the recent mean is still above
FACE_K, FACE_MAX = 0.0, 2   #    -FACE_K standard errors is a near miss: re-anchor and keep playing (at most FACE_MAX per entry)
VENTURE = False   # P2 VENTURE mode gate: the attack parts (②⑬⑩) act only with drawdown < VEN_DD and capital above the start
VEN_DD = 0.05
OVERREST = False  # P3 recovery-dominance penalty: with capital up OR_G or more and no drawdown, the rest does not lengthen
OR_G = 0.10
CTXW = False      # P4 context weights of job values: no drawdown and gains -> upside 1.5 / cost 1.0; drawdown > 10% -> 0.8 / 1.5
META = False      # P5 MetaEngine: switch between calm (B) and attack (B + ②⑬) by mean growth over the last META_N periods
META_N = 50       #    in each mode, at most once every META_N periods
WINDOW = False    # P6 offensive window (OODA H5): the attack parts act only when share of lines read > 0 x (1 - dd / 50%) >= WIN_TH
WIN_TH = 0.3
ABIAS = False     # P9 ActiveBias: after ABIAS_PTH periods with no job, job values get + ABIAS_B x (count - ABIAS_PTH + 1) x CS
ABIAS_PTH, ABIAS_B = 3, 0.15
REPEAT = False    # P10 CyclicFeedback: the last fruitful job's kind gets + REP_B x its cost
REP_B = 0.5
GAPBOOST = False  # P11 oracle-gap drift boost: GAP_N losing periods in a row while betting end the rest
GAP_N = 10
# --- evaluation (PR #37 review, v0.2 §7.6); off by default
FIXRNG = False    # the outside world and the opponent are drawn the same way whatever the engine does: shifts, results
                  #    and work outcomes come from their own streams, one fixed set of draws per period
STRICT = False    # spending budgets check "spent so far + the next action's cost" before the action (not "spent < budget")
FLIP_BUD = None   # a budget for re-draws (flips) alone: FLIP_BUD of capital + SPEND_GAIN of the gains; other work is free
FLIP_K = None     # v0.2 §7.8: after FLIP_K re-draws in a row whose new reading does not beat the line in play (+0.002),
                  #    stop re-drawing; resume on a new observation: a surprise/decline signal on the line in play, or a
                  #    search that finds a line reading above the line in play (+0.002). Observable information only.


def run(engine, w, seed, T, *, goal=None, plans=None):
    pure = engine == "pure_attack"
    if goal is not None and not pure:
        raise ValueError("goal applies only to pure_attack")
    if pure:
        from pure_attack import choose
    if engine == "conductor":
        return run_serial("conductor", w, seed, T)
    rng = np.random.default_rng(seed)
    wr = np.random.default_rng(seed + 7)
    rd = lambda mu: mu + 0.004 * wr.standard_normal()
    fx = [np.random.default_rng(seed + k) for k in (101, 102, 103)]   # FIXRNG: shifts / results / work
    ev = None
    lines = [Line(m, rd(m)) for m in w["vis"]]
    for L in lines:
        L.orig = L.read0
    prior = tuple(L.read0 for L in lines)
    lw, low, spent, peak = 0.0, 0.0, 0.0, 0.0
    cur, seg, rs = None, [], []
    stuck, cool, cusum, expect = 0, W, 0.0, None
    tries = dict(search=[], slide=[], flip=[])
    s_hat, sq, ns = 0.03, 0.0, 0
    play = None                                    # orchestra: the player's line
    job, theme, jb, e0, since = None, None, 0.0, None, 0
    rest_until, rest_wait, jobs = 0, 2 * H, 0
    ts_rng = np.random.default_rng(seed + 11)
    probe_left, idle = 0, 0
    nban, nrace = 0, 0
    nface, nmeta, ngap, poor, nojob, last_ok = 0, 0, 0, 0, 0, None
    meta_mode, meta_t, meta_hist = "calm", 0, dict(calm=[], attack=[])
    t_ruin, lw_ruin, nflip, sflip, flips_pre, spent_pre, t_disc, lw_disc = -1, 0.0, 0, 0.0, 0, 0.0, -1, 0.0
    over = -1.0
    fmiss, foff, nfoff = 0, False, 0

    def mu_now(L):
        return L.mu - 0.01 * (1 - np.exp(-L.wear / w["tau"]))

    def pen(L):
        return A_W * (1 - np.exp(-L.wh / TAU_HAT))

    def est_model(L, t):
        # the line's own strength = first reading (prior, sd 0.004) + its results with the engine's own
        # estimate of wear added back, discounted with age (shifts); then subtract the wear it carries now
        if not hasattr(L, "mw"):
            L.mw, L.mn, L.wh, L.tu = 0.0, 0.0, 0.0, t
        f = DECAY ** (t - L.tu); L.mw *= f; L.mn *= f; L.tu = t
        p0 = (s_hat / 0.004) ** 2 * getattr(L, "ps", 1.0)
        return (L.read0 * p0 + L.mw) / (p0 + L.mn) - pen(L)

    def est(L, t):
        if EST == "bayes":
            # the first reading (sd 0.004) is the prior; the line's own results since its rule
            # last changed are the evidence, discounted with age so that wear, rest and shifts show
            if not hasattr(L, "sw"):
                L.sw, L.sn, L.tu = 0.0, 0.0, t
            f = DECAY ** (t - L.tu); L.sw *= f; L.sn *= f; L.tu = t
            a, b = 1 / 0.004 ** 2, L.sn / s_hat ** 2
            return (L.read0 * a + (L.sw / L.sn if L.sn > 0 else 0.0) * b) / (a + b)
        if L.last is None:
            return L.read0
        return L.last + (L.read0 - L.last) * (1 - np.exp(-REC_GUESS * (t - L.t_last)))

    def close(t):
        nonlocal seg
        if cur is not None and len(seg) >= 3:
            h = max(len(seg) // 2, 1) if READ != "sprt" else max(len(seg) - WE, 0)
            cur.last, cur.t_last = float(np.mean(seg[h:])), t
        seg = []

    for t in range(T):
        if FIXRNG:
            ev = dict(us=fx[0].random(), sh=fx[0].standard_normal(256), z=fx[1].standard_normal(),
                      wu=fx[2].random(2), wn=fx[2].standard_normal(4))
        if (ev["us"] if FIXRNG else rng.random()) < w["shift"]:
            for i, L in enumerate(lines):
                L.mu = 0.5 * L.mu + 0.5 * ((w["hid_mu"] + 0.004 + (w["hid_sd"] + 0.004) * ev["sh"][i % 256]) if FIXRNG
                                           else wr.normal(w["hid_mu"] + 0.004, w["hid_sd"] + 0.004))
        if engine == "nothing":
            lw += np.log(1 - IDLE); continue
        if pure:
            ests = [est_model(L, t) for L in lines]
        elif EST == "oracle":
            ests = [mu_now(L) for L in lines]     # diagnostic only: the true edge, wear included
        elif EST == "model":
            ests = [est_model(L, t) for L in lines]
        elif EST == "bayes":
            ests = [est(L, t) for L in lines]
        elif READ == "sprt" or WE != W:
            ests = [est(L, t) if L is not cur else (np.sum(seg[-WE:]) + est(L, t) * KP) / (len(seg[-WE:]) + KP)
                    for L in lines]
        else:
            ests = [est(L, t) if L is not cur else (np.mean(seg[-W:]) * len(seg[-W:]) + est(L, t) * 4) / (len(seg[-W:]) + 4)
                    for L in lines]
        if engine == "orchestra" and WOLF and cur is not None and cur in lines and len(seg) >= W:
            j = lines.index(cur)
            if ests[j] > WOLF_E:     # a favourable window: read deeper
                ests[j] = (np.sum(seg[-WE_W:]) + est(cur, t) * 12) / (len(seg[-WE_W:]) + 12)
        if engine == "orchestra" and STOP2:
            ests = [x if getattr(L, "ban", -1) < t else -1.0 for x, L in zip(ests, lines)]
        bi = int(np.argmax(ests))
        # --- capital (player)
        if engine == "orchestra":
            if play is None or play not in lines or ests[bi] > ests[lines.index(play)] + SWITCH:
                play = lines[bi]
            elif ROT and play is cur and len(seg) >= ROT:
                ep = ests[lines.index(play)]
                alt = [j for j in range(len(lines)) if lines[j] is not play and ests[j] >= max(ep - ROT_GAP, E_IN)]
                if alt:
                    play = lines[max(alt, key=lambda j: ests[j])]
            pi = lines.index(play)
        else:
            pi = bi
        e = ests[pi]
        left = T - t
        g_now = g(e, s_hat)
        lw0, dd = lw, peak - lw
        gate = ((not VENTURE or (dd < np.log(1 / (1 - VEN_DD)) and lw >= 0.0))
                and (not WINDOW or np.mean([x > 0 for x in ests]) * max(0.0, 1 - dd / np.log(2)) >= WIN_TH)
                and (not META or meta_mode == "attack"))
        small_on, exp_on, pas_on = (SMALL or META) and gate, (EXPIRE or META) and gate, PASSIVE and gate
        wu, wd = 1.0, 1.0
        if engine == "orchestra" and CTXW:
            if dd < np.log(1 / 0.95) and lw > 0:
                wu, wd = 1.5, 1.0
            elif dd > np.log(1 / 0.9):
                wu, wd = 0.8, 1.5

        # --- value of each work job (capital stays on the player's line, so no forgone bet)
        def v_new(move):
            if SEENFIX:   # the world's spread from first readings only, not from lines grown by sliding
                seen = [L.orig for L in lines if L.orig is not None] + [x for x in tries["search"] + tries["flip"] if x > -0.5]
            else:
                seen = [L.read0 for L in lines] + [x for x in tries["search"] + tries["flip"] if x > -0.5]
            m, sd = np.mean(seen), max(np.std(seen), 0.002) * (2 if move == "flip" else 1)
            thr = e + 0.002
            zz = (thr - m) / sd
            p = 0.5 * float(np.exp(-0.5 * zz * zz) / (1 + abs(zz))) if zz > 0 else 0.5
            if move == "search":
                tr = tries["search"]
                hit = sum(1 for x in tr if x > -0.5)
                p *= ts_rng.beta(hit + 1, len(tr) - hit + 1) if (TS and engine == "orchestra") else (hit + 1) / (len(tr) + 2)
            G = g(max(m + sd, thr + 0.002), s_hat) - g_now
            return wu * p * max(G, 0) * left - wd * (CS if move == "search" else CF)

        def v_slide(j):
            hist = tries["slide"]
            ok = [x for x in hist if x > 0]
            p = ts_rng.beta(len(ok) + 0.5, len(hist) - len(ok) + 0.5) if (TS and engine == "orchestra") else (len(ok) + 0.5) / (len(hist) + 1)
            step = np.mean(ok[-5:]) if ok else 0.002
            e_j = ests[j]
            if PLANFIX:
                goal = max(e + SWITCH, E_IN) if j != pi else max(e + 0.002, E_IN)   # the line in play is grown to +E_IN too
            else:
                goal = max(e + SWITCH, E_IN) if j != pi else e + 0.002
            n = int(min(25, max(1, np.ceil((goal - e_j) / max(p * step, 1e-5)))))
            return wu * (g(e_j + n * p * step, s_hat) - g_now) * max(left - n, 0) - wd * n * CR

        def dead():                                  # the worst line that is not being played
            c = [j for j in range(len(lines)) if j != pi]
            return min(c, key=lambda j: ests[j]) if c else None

        work, wj = None, None
        if pure:
            plan = choose(ests, [L.k for L in lines], prior, tries, s_hat, left, lw, goal)
            pi, work, wj = plan.line, plan.work, plan.target
            if plans is not None:
                plans.append(plan)
        elif engine == "all-in":
            opts = [("search", None, v_new("search"))]
            opts += [("slide", j, v_slide(j)) for j in range(len(lines))]
            dj = dead()
            if dj is not None:
                opts.append(("flip", dj, v_new("flip")))
            m = max(opts, key=lambda z: z[2])
            if m[2] > 0:
                work, wj = m[0], m[1]
        elif engine == "orchestra":
            since += 1
            if job is not None:                      # is the job over?
                tv = ests[lines.index(theme)] if (theme is not None and theme in lines) else None
                done = (job == "slide" and (tv is None or (theme is play and tv > E_IN + 0.004)
                                             or (theme is not play and tv > (max(e + SWITCH, E_IN) if PLANFIX else e + SWITCH))))
                pays = (v_slide(lines.index(theme)) > 0) if job == "slide" and theme in lines else (v_new(job) > 0)
                if done or jb <= 0 or (since >= DW and not pays):
                    fruitless = e <= e0 + 0.001
                    last_ok = None if fruitless else job
                    rest_wait = rest_wait * 2 if fruitless else 2 * H
                    if OVERREST and dd < np.log(1 / 0.95) and lw >= np.log(1 + OR_G):
                        rest_wait = 2 * H            # doing well: resting longer is the passive side's risk
                    if exp_on:
                        rest_wait = min(rest_wait, EXP)
                    if fruitless:
                        rest_until = t + rest_wait
                    job, theme = None, None
            gains = max(0.0, np.exp(peak) - 1)
            cost = dict(search=CS, slide=CR, flip=CF)

            def afford(kind):                        # spending budgets (house money)
                nxt = cost[kind] if STRICT else 0.0
                ok = SPEND_BASE >= 1 or (spent + nxt < SPEND_BASE + SPEND_GAIN * gains if not STRICT
                                         else spent + nxt <= SPEND_BASE + SPEND_GAIN * gains)
                if FLIP_K is not None and kind == "flip" and foff:
                    ok = False
                if FLIP_BUD is not None and kind == "flip":
                    ok = ok and (sflip + nxt <= FLIP_BUD + SPEND_GAIN * gains if STRICT else sflip < FLIP_BUD + SPEND_GAIN * gains)
                return ok
            if job is not None and not afford(job):
                job, theme = None, None              # the spending budget is used up
            if exp_on and job is None and t == rest_until and rest_until > 0:
                probe_left = PROBE_N                 # the hold expired: move up to a small probe
            if pas_on and idle >= IDLE_MAX and (peak - lw) < np.log(1 / 0.9):
                probe_left, rest_until, idle = PROBE_N, t, 0     # passive ruin: moving too little
            house_ok = (SPEND_BASE >= 1 or spent < SPEND_BASE + SPEND_GAIN * gains) if not STRICT else afford("search")
            if job is None and t >= rest_until and house_ok and (DD_WORK >= 1 or (peak - lw) < np.log(1 / (1 - DD_WORK))):   # hand out the next job
                cands = [("search", None, v_new("search"))]
                cands += [("slide", lines[j], v_slide(j)) for j in range(len(lines))]
                dj = dead()
                if dj is not None:
                    cands.append(("flip", None, v_new("flip")))
                if FLIP_BUD is not None or STRICT or FLIP_K is not None:
                    cands = [c for c in cands if afford(c[0])]
                if not cands:
                    cands = [("search", None, -1.0)]
                if ABIAS and nojob >= ABIAS_PTH:       # moving too little: lift the active options
                    cands = [(k, th, v + ABIAS_B * (nojob - ABIAS_PTH + 1) * CS) for k, th, v in cands]
                if REPEAT and last_ok is not None:     # the kind of job that last paid off
                    cands = [(k, th, v + (REP_B * cost[k] if k == last_ok else 0.0)) for k, th, v in cands]
                m = max(cands, key=lambda z: z[2])
                if m[2] > 0:
                    job, theme, jb, e0, since, jobs = m[0], m[1], BUDGET, e, 0, jobs + 1
            nojob = 0 if job is not None else nojob + 1
            if job is not None:
                work = job
                wj = lines.index(theme) if job == "slide" else (dead() if job == "flip" else None)
                if job == "flip" and wj is None:
                    work = None
            elif t % H == 0 and (not STRICT or afford("search")):
                work = "search"                      # resting: one cheap probe
        # Work settles after the current return. No terminal resale or carry-over.
        if left == 1:
            work, wj = None, None
        if TRACE is not None:
            TRACE.append((t, work, wj, round(e,4), round(lines[pi].mu,4), [round(L.mu,4) for L in lines][:6], [round(x,4) for x in ests][:6]))
        # --- carry out capital
        x_force = None
        if engine == "orchestra" and e <= 0:
            Lp = lines[pi]
            n_l = getattr(Lp, "nb", 0)          # results on this line since its rule last changed
            if probe_left > 0:
                x_force = XP; probe_left -= 1
            elif (small_on and e > -SMALL_K * s_hat / np.sqrt(n_l + 4) and getattr(Lp, "ban", -1) < t
                  and getattr(Lp, "probes", 0) < PROBE_MAX):
                x_force = XP; Lp.probes = getattr(Lp, "probes", 0) + 1
        betting = engine in ("base", "all-in", "orchestra") and (e > 0 or x_force is not None)
        if pure:
            betting = plan.fraction > 0
        if engine == "orchestra":
            idle = 0 if (betting or work is not None) else idle + 1
        if betting:
            L = lines[pi]
            if L is not cur:
                close(t); cur = L; stuck, cool, cusum, expect = 0, W, 0.0, e
                L.faces = 0
            if pure:
                x = plan.fraction
            else:
                n_eff = len(seg[-W:]) + 4
                e_bet = e - SHRINK * s_hat / np.sqrt(n_eff)
                kf = 0.75 if (engine == "orchestra" and RACE and e > E_IN and (peak - lw) < np.log(1 / 0.95)) else 0.5
                x = float(np.clip(kf * e_bet / s_hat ** 2, 0.0, XCAP if engine == "orchestra" else 1.0))
                if kf > 0.5 and 0.5 * e_bet / s_hat ** 2 < XCAP:
                    nrace += 1                           # race changed the stake (not already at the cap)
                if engine == "orchestra" and LADDER:
                    nb, rsum = getattr(L, "nb", 0), getattr(L, "rsum", 0.0)
                    stage = getattr(L, "stage", 0)
                    if stage == 0 and nb >= G1:
                        stage = 1 if rsum > 0 else 0
                        if rsum <= 0:
                            L.nb, L.rsum = 0, 0.0          # gate 1 failed: start the probe again
                    elif stage == 1 and nb >= G2:
                        stage = 2 if rsum > 0 else 0
                        if rsum <= 0:
                            L.nb, L.rsum = 0, 0.0
                    L.stage = stage
                    x *= (0.25, 0.6, 1.0)[stage]
                if x_force is not None:
                    x = x_force
                if engine == "orchestra" and RISK:
                    dd = peak - lw
                    x *= 1.0 if dd < np.log(1 / 0.9) else (0.5 if dd < np.log(1 / 0.8) else 0.25)
            r = mu_now(L) + w["sig"] * (ev["z"] if FIXRNG else rng.standard_normal())
            if t_disc < 0 and mu_now(L) >= E_IN:
                t_disc, lw_disc = t, lw
            L.wear += 1
            lw += np.log(max(1 + x * r - (1 - x) * IDLE, 1e-9))
            seg.append(r); rs.append(r)
            L.nb, L.rsum = getattr(L, "nb", 0) + 1, getattr(L, "rsum", 0.0) + r
            if not pure and EST == "bayes":
                est(L, t); L.sw += r; L.sn += 1
            if pure or EST == "model":
                est_model(L, t); L.mw += r + pen(L); L.mn += 1; L.wh += 1
            ns += 1; sq += r * r
            s_hat = float(np.sqrt(max(sq / ns - (np.mean(rs[-50:]) ** 2), 1e-4))) if ns > 10 else s_hat
            cool -= 1
            if not pure and READ != "sprt":
                ref = expect if REF == "entry" else min(expect, E_IN)
                cusum = max(0.0, cusum + (ref - r) - 0.5 * s_hat / np.sqrt(W))
            if not pure and READ == "sprt":
                d0 = E_IN
                cusum = max(0.0, cusum + d0 / s_hat ** 2 * (d0 / 2 - r))
                if cusum > H_STOP:
                    if STATS is not None:
                        STATS.append((w["kind"], "sprt", mu_now(L) > 0))
                    if engine == "orchestra":
                        play = None
                        if WAKE:
                            rest_until, rest_wait = t, 2 * H
                    close(t); cur = None; cusum = 0.0
            elif not pure and cool <= 0:
                cool = W // D
                stuck = stuck + 1 if np.sum(seg[-W:]) <= 0 else 0
                h = len(seg) // 2
                decline = DECLINE and len(seg) >= W and np.mean(seg[:h]) - np.mean(seg[h:]) > 1.5 * s_hat / np.sqrt(h)
                if (FACE and engine == "orchestra" and stuck < D and (cusum > 2 * s_hat or decline)
                        and np.mean(seg[-W:]) > -FACE_K * s_hat / np.sqrt(len(seg[-W:]))
                        and getattr(L, "faces", 0) < FACE_MAX):
                    # a near miss, not a failure: still winning, only less than first read -> re-anchor, keep playing
                    L.faces = getattr(L, "faces", 0) + 1; nface += 1
                    expect, cusum = float(np.mean(seg[-W:])), 0.0
                    seg = seg[h:]
                    decline = False
                    if STATS is not None:
                        STATS.append((w["kind"], "face", mu_now(L) > 0))
                elif stuck >= D or cusum > 2 * s_hat or decline:
                    if STATS is not None:
                        why = "stuck" if stuck >= D else ("surprise" if cusum > 2 * s_hat else "decline")
                        STATS.append((w["kind"], why, mu_now(L) > 0))
                    if EST == "model" and (cusum > 2 * s_hat or decline):
                        L.ps = getattr(L, "ps", 1.0) * DOUBT   # the position may have changed: trust the first reading less
                    if engine == "orchestra" and STOP2 and len(seg) >= 3 and np.mean(seg) < 0:
                        L.fails = getattr(L, "fails", 0) + 1
                        if L.fails >= 2:
                            L.ban, L.fails = t + BAN, 0      # two failed attempts: leave this line for a while
                            nban += 1
                    if engine == "orchestra":
                        play = None
                        if WAKE and (cusum > 2 * s_hat or decline):
                            rest_until, rest_wait = t, 2 * H
                        if FLIP_K is not None and (cusum > 2 * s_hat or decline):
                            foff, fmiss = False, 0           # the position may have changed: re-draws allowed again
                    close(t); cur = None; cusum = 0.0
        else:
            lw += np.log(1 - IDLE)
        # --- carry out work
        if work == "search":
            lw += np.log(1 - CS); spent += CS; jb -= CS
            if (ev["wu"][0] if FIXRNG else wr.random()) < w["q"]:
                if FIXRNG:
                    m = w["hid_mu"] + w["hid_sd"] * ev["wn"][0]; L = Line(m, m + 0.004 * ev["wn"][1])
                else:
                    m = wr.normal(w["hid_mu"], w["hid_sd"]); L = Line(m, rd(m))
                L.orig = L.read0; lines.append(L)
                tries["search"].append(L.read0)
                if FLIP_K is not None and L.read0 > e + 0.002:
                    foff, fmiss = False, 0                   # a better line was seen: re-draws allowed again
            else:
                tries["search"].append(-1.0)
        elif work == "slide":
            lw += np.log(1 - CR); spent += CR; jb -= CR
            L = lines[wj]
            step = w["d0"] * 0.85 ** L.k if (ev["wu"][1] if FIXRNG else wr.random()) < w["ps"] else 0.0
            L.mu += step; L.k += 1; L.read0 += step
            if step > 0 and L is not cur:
                L.last = None
            if step > 0 and EST == "bayes":
                L.sw, L.sn = 0.0, 0.0
            if step > 0:
                L.nb, L.rsum, L.stage, L.fails, L.ban, L.probes = 0, 0.0, 0, 0, -1, 0
            if step > 0 and (pure or EST == "model") and hasattr(L, "mw"):
                L.mw += step * L.mn       # the rule moved by a known step: old results, moved with it
            tries["slide"].append(step / .85**(L.k - 1) if pure else step)
        elif work == "flip":
            lw += np.log(1 - CF); spent += CF; jb -= CF
            L = lines[wj]
            m = w["hid_mu"] + 2 * w["hid_sd"] * ev["wn"][2] if FIXRNG else wr.normal(w["hid_mu"], 2 * w["hid_sd"])
            L.mu, L.read0, L.last, L.k, L.wear = m, (m + 0.004 * ev["wn"][3] if FIXRNG else rd(m)), None, 0, 0.0
            nflip += 1; sflip += CF
            L.sw, L.sn = 0.0, 0.0
            L.mw, L.mn, L.wh, L.ps = 0.0, 0.0, 0.0, 1.0
            L.nb, L.rsum, L.stage, L.fails, L.ban, L.probes = 0, 0.0, 0, 0, -1, 0
            L.orig = None     # a flipped line is drawn with twice the spread: kept out of the world's spread (its reading is in tries["flip"])
            tries["flip"].append(L.read0)
            if FLIP_K is not None:
                fmiss = fmiss + 1 if L.read0 <= e + 0.002 else 0
                if fmiss >= FLIP_K and not foff:
                    foff, nfoff = True, nfoff + 1
        active = betting if pure else e > 0
        for L in lines:
            if L is not (lines[pi] if active else None):
                L.wear *= 1 - w["rec"]
                if hasattr(L, "wh"):
                    L.wh *= 1 - REC_HAT
        if engine == "orchestra":
            poor = poor + 1 if (betting and lw < lw0) else 0
            if GAPBOOST and poor >= GAP_N and job is None and rest_until > t:
                rest_until, rest_wait, poor = t + 1, 2 * H, 0     # losing streak: the world may have moved, go back to work
                ngap += 1
            if META:
                meta_hist[meta_mode] = (meta_hist[meta_mode] + [lw - lw0])[-META_N:]
                meta_t += 1
                if meta_t >= META_N:
                    other = "attack" if meta_mode == "calm" else "calm"
                    if not meta_hist[other] or np.mean(meta_hist[other]) > np.mean(meta_hist[meta_mode]):
                        meta_mode, nmeta = other, nmeta + 1
                    meta_t = 0
        if engine == "orchestra" and SPEND_BASE < 1:
            over = max(over, spent - (SPEND_BASE + SPEND_GAIN * max(0.0, np.exp(peak) - 1)))
        if engine == "orchestra" and FLIP_BUD is not None:
            over = max(over, sflip - (FLIP_BUD + SPEND_GAIN * max(0.0, np.exp(peak) - 1)))
        low = min(low, lw); peak = max(peak, lw)
        if t_ruin < 0 and lw < np.log(0.5):          # absorbing ruin: capital and costs frozen at the first crossing
            t_ruin, lw_ruin, flips_pre, spent_pre = t, lw, nflip, spent
    return dict(g=lw / T * 100, ruin=low < np.log(0.5), spent=spent * 100, modes=jobs, bans=nban, races=nrace,
                faces=nface, metas=nmeta, gaps=ngap,
                g_abs=(lw_ruin if t_ruin >= 0 else lw) / T * 100, t_ruin=t_ruin, flips=nflip, sflip=sflip * 100,
                flips_pre=flips_pre if t_ruin >= 0 else nflip, spent_pre=(spent_pre if t_ruin >= 0 else spent) * 100,
                over=over * 100, flip_offs=nfoff, lw_end=lw, lw_ruin=lw_ruin, lw_disc=lw_disc, t_disc=t_disc, g_after=((lw - lw_disc) / max(T - t_disc, 1) * 100) if t_disc >= 0 else None)


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 71
    rng = np.random.default_rng(seed)
    worlds = [draw_world(rng, KINDS[int(rng.integers(len(KINDS)))]) for _ in range(nw)]
    engines = ["nothing", "base", "all-in", "conductor", "orchestra"]
    res = {e: [run(e, w, seed * 100000 + i, T) for i, w in enumerate(worlds)] for e in engines}
    kinds = np.array([w["kind"] for w in worlds])
    print(f"worlds={nw}, periods={T}, seed={seed}; growth per period x100 "
          f"(capital and one work action per period; conductor = serial, one or the other)")
    print(f"{'engine':10s} {'median':>8s} {'share>0':>8s} {'worst 5%':>9s} {'ruin':>6s} {'cost %':>7s} "
          + " ".join(f"{k:>8s}" for k in KINDS))
    for e in engines:
        gg = np.array([o["g"] for o in res[e]])
        print(f"{e:10s} {np.median(gg):+8.4f} {np.mean(gg > 0):8.2f} {np.percentile(gg, 5):+9.4f} "
              f"{np.mean([o['ruin'] for o in res[e]]):6.3f} {np.median([o['spent'] for o in res[e]]):7.2f} "
              + " ".join(f"{np.median(gg[kinds == k]):+8.4f}" for k in KINDS))
    a = np.array([o["g"] for o in res["all-in"]]); c = np.array([o["g"] for o in res["orchestra"]])
    print(f"orchestra beats all-in in {np.mean(c > a + 1e-12):.2f} of worlds; "
          f"jobs per run (median) {np.median([o['modes'] for o in res['orchestra']]):.0f}")


if __name__ == "__main__":
    main()
