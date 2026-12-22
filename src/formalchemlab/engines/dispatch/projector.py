"""Compile a non-actuating, human-reviewed protocol dispatch package."""

from copy import deepcopy

from formalchemlab.contracts import canonical_bytes, self_digest, validate_contract
from formalchemlab.contracts.compatibility import (
    barrier_gaps, convert_unit, discriminability_check, effective_separation, unresolved_pairs,
)
from formalchemlab.contracts.v3_checks import REASON_CODES, projection_status
from formalchemlab.core import RatInterval, canonical_rat as rat, parse_rat as q

from ._binding import bind, exact_json, producer_commit, source_refs
from ._projection import Projection
from .capability import StaleCapability, load_bench_capability, utc_now


def _bench_checks(bench, domain, inputs, report):
    profile = bench.get("domain_profile", {})
    classes = {"generic", domain}
    if domain == "electrochem_cell":
        classes.update(("electrochemical_flow_cell", "three_electrode_station"))
        if profile.get("voltage_basis", "cell_voltage") != "cell_voltage":
            report(6, "No cell voltage reference conversion")
    elif domain == "reactor_thermal":
        classes.update(("fixed_bed", "fixed_bed_thermal"))
        if (profile.get("bed_type", "fixed_bed") not in ("fixed_bed", "fixed")
                or profile.get("pressure_basis", "absolute") not in ("absolute", "abs")):
            report(6, "Incompatible bed or pressure basis")
    if (bench["bench_class"] not in classes
            or inputs.get("target_bench_id", bench["bench_id"]) != bench["bench_id"]):
        report(3, "Bench identity or class mismatch")
    if bench["local_interlock_owner"] != "hardware_or_terminal":
        report(4, "Required local interlock is unavailable")
    if not bench["dispatchable"] or bench["transport_class"] not in (
            "direct_sdk", "terminal_http", "http_push", "mqtt_push", "simulated_sdk"):
        report(14, "Transport unavailable")


def _barriers(ag, limits, requirements, report):
    env = ag["operating_envelope"]
    bindings = []
    for field, terms in (
            ("max_transmembrane_dp_bar", ("p_gas", "p_liq")),
            ("max_thermal_drive_K", ("T_K", "T_cool_K"))):
        if field not in env:
            continue
        requirements.append(dict(constraint_id=field, terms=[[terms[0], 1], [terms[1], -1]],
                                 rhs=env[field]))
    for row in requirements:
        kind = row["terms"][0][0].split(".")[-1].lower() if row["terms"] else ""
        thermal = kind in ("t", "t_k")
        field = "max_thermal_drive_K" if thermal else "max_transmembrane_dp_bar"
        limit = limits.get(field)
        value = None
        if limit:
            try:
                if thermal and limit["unit"] == "K":
                    value = q(limit["max"])
                elif not thermal:
                    value = convert_unit(limit["max"], limit["unit"], "bar")
            except ValueError:
                pass
        gaps = barrier_gaps([row], max_dp_bar=None if thermal else value,
                            max_thermal_drive_K=value if thermal else None)
        status = "satisfied"
        if gaps:
            status = "unsupported" if value is None or gaps[0]["reason"] == "unsupported_barrier" else "violated"
            report(9, "Unverified bench barrier")
        bindings.append(dict(constraint_id=row["constraint_id"], binding_kind="linear_difference",
                             bench_field=field, status=status))
    return bindings


def _materials(ag, bench, inputs, attestations, falsified, report):
    fixed = deepcopy(ag["operating_setpoints"])
    units = {"temperature_K": "K", "pressure_bar": "bar", "space_velocity_per_h": "1/h",
             "jacket_setpoint_K": "K", "current_density_A_cm2": "A/cm^2"}
    conditions = {key: dict(lower=fixed[key], upper=fixed[key], unit=unit)
                  for key, unit in units.items() if key in fixed}
    if "feed_electrolyte" in fixed:
        conditions["feed_electrolyte"] = fixed["feed_electrolyte"]
    allowed = bench.get("allowed_material_ids")
    materials = [dict(material_id=item, role=role, bench_allowlisted=allowed is None or item in allowed)
                 for role in ("feed", "electrode", "catalyst")
                 for item in sorted(fixed.get(role + "_material_ids", []))]
    contacts = set(inputs.get("contact_pair_ids", []))
    for feed in fixed.get("feed_material_ids", []):
        for row in materials:
            if row["role"] != "feed" and row["material_id"] != feed:
                contacts.add("::".join(sorted((feed, row["material_id"]))))
    declared = {row["material_id"] for row in materials}
    for item in sorted({m for pair in contacts for m in pair.split("::")} - declared):
        materials.append(dict(material_id=item, role="contact", bench_allowlisted=allowed is None or item in allowed))
    if any(not row["bench_allowlisted"] for row in materials):
        report(11, "Material outside bench allowlist")
    # Allowlisting never establishes pair compatibility. Applicable negative
    # evidence takes precedence even when an attestation covers the setpoints.
    if contacts.intersection(falsified) or unresolved_pairs(contacts, conditions, attestations):
        report(10, "Unresolved contact pair at operating conditions")
    return dict(material_bindings=materials, contact_pair_ids=sorted(contacts),
                operating_conditions=conditions, material_compatibility_attestations=attestations,
                falsified_pair_ids=falsified)


def _interval(value):
    if isinstance(value, RatInterval):
        return value
    if isinstance(value, dict):
        if "lo" in value:
            return RatInterval(value["lo"], value["hi"])
        return RatInterval(value["lower"], value["upper"])
    return RatInterval(*value)


