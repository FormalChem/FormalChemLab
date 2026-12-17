"""JSON interchange only. No dependency on the candidate generator."""

import json
import re
from copy import deepcopy
from itertools import product

from ..assumptions import AssumptionLedger
from ..contracts import sha256_anchor, validate_contract
from ..contracts.registry import validate_incompatibility_evidence, validate_material_ids
from ..core import canonical_rat, parse_rat


def read_assumption_ledger(payload):
    return AssumptionLedger(json.loads(payload))


def emit_assumption_ledger(ledger):
    return json.dumps(ledger.record, sort_keys=True, allow_nan=False)


def _check(packet, ledger, linked):
    ledger.check_candidate(packet)
    events = {}
    for record in linked:
        validate_contract(record, system_id=packet["system_id"])
        if record["schema"] not in ("experiment_observation@2", "discrepancy_cert@2", "fallback_event@2"):
            raise ValueError("unexpected evidence type")
        if record["schema"] == "fallback_event@2":
            events[record["event_id"]] = sha256_anchor(record)
    for event in packet.get("runtime_breach_events", []):
        if event["system_id"] != packet["system_id"] or events.get(event["event_id"]) != event["sha256"]:
            raise ValueError("unresolved runtime breach")


def read_candidate_mechanisms(payload, ledger, linked=()):
    packet = json.loads(payload)
    _check(packet, ledger, linked)
    if not isinstance(packet.get("mechanisms"), list) or not packet["mechanisms"]:
        raise ValueError("missing candidate mechanisms")
    return packet["mechanisms"]


def read_discovery_feedback(payload, ledger, linked=()):
    packet = json.loads(payload)
    validate_contract(packet)
    if packet["schema"] != "discovery_feedback@2":
        raise ValueError("expected discovery feedback")
    _check(packet, ledger, linked)
    return packet


def emit_discovery_feedback(packet, ledger, linked=()):
    payload = json.dumps(packet, sort_keys=True, allow_nan=False)
    read_discovery_feedback(payload, ledger, linked)
    return payload


_UNRESOLVED = ("default_fallbacks", "dropped_declarations", "unmodeled_gaps")
_REVIEW = "candidate_for_lab_protocol_review"
_LEAN_KEYWORDS = frozenset("by let fun forall in if then else match with do have show from return "
                           "theorem lemma def axiom opaque sorry sorryAx admit macro elab syntax".split())
_REF_FIELDS = {
    "schema", "system_ref_id", "system_sha256", "spec_sha256", "domain_tag", "name",
    "module_prefix", "required_theorems", "screen_status", "cert_status", "producer_version",
    "material_ids", "compartments", "barrier_requirements", "assumption_discharge", "claim_scope",
}


def _unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate system reference field")
    return obj


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _strings(values):
    return isinstance(values, list) and all(map(_text, values))


def _rational_text(value):
    return isinstance(value, str) and re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", value)


def _check_barrier(row):
    if (not isinstance(row, dict) or row.keys() != {"constraint_id", "terms", "rhs"}
            or not _text(row["constraint_id"]) or not _rational_text(row["rhs"])
            or not isinstance(row["terms"], list)):
        raise ValueError("invalid barrier requirement")
    seen = set()
    for term in row["terms"]:
        if (not isinstance(term, list) or len(term) != 2 or not _text(term[0])
                or term[0] in seen or not _rational_text(term[1])):
            raise ValueError("invalid barrier term")
        seen.add(term[0])


