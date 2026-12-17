"""Exact, single-hold reactor obligations. No online controller or actuation."""

import json
from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from contextlib import contextmanager
from contextvars import ContextVar
import re

from formalchemlab.contracts import validate_contract
from formalchemlab.contracts.registry import validate_material_ids
from formalchemlab.core.intervals import Interval
from formalchemlab.core.rationals import canonical_rat as rat, obj_to_rat as q, parse_rat as to_rat

AG = "protocol_ag_contract@1"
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


_POINTERS = {
    "sensor_bound_json_pointer": ("/assumptions/sensor_bound_K", "sensor_bound_K"),
    "residual_ref_lower_json_pointer": ("/residual_ref_K_per_min/lower", "cbf_residual_ref"),
    "nominal_residual_loss_json_pointer": ("/nominal_residual_loss_K_per_min", "nominal_residual_loss_K_per_min"),
}
_CERT_FIELDS = {
    "delta_bound_K_per_min": "delta_bound", "d_x_K": "trajectory_bound_dX",
    "d0_K": "initial_bound_d0", "actuator_bound_K": "input_bound_dU",
    "lx": "lipschitz_Lx", "lu": "lipschitz_Lu",
}
_ACTIVE = {"controlled_charge", "certified_hold", "controlled_quench"}
ASSUMED = ("t_d24", "x_accum", "mtt")


@dataclass(frozen=True)
class RatBox2:
    c_a: tuple[Fraction, Fraction]
    temp_K: tuple[Fraction, Fraction]

    def __post_init__(self):
        for name in ("c_a", "temp_K"):
            lo, hi = map(to_rat, getattr(self, name))
            if lo > hi:
                raise ValueError("inverted box")
            object.__setattr__(self, name, (lo, hi))

    @classmethod
    def from_obj(cls, box):
        if isinstance(box, cls):
            return box
        if box["c_a"]["unit"] != "mol/L" or box["temp_K"]["unit"] != "K":
            raise ValueError("wrong box units")
        return cls(*[(q(b["lo"]), q(b["hi"])) for b in (box["c_a"], box["temp_K"])])

    def to_obj(self):
        return {name: dict(lo=rat(lo), hi=rat(hi), unit=unit)
                for name, (lo, hi), unit in (("c_a", self.c_a, "mol/L"), ("temp_K", self.temp_K, "K"))}


def box_contains(outer, inner):
    a, b = map(RatBox2.from_obj, (outer, inner))
    return all(lo <= x <= y <= hi for (lo, hi), (x, y) in
               ((a.c_a, b.c_a), (a.temp_K, b.temp_K)))


def check_stoessel(stoessel):
    s = {k: q(v) for k, v in stoessel.items() if k != "assumed_parameters"}
    rise = s["h_coeff_K_L_mol"] * s["c_a_max_mol_L"]
    mtsr = s["t_proc_K"] + rise * s["x_accum"]
    if (stoessel["assumed_parameters"] != list(ASSUMED) or not 0 <= s["x_accum"] <= 1
            or min(s["h_coeff_K_L_mol"], s["c_a_max_mol_L"]) < 0 or s["t_proc_K"] <= 0
            or rise != s["delta_t_ad_K"] or mtsr != s["mtsr_K"] or mtsr >= min(s["mtt_K"], s["t_d24_K"])):
        raise ValueError("stoessel_criticality_violation")
    return mtsr


def margins(budget):
    b = {k: q(v) for k, v in budget.items() if k != "max_consecutive_dropouts"}
    slack = b["cbf_residual_ref"] - (b["lx"] * b["d_x_K"] + b["lu"] * b["actuator_bound_K"])
    return slack, slack - b["nominal_residual_loss_K_per_min"] - b["delta_bound_K_per_min"]


