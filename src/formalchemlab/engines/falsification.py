"""Exact single-experiment design criteria and diagnostic statistical comparators."""

from collections.abc import Iterable, Mapping
from fractions import Fraction
from itertools import combinations

from math import exp, isfinite, log

from formalchemlab.contracts import validate_contract
from formalchemlab.core.intervals import Interval
from formalchemlab.core.rationals import canonical_rat, parse_rat
from formalchemlab.core.subdivision import subdivide_enclosure
from formalchemlab.core.transcendentals import ln_interval
from formalchemlab.engines.uncertainty import (
    evaluate_empirical_verdict, validate_bundle as _validate_m1_bundle, validate_m1_contract,
)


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
    array = list(map(float, values))
    if len(array) < 2 or (size is not None and len(array) != size):
        raise ValueError(f"{name} must have one entry per competing model")
    if not all(map(isfinite, array)):
        raise ValueError(f"nonfinite {name}")
    return array


def _predictions(means, pred_vars, obs_var):
    means = _vector(means, "means")
    pred_vars = _vector(pred_vars, "prediction variances", len(means))
    obs_var = float(obs_var)
    total = [v + obs_var for v in pred_vars]
    if obs_var < 0 or min(pred_vars) < 0 or min(total) <= 0 or not all(map(isfinite, total)):
        raise ValueError("variances must be nonnegative with finite positive totals")
    return means, total


def _probabilities(weights, size):
    p = _vector(weights, "weights", size)
    total = sum(p)
    if min(p) < 0 or total <= 0 or not isfinite(total):
        raise ValueError("weights must be nonnegative with finite positive sum")
    return [v / total for v in p]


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

    y, v = _predictions(means, pred_vars, obs_var)
    p = _probabilities(weights, len(y))
    observation = float(observation)
    if not isfinite(observation):
        raise ValueError("nonfinite observation")
    logits = [log(w) - 0.5 * (log(var) + (observation - mean)**2 / var)
              if w else -float("inf") for mean, var, w in zip(y, v, p)]
    peak = max(logits)
    if not isfinite(peak):
        raise ValueError("nonfinite posterior normalization")
    return _probabilities([exp(value - peak) for value in logits], len(p))


def buzzi_ferraris_forzatti_score(means, pred_vars, obs_var) -> float:
    y, v = _predictions(means, pred_vars, obs_var)
    return float(max(
        (y[i] - y[j]) ** 2 / (v[i] + v[j])
        for i, j in combinations(range(len(y)), 2)
    ))


def contrapositive_refutation(envelope: Interval, observation: Interval) -> bool:
    """Only strict separation refutes a forward enclosure with closed endpoints."""
    return envelope.is_disjoint(observation)


def separate_by_subdivision(eval_fn, box, observation, *, max_boxes=32, target_width=None):
    """Retain each leaf as evidence, since the hull may fill a gap."""
    hull, leaves = subdivide_enclosure(eval_fn, box, max_boxes, target_width)
    rejected = all(contrapositive_refutation(row["enclosure"], observation) for row in leaves)
    return dict(refuted=rejected, hull=hull, leaves=leaves)


def _conditions(values):
    return {name: dict(lower=canonical_rat(row["lower"]), upper=canonical_rat(row["upper"]),
                       unit=row["unit"]) for name, row in values.items()}


def build_falsification_oed(*, system_id, provenance_tier, candidate_ref_ids,
                            condition_domain, criterion, falsified_ref_ids=(),
                            witness_conditions=None, error_bound=None,
                            non_identifiability_witnesses=()):
    """Serialize only certified interval criteria, never floating-point diagnostics."""
    rejected = list(falsified_ref_ids)
    if len(set(rejected)) != len(rejected):
        raise ValueError("duplicate refutation")
    recommendation = dict(witness_conditions=_conditions(witness_conditions or {}))
    if error_bound is not None:
        if parse_rat(error_bound) < 0:
            raise ValueError("negative observation error")
        recommendation["error_bound"] = canonical_rat(error_bound)
    record = dict(schema="falsification_oed@2", system_id=system_id, provenance_tier=provenance_tier,
                  task_spec=dict(candidate_ref_ids=list(candidate_ref_ids), criterion=criterion,
                                 condition_domain=_conditions(condition_domain)),
                  verdict=dict(falsified_ref_ids=rejected), oed_recommendation=recommendation,
                  non_identifiability_witnesses=list(non_identifiability_witnesses),
                  lean_status="not_run", proof_decl_ref=None, lean_file_sha256=None)
    validate_contract(record)
    return record


def run_falsification_oed(envelopes, observation, designs, criterion):
    """Refute against one observed bracket, then rank a finite grid for survivors."""
    rejected = [key for key, value in envelopes.items() if contrapositive_refutation(value, observation)]
    active = [key for key, value in envelopes.items() if not value.is_disjoint(observation)]
    best = select_design(designs, criterion, active) if len(active) >= 2 else None
    return dict(falsified_ref_ids=rejected, surviving_ids=active, design=best)


_M2_TASK = "discrimination_task@1"
_M2_RESULT = "discrimination_result@1"


def validate_m2_contract(record: dict) -> None:
    """Validate one M1/M2 @1 sidecar including discrimination domain semantics."""
    validate_contract(record)
    schema = record["schema"]
    if schema not in (_M2_TASK, _M2_RESULT):
        validate_m1_contract(record)
        if schema == "model_discrepancy_cert@1" and record["delta_space"] == "log":
            if parse_rat(record["envelope_L"]) <= 0:
                raise ValueError("a multiplicative discrepancy requires a positive envelope")
        return
    candidates = set(record["candidate_ref_ids"])
    if len(candidates) != len(record["candidate_ref_ids"]):
        raise ValueError("candidate references must be unique")
    domain = record["condition_domain"]
    bounds = {key: Interval(entry["lower"], entry["upper"]) for key, entry in domain.items()}
    if schema == _M2_RESULT:
        if not candidates.issuperset(record["falsified_ref_ids"]):
            raise ValueError("falsified references must be candidates")
        for key, witness in record["witness_conditions"].items():
            if key not in domain or witness["unit"] != domain[key]["unit"]:
                raise ValueError(f"unknown witness variable or mismatched unit: {key}")
            if not bounds[key].contains(Interval(witness["lower"], witness["upper"])):
                raise ValueError(f"witness outside condition domain: {key}")


def validate_bundle(mechanism: dict, parameters: list[dict], observations: list[dict],
                    certificate: dict) -> None:
    """Check an M1/M2 discrepancy certificate bundle including positive log envelopes."""
    validate_m2_contract(certificate)
    _validate_m1_bundle(mechanism, parameters, observations, certificate)


def validate_discrimination_bundle(task: dict, result: dict, mechanisms: list[dict]) -> None:
    """Resolve candidate references and ensure the result describes the same task."""
    validate_m2_contract(task)
    validate_m2_contract(result)
    if task["schema"] != _M2_TASK or result["schema"] != _M2_RESULT:
        raise ValueError("expected a discrimination task and result")
    for key in ("candidate_ref_ids", "condition_domain", "criterion"):
        if task[key] != result[key]:
            raise ValueError(f"task and result differ in {key}")
    ids = set()
    for mechanism in mechanisms:
        validate_m2_contract(mechanism)
        if mechanism["schema"] != "mechanism_ref@1" or mechanism["mechanism_ref_id"] in ids:
            raise ValueError("expected distinct mechanism references")
        ids.add(mechanism["mechanism_ref_id"])
    if not ids.issuperset(task["candidate_ref_ids"]):
        raise ValueError("unresolved candidate reference")