def read_system_ref_v2(payload):
    """Read the extended Gen v1.2 record without changing its rational tokens."""
    ref = (json.loads(payload, object_pairs_hook=_unique_object)
           if isinstance(payload, (str, bytes, bytearray)) else deepcopy(payload))
    if not isinstance(ref, dict) or ref.keys() != _REF_FIELDS or ref["schema"] != "system_ref@2":
        raise ValueError("expected an extended system_ref@2")
    for key in ("system_sha256", "spec_sha256"):
        if not _text(ref[key]) or not re.fullmatch(r"[0-9a-f]{64}", ref[key]):
            raise ValueError(f"invalid {key}")
    if ref["system_ref_id"] != "fcg:" + ref["system_sha256"]:
        raise ValueError("system reference digest mismatch")
    if (not all(_text(ref[k]) for k in ("name", "domain_tag", "screen_status", "cert_status",
                                         "producer_version", "module_prefix"))
            or not re.fullmatch(r"[a-z][a-z0-9_.-]*", ref["domain_tag"])
            or not _strings(ref["required_theorems"])):
        raise ValueError("invalid system reference metadata")
    for name in (ref["module_prefix"], *ref["required_theorems"]):
        if (not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name) or name in _LEAN_KEYWORDS
                or name.startswith(("Lean", "Mathlib", "Init", "Std"))):
            raise ValueError("invalid declaration identifier")
    validate_material_ids(ref["material_ids"], minimum=0)
    if ref["material_ids"] != sorted(ref["material_ids"]):
        raise ValueError("expected sorted material IDs")
    if not _strings(ref["compartments"]) or ref["compartments"] != sorted(set(ref["compartments"])):
        raise ValueError("invalid compartments")
    if not isinstance(ref["barrier_requirements"], list):
        raise ValueError("expected a list of barrier requirements")
    for row in ref["barrier_requirements"]:
        _check_barrier(row)
    discharge = ref["assumption_discharge"]
    if (not isinstance(discharge, dict)
            or discharge.keys() != {"lean_assumptions", "literature_conditions", *_UNRESOLVED}
            or not all(map(_strings, discharge.values()))):
        raise ValueError("invalid assumption discharge")
    eligible = ref["cert_status"] == "certificate_verified" and not any(discharge[k] for k in _UNRESOLVED)
    if ref["claim_scope"] != (_REVIEW if eligible else "partial_model_only"):
        raise ValueError("claim scope disagrees with certificate or assumption discharge")
    return ref


def canonical_pair_id(mat_a, mat_b):
    validate_material_ids([mat_a, mat_b])
    return "::".join(sorted((mat_a, mat_b)))


def _pressure_limit(row):
    """Recognize a scaled pressure difference in bar, never an arbitrary affine bound."""
    terms = row["terms"]
    if len(terms) != 2:
        return None
    (a, x), (b, y) = terms
    scale = parse_rat(x)
    if not scale or scale != -parse_rat(y):
        return None
    names = {name.rsplit(".", 1)[-1].lower() for name in (a, b)}
    if names not in ({"p_gas", "p_liq"}, {"p_gas_bar", "p_liq_bar"}):
        return None
    return parse_rat(row["rhs"]) / abs(scale)


def _thermal_drive_limit(row):
    """Recognize scaled reactor-to-coolant temperature differences in kelvin."""
    terms = row["terms"]
    if len(terms) != 2:
        return None
    (a, x), (b, y) = terms
    scale = parse_rat(x)
    if not scale or scale != -parse_rat(y):
        return None
    names = {name.rsplit(".", 1)[-1].lower() for name in (a, b)}
    if names not in ({"t_k", "t_cool_k"}, {"t", "t_cool"}):
        return None
    return parse_rat(row["rhs"]) / abs(scale)


def _barrier_gaps(requirements, *, max_dp_bar=None, max_thermal_drive_K=None):
    gaps = []
    for row in requirements:
        if (required := _pressure_limit(row)) is not None:
            if max_dp_bar is None or parse_rat(max_dp_bar) > required:
                gaps.append(dict(constraint_id=row["constraint_id"], required_max_dp_bar=canonical_rat(required),
                                 max_transmembrane_dp_bar=max_dp_bar,
                                 reason="missing_pressure_limit" if max_dp_bar is None else "pressure_limit_exceeded"))
        elif (required := _thermal_drive_limit(row)) is not None:
            if max_thermal_drive_K is None or parse_rat(max_thermal_drive_K) > required:
                gaps.append(dict(constraint_id=row["constraint_id"], required_max_thermal_drive_K=canonical_rat(required),
                                 max_thermal_drive_K=max_thermal_drive_K,
                                 reason="missing_thermal_drive_limit" if max_thermal_drive_K is None
                                 else "thermal_drive_limit_exceeded"))
        else:
            gaps.append(dict(constraint_id=row["constraint_id"], reason="unsupported_barrier"))
    return gaps