def check_cbf_and_held_margin(budget):
    slack, held = margins(budget)
    b = {k: q(v) for k, v in budget.items() if k != "max_consecutive_dropouts"}
    n, tau = budget["max_consecutive_dropouts"], b["tau_min"]
    if (type(n) is not int or n < 0 or tau <= 0 or b["t_safe_K"] <= 0
            or b["max_age_min"] != (n + 1) * tau or not 0 <= b["delay_max_min"] <= tau
            or not 0 < b["gamma_per_min"] * tau <= 1
            or not 0 < b["u_min_K"] <= b["certified_u_min_K"] <= b["tc_ref_K"]
            <= b["certified_u_max_K"] <= b["u_max_K"]
            or any(b[k] < 0 for k in (*_CERT_FIELDS, "sensor_bound_K", "nominal_residual_loss_K_per_min"))
            or b["cbf_margin"] != slack or b["held_margin_K_per_min"] != held or min(slack, held) < 0):
        raise ValueError(f"cbf_ag_margin_violation (slack={slack}, held={held})")
    return slack, held


@dataclass(frozen=True)
class ReactorReference:
    """Run-local audit and optional independent structural comparison domain."""
    audit_bytes: bytes
    audit_path: str
    target: str
    safety_ceiling_K: Fraction
    comparison_target: str | None = None
    comparison_domain: RatBox2 | None = None
    comparison_inputs: tuple | None = None
    comparison_reference_K: Fraction | None = None

    def __post_init__(self):
        if not self.target or self.target == self.comparison_target or to_rat(self.safety_ceiling_K) <= 0:
            raise ValueError("invalid reference identity or safety ceiling")
        if self.comparison_target is not None:
            if self.comparison_inputs is None or not isinstance(self.comparison_domain, RatBox2):
                raise ValueError("missing structural domain")
            lo, hi = map(to_rat, self.comparison_inputs)
            if not lo <= to_rat(self.comparison_reference_K) <= hi:
                raise ValueError("structural setpoint outside actuator domain")
            object.__setattr__(self, "comparison_inputs", (lo, hi))


_reference = ContextVar("reactor_reference", default=None)


@contextmanager
def use_reference(reference: ReactorReference):
    """Bind audit bytes for a complete compilation, including nested trace checks."""
    token = _reference.set(reference)
    try:
        yield reference
    finally:
        _reference.reset(token)


def _current():
    reference = _reference.get()
    if reference is None:
        raise ValueError("bind a reactor audit with use_reference")
    return reference


def _audit(cert_id=None, *, tag=None):
    raw = _current().audit_bytes
    audit = json.loads(raw)
    ref = dict(audit_path=_current().audit_path, audit_sha256=sha256(raw).hexdigest(),
               **{k: p for k, (p, _) in _POINTERS.items()})
    for key, entry in audit.items():
        if not isinstance(entry, dict) or (tag is not None and tag != key):
            continue
        cert = entry.get("contracts", {}).get("model_discrepancy_cert")
        if cert and (tag is not None or cert["cert_id"] == cert_id):
            if cert["schema"] != "model_discrepancy_cert@1":
                raise ValueError("expected discrepancy certificate")
            validate_contract(cert)
            return audit, ref, cert
    raise ValueError("unknown reactor discrepancy certificate")


def _bindings(audit, cert):
    a = audit["assumptions"]
    fields = {key: rat(cert[field]) for key, field in _CERT_FIELDS.items()}
    for pointer, key in _POINTERS.values():
        fields[key] = rat(resolve_json_pointer(audit, pointer))
    fields.update(tau_min=rat(a["sampling_period_min"]), gamma_per_min=rat(a["gamma_per_min"]),
                  tc_ref_K=rat(a["reference"][2]), t_safe_K=rat(_current().safety_ceiling_K),
                  u_min_K=rat(a["operating_box"][2][0]), u_max_K=rat(a["operating_box"][2][1]))
    return fields


def target_c_budget(tag="single_hold", *, delay=0, dropouts=0):
    """Return even failing numbers for trace diagnostics, never an active contract."""
    audit, _, cert = _audit(tag=tag)
    b = _bindings(audit, cert)
    b.update(certified_u_min_K=rat(audit["applied_jacket_K"]["lower"]),
             certified_u_max_K=rat(audit["applied_jacket_K"]["upper"]),
             delay_max_min=rat(delay), max_consecutive_dropouts=dropouts,
             max_age_min=rat((dropouts + 1) * q(b["tau_min"])))
    slack, held = margins(b)
    if (slack != to_rat(audit[tag]["budget"]["slack"])
            or held != to_rat(audit[tag]["held_margin_with_drift_and_mismatch"])):
        raise ValueError("inconsistent M1 audit margins")
    b.update(cbf_margin=rat(slack), held_margin_K_per_min=rat(held))
    return b


