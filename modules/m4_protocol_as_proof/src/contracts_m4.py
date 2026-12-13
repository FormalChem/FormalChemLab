"""Draft 2020-12 protocol sidecars and run-scoped foreign keys."""

import json
import re
import sys
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

_ROOT = Path(__file__).resolve().parents[1]
# Both modules also run standalone as "src". Import the sibling by its full name.
sys.path.insert(0, str(_ROOT.parent))
try:
    from m3_physics_guardrails.src import contracts_m3
    from m3_physics_guardrails.src.guard_stoich_barrier import check_stoichiometry_charge
    from m3_physics_guardrails.src.rational_linalg import obj_to_rat, rat_to_obj, to_rat
finally:
    sys.path.pop(0)

validate_m0_record = contracts_m3.validate_m0_record
SPEC, CERT, AG = "protocol_spec@1", "protocol_cert@1", "protocol_ag_contract@1"
CASES = {
    "4A": ("xdl_synthesis", "xdl_xml", "real_xdl_protocol", ("capacity", "thermal_boiling")),
    "4B": ("incompatibility_quench", "clean_room_json", "clean_room_rulebase_benchmark",
           ("incompatibility_taint",)),
    "4C": ("reactor_ag_handoff", "reactor_sop_json", "simulated_benchmark",
           ("reactor_ag", "thermal_boiling")),
}
# The last seven entries in the schema enum are not in precedence order.
PRECEDENCE = (
    "vessel_overfill", "negative_inventory", "stoichiometry_imbalance", "mass_transfer_mismatch",
    "temperature_out_of_bounds", "pressure_limit_violation", "sealed_boiling_violation",
    "unvented_gas_evolution", "atmosphere_not_inert", "moisture_contamination",
    "pairwise_incompatibility", "transitive_taint_incompatibility", "incompatible_wash_solvent",
    "unsafe_quench_guard", "actuator_saturation_violation", "certified_input_envelope_violation",
    "phase_box_chaining_violation", "certified_domain_inclusion_violation",
    "non_zeno_dwell_violation", "stoessel_criticality_violation", "cbf_ag_margin_violation",
)


