"""Exact, stateless decisions shared by dispatch and intake. No engine dependencies."""

import re
from fractions import Fraction
from itertools import combinations

from ..core import RatInterval, canonical_rat, parse_rat


def validate_material_ids(ids, *, minimum=1):
    if (not isinstance(ids, list) or len(ids) < minimum
            or any(not isinstance(s, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", s)
                   for s in ids) or len(set(ids)) != len(ids)):
        raise ValueError("expected distinct canonical material IDs")


def to_v2_provenance(tier):
    """Translate the measured intake tier only. Other sources need their own admission policy."""
    if tier != "lab_measured":
        raise ValueError("expected lab_measured")
    return "wet_lab"


def convert_unit(value, from_unit, to_unit, *, electrode_area_cm2=None):
    """Return a Fraction. Voltage reference changes require a separate physical model."""
    value = parse_rat(value)
    if from_unit == to_unit:
        return value
    if from_unit in ("A/cm^2", "A/cm2") and to_unit == "mA":
        if electrode_area_cm2 is None or parse_rat(electrode_area_cm2) <= 0:
            raise ValueError("positive electrode area required")
        return value * parse_rat(electrode_area_cm2) * 1000
    for source, target, scale, offset in (
        ("K", "C", 1, Fraction(-5463, 20)), ("V", "mV", 1000, 0),
        ("A", "mA", 1000, 0), ("bar", "Pa", 100000, 0), ("min", "s", 60, 0),
    ):
        if (from_unit, to_unit) == (source, target):
            return value * scale + offset
        if (from_unit, to_unit) == (target, source):
            return (value - offset) / scale
    raise ValueError("unsupported unit conversion")


def effective_separation(predictions, errors, scales):
    """D(e) for a sequence of {observable: RatInterval} at one evaluated point."""
    if len(predictions) < 2 or not scales or scales.keys() != errors.keys():
        raise ValueError("incomplete separation inputs")
    scales = {q: parse_rat(s) for q, s in scales.items()}
    errors = {q: parse_rat(e) for q, e in errors.items()}
    if min(scales.values()) <= 0 or min(errors.values()) < 0:
        raise ValueError("invalid observable scale or error")
    if any(not isinstance(row.get(q), RatInterval) for row in predictions for q in scales):
        raise ValueError("missing observable envelope")

    def gap(a, b, q):
        return max(Fraction(), max(a.lo - b.hi, b.lo - a.hi) - 2 * errors[q]) / scales[q]

    return min(max(gap(a[q], b[q], q) for q in scales) for a, b in combinations(predictions, 2))


def discriminability_check(before, after, policy):
    """Classify two independently evaluated separations. None denotes missing evidence."""
    threshold = parse_rat(policy["min_retention_ratio"])
    scales = policy["observable_scales"]
    if not 0 < threshold <= 1 or not scales or any(parse_rat(s) <= 0 for s in scales.values()):
        raise ValueError("invalid discriminability policy")
    required = policy["require_positive_discriminability"]
    before = None if before is None else parse_rat(before)
    after = None if after is None else parse_rat(after)
    if any(d is not None and d < 0 for d in (before, after)):
        raise ValueError("negative separation")
    ratio = subcode = None
    status = "retained"
    if before is None or after is None:
        status = "not_evaluated"
        if required:
            subcode = "discriminability_not_evaluated"
    elif not before:
        status = "not_established"
        if required:
            subcode = "discriminability_not_established"
    else:
        ratio = after / before
        if not after:
            subcode = "discriminability_zero_after_projection"
        elif ratio < threshold:
            subcode = "discriminability_below_threshold"
    return dict(status="blocked" if subcode else status, subcode=subcode,
                D_before=None if before is None else canonical_rat(before),
                D_after=None if after is None else canonical_rat(after),
                separation_retention_ratio=None if ratio is None else canonical_rat(ratio))


def barrier_gaps(requirements, *, max_dp_bar=None, max_thermal_drive_K=None):
    """Recognize only scaled gas/liquid pressure or reactor/coolant temperature differences."""
    gaps = []
    for row in requirements:
        terms = row["terms"]
        names = tuple(name.rsplit(".", 1)[-1].lower() for name, _ in terms)
        scale = parse_rat(terms[0][1]) if len(terms) == 2 else None
        rhs = parse_rat(row["rhs"])
        if scale is None or scale <= 0 or rhs < 0 or scale != -parse_rat(terms[1][1]):
            names = ()
        if names in (("p_gas", "p_liq"), ("p_gas_bar", "p_liq_bar")):
            limit, key, kind, required = max_dp_bar, "max_transmembrane_dp_bar", "pressure", "required_max_dp_bar"
        elif names in (("t_k", "t_cool_k"), ("t", "t_cool")):
            limit, key, kind = max_thermal_drive_K, "max_thermal_drive_K", "thermal_drive"
            required = "required_max_thermal_drive_K"
        else:
            gaps.append(dict(constraint_id=row["constraint_id"], reason="unsupported_barrier"))
            continue
        bound = rhs / scale
        if limit is None or not 0 <= parse_rat(limit) <= bound:
            reason = f"missing_{kind}_limit" if limit is None else f"{kind}_limit_exceeded"
            gaps.append(dict(constraint_id=row["constraint_id"], reason=reason,
                             **{key: limit, required: canonical_rat(bound)}))
    return gaps


def _covers(window, conditions):
    if not conditions or window.keys() != conditions.keys():
        return False
    for key, current in conditions.items():
        bound = window[key]
        if isinstance(current, str):
            if current != bound:
                return False
        elif (not isinstance(bound, dict) or current["unit"] != bound["unit"]
              or not parse_rat(bound["lower"]) <= parse_rat(current["lower"])
              <= parse_rat(current["upper"]) <= parse_rat(bound["upper"])):
            return False
    return True


def unresolved_pairs(contact_pairs, conditions, attestations, incompatibility_evidence=()):
    """Return uncovered pair IDs. Negative evidence for these conditions takes precedence.

    Callers supply validated attestations and the applicable negative evidence.
    An allowlist alone never discharges a pair.
    """
    negative = {row["pair_id"] for row in incompatibility_evidence
                if row["status"] == "falsified_at_conditions"}
    covered = {row["pair_id"] for row in attestations
               if row["status"] == "compatible_under_conditions"
               and row["pair_id"] == "::".join(sorted(row["materials"]))
               and _covers(row["conditions_window"], conditions)}
    return sorted(set(contact_pairs) - (covered - negative))