def _link(plan, linked_m1_cert=None):
    b = plan["cbf_budget"]
    ref = _current()
    if ref.comparison_target is not None and plan["target_control_benchmark"] == ref.comparison_target:
        if (plan["discrepancy_cert_id"] is not None or plan["linked_m1_audit_ref"] is not None
                or linked_m1_cert is not None or q(b["tc_ref_K"]) != to_rat(ref.comparison_reference_K)
                or (q(b["u_min_K"]), q(b["u_max_K"]), q(b["t_safe_K"])) != (*ref.comparison_inputs, ref.comparison_domain.temp_K[1])):
            raise ValueError("invalid FormalControl reference")
        return ref.comparison_domain, ref.comparison_inputs
    if plan["target_control_benchmark"] != ref.target:
        raise ValueError("unknown benchmark")
    audit, ref, cert = _audit(plan["discrepancy_cert_id"])
    if ref != plan["linked_m1_audit_ref"] or (linked_m1_cert is not None and cert != linked_m1_cert):
        raise ValueError("M1 reference mismatch")
    if any(q(b[key]) != q(value) for key, value in _bindings(audit, cert).items()):
        raise ValueError("M1 scalar mismatch")
    domain = cert["domain"]
    ca, temp, tc = [(to_rat(domain[k]["lower"]), to_rat(domain[k]["upper"])) for k in ("c_A", "T", "T_c")]
    applied = audit["applied_jacket_K"]
    return RatBox2(ca, temp), (max(tc[0], to_rat(applied["lower"])), min(tc[1], to_rat(applied["upper"])))


def phase_violations(plan, index, linked_m1_cert=None):
    """Evaluate the incoming boundary only, so future faults do not move earlier."""
    errors = set()
    phases, b = plan["phases"], plan["cbf_budget"]
    p = phases[index]
    kind = p["phase_kind"]
    if kind not in _ACTIVE | {"precheck_inertize", "safe_shutdown"}:
        errors.add("phase_box_chaining_violation")
    prev = phases[index - 1] if index else None
    start, end, dwell = q(p["t_start_min"]), q(p["t_end_min"]), q(plan["min_dwell_min"])
    if (start != (q(prev["t_end_min"]) if prev else 0) or not end - start >= dwell >= q(b["tau_min"]) > 0
            or any(other["phase_id"] == p["phase_id"] for other in phases[:index])):
        errors.add("non_zeno_dwell_violation")
    if kind == "controlled_quench" and not p["vented_required"]:
        errors.add("unsafe_quench_guard")
    tc = p["jacket_setpoint_K"]
    if tc is not None and not q(b["u_min_K"]) <= q(tc) <= q(b["u_max_K"]):
        errors.add("actuator_saturation_violation")
    try:
        entry, exit_box = [RatBox2.from_obj(p[k]) if p[k] is not None else None
                           for k in ("entry_box", "exit_box")]
        if kind in _ACTIVE:
            if entry is None or exit_box is None or exit_box.temp_K[1] > q(b["t_safe_K"]):
                errors.add("phase_box_chaining_violation")
            if prev and prev["phase_kind"] in _ACTIVE and not box_contains(entry, prev["exit_box"]):
                errors.add("phase_box_chaining_violation")
    except (ValueError, TypeError, KeyError):
        errors.add("phase_box_chaining_violation")
    if kind == "certified_hold":
        lo, hi = q(b["certified_u_min_K"]), q(b["certified_u_max_K"])
        if tc is None or not lo <= q(tc) <= hi:
            errors.add("certified_input_envelope_violation")
        try:
            domain, (u_min, u_max) = _link(plan, linked_m1_cert)
            if not u_min <= lo <= hi <= u_max:
                errors.add("certified_domain_inclusion_violation")
            if "phase_box_chaining_violation" not in errors and (
                not box_contains(domain, entry) or not box_contains(domain, exit_box)
            ):
                errors.add("certified_domain_inclusion_violation")
        except ValueError:
            errors.add("cbf_ag_margin_violation")
        try:
            check_stoessel(plan["stoessel"])
        except ValueError:
            errors.add("stoessel_criticality_violation")
        try:
            check_cbf_and_held_margin(b)
        except ValueError:
            errors.add("cbf_ag_margin_violation")
    return sorted(errors, key=PRECEDENCE.index)


