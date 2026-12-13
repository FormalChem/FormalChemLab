"""Exact single-experiment design criteria and diagnostic statistical comparators."""

from collections.abc import Iterable, Mapping
from fractions import Fraction
from itertools import combinations

from .m1_bridge import Interval, ln_interval, parse_rat


def interval_gap(a: Interval, b: Interval) -> Fraction:
    return max(Fraction(0), a.lo - b.hi, b.lo - a.hi)


def observation_half_diameter(y_lo: Fraction, y_hi: Fraction) -> Fraction:
    return Interval(y_lo, y_hi).width() / 2


def relative_log_half_diameter(r: Fraction) -> Fraction:
    """Upper bound on half the diameter of a relative bracket in log space."""
    r = parse_rat(r)
    if not 0 < r < 1:
        raise ValueError("relative uncertainty must lie strictly between zero and one")
    log_ratio, _ = ln_interval(Interval.point((1 + r) / (1 - r)))
    return log_ratio.hi / 2


def score_design(
    envelopes: Mapping[str, Interval],
    epsilon_obs: Fraction,
    cost: Fraction,
    criterion: str,
    surviving_ids: Iterable[str] | None = None,
) -> dict:
    """Score one design. Envelopes and observation diameter must share a space."""
    epsilon_obs, cost = parse_rat(epsilon_obs), parse_rat(cost)
    if epsilon_obs < 0 or cost <= 0:
        raise ValueError("require a nonnegative observation radius and positive cost")
    ids = sorted(envelopes if surviving_ids is None else surviving_ids)
    if len(ids) < 2 or len(set(ids)) != len(ids) or not set(ids) <= envelopes.keys():
        raise ValueError("require at least two distinct survivors with envelopes")
    gaps = {
        (i, j): interval_gap(envelopes[i], envelopes[j])
        for i, j in combinations(ids, 2)
    }
    diameter = 2 * epsilon_obs
    split = [pair for pair, gap in gaps.items() if gap > diameter]
    margin = max(gaps.values()) - diameter
    if criterion == "set_disjointness":
        score = Fraction(len(split))
    elif criterion == "max_interval_separation":
        score = margin
    elif criterion == "cost_weighted_separation":
        score = max(Fraction(0), margin) / cost
    else:
        raise ValueError(f"unknown discrimination criterion: {criterion!r}")
    return {
        "criterion": criterion,
        "score": score,
        "gap_matrix": gaps,
        "guaranteed_pairs": split,
        "max_margin": margin,
        "min_margin": min(gaps.values()) - diameter,
        "epsilon_obs": epsilon_obs,
        "cost": cost,
    }


def select_design(
    designs: Iterable[dict], criterion: str, surviving_ids: Iterable[str] | None = None
) -> dict:
    """Select from ordered rows with u, o, envelopes, epsilon_obs and cost.

    Keep the same competing pairs across the grid. Input order resolves exact
    ties after the prescribed margin and cost tie breaks for set disjointness.
    An empty guaranteed_pairs list conveys that no split is certified.
    """
    active = None if surviving_ids is None else tuple(surviving_ids)
    best = None
    for row in designs:
        envelopes = row["envelopes"]
        if active is None:
            active = tuple(envelopes)
        if surviving_ids is None and envelopes.keys() != set(active):
            raise ValueError("designs have different candidate sets")
        result = score_design(envelopes, row["epsilon_obs"], row["cost"], criterion, active)
        rank = (result["score"],)
        if criterion == "set_disjointness":
            rank += (result["max_margin"], -result["cost"])
        if best is None or rank > best_rank:
            best_rank = rank
            best = {"witness": (row["u"], row["o"]), **result}
    if best is None:
        raise ValueError("the design grid is empty")
    return best


# The following scalar-response diagnostics accept arrays in the same model order.
# Floating-point results never enter interval bounds or guaranteed split decisions.
def _vector(values, name, size=None):
    import numpy as np

    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or len(array) < 2 or (size is not None and len(array) != size):
        raise ValueError(f"{name} must have one entry per competing model")
    if not np.isfinite(array).all():
        raise ValueError(f"nonfinite {name}")
    return array


def _predictions(means, pred_vars, obs_var):
    import numpy as np

    means = _vector(means, "means")
    pred_vars = _vector(pred_vars, "prediction variances", len(means))
    obs_var = float(obs_var)
    total = pred_vars + obs_var
    if obs_var < 0 or (pred_vars < 0).any() or (total <= 0).any() or not np.isfinite(total).all():
        raise ValueError("variances must be nonnegative with finite positive totals")
    return means, total


def _probabilities(weights, size):
    import numpy as np

    p = _vector(weights, "weights", size)
    if (p < 0).any() or p.sum() <= 0 or not np.isfinite(p.sum()):
        raise ValueError("weights must be nonnegative with finite positive sum")
    return p / p.sum()


def hunter_reiner_score(means) -> float:
    y = _vector(means, "means")
    return float(sum((a - b) ** 2 for a, b in combinations(y, 2)))


def box_hill_score(means, pred_vars, obs_var, weights) -> float:
    y, v = _predictions(means, pred_vars, obs_var)
    p = _probabilities(weights, len(y))
    return float(0.5 * sum(
        p[i] * p[j] * (
            (v[i] - v[j]) ** 2 / (v[i] * v[j])
            + (y[i] - y[j]) ** 2 * (1 / v[i] + 1 / v[j])
        )
        for i, j in combinations(range(len(y)), 2)
    ))


def bayesian_weight_update(means, pred_vars, obs_var, weights, observation):
    """Return posterior model probabilities under scalar Gaussian predictions."""
    import numpy as np
    from scipy.special import softmax

    y, v = _predictions(means, pred_vars, obs_var)
    p = _probabilities(weights, len(y))
    observation = float(observation)
    if not np.isfinite(observation):
        raise ValueError("nonfinite observation")
    log_prior = np.log(p, out=np.full_like(p, -np.inf), where=p > 0)
    log_likelihood = -0.5 * (np.log(v) + (observation - y) ** 2 / v)
    return softmax(log_prior + log_likelihood)


def buzzi_ferraris_forzatti_score(means, pred_vars, obs_var) -> float:
    y, v = _predictions(means, pred_vars, obs_var)
    return float(max(
        (y[i] - y[j]) ** 2 / (v[i] + v[j])
        for i, j in combinations(range(len(y)), 2)
    ))
