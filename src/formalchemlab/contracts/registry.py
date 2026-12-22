"""Versioned JSON Schema validation and field ownership."""

import json
from functools import cache
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

from ..core import obj_to_rat, parse_rat
from .compatibility import validate_material_ids
from .v3_checks import SELF_FIELDS, validate_v3

V1_FROZEN_SCHEMAS = frozenset({
    "discrimination_result@1", "discrimination_task@1", "fallback_event@1",
    "guardrail_cert@1", "guardrail_spec@1", "mechanism_ref@1",
    "model_discrepancy_cert@1", "observable_observation@1", "parameter_interval@1",
    "protocol_ag_contract@1", "protocol_cert@1", "protocol_spec@1",
    "runtime_monitor_cert@1", "safety_filter_spec@1",
})


class SchemaRegistry:
    def __init__(self):
        root = files("formalchemlab").joinpath("schemas")
        if not root.is_dir():
            root = Path(__file__).resolve().parents[3] / "schemas"
        self.schemas = {}
        self.schema_version_dir = {}
        for version in ("v1", "v2", "v3"):
            for path in sorted(root.joinpath(version).iterdir(), key=lambda p: p.name):
                if path.name.endswith(".schema.json"):
                    schema = json.loads(path.read_text(encoding="utf-8"))
                    Draft202012Validator.check_schema(schema)
                    name = schema["title"]
                    if name in self.schemas or schema["properties"]["schema"]["const"] != name:
                        raise ValueError(f"duplicate or misnamed schema: {name}")
                    self.schemas[name] = schema
                    self.schema_version_dir[name] = version
        for version, expected in (("v1", V1_FROZEN_SCHEMAS), ("v3", SELF_FIELDS.keys())):
            if {k for k, v in self.schema_version_dir.items() if v == version} != expected:
                raise ValueError(f"{version} schema inventory mismatch")
        self.validators = {k: Draft202012Validator(v) for k, v in self.schemas.items()}

    @property
    def counts(self):
        versions = self.schema_version_dir.values()
        return {v: sum(item == v for item in versions) for v in ("v1", "v2", "v3")}

    def validate(self, record, *, system_id=None, allow_test_fixtures=False, verified_at=None):
        name = record.get("schema") if isinstance(record, dict) else None
        if not isinstance(name, str) or name not in self.validators:
            raise ValueError("unknown or absent schema")
        try:
            self.validators[name].validate(record)
        except ValidationError as exc:
            raise ValueError(f"{name} {exc.json_path}: {exc.message}") from exc
        _check(record, record.get("system_id") if system_id is None else system_id)
        if self.schema_version_dir[name] == "v3" and system_id is not None and "system_id" not in record:
            raise ValueError(f"{name} has no system_id field")
        _domain_checks(name, record, allow_test_fixtures=allow_test_fixtures, verified_at=verified_at)
        if name == "fallback_event@2" and record["ag_contract_id"] is None:
            if record.get("migration_metadata", {}).get("migrated_from_v1_schema") != "fallback_event@1":
                raise ValueError("missing governing contract")
        if name == "assumption_ledger@2" and record.get("uncertainty") == "measured":
            if not record.get("native_uncertainty_columns"):
                raise ValueError("measured uncertainty requires native columns")
        if name == "protocol_ag_contract@2":
            env = record["operating_envelope"]
            if parse_rat(env["dwell_s"]) < 0 or (env["horizon_s"] is not None
                    and parse_rat(env["horizon_s"]) < parse_rat(env["dwell_s"])):
                raise ValueError("invalid trajectory timing")
        if self.schema_version_dir[name] == "v2" and "migration_metadata" in record:
            original = record["migration_metadata"]["original_provenance_tier"]
            if original is not None and original != record["provenance_tier"]:
                raise ValueError("changed historical provenance")


def _check_pairs(rows):
    seen = set()
    for row in rows:
        validate_material_ids(row["materials"], minimum=2)
        pair_id = row["pair_id"]
        if pair_id in seen:
            raise ValueError("duplicate pair_id")
        seen.add(pair_id)
        if pair_id != "::".join(sorted(row["materials"])):
            raise ValueError("pair_id does not match materials")
        if row["status"] == "falsified_at_conditions" and row["evidence_ref"] is None:
            raise ValueError("falsification requires evidence")
        if row["status"] == "not_checked" and row["evidence_ref"] is not None:
            raise ValueError("unchecked pair cannot cite evidence")


