"""ALB finite-horizon attack planner. Inputs are readings, never world truth.

Compare staying, search, improving a line and replacing a spare line.
Only execute the first step. The proposed spend is an output, not a limit.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import ceil, erfc, expm1, log, log1p, sqrt
from statistics import NormalDist

from conductor import CS, CR, CF, IDLE

COST = {None: 0., "search": CS, "slide": CR, "flip": CF}
# Equal-probability quadrature for the observed quality of a new candidate.
Z = tuple(NormalDist().inv_cdf((i + .5) / 9) for i in range(9))


@dataclass(frozen=True)
class Plan:
    line: int
    fraction: float
    work: str | None
    target: int | None
    steps: int
    score: float

    @property
    def spend(self):
        return -expm1(self.steps * log1p(-COST[self.work]))


@lru_cache(None)
def wear(periods):
    return .01 * (1 + expm1(-periods/60.) / (-expm1(-1/60.) * periods))


@lru_cache(None)
def lengths(left):
    # Logarithmic planning mesh. Always include one and the entire useful horizon.
    return sorted({left - 1, *(1 << i for i in range((left - 1).bit_length()))})


def choose(edges, counts, prior, observations, sigma, left, wealth_log=0., goal=None):
    """Approximate expected log growth, or terminal target probability.

    The target is a gross multiple of starting capital. No drawdown, ruin,
    minimum move, spend ceiling, forced probe or cooldown enters the score.
    """
    if left < 1 or sigma <= 0 or (goal is not None and goal <= 0):
        raise ValueError("positive horizon, volatility and optional target required")
    i = max(range(len(edges)), key=edges.__getitem__)
    edge = edges[i]
    var = sigma ** 2
    idle = log1p(-IDLE)
    gap = None if goal is None else log(goal) - wealth_log

    def stake(mean, periods, need):
        # Quadratic log-growth approximation. For target mode maximize
        # the standardized terminal surplus, allowing a full stake.
        if need is None:
            return min(1., max(0., (mean - idle) / var))
        return min(1., sqrt(max(0., 2 * (need / periods - idle) / var)))

    def rate(mean, x):
        return idle + x * (mean - idle) - .5 * var * x * x

    def value(mu, variance):
        if gap is None:
            return mu
        if variance == 0:
            return float(mu >= gap)
        return .5 * erfc((gap - mu) / sqrt(2 * variance))

    x = stake(edge, left, gap)
    best = Plan(i, x, None, None, 0, value(left * rate(edge, x), left * var * x*x))
    if left == 1:
        return best

    search = observations["search"]
    hits = [v for v in search if v > -.5]
    p = (1 + len(hits)) / (2 + len(search))
    # Search and replacement have different distributions. Do not inflate
    # replacement variance twice or mistake measurement noise for new upside.
    def predict(sample, scale):
        centre = sum(sample) / len(sample)
        noise = .004**2
        between = max(0., sum((v-centre)**2 for v in sample) / len(sample) - noise)
        return centre, sqrt(scale**2 * between + noise / len(sample))

    search_dist = predict(hits if len(hits) >= 2 else list(prior) + hits, 1.)
    flips = observations["flip"]
    flip_dist = predict(flips, 1.) if len(flips) >= 2 else predict(list(prior) + hits, 2.)
    slides = observations["slide"]
    step = (sum(slides) + .002) / (len(slides) + 1)
    spare = min((j for j in range(len(edges)) if j != i), key=edges.__getitem__, default=None)

    for n in lengths(left):
        future = left - n
        def evaluate(kind, target, outcomes):
            nonlocal best
            fee = n * log1p(-COST[kind])
            # A short-lived opportunity can be exploited and then abandoned.
            # Stay with the current edge once the new advantage wears out.
            paths = []
            for quality, weight in outcomes:
                delta = quality - max(edge, idle)
                use = future if delta >= .01 else (
                    min(future, ceil(-60 * log1p(-delta / .01))) if delta > 0 else 0)
                improved = quality - wear(use) if use else edge
                paths.append((weight, use, improved))

            now = stake(edge, left, None if gap is None else gap - fee)
            # In a deadline race we may wait for preparation instead of
            # staking capital on a currently unfavourable line.
            for first in ((now, 0.) if goal is not None and now else (now,)):
                base = n * rate(edge, first) + fee
                need = None if gap is None else gap - base
                score = 0.
                for weight, use, improved in paths:
                    y = stake(improved, future, need)
                    z = stake(edge, future, need)
                    total = base + use * rate(improved, y) + (future - use) * rate(edge, z)
                    variance = var * (n * first**2 + use * y**2 + (future-use) * z**2)
                    score += weight * value(total, variance)
                if score > best.score + 1e-14:
                    best = Plan(i, first, kind, target, n, score)

        # Expected improvement from repeated preparation with diminishing returns.
        # Observations are normalised to the first attempt by the simulator.
        j = max(range(len(edges)), key=lambda k:
                edges[k] + step * .85**counts[k] * (1 - .85**n) / .15)
        improved = edges[j] + step * .85**counts[j] * (1 - .85**n) / .15
        if improved > edge:
            evaluate("slide", j, [(improved, 1.)])

        for kind, target, chance, (m, width) in (
            ("search", None, p, search_dist), ("flip", spare, 1., flip_dist)
        ):
            if kind == "flip" and spare is None:
                continue
            # Search keeps the best discovery. A flip overwrites the spare,
            # so only the final draw survives a sequence of replacements.
            if kind == "flip" and n > 1:
                continue
            cdf = (1 - chance)**n
            outcomes = [(edge, cdf)]
            for k, z in enumerate(Z, 1):
                nxt = (1 - chance + chance * k / len(Z))**n
                outcomes.append((max(edge, m + z * width), nxt - cdf))
                cdf = nxt
            evaluate(kind, target, outcomes)
    return best
