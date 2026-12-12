"""Draft 2020-12 sidecar validation and cross-record guardrail rules."""

import json
from fractions import Fraction
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

from .rational_linalg import obj_to_rat

_ROOT = Path(__file__).resolve().parents[1]
_SPEC = "guardrail_spec@1"
_CERT = "guardrail_cert@1"
_M0 = {
    "mechanism_ref@1": "m1_uncertainty",
    "parameter_interval@1": "m1_uncertainty",
    "observable_observation@1": "m1_uncertainty",
    "model_discrepancy_cert@1": "m1_uncertainty",
    "discrimination_task@1": "m2_falsification_oed",
    "discrimination_result@1": "m2_falsification_oed",
}
_STOICH = "stoichiometry_charge"
_RIGID = "mlip_rigid_body_momentum"
_PATH = "mlip_path_work_conservatism"
_MODES = {
    _STOICH: {"exact_integer"},
    "barrier_enthalpy_cone": {"affine_only", "nonnegative_cone"},
    "wegscheider_hess_cycle": {"unweighted_l2", "weighted_inverse_variance"},
    _RIGID: {"rigid_body_l2"},
    _PATH: {"calibrated_quadrature_bound"},
}
_WITNESS = {
    "pass": "pass_zero_residual",
    "repaired_certified": "kkt_projection",
    "rejected_hard_invariant": "violation_witness",
    "rejected_non_conservative": "violation_witness",
}


@cache
def get_validator(schema: str) -> Draft202012Validator:
    if schema in (_SPEC, _CERT):
        module = _ROOT
    elif schema in _M0:
        module = _ROOT.parent / _M0[schema]
    else:
        raise ValueError(f"unknown schema: {schema!r}")
    path = module / "schemas" / f"{schema.split('@')[0]}.v1.schema.json"
    definition = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(definition)
    return Draft202012Validator(definition)


def _validate(schema, record):
    try:
        get_validator(schema).validate(record)
    except ValidationError as exc:
        raise ValueError(f"{schema} {exc.json_path}: {exc.message}") from exc


def validate_m0_record(schema_name, payload):
    """Use the original M0 string-rational schemas without coercion."""
    if schema_name not in _M0:
        raise ValueError("expected a versioned M0 schema name")
    _validate(schema_name, payload)


def _check_extension(entries):
    # Draft 2020-12 also accepts integral floats as integers. Require JSON ints.
    for entry in entries.values():
        for value in entry if isinstance(entry, list) else [entry]:
            if isinstance(value, dict):
                obj_to_rat(value)
            elif type(value) not in (int, str):
                raise ValueError("expected an exact sidecar number or string")


def _nonnegative(obj):
    if obj is None:
        return None
    q = obj_to_rat(obj)
    if q < 0:
        raise ValueError("negative tolerance or squared norm")
    return q


def validate_spec(spec, mechanism_ref=None):
    """Supply the M0 anchor for external source-type and graph checks."""
    _validate(_SPEC, spec)
    _check_extension(spec["domain_parameters"])
    cls = spec["invariant_class"]
    mol, mech = spec["molecule_id"], spec["mechanism_ref_id"]
    graph = spec["graph_sha256"]
    if cls in (_RIGID, _PATH):
        if mol is None:
            raise ValueError("MLIP classes require a molecule")
    elif mech is None or mol is not None:
        raise ValueError("reaction classes require only a mechanism anchor")
    if mech is None and graph is not None:
        raise ValueError("a graph requires a mechanism anchor")
    source = spec["domain_parameters"].get("source_type")
    if mechanism_ref is not None:
        validate_m0_record("mechanism_ref@1", mechanism_ref)
        if mech != mechanism_ref["mechanism_ref_id"] or graph != mechanism_ref["graph_sha256"]:
            raise ValueError("M0 mechanism reference or graph mismatch")
        if source is not None and source != mechanism_ref["source_type"]:
            raise ValueError("conflicting source types")
        source = mechanism_ref["source_type"]
    if source == "formalchemgen" and graph is None:
        raise ValueError("FormalChemGen requires a graph")
    if source in ("standalone_literature", "md") and graph is not None:
        raise ValueError("standalone anchors have no graph")
    if spec["epistemic_mode"] not in _MODES[cls]:
        raise ValueError("mode does not match invariant class")
    policy = "filter_only" if cls in (_STOICH, _PATH) else "certified_projection"
    if spec["repair_policy"] != policy:
        raise ValueError("repair policy does not match invariant class")
    tol = spec["tolerances"]
    residual = _nonnegative(tol["residual_sq_tolerance"])
    quad = _nonnegative(tol["quadrature_tolerance"])
    curl = _nonnegative(tol["curl_ratio_sq_tolerance"])
    if cls == _PATH:
        if quad is None or curl is None or curl > 1 or residual != quad**2:
            raise ValueError("invalid quadrature, residual or curl tolerance")
    elif quad is not None or curl is not None:
        raise ValueError("quadrature and curl tolerances require a path")