def _pair_evidence(feeds, solids, unmatched, cache):
    if not isinstance(cache, dict):
        raise ValueError("expected evidence cache keyed by pair_id")
    # Gen's unclassified IDs may play either role. Include new-new contacts as well.
    pairs = {canonical_pair_id(a, b) for a, b in product(feeds | unmatched, solids | unmatched)
             if a != b}
    rows = []
    for pair_id in sorted(pairs):
        if pair_id in cache:
            row = deepcopy(cache[pair_id])
            if not isinstance(row, dict) or row.get("pair_id") != pair_id:
                raise ValueError("cache key and pair_id disagree")
        else:
            row = dict(pair_id=pair_id, materials=pair_id.split("::"), status="not_checked",
                       conditions={}, evidence_ref=None)
        rows.append(row)
    validate_incompatibility_evidence(rows)
    return rows


def reconcile_system_ref_with_protocol(system_ref, ag_contract, *, ledger=None, evidence_cache=None):
    """Check eligibility for protocol review only.

    A cached falsification warrants review of its conditions before proceeding.
    Evidence gaps and unchecked pairs stay visible without asserting compatibility.
    """
    ref = read_system_ref_v2(system_ref)
    validate_contract(ag_contract)
    if ag_contract["schema"] != "protocol_ag_contract@2":
        raise ValueError("expected protocol_ag_contract@2")
    candidate = dict(system_id=ag_contract["system_id"], candidate_id=ref["system_ref_id"],
                     candidate_revision=ref["system_sha256"])
    if ledger is not None:
        if isinstance(ledger, dict):
            ledger = AssumptionLedger(ledger)
        if not isinstance(ledger, AssumptionLedger):
            raise ValueError("expected an assumption ledger")
        candidate["assumption_ledger_ref"] = ledger.reference
        ledger.check_candidate(candidate)
    fixed = ag_contract["operating_setpoints"]
    feeds = set(fixed.get("feed_material_ids", []))
    electrodes = set(fixed.get("electrode_material_ids", []))
    catalysts = set(fixed.get("catalyst_material_ids", []))
    solids = electrodes | catalysts
    unmatched = set(ref["material_ids"]) - feeds - solids
    mismatches = {}
    if not ref["material_ids"]:
        mismatches["undeclared_system_materials"] = True
    if not feeds:
        mismatches["undeclared_protocol_materials"] = True
    if unmatched:
        mismatches["unmatched_system_materials"] = sorted(unmatched)
    discharge = ref["assumption_discharge"]
    unresolved = {k: discharge[k] for k in _UNRESOLVED if discharge[k]}
    envelope = ag_contract["operating_envelope"]
    gaps = _barrier_gaps(ref["barrier_requirements"], max_dp_bar=envelope.get("max_transmembrane_dp_bar"),
                         max_thermal_drive_K=envelope.get("max_thermal_drive_K"))
    evidence = _pair_evidence(feeds, solids, unmatched, {} if evidence_cache is None else evidence_cache)
    blocked = any(row["status"] == "falsified_at_conditions" for row in evidence)
    admissible = ref["claim_scope"] == _REVIEW and not (unresolved or mismatches or gaps or blocked)
    return dict(candidate, system_ref_id=ref["system_ref_id"], contract_id=ag_contract["contract_id"],
                claim_scope=ref["claim_scope"], protocol_admissible=admissible,
                unresolved_assumptions=unresolved, material_mismatches=mismatches,
                barrier_gaps=gaps, incompatibility_evidence=evidence)