class ScheduleViolation(ValueError):
    """A schedule rejection may be bound to its trace step by the certificate emitter."""

    def __init__(self, phase, codes):
        self.phase = phase
        self.codes = codes
        super().__init__(f"{codes[0]} at {phase['phase_id']}")

    def witness(self, step_index, *, vessel_id=None):
        if self.codes[0] not in PRECEDENCE[14:]:
            if vessel_id is None:
                raise ValueError("vessel-level guard requires vessel_id")
            return dict(step_index=step_index, op_kind="EnterControlPhase", phase_id=None,
                        vessel_id=vessel_id, invariant_code=self.codes[0], summary=str(self),
                        rational_witnesses={k: self.phase[k] for k in ("t_start_min", "t_end_min")},
                        symbolic_witnesses={"phase_kind": self.phase["phase_kind"]})
        return dict(step_index=step_index, op_kind="PhaseSchedule", phase_id=self.phase["phase_id"],
                    vessel_id=None, invariant_code=self.codes[0], summary=str(self),
                    rational_witnesses={k: self.phase[k] for k in ("t_start_min", "t_end_min")},
                    symbolic_witnesses={"phase_kind": self.phase["phase_kind"]})


def check_phase_schedule(plan, linked_m1_cert=None):
    if not plan["phases"]:
        raise ValueError("empty schedule")
    for index, p in enumerate(plan["phases"]):
        if errors := phase_violations(plan, index, linked_m1_cert):
            raise ScheduleViolation(p, errors)


def check_ag_payload(plan, linked_m1_cert=None):
    check_phase_schedule(plan, linked_m1_cert)
    _, (lo, hi) = _link(plan, linked_m1_cert)
    b = plan["cbf_budget"]
    if not lo <= q(b["certified_u_min_K"]) <= q(b["certified_u_max_K"]) <= hi:
        raise ValueError("certified_domain_inclusion_violation")
    check_stoessel(plan["stoessel"])
    check_cbf_and_held_margin(plan["cbf_budget"])
    if plan["emergency_fallback_trigger"]["threshold_delta_K_per_min"] != plan["cbf_budget"]["delta_bound_K_per_min"]:
        raise ValueError("fallback threshold mismatch")


def reactor_plan(phases, stoessel, *, target_control_benchmark=None, tag="single_hold",
                 cbf_budget=None, min_dwell_min=None):
    """Build trace inputs. FormalControl requires a separate caller-supplied structural budget."""
    reference = _current()
    if target_control_benchmark is None:
        target_control_benchmark = reference.target
    if target_control_benchmark == reference.target:
        audit, ref, cert = _audit(tag=tag)
        cert_id, scope = cert["cert_id"], audit["scope"]["hold"]
        if cbf_budget is None:
            cbf_budget = target_c_budget(tag)
    elif target_control_benchmark == reference.comparison_target and cbf_budget is not None:
        ref = cert_id = None
        scope = "Structural comparison only. No sampled-data guarantee from FormalControl."
    else:
        raise ValueError("unknown benchmark or missing structural budget")
    return deepcopy(dict(
        discrepancy_cert_id=cert_id, linked_m1_audit_ref=ref, target_control_benchmark=target_control_benchmark,
        provenance_tier="simulated_benchmark", stoessel=stoessel, cbf_budget=cbf_budget, phases=phases,
        min_dwell_min=cbf_budget["tau_min"] if min_dwell_min is None else rat(min_dwell_min),
        compile_time_guarantees=["Phase chaining, dwell, actuator bounds and static thermal and budget checks."],
        runtime_assumptions_for_m5=[scope, "Enforce sensor, delay, dropout, actuator and residual bounds.",
                                    "Check saturated filter feasibility and recursive invariance at runtime."],
        emergency_fallback_trigger=dict(condition_kind="residual_exceeds_delta",
                                        condition="Observed residual exceeds the discrepancy bound.",
                                        threshold_delta_K_per_min=cbf_budget["delta_bound_K_per_min"],
                                        action="emergency_shutdown")))


