"""Exact, single-hold reactor obligations. No online controller or actuation."""

import json
from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from .contracts_m4 import (
    AG, PRECEDENCE, obj_to_rat as q, rat_to_obj as rat, resolve_json_pointer,
    to_rat, validate_ag_contract, validate_m0_record,
)

HENSON = "exothermic_cstr_henson_seborg"
FORMAL = "cstr_example_formalcontrol"
AUDIT_PATH = "modules/m1_uncertainty/reports/target_c_audit.json"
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


def _audit(cert_id):
    raw = (Path(__file__).resolve().parents[3] / AUDIT_PATH).read_bytes()
    audit = json.loads(raw)
    ref = dict(audit_path=AUDIT_PATH, audit_sha256=sha256(raw).hexdigest(),
               **{k: p for k, (p, _) in _POINTERS.items()})
    for tag in ("single_hold", "full"):
        cert = audit[tag]["contracts"]["model_discrepancy_cert"]
        if cert["cert_id"] == cert_id:
            validate_m0_record("model_discrepancy_cert@1", cert)
            return audit, ref, cert
    raise ValueError("unknown Target C discrepancy certificate")


def _bindings(audit, cert):
    a = audit["assumptions"]
    fields = {key: rat(cert[field]) for key, field in _CERT_FIELDS.items()}
    for pointer, key in _POINTERS.values():
        fields[key] = rat(resolve_json_pointer(audit, pointer))
    fields.update(tau_min=rat(a["sampling_period_min"]), gamma_per_min=rat(a["gamma_per_min"]),
                  tc_ref_K=rat(a["reference"][2]), t_safe_K=rat(365),
                  u_min_K=rat(a["operating_box"][2][0]), u_max_K=rat(a["operating_box"][2][1]))
    return fields


def target_c_budget(tag="single_hold", *, delay=0, dropouts=0):
    """Return even failing numbers for trace diagnostics, never an active contract."""
    audit, _, cert = _audit("cstr-" + tag)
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
    if plan["target_control_benchmark"] == FORMAL:
        if (plan["discrepancy_cert_id"] is not None or plan["linked_m1_audit_ref"] is not None
                or linked_m1_cert is not None or q(b["tc_ref_K"]) != 290
                or (q(b["u_min_K"]), q(b["u_max_K"]), q(b["t_safe_K"])) != (285, 295, 360)):
            raise ValueError("invalid FormalControl reference")
        return RatBox2(("1/10", 1), (300, 360)), (285, 295)
    if plan["target_control_benchmark"] != HENSON:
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


def reactor_plan(phases, stoessel, *, target_control_benchmark=HENSON, tag="single_hold",
                 cbf_budget=None, min_dwell_min=None):
    """Build trace inputs. FormalControl requires a separate caller-supplied structural budget."""
    if target_control_benchmark == HENSON:
        audit, ref, cert = _audit("cstr-" + tag)
        cert_id, scope = cert["cert_id"], audit["scope"]["hold"]
        if cbf_budget is None:
            cbf_budget = target_c_budget(tag)
    elif target_control_benchmark == FORMAL and cbf_budget is not None:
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
    validate_ag_contract(contract, cert, spec, audited_theorems=audited_theorems)
    return contract