def _discrimination(policy, before, after, epsilons, ag):
    if policy is None:
        if any(v is not None for v in (before, after, epsilons)):
            raise ValueError("evaluating candidate envelopes requires explicit observable scales")
        policy = dict(require_positive_discriminability=False, min_retention_ratio=rat(1),
                      observable_scales={name: rat(1) for name in ag["measured_telemetry_channels"]})
    policy = dict(policy, min_retention_ratio=rat(policy["min_retention_ratio"]),
                  observable_scales={k: rat(v) for k, v in policy["observable_scales"].items()})
    scales = policy["observable_scales"]

    def evaluate(rows, side):
        if isinstance(rows, dict):
            rows = rows.values()
        errors = epsilons
        if errors and ("before" in errors or "after" in errors) and errors.keys() != scales.keys():
            errors = errors.get(side)
        if (not rows or len(rows) < 2 or not errors or not scales.keys() <= errors.keys()
                or any(row.get(k) is None or errors[k] is None for row in rows for k in scales)):
            return None
        predictions = [{k: _interval(row[k]) for k in scales} for row in rows]
        return effective_separation(predictions, {k: errors[k] for k in scales}, scales)

    if before and after:
        if isinstance(before, dict) != isinstance(after, dict):
            raise ValueError("inconsistent candidate indexing")
        if len(before) != len(after) or isinstance(before, dict) and before.keys() != after.keys():
            # A missing candidate must never improve the minimum over pairs.
            after = None
    check = discriminability_check(evaluate(before, "before"), evaluate(after, "after"), policy)
    return policy, check


def compile_dispatch_package(protocol_spec, protocol_cert, protocol_ag_contract, bench_capability, *,
                             compile_inputs, safety_assumptions_complete,
                             material_compatibility_attestations=(), falsified_pair_ids=(),
                             discriminability_policy=None, candidate_envelopes_before=None,
                             candidate_envelopes_after=None, measurement_epsilons=None, now=None,
                             allow_test_fixtures=False, manual_parameters_filled=None):
    """Project a complete domain compiler invocation, preserving the original evidence.

    compile_inputs contains the original keyword arguments including steps. Optional
    dispatch context keys are listed in _binding.CONTEXT. Installed wheels require
    producer_commit_sha. Include all domain safety ceilings in the assumptions.
    Manual values use zero-based step_02.parameter paths and
    bench units. Candidate rows are observable-to-interval maps at each actual point.
    Errors may be shared or keyed by before and after. No automatic dispatch occurs.
    """
    timestamp = utc_now(now)
    reasons = {}

    def report(number, detail, index=None, **extra):
        code = REASON_CODES[number - 1]
        reasons.setdefault(code, dict(code=code, detail=detail, step_index=index, **extra))

    try:
        bench = load_bench_capability(bench_capability, now=timestamp, allow_test_fixtures=allow_test_fixtures)
    except StaleCapability as exc:
        bench = exc.record
        report(2, "Capability expired")
    records = (protocol_spec, protocol_cert, protocol_ag_contract)
    refs = source_refs(records, bench, allow_test_fixtures)
    inputs = exact_json(compile_inputs)
    if not isinstance(inputs, dict) or not isinstance(inputs.get("steps"), list):
        raise ValueError("compile_inputs must contain steps")
    if manual_parameters_filled is not None:
        if "manual_parameters_filled" in inputs:
            raise ValueError("duplicate manual parameter inputs")
        inputs["manual_parameters_filled"] = exact_json(manual_parameters_filled)
    if not isinstance(inputs.get("manual_parameters_filled", {}), dict):
        raise ValueError("expected a map of manual parameter paths to exact values")
    filled = bool(inputs.get("manual_parameters_filled"))
    _bench_checks(bench, protocol_spec["protocol_domain"], inputs, report)
    projection = Projection(bench, inputs, report)
    projection.project(protocol_spec["steps"])
    projection.envelope(protocol_ag_contract)
    changed = projection.changed or canonical_bytes(inputs["steps"]) != canonical_bytes(projection.actual)
    binding = bind(records, refs, inputs, exact_json(safety_assumptions_complete),
                   projection.actual, changed, filled, report)
    barriers = _barriers(protocol_ag_contract, projection.limits, list(inputs.get("barrier_requirements", [])), report)
    materials = _materials(protocol_ag_contract, bench, inputs, deepcopy(list(material_compatibility_attestations)),
                           sorted(set(falsified_pair_ids)), report)
    policy, check = _discrimination(
        discriminability_policy, candidate_envelopes_before, candidate_envelopes_after,
        measurement_epsilons, protocol_ag_contract)
    if check["subcode"]:
        report(13, "Discriminability policy failed", subcode=check["subcode"])
    package = dict(
        schema="protocol_dispatch_package@1", producer_commit_sha=producer_commit(inputs),
        system_id=protocol_spec["system_id"], bench_id=bench["bench_id"],
        provenance_tier=protocol_spec["provenance_tier"],
        created_at=timestamp.isoformat().replace("+00:00", "Z"),
        compiler_version="formalchemlab-dispatch/1.0", source_refs=refs, compile_binding=binding,
        projection_status=projection_status(reasons),
        blocked_reasons=[reasons[k] for k in REASON_CODES if k in reasons],
        can_auto_dispatch=False, requires_human_approval=True, projected_steps=projection.steps,
        manual_parameters_required=sorted(projection.pending), manual_parameters_completed=filled,
        projection_changed=changed, discriminability_policy=policy, discriminability_check=check,
        unit_conversions=projection.conversions, envelope_checks=projection.checks,
        barrier_bindings=barriers, **materials)
    package["package_id"] = self_digest(package)
    validate_contract(package, allow_test_fixtures=allow_test_fixtures)
    return package