def build_protocol_ag_contract(spec, cert, plan, *, contract_id=None, audited_theorems=()):
    contract = dict(deepcopy(plan), schema=AG, spec_id=spec["spec_id"], cert_id=cert["cert_id"],
                    contract_id=contract_id or "ag-" + cert["cert_id"])
    for record in (spec, cert, contract):
        validate_contract(record)
    expected_tier = ("synthetic_fault_over_simulated_benchmark"
                     if spec["source_format"] == "synthetic_fault_mutation" else "simulated_benchmark")
    if (cert["provenance_tier"] != expected_tier or spec["schema"] != "protocol_spec@1" or cert["schema"] != "protocol_cert@1"
            or cert["spec_id"] != spec["spec_id"] or cert["steps_total"] != spec["step_count"]
            or spec["protocol_domain"] != "reactor_ag_handoff"
            or cert["protocol_domain"] != spec["protocol_domain"] or cert["verdict"] != "compiled_safe"
            or cert["first_failing_step"] is not None or cert["violated_invariants"]
            or cert["counterexample_witness"] is not None
            or not all(spec["safety_policy"]["enforce_" + key] for key in ("reactor_ag", "thermal_boiling"))):
        raise ValueError("handoff requires a matching safe reactor certificate")
    name = cert["lean_theorem_name"]
    if (cert["lean_status"] == "verified") != (name is not None) or (
            name is not None and name not in audited_theorems):
        raise ValueError("Lean status requires a successfully audited theorem")
    check_ag_payload(contract)
    return contract


def compile_protocol(spec, cert, plan, **bindings):
    """Compile a checked thermal handoff in the current reference context."""
    return build_protocol_ag_contract(spec, cert, plan, **bindings)


_FB_UNITS = {"temperature_K": "K", "duration_s": "s", "pressure_bar": "bar", "space_velocity_per_h": "1/h"}
_FB_FIELDS = {
    "catalyst_reduction": ("temperature_K", "duration_s", "pressure_bar"),
    "pressurize_reactor": ("pressure_bar",),
    "fixed_bed_catalysis": ("temperature_K", "pressure_bar", "space_velocity_per_h", "duration_s"),
    "depressurize_and_cool": (),
}


def _fb_step(operation, **parameters):
    rows = []
    for name, value in parameters.items():
        if isinstance(value, Interval):
            if value.width():
                raise ValueError("expected fixed quantity")
            value = value.lo
        rows.append(dict(name=name, lo=rat(value), hi=rat(value), unit=_FB_UNITS[name]))
    return dict(operation=operation, parameters=rows)


def catalyst_reduction(temperature_K, duration_s, pressure_bar):
    return _fb_step("catalyst_reduction", temperature_K=temperature_K, duration_s=duration_s,
                    pressure_bar=pressure_bar)


def pressurize_reactor(pressure_bar):
    return _fb_step("pressurize_reactor", pressure_bar=pressure_bar)


def fixed_bed_catalysis(temperature_K, pressure_bar, space_velocity_per_h, duration_s):
    return _fb_step("fixed_bed_catalysis", temperature_K=temperature_K, pressure_bar=pressure_bar,
                    space_velocity_per_h=space_velocity_per_h, duration_s=duration_s)


def depressurize_and_cool():
    return _fb_step("depressurize_and_cool")


def _fb_parameters(step):
    op, rows = step["operation"], step["parameters"]
    if op not in _FB_FIELDS or sorted(row["name"] for row in rows) != sorted(_FB_FIELDS[op]):
        raise ValueError("unknown operation or invalid parameter inventory")
    result = {}
    for row in rows:
        name = row["name"]
        if row["unit"] != _FB_UNITS[name]:
            raise ValueError("incorrect parameter unit")
        iv = Interval(row["lo"], row["hi"])
        if iv.width() or iv.lo <= 0:
            raise ValueError("expected positive fixed quantity")
        result[name] = iv
    return result