def validate_incompatibility_evidence(rows):
    """Apply the feedback field's schema and semantics to standalone cache results."""
    validator = registry().validators["discovery_feedback@2"]
    schema = validator.schema["properties"]["incompatibility_evidence"]
    error = next(validator.descend(rows, schema), None)
    if error is not None:
        raise ValueError(f"incompatibility_evidence {error.json_path}: {error.message}") from error
    _check(rows, None)
    _check_pairs(rows)


def _domain_checks(name, record, *, allow_test_fixtures=False, verified_at=None):
    if name in SELF_FIELDS:
        return validate_v3(record, allow_test_fixtures=allow_test_fixtures, verified_at=verified_at)
    if name == "discovery_feedback@2":
        _check_pairs(record.get("incompatibility_evidence", []))
    if name in ("observable_observation@1", "experiment_observation@2"):
        factor = record["coverage_factor"]
        if (record["bound_interpretation"] == "hard_bound") != (factor is None):
            raise ValueError("coverage factor incompatible with bound interpretation")
        if factor is not None and parse_rat(factor) <= 0:
            raise ValueError("nonpositive coverage factor")
    if name in ("model_discrepancy_cert@1", "discrepancy_cert@2"):
        if parse_rat(record["delta_bound"]) < 0:
            raise ValueError("negative discrepancy")
        vector = record["delta_semantics"] == "vector_field_bound"
        for key in ("initial_bound_d0", "trajectory_bound_dX", "input_bound_dU", "lipschitz_Lx", "lipschitz_Lu"):
            value = record[key]
            if (value is not None) != vector or (value is not None and parse_rat(value) < 0):
                raise ValueError("invalid vector field bound")
        if (not record["observation_ids"]) != (record["empirical_verdict"] == "not_evaluated"):
            raise ValueError("observation IDs and evaluation status disagree")
    if name in ("discrimination_task@1", "discrimination_result@1", "falsification_oed@2"):
        task = record.get("task_spec", record)
        candidates = task["candidate_ref_ids"]
        rejected = record.get("verdict", record).get("falsified_ref_ids", [])
        if len(set(candidates)) != len(candidates) or not set(rejected) <= set(candidates):
            raise ValueError("invalid candidate references")
        for key, w in record.get("oed_recommendation", record).get("witness_conditions", {}).items():
            domain = task["condition_domain"].get(key)
            if not domain or w["unit"] != domain["unit"] or not (
                parse_rat(domain["lower"]) <= parse_rat(w["lower"]) <=
                parse_rat(w["upper"]) <= parse_rat(domain["upper"])
            ):
                raise ValueError("witness outside condition domain")
    if name in ("guardrail_cert@2", "runtime_monitor_cert@2"):
        spec = record.get("spec", record.get("filter_spec"))
        if spec and "cert_id" in record and record["spec_id"] != spec["spec_id"]:
            raise ValueError("certificate and specification disagree")
        if "cert_id" not in record and record["lean_status"] != "not_run":
            raise ValueError("a specification alone has no instance proof")
    if name == "protocol_ag_contract@2":
        env = record["operating_envelope"]
        if "max_transmembrane_dp_bar" in env and parse_rat(env["max_transmembrane_dp_bar"]) < 0:
            raise ValueError("negative transmembrane pressure limit")
        if "max_thermal_drive_K" in env and parse_rat(env["max_thermal_drive_K"]) < 0:
            raise ValueError("negative thermal drive limit")
        fixed = record["operating_setpoints"]
        for key in ("feed_material_ids", "electrode_material_ids", "catalyst_material_ids"):
            if key in fixed:
                validate_material_ids(fixed[key])
        for key in ("temperature_K", "jacket_setpoint_K", "pressure_bar", "space_velocity_per_h"):
            if key in fixed and parse_rat(fixed[key]) <= 0:
                raise ValueError("nonpositive operating setpoint")
        channels = record["measured_telemetry_channels"]
        if set(channels).intersection(fixed):
            raise ValueError("setpoints cannot stand in for telemetry")