def _curl_ratio(witnesses, int_witnesses):
    """Validate curl witness presence against jacobian_measured and recompute lambda squared."""
    measured = int_witnesses.get("jacobian_measured")
    if measured not in (0, 1):
        raise ValueError("path certificates require integer_witnesses.jacobian_measured in {0, 1}")
    curl_keys = ("jacobian_anti_norm_sq", "jacobian_norm_sq", "lambda_sq")
    if measured == 0:
        if any(k in witnesses for k in curl_keys) or "curl_ok" in int_witnesses:
            raise ValueError("unmeasured Jacobian must not emit curl ratio or norm witnesses")
        return None
    anti = _nonnegative(witnesses.get("jacobian_anti_norm_sq"))
    total = _nonnegative(witnesses.get("jacobian_norm_sq"))
    if anti is None or total is None or total == 0 or anti > total:
        raise ValueError("missing, zero-denominator, or inconsistent squared Jacobian norms")
    ratio = anti / total
    if "lambda_sq" in witnesses and obj_to_rat(witnesses["lambda_sq"]) != ratio:
        raise ValueError("incorrect squared curl ratio")
    return ratio


def _check_cert(cert, spec):
    _validate(_CERT, cert)
    cls, verdict = cert["invariant_class"], cert["verdict"]
    if spec is not None and (spec["spec_id"] != cert["spec_id"] or spec["invariant_class"] != cls):
        raise ValueError("certificate and specification disagree")
    if cert["lean_status"] == "verified" and cert["lean_theorem_name"] is None:
        raise ValueError("verified status requires a theorem name")
    payload = cert["witness_payload"]
    _check_extension(payload["rational_witnesses"])
    _check_extension(payload["integer_witnesses"])
    if payload["witness_kind"] != _WITNESS[verdict]:
        raise ValueError("verdict and witness kind disagree")
    if payload["integer_witnesses"].get("synthetic_closing_leg") == 1 and cert["provenance_tier"] == "real_ab_initio_md":
        raise ValueError("synthetic closing leg cannot carry provenance_tier real_ab_initio_md")
    raw = _nonnegative(cert["raw_residual_sq"])
    projected = _nonnegative(cert["projected_residual_sq"])
    displacement = _nonnegative(cert["projection_displacement_sq"])
    if cls == _STOICH and raw.denominator != 1:
        raise ValueError("stoichiometric residual must be integral")
    ratio = None
    if cls == _PATH:
        ratio = _curl_ratio(payload["rational_witnesses"], payload["integer_witnesses"])
        if verdict not in ("pass", "rejected_non_conservative"):
            raise ValueError("path work is filter only")
    elif verdict == "rejected_non_conservative":
        raise ValueError("non-conservative rejection requires a path")
    if verdict == "pass":
        if projected != raw or displacement is not None:
            raise ValueError("pass must preserve the raw residual without projection")
    elif verdict == "repaired_certified":
        if cls in (_STOICH, _PATH) or projected != 0 or displacement is None:
            raise ValueError("invalid projection certificate")
    elif projected is not None or displacement is not None:
        raise ValueError("rejection must not report a projection")
    if spec is not None:
        tol = spec["tolerances"]
        within = raw <= obj_to_rat(tol["residual_sq_tolerance"])
        if cls == _PATH:
            if ratio is not None:
                within = within and ratio <= obj_to_rat(tol["curl_ratio_sq_tolerance"])
            if within != (verdict == "pass"):
                raise ValueError("path verdict disagrees with work or curl bound")
        elif verdict == "pass" and not within:
            raise ValueError("raw residual exceeds pass tolerance")


def validate_cert(cert, spec):
    """Validate one certificate and its specification, including both bounds."""
    validate_spec(spec)
    _check_cert(cert, spec)


def validate_contract(record):
    """Check one sidecar locally. Use validate_run_bundle for foreign keys."""
    if not isinstance(record, dict):
        raise ValueError("expected a sidecar object")
    if record.get("schema") == _SPEC:
        validate_spec(record)
    elif record.get("schema") == _CERT:
        _check_cert(record, None)
    else:
        raise ValueError("expected a guardrail sidecar")


def validate_run_bundle(specs, certs, mechanism_refs=None):
    """Resolve every certificate and optionally require matching M0 mechanisms."""
    refs = {}
    if mechanism_refs is not None:
        for ref in mechanism_refs:
            validate_m0_record("mechanism_ref@1", ref)
            key = ref["mechanism_ref_id"]
            if key in refs:
                raise ValueError("duplicate mechanism reference")
            refs[key] = ref
    by_id = {}
    for spec in specs:
        validate_spec(spec)
        key = spec["spec_id"]
        if key in by_id:
            raise ValueError("duplicate spec_id")
        mech = spec["mechanism_ref_id"]
        if mechanism_refs is not None and mech is not None:
            if mech not in refs:
                raise ValueError("unknown mechanism reference")
            validate_spec(spec, refs[mech])
        by_id[key] = spec
    for cert in certs:
        key = cert.get("spec_id") if isinstance(cert, dict) else None
        if not isinstance(key, str) or key not in by_id:
            raise ValueError("unknown spec_id")
        _check_cert(cert, by_id[key])