def validate_fixed_bed_steps(steps, *, temp_range_K, pressure_range_bar, temperature_K, pressure_bar,
                             space_velocity_per_h, horizon_s, dwell_s, reduction_temp_ceiling_K=None,
                             pressure_ceiling_bar=None):
    """Check the complete sequence. Only catalytic holds count toward the monitoring horizon."""
    dwell = to_rat(dwell_s)
    horizon = None if horizon_s is None else to_rat(horizon_s)
    if dwell <= 0 or (horizon is not None and horizon < dwell):
        raise ValueError("invalid monitoring horizon or dwell")
    if temp_range_K.lo <= 0:
        raise ValueError("temperature_out_of_bounds")
    p_ceil = None if pressure_ceiling_bar is None else to_rat(pressure_ceiling_bar)
    if pressure_range_bar.lo <= 0 or (p_ceil is not None and pressure_range_bar.hi >= p_ceil):
        raise ValueError("pressure_limit_violation")
    reduction_ceiling = temp_range_K.hi if reduction_temp_ceiling_K is None else to_rat(reduction_temp_ceiling_K)
    steps = list(steps)
    ops = [step["operation"] for step in steps]
    if not ops or ops[0] != "catalyst_reduction":
        raise ValueError("missing_catalyst_reduction")
    if len(ops) < 2 or ops[1] != "pressurize_reactor":
        raise ValueError("missing_pressurize_reactor")
    if ops[-1] != "depressurize_and_cool":
        raise ValueError("missing_depressurize_and_cool")
    if len(ops) < 4 or any(op != "fixed_bed_catalysis" for op in ops[2:-1]):
        raise ValueError("invalid fixed-bed catalysis sequence")

    elapsed = 0
    for step in steps:
        params = _fb_parameters(step)
        if step["operation"] == "catalyst_reduction":
            if params["temperature_K"].lo > reduction_ceiling:
                raise ValueError("temperature_out_of_bounds")
            pressure = params["pressure_bar"].lo
            if (pressure > pressure_range_bar.hi if p_ceil is None else pressure >= p_ceil):
                raise ValueError("pressure_limit_violation")
        elif step["operation"] == "pressurize_reactor":
            if not pressure_range_bar.contains(params["pressure_bar"]):
                raise ValueError("pressure_limit_violation")
        elif step["operation"] == "fixed_bed_catalysis":
            if (not temp_range_K.contains(params["temperature_K"])
                    or params["temperature_K"].lo != to_rat(temperature_K)):
                raise ValueError("temperature_out_of_bounds")
            if (not pressure_range_bar.contains(params["pressure_bar"])
                    or params["pressure_bar"].lo != to_rat(pressure_bar)):
                raise ValueError("pressure_limit_violation")
            if params["space_velocity_per_h"].lo != to_rat(space_velocity_per_h):
                raise ValueError("space_velocity_mismatch")
            duration = params["duration_s"].lo
            if duration < dwell:
                raise ValueError("hold shorter than dwell")
            elapsed += duration
    if horizon is not None and elapsed > horizon:
        raise ValueError("measurement duration exceeds horizon")