def resolve_json_pointer(doc, pointer):
    if pointer == "":
        return doc
    if not isinstance(pointer, str) or not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
        raise ValueError("invalid JSON pointer")
    for part in pointer[1:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(doc, dict) and key in doc:
            doc = doc[key]
        elif isinstance(doc, list) and re.fullmatch("0|[1-9][0-9]*", key) and int(key) < len(doc):
            doc = doc[int(key)]
        else:
            raise ValueError(f"unresolved JSON pointer {pointer!r}")
    return doc


@cache
def get_validator(schema):
    if schema not in (SPEC, CERT, AG):
        return contracts_m3.get_validator(schema)
    definition = json.loads((_ROOT / "schemas" / f"{schema.split('@')[0]}.v1.schema.json").read_bytes())
    Draft202012Validator.check_schema(definition)
    return Draft202012Validator(definition)


def validate_m3_record(schema_name, payload, spec=None):
    if (not isinstance(payload, dict) or schema_name not in ("guardrail_spec@1", "guardrail_cert@1")
            or payload.get("schema") != schema_name):
        raise ValueError("expected a versioned M3 record")
    if spec is not None and schema_name == "guardrail_cert@1":
        contracts_m3.validate_cert(payload, spec)
    else:
        contracts_m3.validate_contract(payload)


def _exact(value):
    if isinstance(value, float):
        raise ValueError("binary floating point in sidecar")
    if isinstance(value, list):
        for item in value:
            _exact(item)
    if isinstance(value, dict):
        if value.keys() == {"num", "den"} and not isinstance(value["num"], dict):
            obj_to_rat(value)
        for item in value.values():
            _exact(item)


def _validate(schema, record):
    try:
        get_validator(schema).validate(record)
    except ValidationError as exc:
        raise ValueError(f"{schema} {exc.json_path}: {exc.message}") from exc
    _exact(record)


def validate_spec(spec, mechanism_ref=None, *, expected_limits=None):
    """Pass the parser's inferred limits to check completeness against the raw graph."""
    _validate(SPEC, spec)
    case = spec["benchmark_case"]
    domain, source, _, flags = CASES[case]
    if spec["protocol_domain"] != domain or spec["source_format"] not in (source, "synthetic_fault_mutation"):
        raise ValueError("case, domain or source mismatch")
    if not all(spec["safety_policy"]["enforce_" + f] for f in flags):
        raise ValueError("missing mandatory safety policy")
    rate = spec["max_quench_rate_mL_per_min"]
    if case == "4B" and (rate is None or obj_to_rat(rate) <= 0):
        raise ValueError("4B requires a positive quench rate")
    for key in ("graph_sha256", "source_manifest_sha256", "rulebase_sha256"):
        if spec[key] is not None and len(spec[key]) != 64:
            raise ValueError("invalid digest length")
    mech, graph = spec["mechanism_ref_id"], spec["graph_sha256"]
    if mech is None and graph is not None:
        raise ValueError("graph requires mechanism")
    if mechanism_ref is not None:
        validate_m0_record("mechanism_ref@1", mechanism_ref)
        if (mech, graph) != (mechanism_ref["mechanism_ref_id"], mechanism_ref["graph_sha256"]):
            raise ValueError("mechanism or graph mismatch")
        if mechanism_ref["source_type"] == "formalchemgen" and graph is None:
            raise ValueError("FormalChemGen requires graph")
    limits = {}
    for row in spec["assumed_hardware_limits"]:
        key = row["vessel_id"], row["field"]
        val = row["value"]
        if key in limits or key[1].startswith("has_") != isinstance(val, bool):
            raise ValueError("duplicate or mistyped hardware assumption")
        if isinstance(val, dict) and obj_to_rat(val) <= 0:
            raise ValueError("nonpositive hardware limit")
        limits[key] = val
    for v, name in limits:
        if name in ("u_min_K", "t_min_K"):
            high = limits.get((v, name.replace("min", "max")))
            if high is not None and obj_to_rat(limits[v, name]) > obj_to_rat(high):
                raise ValueError("inverted hardware limits")
    if expected_limits is not None and limits != {
        (r["vessel_id"], r["field"]): r["value"] for r in expected_limits
    }:
        raise ValueError("incomplete or inconsistent hardware assumptions")


def provenance_for(spec):
    case = spec["benchmark_case"]
    if spec["source_format"] != "synthetic_fault_mutation":
        return CASES[case][2]
    return ("synthetic_fault_over_simulated_benchmark" if case == "4C"
            else "synthetic_fault_over_real_protocol")


def validate_cert(cert, spec, *, audited_theorems=()):
    """Only the caller's successful build and axiom audit may supply theorem names."""
    validate_spec(spec)
    _validate(CERT, cert)
    if (cert["spec_id"] != spec["spec_id"] or cert["protocol_domain"] != spec["protocol_domain"]
            or cert["steps_total"] != spec["step_count"] or cert["provenance_tier"] != provenance_for(spec)):
        raise ValueError("certificate binding mismatch")
    name = cert["lean_theorem_name"]
    if (cert["lean_status"] == "verified") != (name is not None) or (
        name is not None and name not in audited_theorems
    ):
        raise ValueError("Lean status requires a successfully audited theorem")
    step, codes, w = cert["first_failing_step"], cert["violated_invariants"], cert["counterexample_witness"]
    if cert["verdict"] == "compiled_safe":
        if step is not None or codes or w is not None:
            raise ValueError("safe certificate cannot carry a failure")
        return
    if step is None or step >= cert["steps_total"] or not codes or w is None or w["step_index"] != step:
        raise ValueError("invalid rejection step or missing witness")
    code = min(codes, key=PRECEDENCE.index)
    if w["invariant_code"] != code:
        raise ValueError("witness precedence mismatch")
    schedule = w["op_kind"] == "PhaseSchedule"
    phase = code in PRECEDENCE[14:]
    if (w["phase_id"] is not None) != phase or (w["vessel_id"] is None) != schedule or (schedule and not phase):
        raise ValueError("invalid vessel or phase binding")


def validate_ag_contract(contract, cert, spec, *, linked_m1_cert=None, audited_theorems=()):
    from .reactor_ag_engine import check_ag_payload

    validate_cert(cert, spec, audited_theorems=audited_theorems)
    _validate(AG, contract)
    if (cert["verdict"] != "compiled_safe" or cert["protocol_domain"] != "reactor_ag_handoff"
            or contract["cert_id"] != cert["cert_id"] or contract["spec_id"] != cert["spec_id"]):
        raise ValueError("handoff requires matching safe reactor certificate")
    check_ag_payload(contract, linked_m1_cert)


def validate_contract(record, *, spec=None, cert=None, **bindings):
    """Validate one M4 record with its required references."""
    schema = record.get("schema") if isinstance(record, dict) else None
    if schema == SPEC:
        validate_spec(record, **bindings)
    elif schema == CERT:
        validate_cert(record, spec, **bindings)
    elif schema == AG:
        validate_ag_contract(record, cert, spec, **bindings)
    else:
        raise ValueError("expected a protocol sidecar")


def _index(records, key):
    result = {}
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get(key), str) or record[key] in result:
            raise ValueError(f"duplicate or missing {key}")
        result[record[key]] = record
    return result


def validate_run_bundle(specs, certs, ag_contracts=(), mechanism_refs=(), *, audited_theorems=(),
                        expected_limits=None):
    refs = _index(mechanism_refs, "mechanism_ref_id")
    by_spec, by_cert = _index(specs, "spec_id"), _index(certs, "cert_id")
    for ref in refs.values():
        validate_m0_record("mechanism_ref@1", ref)
    for key, spec in by_spec.items():
        mech = spec.get("mechanism_ref_id")
        if mech is not None and mech not in refs:
            raise ValueError("unresolved mechanism reference")
        limits = None if expected_limits is None else expected_limits.get(key, [])
        validate_spec(spec, refs.get(mech), expected_limits=limits)
    for cert in by_cert.values():
        if cert.get("spec_id") not in by_spec:
            raise ValueError("unresolved spec_id")
        validate_cert(cert, by_spec[cert["spec_id"]], audited_theorems=audited_theorems)
    for ag in _index(ag_contracts, "contract_id").values():
        if ag.get("cert_id") not in by_cert:
            raise ValueError("unresolved cert_id")
        cert = by_cert[ag["cert_id"]]
        validate_ag_contract(ag, cert, by_spec[cert["spec_id"]], audited_theorems=audited_theorems)
