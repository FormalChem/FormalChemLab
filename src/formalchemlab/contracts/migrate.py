"""Lossless upgrades. Supply external provenance and referenced artifact digests explicitly."""

from copy import deepcopy
from fractions import Fraction

from ..core import canonical_rat, obj_to_rat
from .provenance import sha256_anchor
from .registry import V1_FROZEN_SCHEMAS, registry, validate_contract

TARGETS = {
    "mechanism_ref": "assumption_ledger", "parameter_interval": "assumption_ledger",
    "observable_observation": "experiment_observation", "model_discrepancy_cert": "discrepancy_cert",
    "discrimination_task": "falsification_oed", "discrimination_result": "falsification_oed",
    "guardrail_spec": "guardrail_cert", "guardrail_cert": "guardrail_cert",
    "protocol_spec": "protocol_spec", "protocol_cert": "protocol_cert",
    "protocol_ag_contract": "protocol_ag_contract", "safety_filter_spec": "runtime_monitor_cert",
    "runtime_monitor_cert": "runtime_monitor_cert", "fallback_event": "fallback_event",
}


def _convert(value, schema, tokens, path=""):
    # Only the M1/M2 numeric patterns encode rational text. IDs can also look numeric.
    if isinstance(value, str) and "[0-9]" in schema.get("pattern", ""):
        tokens.append({"path": path, "token": value})
        return canonical_rat(value)
    if isinstance(value, dict):
        return {k: _convert(v, schema.get("properties", {}).get(k, schema.get("additionalProperties", {})),
                            tokens, path + "/" + k.replace("~", "~0").replace("/", "~1"))
                for k, v in value.items()}
    return deepcopy(value)


def _handoff(plan, digest):
    phases = plan["phases"]
    bounds = [dict(channel=k, **v) for phase in phases
              for k, v in (phase["entry_box"] or {}).items()]
    jackets = {obj_to_rat(p["jacket_setpoint_K"]) for p in phases if p["jacket_setpoint_K"] is not None}
    fixed = {"jacket_setpoint_K": canonical_rat(jackets.pop())} if len(jackets) == 1 else {}
    horizon = max(obj_to_rat(p["t_end_min"]) for p in phases)
    return dict(contract_id=plan.pop("contract_id"), domain_profile="reactor_cstr",
                primitive_pack="reactor_thermal", discrepancy_cert_id=plan.pop("discrepancy_cert_id"),
                discrepancy_cert_sha256=digest, operating_setpoints=fixed,
                measured_telemetry_channels=sorted({b["channel"] for b in bounds}),
                operating_envelope=dict(horizon_s=canonical_rat(60 * horizon),
                    dwell_s=canonical_rat(60 * obj_to_rat(plan["min_dwell_min"])), bounds=bounds,
                    invariant_set=[dict(channel="temp_K", kind="upper_safety_ceiling",
                                        bound=plan["cbf_budget"]["t_safe_K"], unit="K")]),
                runtime_assumptions=plan["runtime_assumptions_for_m5"],
                fallback_policy=plan["emergency_fallback_trigger"]["action"], reactor_plan=plan)


