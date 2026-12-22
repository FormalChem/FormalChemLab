"""Cross-field rules for the four v3 envelopes. No private custody or execution."""

import json
import re
from datetime import datetime

from ..core import obj_to_rat
from .compatibility import discriminability_check, unresolved_pairs, validate_material_ids
from .provenance import sha256_anchor

SELF_FIELDS = {
    "bench_capability@1": "capability_id",
    "protocol_dispatch_package@1": "package_id",
    "wetlab_return_bundle@1": "bundle_id",
    "wetlab_intake_receipt@1": "receipt_id",
}
SET_FIELDS = frozenset("""
    required_preconditions required_postconditions parameters violations warnings
    indeterminate_exclusions blocked_model_cards uncovered_obligations proved_obligations
    unproved_obligations unresolved_hard_assumptions reason_codes model_card_sha256s
    oracle_request_sha256s oracle_response_sha256s affected_outputs allowed_set allowed
    literature_conditions unmodeled_gaps default_fallbacks dropped_declarations target_model_cards
    proof_obligations species reactions nodes edges operating_vars linear_constraints
    safety_specs exclusion_rules known_failure_domains
    material_ids feed_material_ids electrode_material_ids catalyst_material_ids
    requested_outputs triggered_rule_ids supported_step_types manual_only_steps
    allowed_material_ids control_granularity manual_parameters_required contact_pair_ids
    falsified_pair_ids accepted_observation_ids quarantined_test_event_ids anomaly_flags
""".split())
REASON_CODES = (
    "blocked_protocol_not_compiled_safe", "blocked_stale_capability",
    "blocked_unknown_bench", "blocked_interlock_owner_unsupported",
    "blocked_unsupported_step", "blocked_unit_or_param_unmappable",
    "blocked_parameter_out_of_range", "blocked_current_scale",
    "blocked_barrier_unverified", "blocked_incompatibility_unresolved",
    "blocked_material_not_allowed", "blocked_pre_or_postcondition_missing",
    "blocked_discriminability_lost", "blocked_dispatch_transport_disabled",
    "draft_manual_step_required", "draft_manual_parameters_required",
)
COMPONENT = re.compile(r"[A-Za-z0-9._/-]+")
PRIVATE = re.compile(r"(?<![A-Za-z])(?i:file:)|(?:^|[\s=(]|(?<!https)(?<!http):)(?:/(?!/)|[a-zA-Z]:[\\/]|~[/\\]|\\\\)|(?:^|[/\\])\.\.(?:[/\\]|$)"
                     r"|(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")


def strict_loads(data):
    """Decode a v3 JSON document without losing duplicate fields or numeric tokens."""
    def reject(token):
        raise ValueError("invalid JSON numeric token")

    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate JSON field")
        return obj

    if isinstance(data, bytes):
        data = data.decode("utf-8")
    value = json.loads(data, object_pairs_hook=unique, parse_float=reject, parse_constant=reject)
    _canonical(value)
    return value


