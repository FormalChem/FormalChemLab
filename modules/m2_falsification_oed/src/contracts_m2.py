"""Draft 2020-12 sidecars and cross-record checks for mechanism discrimination."""

import json
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

from .m1_bridge import Interval, contracts, parse_rat

_SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schemas"
_TASK = "discrimination_task@1"
_RESULT = "discrimination_result@1"
_SCHEMAS = {
    "mechanism_ref@1", "parameter_interval@1", "observable_observation@1",
    "model_discrepancy_cert@1", _TASK, _RESULT,
}


@cache
def get_validator(schema: str) -> Draft202012Validator:
    if schema not in _SCHEMAS:
        raise ValueError(f"unknown schema: {schema!r}")
    path = _SCHEMA_DIR / f"{schema.split('@')[0]}.v1.schema.json"
    definition = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(definition)
    return Draft202012Validator(definition)


def _interval(entry: dict) -> Interval:
    return Interval(entry["lower"], entry["upper"])


def validate_contract(record: dict) -> None:
    """Validate a single record. Foreign keys require the corresponding bundle."""
    if not isinstance(record, dict) or not isinstance(record.get("schema"), str):
        raise ValueError("expected a sidecar with a schema discriminator")
    schema = record["schema"]
    try:
        get_validator(schema).validate(record)
    except ValidationError as exc:
        raise ValueError(f"{schema} {exc.json_path}: {exc.message}") from exc

    if schema not in (_TASK, _RESULT):
        contracts.validate_contract(record)
        if schema == "model_discrepancy_cert@1" and record["delta_space"] == "log":
            if parse_rat(record["envelope_L"]) <= 0:
                raise ValueError("a multiplicative discrepancy requires a positive envelope")
        return

    candidates = set(record["candidate_ref_ids"])
    if len(candidates) != len(record["candidate_ref_ids"]):
        raise ValueError("candidate references must be unique")
    domain = record["condition_domain"]
    bounds = {key: _interval(entry) for key, entry in domain.items()}
    if schema == _RESULT:
        if not candidates.issuperset(record["falsified_ref_ids"]):
            raise ValueError("falsified references must be candidates")
        for key, witness in record["witness_conditions"].items():
            if key not in domain or witness["unit"] != domain[key]["unit"]:
                raise ValueError(f"unknown witness variable or mismatched unit: {key}")
            if not bounds[key].contains(_interval(witness)):
                raise ValueError(f"witness outside condition domain: {key}")


def validate_bundle(mechanism: dict, parameters: list[dict], observations: list[dict],
                    certificate: dict) -> None:
    """Check an M1 certificate, including input references, digests and verdict."""
    validate_contract(certificate)
    contracts.validate_bundle(mechanism, parameters, observations, certificate)


def validate_discrimination_bundle(task: dict, result: dict, mechanisms: list[dict]) -> None:
    """Resolve candidate references and ensure the result describes the same task."""
    validate_contract(task)
    validate_contract(result)
    if task["schema"] != _TASK or result["schema"] != _RESULT:
        raise ValueError("expected a discrimination task and result")
    for key in ("candidate_ref_ids", "condition_domain", "criterion"):
        if task[key] != result[key]:
            raise ValueError(f"task and result differ in {key}")
    ids = set()
    for mechanism in mechanisms:
        validate_contract(mechanism)
        if mechanism["schema"] != "mechanism_ref@1" or mechanism["mechanism_ref_id"] in ids:
            raise ValueError("expected distinct mechanism references")
        ids.add(mechanism["mechanism_ref_id"])
    if not ids.issuperset(task["candidate_ref_ids"]):
        raise ValueError("unresolved candidate reference")