def compile_fixed_bed_protocol(steps, *, system_id, spec_id, cert_id, contract_id, provenance_tier,
                               operating_setpoints, bed_temp_K, temp_ceiling_K, reactor_pressure_bar,
                               pressure_ceiling_bar, horizon_s, dwell_s,
                               measured_telemetry_channels=("bed_temp_K", "reactor_pressure_bar"),
                               domain_profile="fixed_bed_thermocatalysis", runtime_assumptions=(),
                               fallback_policy="stop_reactant_feed_inert_purge_and_cool",
                               discrepancy_cert_id=None, discrepancy_cert_sha256=None,
                               feed_material_ids=None, catalyst_material_ids=None, max_thermal_drive_K=None,
                               reduction_temp_ceiling_K=None):
    """Return the fixed-bed specification, static certificate and monitoring handoff.

    The envelope covers catalytic holds. Reduction has a separate temperature ceiling.
    depressurize_and_cool() is a static sequence guard. Runtime interlocks enforce
    the cooldown and depressurization ramp rates.
    """
    def window(value):
        return value if isinstance(value, Interval) else Interval(*value)

    common = dict(system_id=system_id, provenance_tier=provenance_tier)
    pack = dict(domain_profile=domain_profile, primitive_pack="reactor_thermal")
    spec = dict(common, **pack, schema="protocol_spec@2", spec_id=spec_id,
                protocol_domain="reactor_thermal", steps=deepcopy(list(steps)))
    validate_contract(spec)

    fixed = dict(operating_setpoints)
    required = {"temperature_K", "pressure_bar", "space_velocity_per_h"}
    if not required <= fixed.keys() <= required | {"jacket_setpoint_K"}:
        raise ValueError("invalid fixed-bed operating setpoints")
    for field, value in fixed.items():
        scalar = to_rat(value)
        if scalar <= 0:
            raise ValueError("nonpositive operating setpoint")
        fixed[field] = rat(scalar)
    for field, ids in (("feed_material_ids", feed_material_ids), ("catalyst_material_ids", catalyst_material_ids)):
        if ids is not None:
            if isinstance(ids, tuple):
                ids = list(ids)
            validate_material_ids(ids)
            fixed[field] = ids.copy()
    drive = None if max_thermal_drive_K is None else to_rat(max_thermal_drive_K)
    if drive is not None and drive < 0:
        raise ValueError("negative thermal drive limit")
    channels = list(measured_telemetry_channels)
    measured = set(channels)
    if (not {"bed_temp_K", "reactor_pressure_bar"} <= measured
            or len(measured) != len(channels) or measured & fixed.keys()):
        raise ValueError("expected distinct measured channels including bed temperature and reactor pressure")

    temp_win, press_win = window(bed_temp_K), window(reactor_pressure_bar)
    temp_limit, press_limit = to_rat(temp_ceiling_K), to_rat(pressure_ceiling_bar)
    red_ceil = temp_limit if reduction_temp_ceiling_K is None else to_rat(reduction_temp_ceiling_K)
    if temp_win.lo <= 0 or temp_win.hi >= temp_limit or red_ceil <= 0:
        raise ValueError("temperature_out_of_bounds")
    if press_win.lo <= 0 or press_win.hi >= press_limit:
        raise ValueError("pressure_limit_violation")
    validate_fixed_bed_steps(spec["steps"], temp_range_K=temp_win, pressure_range_bar=press_win,
                             temperature_K=fixed["temperature_K"], pressure_bar=fixed["pressure_bar"],
                             space_velocity_per_h=fixed["space_velocity_per_h"], horizon_s=horizon_s,
                             dwell_s=dwell_s, reduction_temp_ceiling_K=red_ceil, pressure_ceiling_bar=press_limit)

    cert = dict(common, schema="protocol_cert@2", spec_id=spec_id, cert_id=cert_id,
                protocol_domain="reactor_thermal", verdict="compiled_safe", steps_total=len(spec["steps"]),
                first_failing_step=None, violated_invariants=[], counterexample_witness=None,
                lean_theorem_name=None, lean_status="not_run", proof_decl_ref=None, lean_file_sha256=None)
    validate_contract(cert)
    envelope = dict(horizon_s=None if horizon_s is None else rat(horizon_s), dwell_s=rat(dwell_s),
                    bounds=[], invariant_set=[])
    for channel, iv, limit, unit in (("bed_temp_K", temp_win, temp_limit, "K"),
                                     ("reactor_pressure_bar", press_win, press_limit, "bar")):
        envelope["bounds"].append(dict(channel=channel, lo=rat(iv.lo), hi=rat(iv.hi), unit=unit))
        envelope["invariant_set"].append(dict(channel=channel, kind="upper_safety_ceiling",
                                              bound=rat(limit), unit=unit))
    if drive is not None:
        envelope["max_thermal_drive_K"] = rat(drive)
    ag = dict(common, **pack, schema="protocol_ag_contract@2", contract_id=contract_id,
              discrepancy_cert_id=discrepancy_cert_id, discrepancy_cert_sha256=discrepancy_cert_sha256,
              operating_setpoints=fixed, measured_telemetry_channels=channels, operating_envelope=envelope,
              runtime_assumptions=list(runtime_assumptions), fallback_policy=fallback_policy)
    validate_contract(ag)
    return spec, cert, ag