def migrate_v1_to_v2(record, *, system_id, provenance_tier=None, source_benchmark_id=None,
                     discrepancy_cert_sha256=None, ag_contract_sha256=None, evidence_strength=None):
    """Upgrade a single record without guessing system identity or artifact hashes.

    Untagged records need a provenance tier. Supply digests of the actual linked
    artifacts for non-null A-G and discrepancy references. The source hash is
    over canonical JSON because the record can be embedded in a larger audit.
    """
    name = record.get("schema") if isinstance(record, dict) else None
    if not isinstance(name, str) or name not in V1_FROZEN_SCHEMAS:
        raise ValueError("expected a frozen v1 contract")
    validate_contract(record)
    kind = name[:-2]
    target = TARGETS[kind] + "@2"
    tokens = []
    data = _convert(record, registry().schemas[name], tokens) if kind in (
        "parameter_interval", "observable_observation", "model_discrepancy_cert",
        "discrimination_task", "discrimination_result") else deepcopy(record)
    del data["schema"]
    tier = data.pop("provenance_tier", None)
    benchmark = data.pop("target_control_benchmark", data.get("benchmark_case", source_benchmark_id))
    original_status = data.pop("proof_status", None)
    if original_status is None:
        original_status = data.pop("lean_status", None)
    if original_status is None:
        original_status = data.get("cert_status")
    metadata = dict(migrated_from_v1_schema=name, migrated_from_v1_sha256=sha256_anchor(record),
                    source_benchmark_id=benchmark, original_provenance_tier=tier,
                    original_status=original_status,
                    raw_rational_tokens=tokens)
    result = dict(schema=target, system_id=system_id, provenance_tier=tier or provenance_tier,
                  migration_metadata=metadata)
    if not result["provenance_tier"]:
        raise ValueError("supply provenance_tier for untagged sources")
    if "lean_status" in registry().schemas[target]["properties"]:
        result.update(lean_status="not_run", proof_decl_ref=None, lean_file_sha256=None)
    if kind in ("mechanism_ref", "parameter_interval"):
        result.update(ledger_id="ledger-" + metadata["migrated_from_v1_sha256"], candidates=[],
                      mechanisms=[], parameters=[], operating_windows=[], hypotheses=[])
        result["parameters" if kind == "parameter_interval" else "mechanisms"].append(data)
    elif kind == "observable_observation":
        spread = data["uncertainty_type"] in ("replicate_spread", "bot_eot_drift")
        result.update(data, evidence_strength=evidence_strength or (
            "descriptive_spread" if spread else "single_trace"), anomaly_preserved=True)
    elif kind.startswith("discrimination_"):
        if kind == "discrimination_result":
            result["verdict"] = {"falsified_ref_ids": data.pop("falsified_ref_ids")}
            result["oed_recommendation"] = {"witness_conditions": data.pop("witness_conditions")}
        result["task_spec"] = data
    elif kind == "guardrail_spec":
        result["spec"] = data
    elif kind == "safety_filter_spec":
        result["filter_spec"] = data
    elif kind == "protocol_spec":
        thermal = data["protocol_domain"] == "reactor_ag_handoff"
        result.update(data, primitive_pack="reactor_thermal" if thermal else "synthesis_xdl",
                      domain_profile="reactor_cstr" if thermal else data["protocol_domain"])
    elif kind == "protocol_ag_contract":
        result.update(_handoff(data, discrepancy_cert_sha256))
    elif kind == "fallback_event":
        result.update(data, discrepancy_cert_sha256=discrepancy_cert_sha256,
                      ag_contract_sha256=ag_contract_sha256)
    else:
        result.update(data)
    validate_contract(result)
    if recover_v1(result) != record:
        raise ValueError("migration changed source data")
    return result


def recover_v1(result):
    """Rebuild a migrated source, checking every text rational and the original digest."""
    meta = result["migration_metadata"]
    name = meta["migrated_from_v1_schema"]
    if not isinstance(name, str) or name not in V1_FROZEN_SCHEMAS:
        raise ValueError("expected a frozen v1 source")
    source = deepcopy(result)
    if name in ("parameter_interval@1", "mechanism_ref@1"):
        source = source["parameters" if name.startswith("parameter") else "mechanisms"][0]
    elif name.startswith("discrimination_"):
        source = {**source["task_spec"], **source.get("verdict", {}), **source.get("oed_recommendation", {})}
    elif name == "guardrail_spec@1":
        source = source["spec"]
    elif name == "safety_filter_spec@1":
        source = source["filter_spec"]
    elif name == "protocol_ag_contract@1":
        source.update(source["reactor_plan"], target_control_benchmark=meta["source_benchmark_id"])
    source["schema"] = name
    for key in ("proof_status", "lean_status"):
        source[key] = meta["original_status"]
    for item in meta.get("raw_rational_tokens", []):
        keys = [s.replace("~1", "/").replace("~0", "~") for s in item["path"].split("/")[1:]]
        parent = source
        for key in keys[:-1]:
            parent = parent[key]
        if obj_to_rat(parent[keys[-1]]) != Fraction(item["token"]):
            raise ValueError("inexact rational conversion")
        parent[keys[-1]] = item["token"]
    record = {k: source[k] for k in registry().schemas[name]["properties"] if k in source}
    if sha256_anchor(record) != meta["migrated_from_v1_sha256"]:
        raise ValueError("source digest mismatch")
    return record