def _dump(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _canonical(value, field=None):
    if isinstance(value, dict):
        if any(not isinstance(k, str) for k in value):
            raise ValueError("expected string keys")
        if value.keys() == {"num", "den"}:
            if obj_to_rat(value).denominator > 10**12:
                raise ValueError("denominator budget exceeded")
        return {k: _canonical(v, k) for k, v in value.items()}
    if isinstance(value, list):
        items = [_canonical(v) for v in value]
        if field in SET_FIELDS:
            items.sort(key=lambda v: v if isinstance(v, str) else _dump(v))
        return items
    if type(value) not in (int, bool, str, type(None)):
        raise ValueError("expected exact JSON")
    if type(value) is int and value.bit_length() > 256:
        raise ValueError("integer budget exceeded")
    return value


def canonical_bytes(value, *, exclude=None):
    """UTF-8 canonical JSON. Exclude only the named top-level self field."""
    if exclude is not None:
        value = {k: v for k, v in value.items() if k != exclude}
    return _dump(_canonical(value)).encode("utf-8")


def self_digest(record):
    return sha256_anchor(canonical_bytes(record, exclude=SELF_FIELDS[record["schema"]]))


def _public_fields(value, allow_test_fixtures):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("attested_from", "raw_path", "absolute_path"):
                raise ValueError("private field")
            _public_fields(key, allow_test_fixtures)
            _public_fields(item, allow_test_fixtures)
    elif isinstance(value, list):
        for item in value:
            _public_fields(item, allow_test_fixtures)
    elif isinstance(value, str):
        if allow_test_fixtures is not True and value.startswith("fixture:"):
            raise ValueError("test fixture rejected")
        if value.endswith(("\r", "\n")) or PRIVATE.search(value):
            raise ValueError("private path or address")


def _utc(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", value):
        raise ValueError("UTC timestamp required")
    return datetime.fromisoformat(value)


def check_attestation_time(attested_at, verified_at):
    if _utc(attested_at) > _utc(verified_at):
        raise ValueError("attestation after verification")


def observation_id(test_event_id, channel_id, quantity):
    parts = (test_event_id, channel_id, quantity)
    if not all(isinstance(v, str) and COMPONENT.fullmatch(v) for v in parts):
        raise ValueError("invalid observation component")
    return "::".join(parts)


def _index(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate {key}")
    return result


def _bench(record):
    supported = set(record["supported_step_types"])
    if not set(record["manual_only_steps"]) <= supported:
        raise ValueError("unsupported manual step")
    if not record["step_parameter_limits"].keys() <= supported:
        raise ValueError("unknown step limits")
    for item in record["required_preconditions"] + record["required_postconditions"]:
        if item["operation"] not in supported:
            raise ValueError("unsupported pre/postcondition")
    for limits in record["step_parameter_limits"].values():
        _index(limits, "parameter")
    _index(record["global_safety_limits"], "quantity")
    for limits in [record["global_safety_limits"], *record["step_parameter_limits"].values()]:
        if any(obj_to_rat(x["min"]) > obj_to_rat(x["max"]) for x in limits):
            raise ValueError("inverted limits")
    for ch in _index(record["measurement_channels"], "channel_id").values():
        if ch["sampling_hz"] is not None and obj_to_rat(ch["sampling_hz"]) <= 0:
            raise ValueError("nonpositive sampling frequency")
        error = ch["uncertainty"]["value"]
        if error is not None and obj_to_rat(error) < 0:
            raise ValueError("negative uncertainty")
    profile = record.get("domain_profile", {})
    if profile.get("electrode_area_cm2") is not None and obj_to_rat(profile["electrode_area_cm2"]) <= 0:
        raise ValueError("invalid electrode area")
    if (profile.get("voltage_basis") not in (None, "cell_voltage")) != bool(profile.get("reference_scale")):
        raise ValueError("inconsistent voltage basis")
    if record["valid_until"] is not None:
        _utc(record["valid_until"])


def projection_status(codes):
    codes = set(codes)
    if not codes <= set(REASON_CODES):
        raise ValueError("unknown reason code")
    if codes.intersection(REASON_CODES[:14]):
        return "blocked"
    return "draft_only" if codes else "dispatchable"


def _binding(record, codes):
    binding = record["compile_binding"]
    inputs = binding["compile_inputs_canonical"]
    if binding["compile_inputs_sha256"] != sha256_anchor(canonical_bytes(inputs)):
        raise ValueError("compile input digest mismatch")
    for key in ("protocol_spec", "protocol_cert", "protocol_ag_contract"):
        if binding[key + "_sha256"] != record["source_refs"][key]["sha256"]:
            raise ValueError("compiler source mismatch")
    triggered = binding["recompile_triggered"]
    if (record["projection_changed"] or record["manual_parameters_completed"]) and not triggered:
        raise ValueError("recompile required")
    for part in ("inputs", "spec", "cert", "ag_contract"):
        if (binding[f"recompiled_{part}_sha256"] is not None) != triggered:
            raise ValueError("recompile digest mismatch")
    verdict = binding["recompile_verdict"]
    if (verdict == "not_needed") == triggered:
        raise ValueError("invalid recompile verdict")
    if verdict == "rejected" and REASON_CODES[0] not in codes:
        raise ValueError("rejection must block dispatch")
    assumptions = binding["safety_assumptions_complete"]
    if any(k not in inputs or canonical_bytes(inputs[k]) != canonical_bytes(v)
           for k, v in assumptions.items()):
        raise ValueError("safety assumptions outside compile inputs")
    if record["projection_status"] == "blocked":
        return
    original = inputs.get("steps")
    if not isinstance(original, list):
        raise ValueError("missing compile steps")
    steps = record["projected_steps"]
    if not assumptions or not steps:
        raise ValueError("missing compilation context or steps")
    if any(step["source_operation"] == "catalyst_reduction" for step in steps):
        if assumptions.get("reduction_temp_ceiling_K") is None:
            raise ValueError("missing reduction temperature ceiling")
    if not triggered:
        if len(original) != len(steps):
            raise ValueError("step count changed without recompile")
        for step, source in zip(steps, original):
            if not isinstance(source, dict) or source.get("operation") != step["source_operation"]:
                raise ValueError("step sequence changed without recompile")
            _unchanged_parameters(source, step)


def _unchanged_parameters(source, step):
    """Check direct point parameters against the canonical v2 compiler input."""
    params = source.get("parameters", [])
    if not isinstance(params, list) or any(not isinstance(p, dict) or not isinstance(p.get("name"), str)
                                           for p in params):
        raise ValueError("invalid source parameters")
    original = _index(params, "name")
    projected = _index(step["parameters"], "name")
    if original.keys() != projected.keys():
        raise ValueError("parameter set changed without recompile")
    for name, item in projected.items():
        old = original[name]
        if item["source"] != "direct" or old.get("unit") != item["unit"]:
            raise ValueError("parameter projection requires recompile")
        bounds = (old["value"],) if "value" in old else (old.get("lo"), old.get("hi"))
        if any(canonical_bytes(v) != canonical_bytes(item["value"]) for v in bounds):
            raise ValueError("parameter changed without recompile")


def _dispatch(record):
    _utc(record["created_at"])
    reasons = record["blocked_reasons"]
    codes = [item["code"] for item in reasons]
    if len(set(codes)) != len(codes):
        raise ValueError("duplicate dispatch reason code")
    if codes != sorted(codes, key=REASON_CODES.index) or record["projection_status"] != projection_status(codes):
        raise ValueError("inconsistent reason priority or projection status")
    _binding(record, codes)
    steps = _index(record["projected_steps"], "step_index")
    for step in steps.values():
        _index(step["parameters"], "name")
    manual = any(step["manual_required"] for step in steps.values())
    if manual != (REASON_CODES[14] in codes):
        raise ValueError("inconsistent manual step reason")
    if bool(record["manual_parameters_required"]) != (REASON_CODES[15] in codes):
        raise ValueError("inconsistent manual parameters")
    check = record["discriminability_check"]
    expected = discriminability_check(check["D_before"], check["D_after"], record["discriminability_policy"])
    if check != expected or bool(check["subcode"]) != (REASON_CODES[12] in codes):
        raise ValueError("inconsistent discriminability")
    for reason in reasons:
        if reason["code"] == REASON_CODES[12]:
            if reason.get("subcode") != check["subcode"]:
                raise ValueError("missing or incorrect subcode")
        elif "subcode" in reason:
            raise ValueError("unexpected subcode")
    attestations = record.get("material_compatibility_attestations", [])
    for row in attestations:
        validate_material_ids(row["materials"], minimum=2)
        if not row["conditions_window"] or row["pair_id"] != "::".join(sorted(row["materials"])):
            raise ValueError("invalid material attestation")
    contacts = set(record.get("contact_pair_ids", []))
    materials = record.get("material_bindings", [])
    feeds = {m["material_id"] for m in materials if m["role"] == "feed"}
    solids = {m["material_id"] for m in materials if m["role"] in ("electrode", "catalyst")}
    contacts.update("::".join(sorted((a, b))) for a in feeds for b in solids if a != b)
    for pair in [*contacts, *record.get("falsified_pair_ids", [])]:
        parts = pair.split("::")
        validate_material_ids(parts, minimum=2)
        if len(parts) != 2 or parts != sorted(parts):
            raise ValueError("invalid pair ID")
    missing = unresolved_pairs(contacts, record.get("operating_conditions", {}), attestations)
    if (missing or set(contacts).intersection(record.get("falsified_pair_ids", []))) and REASON_CODES[9] not in codes:
        raise ValueError("unresolved material compatibility")
    if any(not m["bench_allowlisted"] for m in materials) and REASON_CODES[10] not in codes:
        raise ValueError("material not allowed")
    if any(x["status"] != "satisfied" for x in record.get("barrier_bindings", [])) and REASON_CODES[8] not in codes:
        raise ValueError("unverified barrier")
    if record["projection_status"] != "blocked" and any(
            x["status"] != "satisfied" for x in record.get("envelope_checks", [])):
        raise ValueError("unsatisfied envelope must block dispatch")


def _metadata(row):
    blank = row["blank_control"]
    if (len(blank["blank_ids"]) != len(blank["blank_artifact_sha256"])
            or blank["blank_verified"] and not blank["blank_ids"]):
        raise ValueError("invalid blank evidence")
    group = row["replicate_group"]
    if group["index"] > group["count"] or (row.get("evidence_strength") == "replicate_measured"
                                         and group["count"] < 2):
        raise ValueError("invalid replicate group")


def _manifest(record, events, flagged, excluded):
    manifest = record["anomaly_manifest"]
    listed = {entry["test_event_id"] for entry in manifest}
    marked = {entry["test_event_id"] for entry in manifest if entry["excluded"]}
    if not flagged <= listed <= events or marked != excluded:
        raise ValueError("inconsistent anomaly manifest")


def _bundle(record, verified_at):
    attestation = record["attestation"]
    if verified_at is None:
        _utc(attestation["attested_at"])
    else:
        check_attestation_time(attestation["attested_at"], verified_at)
    artifacts = record["raw_artifacts"]
    by_id = _index(artifacts, "artifact_id")
    by_name = _index(artifacts, "logical_name")
    if (len(by_id) != attestation["raw_file_count"] or
            {k: v["sha256"] for k, v in by_name.items()} != attestation["raw_files_sha256"]):
        raise ValueError("raw digest manifest mismatch")
    blanks = {a["sha256"] for a in artifacts if a["role"] == "blank"}
    events, flagged, excluded, ids = set(), set(), set(), set()
    for row in record["records"]:
        event = row["lineage"]["test_event_id"]
        if not COMPONENT.fullmatch(event) or event in events:
            raise ValueError("invalid or duplicate test_event_id")
        events.add(event)
        _metadata(row)
        if not set(row["blank_control"]["blank_artifact_sha256"]) <= blanks:
            raise ValueError("unbound blank artifact")
        if row["anomaly"]["anomaly_flags"]:
            flagged.add(event)
        if row["qc_status"] != "passed":
            excluded.add(event)
        elif not row["measured_objectives"]:
            raise ValueError("passed record without objectives")
        if row["qc_status"] == "failed" and not row.get("failure_code"):
            raise ValueError("missing failure code")
        ref = row["raw_artifact_ref"]
        raw = by_id.get(ref["artifact_id"])
        if not raw or raw["role"] != "raw_curve" or not raw["sha256"] == ref["sha256"] == row["data_sha256"]:
            raise ValueError("unbound raw curve")
        for condition in row["conditions"].values():
            if (condition["param_state"] == "missing") != (condition["value"] is None):
                raise ValueError("condition state mismatch")
        for obj in row["measured_objectives"]:
            oid = observation_id(event, obj["channel_id"], obj["quantity"])
            if oid in ids:
                raise ValueError("duplicate observation")
            ids.add(oid)
            factor = obj["coverage_factor"]
            if obj_to_rat(obj["sigma"]) <= 0 or (obj["bound_interpretation"] == "hard_bound") != (factor is None):
                raise ValueError("invalid measurement uncertainty")
            if factor is not None and obj_to_rat(factor) <= 0:
                raise ValueError("nonpositive coverage factor")
    _manifest(record, events, flagged, excluded)


def _receipt(record):
    check_attestation_time(record["attested_at"], record["verified_at"])
    if (record["custody_gate_status"] == "private_custody_attested") != bool(record.get("private_custody_receipt_ref")):
        raise ValueError("inconsistent custody reference")
    accepted = set(record["accepted_observation_ids"])
    if not accepted == record["observation_metadata"].keys() == record["observation_digests"].keys():
        raise ValueError("observation indexes disagree")
    quarantined = set(record["quarantined_test_event_ids"])
    rejected = set(_index(record["rejected_records"], "test_event_id"))
    excluded = quarantined | rejected
    events, flagged = set(), set()
    for oid, row in record["observation_metadata"].items():
        event = row["lineage"]["test_event_id"]
        if oid != observation_id(event, row["channel_id"], row["quantity"]) or event in excluded:
            raise ValueError("invalid observation lineage or excluded event")
        _metadata(row)
        events.add(event)
        if row["anomaly"]["anomaly_flags"]:
            flagged.add(event)
    _manifest(record, events | excluded, flagged, excluded)


def validate_v3(record, *, allow_test_fixtures, verified_at):
    name = record["schema"]
    _public_fields(record, allow_test_fixtures)
    identifier = record[SELF_FIELDS[name]]
    if identifier.removeprefix("fixture:") != self_digest(record):
        raise ValueError("self digest mismatch")
    if name == "bench_capability@1":
        if "allowed_material_ids" in record:
            validate_material_ids(record["allowed_material_ids"], minimum=0)
        _bench(record)
    elif name == "protocol_dispatch_package@1":
        _dispatch(record)
    elif name == "wetlab_return_bundle@1":
        _bundle(record, verified_at)
    elif name == "wetlab_intake_receipt@1":
        _receipt(record)
    else:
        raise ValueError("unknown v3 contract")