def _check(value, system_id):
    if isinstance(value, float):
        raise ValueError("binary float outside the exact contract")
    if isinstance(value, list):
        for item in value:
            _check(item, system_id)
    if not isinstance(value, dict):
        return
    if value.keys() == {"num", "den"}:
        obj_to_rat(value)
        return
    if "system_id" in value and value["system_id"] != system_id:
        raise ValueError("system mismatch")
    if value.get("lean_status") == "verified" and str(value.get("schema")) not in V1_FROZEN_SCHEMAS:
        ref = value.get("proof_instance_ref", value)
        if not ref.get("proof_decl_ref") or not ref.get("lean_file_sha256"):
            raise ValueError("missing kernel instance")
    for key in ("ag_contract", "discrepancy_cert"):
        if key + "_id" in value and key + "_sha256" in value and ((value[key + "_id"] is None) != (value[key + "_sha256"] is None)):
            raise ValueError("unpaired reference")
    for a, b in (("lower","upper"), ("lo","hi"), ("value_lower","value_upper"), ("envelope_L","envelope_H")):
        if a in value and b in value and parse_rat(value[a]) > parse_rat(value[b]):
            raise ValueError("inverted bounds")
    for item in value.values():
        _check(item, system_id)


@cache
def registry():
    return SchemaRegistry()


def validate_contract(record, *, system_id=None, allow_test_fixtures=False, verified_at=None):
    registry().validate(record, system_id=system_id, allow_test_fixtures=allow_test_fixtures,
                        verified_at=verified_at)


def property_paths(node, prefix=""):
    """Count each declaration once, including shared definitions and map values."""
    if isinstance(node, list):
        for entry in node:
            yield from property_paths(entry, prefix)
    if not isinstance(node, dict):
        return
    for key, child in node.items():
        if key in ("properties", "$defs", "patternProperties"):
            for field, spec in child.items():
                path = prefix + ("*" if key == "patternProperties" else ("$defs." if key == "$defs" else "") + field)
                if key == "properties":
                    yield path
                yield from property_paths(spec, path + ".")
        else:
            yield from property_paths(child, prefix + ("[]." if key == "items" else ""))


def lint_registry(schemas):
    actual = {name: set(property_paths(s)) for name, s in schemas.items() if name.endswith("@2")}
    if actual.keys() != FIELD_CONSUMERS.keys():
        raise ValueError("schema inventory mismatch")
    for name, paths in actual.items():
        assigned = FIELD_CONSUMERS[name]
        if paths != assigned.keys():
            raise ValueError(f"{name} unmatched fields: {paths ^ assigned.keys()}")
        if not set(assigned.values()) <= {"engine_input", "provenance_anchor", "lean_hypothesis", "feedback_output"}:
            raise ValueError("unrecognized field consumer")
    return sum(map(len, actual.values()))


# Explicit declarations independent of the schemas loaded at runtime.

