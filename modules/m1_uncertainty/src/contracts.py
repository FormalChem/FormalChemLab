"""Validate versioned sidecars and their cross-record relationships."""

import hashlib
import json
from fractions import Fraction
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

from .intervals import Interval, parse_rat

_SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schemas"
_NAMES = ("mechanism_ref", "parameter_interval", "observable_observation",
          "model_discrepancy_cert")
_VECTOR_FIELDS = ("initial_bound_d0", "trajectory_bound_dX", "input_bound_dU",
                  "lipschitz_Lx", "lipschitz_Lu")


@cache
def get_validator(schema: str) -> Draft202012Validator:
    if schema not in {f"{name}@1" for name in _NAMES}:
        raise ValueError(f"unknown schema: {schema!r}")
    path = _SCHEMA_DIR / f"{schema.split('@')[0]}.v1.schema.json"
    definition = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(definition)
    return Draft202012Validator(definition)


def canonical_json_sha256(obj) -> str:
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _ordered(record, lower, upper):
    if parse_rat(record[lower]) > parse_rat(record[upper]):
        raise ValueError(f"{lower} exceeds {upper}")


def _check_mechanism(record):
    graph = record["graph_sha256"]
    spec = record["spec_sha256"]
    prefix = record["module_prefix"]
    if record["source_type"] == "formalchemgen":
        if graph is None or spec is None or prefix != "M" + graph[:12]:
            raise ValueError("missing graph/spec digest or mismatched module prefix")
    elif record["equation_sha256"] is None or any(v is not None for v in (graph, spec, prefix)):
        raise ValueError("standalone mechanisms require only an equation digest")


def _check_observation(record):
    _ordered(record, "value_lower", "value_upper")
    factor = record["coverage_factor"]
    if record["bound_interpretation"] == "hard_bound":
        if factor is not None:
            raise ValueError("hard bounds require a null coverage factor")
    elif factor is None or Fraction(factor) <= 0:
        raise ValueError("statistical intervals require a positive coverage factor")


def _check_certificate(record):
    _ordered(record, "envelope_L", "envelope_H")
    if Fraction(record["delta_bound"]) < 0:
        raise ValueError("negative discrepancy")
    vector = record["delta_semantics"] == "vector_field_bound"
    for key in _VECTOR_FIELDS:
        if (record[key] is not None) != vector:
            raise ValueError(f"{key} must be present only for vector field bounds")
    if (not record["observation_ids"]) != (record["empirical_verdict"] == "not_evaluated"):
        raise ValueError("observation IDs and evaluation status disagree")


def validate_contract(record: dict) -> None:
    """Check one sidecar. Use validate_bundle for foreign keys and digests."""
    if not isinstance(record, dict) or not isinstance(record.get("schema"), str):
        raise ValueError("expected a sidecar with a schema discriminator")
    schema = record["schema"]
    try:
        get_validator(schema).validate(record)
    except ValidationError as exc:
        raise ValueError(f"{schema} {exc.json_path}: {exc.message}") from exc

    for key in ("operating_conditions", "domain"):
        for interval in record.get(key, {}).values():
            _ordered(interval, "lower", "upper")
    if schema == "mechanism_ref@1":
        _check_mechanism(record)
    elif schema == "parameter_interval@1":
        _ordered(record, "lower", "upper")
    elif schema == "observable_observation@1":
        _check_observation(record)
    else:
        _check_certificate(record)


def evaluate_empirical_verdict(envelope: Interval, observations: list[dict]) -> str:
    """For a common envelope, a disjoint hard bound takes precedence."""
    verdict = "consistent" if observations else "not_evaluated"
    for obs in observations:
        bracket = Interval(parse_rat(obs["value_lower"]), parse_rat(obs["value_upper"]))
        kind = obs["bound_interpretation"]
        if kind not in ("hard_bound", "standard_uncertainty", "expanded_uncertainty"):
            raise ValueError("unknown bound interpretation")
        if envelope.is_disjoint(bracket):
            if kind == "hard_bound":
                return "falsified_hard_bound"
            verdict = "inconsistent_at_coverage"
    return verdict


def validate_bundle(mechanism: dict, parameters: list[dict], observations: list[dict],
                    certificate: dict) -> None:
    """Validate the exact input lists (digest order matters) for one certificate."""
    groups = ([mechanism], parameters, observations, [certificate])
    for name, records in zip(_NAMES, groups, strict=True):
        for record in records:
            validate_contract(record)
            if record["schema"] != f"{name}@1":
                raise ValueError(f"expected {name}@1")
    for record in [*parameters, certificate]:
        if record["mechanism_ref_id"] != mechanism["mechanism_ref_id"]:
            raise ValueError("mechanism reference mismatch")
    if any(p["graph_sha256"] != mechanism["graph_sha256"] for p in parameters):
        raise ValueError("parameter graph digest mismatch")
    if len({p["parameter"] for p in parameters}) != len(parameters):
        raise ValueError("duplicate parameter")
    ids = [o["observation_id"] for o in observations]
    if len(set(ids)) != len(ids) or sorted(ids) != sorted(certificate["observation_ids"]):
        raise ValueError("observation IDs must identify exactly the supplied observations")
    if certificate["input_digests"] != {
        "mechanism_ref_sha256": canonical_json_sha256(mechanism),
        "parameter_intervals_sha256": canonical_json_sha256(parameters),
        "observations_sha256": canonical_json_sha256(observations),
    }:
        raise ValueError("certificate input digest mismatch")
    envelope = Interval(Fraction(certificate["envelope_L"]), Fraction(certificate["envelope_H"]))
    if certificate["empirical_verdict"] != evaluate_empirical_verdict(envelope, observations):
        raise ValueError("empirical verdict does not match observations")