FIELD_CONSUMERS = {
    "assumption_ledger@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num delta_bound delta_bound.delta_semantics "
            "delta_bound.delta_space delta_bound.unit delta_bound.value hypotheses "
            "hypotheses.[].hypothesis hypotheses.[].origin hypotheses.[].upstream_theorem "
            "mechanisms.[].required_theorems operating_windows operating_windows.[].channel "
            "operating_windows.[].hi operating_windows.[].lo operating_windows.[].unit "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "candidates candidates.[].candidate_revision mechanisms mechanisms.[].family "
            "mechanisms.[].module_prefix mechanisms.[].name native_uncertainty_columns parameters "
            "parameters.[].basis parameters.[].lower parameters.[].parameter parameters.[].unit "
            "parameters.[].upper uncertainty "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "candidates.[].candidate_id ledger_id mechanisms.[].cert_status mechanisms.[].equation_sha256 "
            "mechanisms.[].graph_sha256 mechanisms.[].mechanism_ref_id mechanisms.[].screen_status "
            "mechanisms.[].sibling_repo_ref mechanisms.[].source_type mechanisms.[].spec_sha256 "
            "migration_metadata migration_metadata.migrated_from_v1_schema "
            "migration_metadata.migrated_from_v1_sha256 migration_metadata.original_provenance_tier "
            "migration_metadata.original_status migration_metadata.raw_rational_tokens "
            "migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "parameters.[].graph_sha256 parameters.[].mechanism_ref_id parameters.[].provenance "
            "provenance_tier schema system_id "
        ).split(), "provenance_anchor"),
    },
    "discovery_feedback@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num delta_bound delta_bound.delta_semantics "
            "delta_bound.delta_space delta_bound.unit delta_bound.value "
            "falsified_mechanisms.[].upstream_theorem "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "assumption_ledger_ref assumption_ledger_ref.id assumption_ledger_ref.sha256 candidate_id "
            "evidence_ref evidence_ref.doi evidence_ref.manifest_sha256 "
            "falsified_mechanisms.[].lean_status falsified_mechanisms.[].proof_instance_ref "
            "falsified_mechanisms.[].proof_instance_ref.lean_file_sha256 "
            "falsified_mechanisms.[].proof_instance_ref.proof_decl_ref feedback_id migration_metadata "
            "incompatibility_evidence.[].evidence_ref incompatibility_evidence.[].evidence_ref.doi "
            "incompatibility_evidence.[].evidence_ref.manifest_sha256 "
            "incompatibility_evidence.[].evidence_ref.quote_excerpt "
            "migration_metadata.migrated_from_v1_schema migration_metadata.migrated_from_v1_sha256 "
            "migration_metadata.original_provenance_tier migration_metadata.original_status "
            "migration_metadata.raw_rational_tokens migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "non_identifiability_witnesses non_identifiability_witnesses.[].collision_regime "
            "non_identifiability_witnesses.[].recommended_oed_observable "
            "non_identifiability_witnesses.[].upstream_theorem provenance_tier "
            "runtime_breach_events.[].event_id runtime_breach_events.[].sha256 "
            "runtime_breach_events.[].system_id schema system_id "
        ).split(), "provenance_anchor"),
        **dict.fromkeys((
            "candidate_revision falsified_mechanisms falsified_mechanisms.[].evidence_strength "
            "falsified_mechanisms.[].mechanism_class runtime_breach_events target_consumer "
            "incompatibility_evidence incompatibility_evidence.[].pair_id "
            "incompatibility_evidence.[].materials incompatibility_evidence.[].status "
            "incompatibility_evidence.[].conditions incompatibility_evidence.[].conditions.solvent "
            "incompatibility_evidence.[].conditions.pressure_bar "
            "incompatibility_evidence.[].conditions.temperature_K "
            "incompatibility_evidence.[].conditions.anode_regime incompatibility_evidence.[].conditions.notes "
        ).split(), "feedback_output"),
    },
    "discrepancy_cert@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num delta_bound delta_semantics delta_space "
            "envelope_H envelope_L "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "cert_id input_digests.mechanism_ref_sha256 input_digests.observations_sha256 "
            "input_digests.parameter_intervals_sha256 lean_file_sha256 lean_status mechanism_ref_id "
            "migration_metadata migration_metadata.migrated_from_v1_schema "
            "migration_metadata.migrated_from_v1_sha256 migration_metadata.original_provenance_tier "
            "migration_metadata.original_status migration_metadata.raw_rational_tokens "
            "migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "observation_ids proof_decl_ref provenance_tier schema system_id "
        ).split(), "provenance_anchor"),
        **dict.fromkeys((
            "checker_backend domain domain.*.lower domain.*.unit domain.*.upper empirical_verdict "
            "initial_bound_d0 input_bound_dU input_digests lean_certificate_path lipschitz_Lu "
            "lipschitz_Lx trajectory_bound_dX "
        ).split(), "engine_input"),
    },
    "experiment_observation@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "anomaly_preserved bound_interpretation coverage_factor evidence_strength "
            "operating_conditions operating_conditions.*.lower operating_conditions.*.unit "
            "operating_conditions.*.upper quantity uncertainty_type unit value_lower value_upper "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "data_sha256 dataset_doi dataset_license migration_metadata "
            "migration_metadata.migrated_from_v1_schema migration_metadata.migrated_from_v1_sha256 "
            "migration_metadata.original_provenance_tier migration_metadata.original_status "
            "migration_metadata.raw_rational_tokens migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "observation_id provenance_tier schema source system_id "
        ).split(), "provenance_anchor"),
    },
    "fallback_event@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "active_triggers latch_engaged new_mode previous_mode primary_trigger rational_evidence "
            "recalibration_required step_index summary symbolic_evidence time_unit timestamp "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "ag_contract_id ag_contract_sha256 cert_id discrepancy_cert_id discrepancy_cert_sha256 "
            "event_id migration_metadata migration_metadata.migrated_from_v1_schema "
            "migration_metadata.migrated_from_v1_sha256 migration_metadata.original_provenance_tier "
            "migration_metadata.original_status migration_metadata.raw_rational_tokens "
            "migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "provenance_tier schema spec_id system_id "
        ).split(), "provenance_anchor"),
        **dict.fromkeys((
            "fallback_action_commanded "
        ).split(), "feedback_output"),
    },
    "falsification_oed@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "lean_file_sha256 lean_status migration_metadata migration_metadata.migrated_from_v1_schema "
            "migration_metadata.migrated_from_v1_sha256 migration_metadata.original_provenance_tier "
            "migration_metadata.original_status migration_metadata.raw_rational_tokens "
            "migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "non_identifiability_witnesses proof_decl_ref provenance_tier schema system_id "
            "task_spec.candidate_ref_ids verdict.falsified_ref_ids "
        ).split(), "provenance_anchor"),
        **dict.fromkeys((
            "oed_recommendation oed_recommendation.error_bound oed_recommendation.witness_conditions "
            "oed_recommendation.witness_conditions.*.lower oed_recommendation.witness_conditions.*.unit "
            "oed_recommendation.witness_conditions.*.upper verdict "
        ).split(), "feedback_output"),
        **dict.fromkeys((
            "task_spec task_spec.condition_domain task_spec.condition_domain.*.lower "
            "task_spec.condition_domain.*.unit task_spec.condition_domain.*.upper task_spec.criterion "
        ).split(), "engine_input"),
    },
    "guardrail_cert@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num lean_theorem_name "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "cert_id lean_file_sha256 lean_status migration_metadata "
            "migration_metadata.migrated_from_v1_schema migration_metadata.migrated_from_v1_sha256 "
            "migration_metadata.original_provenance_tier migration_metadata.original_status "
            "migration_metadata.raw_rational_tokens migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "proof_decl_ref provenance_tier schema spec.graph_sha256 spec.input_manifest_sha256 "
            "spec.mechanism_ref_id spec.molecule_id spec.spec_id spec_id system_id "
        ).split(), "provenance_anchor"),
        **dict.fromkeys((
            "invariant_class projected_residual_sq projection_displacement_sq raw_residual_sq spec "
            "spec.domain_parameters spec.epistemic_mode spec.invariant_class spec.repair_policy "
            "spec.tolerances spec.tolerances.curl_ratio_sq_tolerance spec.tolerances.quadrature_tolerance "
            "spec.tolerances.residual_sq_tolerance witness_payload witness_payload.integer_witnesses "
            "witness_payload.rational_witnesses witness_payload.summary witness_payload.witness_kind "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "verdict "
        ).split(), "feedback_output"),
    },
    "protocol_ag_contract@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "$defs.rat_interval.hi $defs.rat_interval.lo $defs.rat_interval.unit $defs.reactor_box.c_a "
            "$defs.reactor_box.temp_K domain_profile fallback_policy measured_telemetry_channels "
            "operating_envelope operating_envelope.bounds operating_envelope.bounds.[].channel "
            "operating_envelope.bounds.[].hi operating_envelope.bounds.[].lo "
            "operating_envelope.bounds.[].unit operating_envelope.cell_voltage_V "
            "operating_envelope.cell_voltage_V.hi operating_envelope.cell_voltage_V.lo "
            "operating_envelope.cell_voltage_V.unit operating_envelope.dwell_s "
            "operating_envelope.horizon_s operating_envelope.invariant_set "
            "operating_envelope.max_transmembrane_dp_bar operating_envelope.max_thermal_drive_K "
            "operating_envelope.invariant_set.[].bound operating_envelope.invariant_set.[].channel "
            "operating_envelope.invariant_set.[].kind operating_envelope.invariant_set.[].unit "
            "operating_setpoints operating_setpoints.current_density_A_cm2 "
            "operating_setpoints.feed_material_ids operating_setpoints.electrode_material_ids "
            "operating_setpoints.catalyst_material_ids operating_setpoints.pressure_bar "
            "operating_setpoints.space_velocity_per_h "
            "operating_setpoints.feed_electrolyte operating_setpoints.jacket_setpoint_K "
            "operating_setpoints.temperature_K primitive_pack reactor_plan reactor_plan.cbf_budget "
            "reactor_plan.cbf_budget.actuator_bound_K reactor_plan.cbf_budget.cbf_margin "
            "reactor_plan.cbf_budget.certified_u_max_K reactor_plan.cbf_budget.certified_u_min_K "
            "reactor_plan.cbf_budget.d0_K reactor_plan.cbf_budget.d_x_K "
            "reactor_plan.cbf_budget.delay_max_min reactor_plan.cbf_budget.delta_bound_K_per_min "
            "reactor_plan.cbf_budget.gamma_per_min reactor_plan.cbf_budget.held_margin_K_per_min "
            "reactor_plan.cbf_budget.lu reactor_plan.cbf_budget.lx reactor_plan.cbf_budget.max_age_min "
            "reactor_plan.cbf_budget.max_consecutive_dropouts "
            "reactor_plan.cbf_budget.nominal_residual_loss_K_per_min "
            "reactor_plan.cbf_budget.sensor_bound_K reactor_plan.cbf_budget.t_safe_K "
            "reactor_plan.cbf_budget.tau_min reactor_plan.cbf_budget.u_max_K "
            "reactor_plan.cbf_budget.u_min_K reactor_plan.compile_time_guarantees "
            "reactor_plan.emergency_fallback_trigger reactor_plan.emergency_fallback_trigger.action "
            "reactor_plan.emergency_fallback_trigger.condition "
            "reactor_plan.emergency_fallback_trigger.condition_kind "
            "reactor_plan.emergency_fallback_trigger.threshold_delta_K_per_min reactor_plan.min_dwell_min "
            "reactor_plan.phases reactor_plan.phases.[].entry_box reactor_plan.phases.[].exit_box "
            "reactor_plan.phases.[].jacket_setpoint_K reactor_plan.phases.[].phase_kind "
            "reactor_plan.phases.[].t_end_min reactor_plan.phases.[].t_start_min "
            "reactor_plan.phases.[].vented_required reactor_plan.runtime_assumptions_for_m5 "
            "reactor_plan.stoessel reactor_plan.stoessel.assumed_parameters "
            "reactor_plan.stoessel.c_a_max_mol_L reactor_plan.stoessel.delta_t_ad_K "
            "reactor_plan.stoessel.h_coeff_K_L_mol reactor_plan.stoessel.mtsr_K "
            "reactor_plan.stoessel.mtt_K reactor_plan.stoessel.t_d24_K reactor_plan.stoessel.t_proc_K "
            "reactor_plan.stoessel.x_accum runtime_assumptions "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "contract_id discrepancy_cert_id discrepancy_cert_sha256 migration_metadata "
            "migration_metadata.migrated_from_v1_schema migration_metadata.migrated_from_v1_sha256 "
            "migration_metadata.original_provenance_tier migration_metadata.original_status "
            "migration_metadata.raw_rational_tokens migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "provenance_tier reactor_plan.cbf_budget.cbf_residual_ref reactor_plan.cbf_budget.tc_ref_K "
            "reactor_plan.cert_id reactor_plan.linked_m1_audit_ref "
            "reactor_plan.linked_m1_audit_ref.audit_path reactor_plan.linked_m1_audit_ref.audit_sha256 "
            "reactor_plan.linked_m1_audit_ref.nominal_residual_loss_json_pointer "
            "reactor_plan.linked_m1_audit_ref.residual_ref_lower_json_pointer "
            "reactor_plan.linked_m1_audit_ref.sensor_bound_json_pointer reactor_plan.phases.[].phase_id "
            "reactor_plan.spec_id schema system_id "
        ).split(), "provenance_anchor"),
    },
    "protocol_cert@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num lean_theorem_name "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "cert_id counterexample_witness.phase_id counterexample_witness.vessel_id lean_file_sha256 "
            "lean_status migration_metadata migration_metadata.migrated_from_v1_schema "
            "migration_metadata.migrated_from_v1_sha256 migration_metadata.original_provenance_tier "
            "migration_metadata.original_status migration_metadata.raw_rational_tokens "
            "migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "proof_decl_ref provenance_tier schema spec_id system_id "
        ).split(), "provenance_anchor"),
        **dict.fromkeys((
            "counterexample_witness counterexample_witness.invariant_code counterexample_witness.op_kind "
            "counterexample_witness.rational_witnesses counterexample_witness.step_index "
            "counterexample_witness.summary counterexample_witness.symbolic_witnesses first_failing_step "
            "protocol_domain steps_total "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "verdict violated_invariants "
        ).split(), "feedback_output"),
    },
    "protocol_spec@2": {
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "assumed_hardware_limits assumed_hardware_limits.[].basis assumed_hardware_limits.[].field "
            "assumed_hardware_limits.[].value benchmark_case domain_profile max_quench_rate_mL_per_min "
            "primitive_pack protocol_domain reagent_count safety_policy "
            "safety_policy.enforce_atmosphere_moisture safety_policy.enforce_capacity "
            "safety_policy.enforce_incompatibility_taint safety_policy.enforce_reactor_ag "
            "safety_policy.enforce_stoichiometry safety_policy.enforce_thermal_boiling step_count steps "
            "steps.[].operation steps.[].parameters steps.[].parameters.[].hi steps.[].parameters.[].lo "
            "steps.[].parameters.[].name steps.[].parameters.[].unit vessel_count "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "assumed_hardware_limits.[].vessel_id graph_sha256 mechanism_ref_id migration_metadata "
            "migration_metadata.migrated_from_v1_schema migration_metadata.migrated_from_v1_sha256 "
            "migration_metadata.original_provenance_tier migration_metadata.original_status "
            "migration_metadata.raw_rational_tokens migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "provenance_tier rulebase_sha256 schema source_format source_manifest_sha256 spec_id "
            "system_id "
        ).split(), "provenance_anchor"),
    },
    "runtime_monitor_cert@2": {
        **dict.fromkeys((
            "$defs.betting_grid_entry.lambda_rat $defs.betting_grid_entry.weight_rat "
            "$defs.farkas_witness.a_vec $defs.farkas_witness.b_rob $defs.farkas_witness.deficit "
            "$defs.farkas_witness.phi_max $defs.farkas_witness.step_index "
            "$defs.input_box_channel.actuator_bound $defs.input_box_channel.certified_u_max "
            "$defs.input_box_channel.certified_u_min $defs.input_box_channel.lipschitz_Lu "
            "$defs.input_box_channel.qp_weight $defs.input_box_channel.u_max "
            "$defs.input_box_channel.u_min $defs.input_box_channel.unit $defs.kkt_witness.a_vec "
            "$defs.kkt_witness.b_rob $defs.kkt_witness.lambda_star $defs.kkt_witness.mu_hi "
            "$defs.kkt_witness.mu_lo $defs.kkt_witness.qp_weights $defs.kkt_witness.step_index "
            "$defs.kkt_witness.u_nom $defs.kkt_witness.u_star absorbing_latch_preserved fallback_latched "
            "filter_domain filter_spec filter_spec.assumed_runtime_parameters "
            "filter_spec.assumed_runtime_parameters.[].basis "
            "filter_spec.assumed_runtime_parameters.[].parameter "
            "filter_spec.assumed_runtime_parameters.[].unit "
            "filter_spec.assumed_runtime_parameters.[].value filter_spec.benchmark_case "
            "filter_spec.cbf_parameters filter_spec.cbf_parameters.cbf_margin "
            "filter_spec.cbf_parameters.ceiling_unit filter_spec.cbf_parameters.certified_box_ceiling "
            "filter_spec.cbf_parameters.certified_box_floor filter_spec.cbf_parameters.d0 "
            "filter_spec.cbf_parameters.d_x_eff filter_spec.cbf_parameters.d_x_m1 "
            "filter_spec.cbf_parameters.degraded_margin_eta filter_spec.cbf_parameters.delta_cert "
            "filter_spec.cbf_parameters.delta_unit filter_spec.cbf_parameters.field_lipschitz_Lf "
            "filter_spec.cbf_parameters.gamma filter_spec.cbf_parameters.held_margin "
            "filter_spec.cbf_parameters.issf_delta_excess_max filter_spec.cbf_parameters.lipschitz_Lx "
            "filter_spec.cbf_parameters.nominal_residual_loss_m1 "
            "filter_spec.cbf_parameters.nominal_residual_loss_tau_eff_max "
            "filter_spec.cbf_parameters.safety_envelope_ceiling filter_spec.cbf_parameters.sensor_bound "
            "filter_spec.cbf_parameters.state_unit filter_spec.filter_domain filter_spec.input_channels "
            "filter_spec.input_dimension filter_spec.residual_monitor_config "
            "filter_spec.residual_monitor_config.betting_alpha_alarm "
            "filter_spec.residual_monitor_config.betting_alpha_warn "
            "filter_spec.residual_monitor_config.betting_deadband "
            "filter_spec.residual_monitor_config.betting_grid "
            "filter_spec.residual_monitor_config.betting_mu0 "
            "filter_spec.residual_monitor_config.betting_rounding_grid_den "
            "filter_spec.residual_monitor_config.cusum_h_alarm "
            "filter_spec.residual_monitor_config.cusum_h_warn "
            "filter_spec.residual_monitor_config.cusum_slack_kappa "
            "filter_spec.residual_monitor_config.cusum_triggers_hard_fallback "
            "filter_spec.residual_monitor_config.layer1_bound_basis "
            "filter_spec.residual_monitor_config.layer1_bound_mode "
            "filter_spec.residual_monitor_config.layer1_delta_cert "
            "filter_spec.residual_monitor_config.layer1_noise_margin "
            "filter_spec.residual_monitor_config.layer1_unit "
            "filter_spec.residual_monitor_config.stuck_sensor_active_channels "
            "filter_spec.residual_monitor_config.stuck_sensor_window_k filter_spec.rta_policy "
            "filter_spec.rta_policy.dwell_steps_k filter_spec.rta_policy.fallback_action "
            "filter_spec.rta_policy.fallback_is_absorbing filter_spec.rta_policy.hysteresis_margin_eta "
            "filter_spec.sampling_and_timing filter_spec.sampling_and_timing.delay_max_min "
            "filter_spec.sampling_and_timing.max_age_min "
            "filter_spec.sampling_and_timing.max_consecutive_dropouts "
            "filter_spec.sampling_and_timing.tau_eff_max_min filter_spec.sampling_and_timing.tau_min "
            "filter_spec.sampling_and_timing.time_unit filter_summary filter_summary.box_violation_count "
            "filter_summary.first_farkas_witness filter_summary.infeasible_count "
            "filter_summary.interventions_count filter_summary.kkt_witness_sample "
            "filter_summary.min_cbf_margin_observed final_mode first_fallback_step first_fallback_trigger "
            "hysteresis_dwell_preserved mode_counts mode_counts.Degraded mode_counts.Fallback "
            "mode_counts.Filtered mode_counts.Nominal monitor_summary monitor_summary.betting_alarm_step "
            "monitor_summary.betting_warn_step monitor_summary.cusum_alarm_step "
            "monitor_summary.cusum_warn_step monitor_summary.layer1_breach_count "
            "monitor_summary.max_abs_residual monitor_summary.max_betting_wealth "
            "monitor_summary.max_consecutive_dropouts_observed monitor_summary.max_cusum_stat "
            "monitor_summary.per_channel_max_abs_residuals monitor_summary.stuck_sensor_faults_count "
            "steps_evaluated "
        ).split(), "engine_input"),
        **dict.fromkeys((
            "$defs.exact_rational.den $defs.exact_rational.num lean_theorem_name "
        ).split(), "lean_hypothesis"),
        **dict.fromkeys((
            "$defs.farkas_witness.barrier_id $defs.input_box_channel.channel_id "
            "$defs.linked_m1_audit_ref.audit_path $defs.linked_m1_audit_ref.audit_sha256 "
            "$defs.linked_m1_audit_ref.discrepancy_cert_id $defs.linked_m4_contract_ref.ag_contract_id "
            "$defs.linked_m4_contract_ref.contract_path $defs.linked_m4_contract_ref.contract_sha256 "
            "cert_id fallback_event_id fallback_event_ids filter_spec.ag_contract_id "
            "filter_spec.cbf_parameters.cbf_residual_ref filter_spec.cbf_parameters.tc_ref "
            "filter_spec.discrepancy_cert_id filter_spec.graph_sha256 filter_spec.linked_m1_audit_ref "
            "filter_spec.linked_m4_contract_ref filter_spec.mechanism_ref_id filter_spec.source_format "
            "filter_spec.source_manifest_sha256 filter_spec.spec_id lean_file_sha256 lean_status "
            "migration_metadata migration_metadata.migrated_from_v1_schema "
            "migration_metadata.migrated_from_v1_sha256 migration_metadata.original_provenance_tier "
            "migration_metadata.original_status migration_metadata.raw_rational_tokens "
            "migration_metadata.raw_rational_tokens.[].path "
            "migration_metadata.raw_rational_tokens.[].token migration_metadata.source_benchmark_id "
            "proof_decl_ref provenance_tier scenario_id schema spec_id system_id "
        ).split(), "provenance_anchor"),
        **dict.fromkeys((
            "verdict "
        ).split(), "feedback_output"),
    },
}
