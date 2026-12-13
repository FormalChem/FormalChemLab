"""Draft 2020-12 sidecars, exact witnesses and run-scoped reference checks."""

import json
import re
from fractions import Fraction
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

from . import contracts_m4, gronwall_bound, obj_to_rat, rat_to_obj, reactor_ag_engine, to_rat
from .residual_monitor import betting_parameters
from .rta_automaton import PRECEDENCE, REJECTIONS, hard_trigger
from .safety_filter import (
    KKTWitness, check_issf_clearance, compute_robust_margin, hold_horizon, support, verify_kkt,
)

_ROOT = Path(__file__).resolve().parents[1]
SPEC, CERT, EVENT = "safety_filter_spec@1", "runtime_monitor_cert@1", "fallback_event@1"
validate_m0_record = contracts_m4.validate_m0_record
validate_m3_record = contracts_m4.validate_m3_record
validate_m4_record = contracts_m4.validate_contract
q = obj_to_rat
CASES = {
    "5A": ("exothermic_cstr_closed_loop", "m4_ag_contract_handoff", "K", 3, ["T_reactor_K"]),
    "5B": ("aem_electrolyzer_voltage_derating", "real_electrolyzer_csv", "mV", 5, ["Ewe_mV"]),
    "5C": ("miniplant_multisensor_monitoring", "real_miniplant_csv", "dimensionless", 4,
           ["T210_C", "T212_C", "PIC101_mbar", "M203_kg_per_h"]),
}
BANKS = {"heater_tracking", "column_thermal_parity", "mass_balance_parity", "pressure_margin"}
_AUDIT = "4e65a6c6f6fb16fd36c95f779b5e609f5dcb5d397226a153ce3ffe57efb3b163"
_CHANNEL_FIELDS = {
    "u_min": "u_min_K", "u_max": "u_max_K", "certified_u_min": "certified_u_min_K",
    "certified_u_max": "certified_u_max_K", "actuator_bound": "actuator_bound_K",
    "lipschitz_Lu": "lu",
}
_CBF_FIELDS = {
    "gamma": "gamma_per_min", "tc_ref": "tc_ref_K", "d0": "d0_K", "d_x_m1": "d_x_K",
    "sensor_bound": "sensor_bound_K", "lipschitz_Lx": "lx",
    "nominal_residual_loss_m1": "nominal_residual_loss_K_per_min",
    "delta_cert": "delta_bound_K_per_min", "cbf_residual_ref": "cbf_residual_ref",
    "cbf_margin": "cbf_margin", "held_margin": "held_margin_K_per_min",
    "safety_envelope_ceiling": "t_safe_K",
}


@cache
def get_validator(schema):
    if schema not in (SPEC, CERT, EVENT):
        return contracts_m4.get_validator(schema)
    definition = json.loads((_ROOT / "schemas" / f"{schema.split('@')[0]}.v1.schema.json").read_bytes())
    Draft202012Validator.check_schema(definition)
    return Draft202012Validator(definition)


def _exact(value):
    if isinstance(value, float):
        raise ValueError("binary floating point in sidecar")
    if isinstance(value, list):
        for item in value:
            _exact(item)
    if isinstance(value, dict):
        # Open evidence maps can themselves have keys named num and den.
        if value.keys() == {"num", "den"} and type(value["num"]) is int:
            q(value)
        for item in value.values():
            _exact(item)


def _validate(schema, record):
    try:
        get_validator(schema).validate(record)
    except ValidationError as exc:
        raise ValueError(f"{schema} {exc.json_path}: {exc.message}") from exc
    _exact(record)


def provenance_for(spec):
    simulated = spec["benchmark_case"] == "5A"
    if spec["source_format"] == "synthetic_fault_injection":
        return "synthetic_fault_over_simulated_benchmark" if simulated else "synthetic_fault_over_real_data"
    return "simulated_benchmark" if simulated else "real_experimental_time_series"


def _references(spec, mechanism_ref, discrepancy_cert, ag_contract):
    for field, ref in (("ag_contract_id", "linked_m4_contract_ref"),
                       ("discrepancy_cert_id", "linked_m1_audit_ref")):
        link = spec[ref]
        if spec[field] != (link[field] if link else None):
            raise ValueError(f"unbound {field}")
    mech, graph = spec["mechanism_ref_id"], spec["graph_sha256"]
    if (mech is None) != (graph is None):
        raise ValueError("mechanism and graph must be paired")
    if mechanism_ref is not None:
        validate_m0_record("mechanism_ref@1", mechanism_ref)
        if (mech, graph) != (mechanism_ref["mechanism_ref_id"], mechanism_ref["graph_sha256"]):
            raise ValueError("mechanism or graph mismatch")
    if discrepancy_cert is not None:
        validate_m0_record("model_discrepancy_cert@1", discrepancy_cert)
        if (discrepancy_cert["cert_id"] != spec["discrepancy_cert_id"]
                or mech is not None and discrepancy_cert["mechanism_ref_id"] != mech):
            raise ValueError("discrepancy certificate mismatch")
    if spec["benchmark_case"] == "5A":
        if (spec["ag_contract_id"] != "ag-4C-cert-canonical"
                or spec["discrepancy_cert_id"] != "cstr-single_hold"
                or spec["linked_m1_audit_ref"]["audit_sha256"] != _AUDIT):
            raise ValueError("5A requires the canonical M4 and M1 references")
        if discrepancy_cert is not None:
            audit = json.loads((_ROOT.parents[1] / reactor_ag_engine.AUDIT_PATH).read_bytes())
            if discrepancy_cert != audit["single_hold"]["contracts"]["model_discrepancy_cert"]:
                raise ValueError("Target C record mismatch")
    if spec["ag_contract_id"] is not None and spec["rta_policy"]["fallback_action"] != "emergency_shutdown":
        raise ValueError("M4 requires emergency_shutdown")
    if ag_contract is not None:
        _validate(contracts_m4.AG, ag_contract)
        reactor_ag_engine.check_ag_payload(ag_contract, discrepancy_cert)
        if (ag_contract["contract_id"] != spec["ag_contract_id"]
                or ag_contract["discrepancy_cert_id"] != spec["discrepancy_cert_id"]
                or ag_contract["emergency_fallback_trigger"]["action"] != spec["rta_policy"]["fallback_action"]):
            raise ValueError("M4 handoff mismatch")
        link = ag_contract["linked_m1_audit_ref"]
        if link and any(link[k] != spec["linked_m1_audit_ref"][k] for k in ("audit_path", "audit_sha256")):
            raise ValueError("M4 and M5 reference different audits")
        if spec["benchmark_case"] == "5A" and (
                ag_contract["cert_id"] != "4C-cert-canonical"
                or ag_contract["spec_id"] != "4C-spec-canonical"
                or ag_contract["cbf_budget"] != reactor_ag_engine.target_c_budget()):
            raise ValueError("noncanonical M4 certificate or budget")


def _check_cstr(spec, mode):
    cbf, channels = spec["cbf_parameters"], spec["input_channels"]
    timing, assumptions = spec["sampling_and_timing"], spec["assumed_runtime_parameters"]
    if channels[0]["unit"] != "K" or q(cbf["safety_envelope_ceiling"]) != 365:
        raise ValueError("expected jacket temperature and a 365 K barrier")
    if mode == "time_indexed_gronwall":
        budget = reactor_ag_engine.target_c_budget()
        if len(channels) != 1 or timing["tau_min"] != budget["tau_min"]:
            raise ValueError("Regime A requires the M1 sampling period and one actuator")
        for obj, fields in ((channels[0], _CHANNEL_FIELDS), (cbf, _CBF_FIELDS)):
            for key, source in fields.items():
                if obj[key] != budget[source]:
                    raise ValueError(f"Regime A budget mismatch: {key}")
        if (q(cbf["field_lipschitz_Lf"]) != Fraction(1459094519, 100000000)
                or q(cbf["certified_box_floor"]) != 353 or q(cbf["certified_box_ceiling"]) != 357):
            raise ValueError("incorrect transient-hold field or box")
        horizon = q(timing["tau_eff_max_min"])
        tube = gronwall_bound(q(cbf["d0"]), q(cbf["delta_cert"]), q(cbf["field_lipschitz_Lf"]), horizon)
        if q(cbf["d_x_eff"]) < tube + q(cbf["sensor_bound"]):
            raise ValueError("effective state budget does not enclose the M1 Gronwall tube")
        if horizon > q(timing["tau_min"]) and not any(
                re.search(r"pre[ _-]?hold|u_?\{?-1|u_minus_?1|u_prev", row["parameter"], re.I)
                and row["unit"] == "K" and row["value"] == rat_to_obj(290) for row in assumptions):
            raise ValueError("extended Regime A hold requires an explicit 290 K pre-hold input")
    else:
        if (len(channels) not in (1, 2) or len(channels) == 2 and channels[1]["unit"] != "L/min"
                or not q(channels[0]["certified_u_min"]) <= 300 <= q(channels[0]["certified_u_max"])
                or q(cbf["tc_ref"]) != 300 or q(cbf["certified_box_floor"]) != 318
                or q(cbf["certified_box_ceiling"]) != 336 or cbf["d_x_m1"] is not None
                or cbf["nominal_residual_loss_m1"] is not None or not assumptions):
            raise ValueError("expected a declared Regime B equilibrium budget and actuator units")


def _check_monitor(spec):
    case, cfg, cbf = spec["benchmark_case"], spec["residual_monitor_config"], spec["cbf_parameters"]
    _, _, unit, window, sensors = CASES[case]
    if (cfg["layer1_unit"] != unit or cfg["stuck_sensor_window_k"] != window
            or cfg["stuck_sensor_active_channels"] != sensors):
        raise ValueError("incorrect layer-1 unit or stuck-sensor configuration")
    mode, basis = cfg["layer1_bound_mode"], cfg["layer1_bound_basis"]
    delta, noise, band = (q(cfg[k]) for k in ("layer1_delta_cert", "layer1_noise_margin", "betting_deadband"))
    if min(delta, noise) < 0 or not 0 <= band < delta + noise:
        raise ValueError("invalid layer-1 tolerance or deadband")
    if case == "5A":
        if (mode, basis) not in (("time_indexed_gronwall", "m1_hard_bound"),
                                 ("time_uniform_iss", "iss_lyapunov_hard_bound")):
            raise ValueError("expected a hard CSTR bound")
        _check_cstr(spec, mode)
        sensor = q(cbf["sensor_bound"])
        if noise < sensor or (mode == "time_uniform_iss" and delta <= 0):
            raise ValueError("invalid CSTR sensor or ISS budget")
        if mode == "time_indexed_gronwall" and (delta < q(cbf["d0"]) or band >= q(cbf["d0"]) + sensor):
            raise ValueError("inconsistent initial Gronwall bound")
    elif ((mode, basis) != ("empirical_burnin_constant", "empirical_burnin_baseline")
          or case == "5B" and delta != q(cbf["delta_cert"])):
        raise ValueError("inconsistent empirical baseline")
    betting_parameters(cfg)
    if (not 0 < q(cfg["betting_alpha_alarm"]) < q(cfg["betting_alpha_warn"]) < 1
            or q(cfg["cusum_slack_kappa"]) < 0
            or not 0 < q(cfg["cusum_h_warn"]) < q(cfg["cusum_h_alarm"])):
        raise ValueError("inconsistent betting or CUSUM thresholds")


def validate_spec(spec, mechanism_ref=None, *, discrepancy_cert=None, ag_contract=None):
    _validate(SPEC, spec)
    case = spec["benchmark_case"]
    domain, source, unit, _, _ = CASES[case]
    if spec["filter_domain"] != domain or spec["source_format"] not in (source, "synthetic_fault_injection"):
        raise ValueError("case, domain or source mismatch")
    _references(spec, mechanism_ref, discrepancy_cert, ag_contract)
    channels, cbf = spec["input_channels"], spec["cbf_parameters"]
    if (len(channels) != spec["input_dimension"] or len({ch["channel_id"] for ch in channels}) != len(channels)
            or (case == "5C") != (not channels) or (case == "5C") != (cbf is None)):
        raise ValueError("invalid channel dimension, identity or CBF presence")
    for ch in channels:
        if (not q(ch["u_min"]) <= q(ch["certified_u_min"]) <= q(ch["certified_u_max"]) <= q(ch["u_max"])
                or q(ch["qp_weight"]) <= 0):
            raise ValueError("invalid certified actuator box or weight")
    horizon = hold_horizon(spec["sampling_and_timing"])
    if cbf is not None:
        compute_robust_margin(spec)
        check_issf_clearance(cbf)
        if (q(cbf["gamma"]) * horizon > 1 or min(q(cbf["sensor_bound"]), q(cbf["d0"])) < 0
                or cbf["delta_unit"] != ("K/min" if case == "5A" else "mV")
                or cbf["state_unit"] != unit or cbf["ceiling_unit"] != unit):
            raise ValueError("invalid CBF rate, uncertainty or unit")
        lo, hi = cbf["certified_box_floor"], cbf["certified_box_ceiling"]
        if lo is not None and hi is not None and q(lo) > q(hi):
            raise ValueError("inverted domain box")
    _check_monitor(spec)
    if q(spec["rta_policy"]["hysteresis_margin_eta"]) <= 0:
        raise ValueError("nonpositive hysteresis")


def _check_verdict(cert, spec):
    counts, final, n = cert["mode_counts"], cert["final_mode"], cert["steps_evaluated"]
    if sum(counts.values()) != n or not counts[final]:
        raise ValueError("invalid mode counts or final mode")
    if not cert["absorbing_latch_preserved"] or not cert["hysteresis_dwell_preserved"]:
        raise ValueError("supervisory invariant violated")
    if not spec["input_dimension"] and counts["Filtered"]:
        raise ValueError("monitor-only run cannot enter Filtered")
    step, trigger = cert["first_fallback_step"], cert["first_fallback_trigger"]
    event, ids = cert["fallback_event_id"], cert["fallback_event_ids"]
    if counts["Fallback"]:
        if (final != "Fallback" or not cert["fallback_latched"] or event is None or event not in ids
                or step != n - counts["Fallback"] or not hard_trigger(trigger, spec["residual_monitor_config"])):
            raise ValueError("invalid latch step, trigger or event")
        expected = "rejected_assumption_violation" if trigger in REJECTIONS else "certified_fallback_latched"
    else:
        if cert["fallback_latched"] or event is not None or ids or step is not None or trigger is not None:
            raise ValueError("non-fallback run cannot reference a latch")
        expected = ("certified_degraded" if counts["Degraded"] else
                    "certified_filtered" if counts["Filtered"] else "certified_nominal")
    if cert["verdict"] != expected:
        raise ValueError(f"expected {expected} from mode history and first trigger")


def _check_witnesses(cert, spec):
    summary, n = cert["filter_summary"], cert["steps_evaluated"]
    channels = spec["input_channels"]
    lo, hi, weights = (tuple(q(ch[k]) for ch in channels)
                       for k in ("certified_u_min", "certified_u_max", "qp_weight"))
    sample, farkas = summary["kkt_witness_sample"], summary["first_farkas_witness"]
    if not channels and (summary["interventions_count"] or summary["infeasible_count"]
                         or summary["box_violation_count"] or summary["min_cbf_margin_observed"] is not None):
        raise ValueError("monitor-only run has filter statistics")
    if sample is not None:
        if sample["step_index"] >= n or tuple(map(q, sample["qp_weights"])) != weights:
            raise ValueError("KKT step or locked weight mismatch")
        witness = KKTWitness(sample["u_star"], sample["lambda_star"], sample["mu_lo"], sample["mu_hi"], weights)
        verify_kkt(sample["u_nom"], lo, hi, sample["a_vec"], sample["b_rob"], witness)
    if (bool(summary["infeasible_count"]) != (farkas is not None)
            or cert["first_fallback_trigger"] == "filter_box_infeasible" and farkas is None):
        raise ValueError("inconsistent infeasibility count, trigger or witness")
    if farkas is not None:
        phi, b = q(farkas["phi_max"]), q(farkas["b_rob"])
        if (not farkas["barrier_id"].strip() or farkas["step_index"] >= n
                or phi != support(farkas["a_vec"], lo, hi) or not phi < b
                or q(farkas["deficit"]) != b - phi or farkas["step_index"] != cert["first_fallback_step"]
                or cert["first_fallback_trigger"] not in PRECEDENCE[:4]):
            raise ValueError("invalid named Farkas witness or latch step")


def validate_cert(cert, spec, *, audited_theorems=()):
    """Only successful external build and axiom audits may supply theorem names."""
    validate_spec(spec)
    _validate(CERT, cert)
    if (cert["spec_id"] != spec["spec_id"] or cert["filter_domain"] != spec["filter_domain"]
            or cert["provenance_tier"] != provenance_for(spec)):
        raise ValueError("certificate binding mismatch")
    name = cert["lean_theorem_name"]
    if ((cert["lean_status"] == "verified") != (name is not None)
            or name is not None and (not name.strip() or isinstance(audited_theorems, str)
                                     or name not in audited_theorems)):
        raise ValueError("Lean status requires a successfully audited theorem")
    _check_verdict(cert, spec)
    _check_witnesses(cert, spec)
    summary = cert["monitor_summary"]
    values = {k: q(v) for k, v in summary["per_channel_max_abs_residuals"].items()}
    maximum = q(summary["max_abs_residual"])
    if min(maximum, q(summary["max_betting_wealth"]), q(summary["max_cusum_stat"]), *values.values()) < 0:
        raise ValueError("negative detector or residual maximum")
    if spec["benchmark_case"] == "5C" and (not BANKS <= values.keys() or maximum != max(values.values())):
        raise ValueError("incomplete or inconsistent sensor bank maxima")
    for key in ("betting_warn_step", "betting_alarm_step", "cusum_warn_step", "cusum_alarm_step"):
        if summary[key] is not None and summary[key] >= cert["steps_evaluated"]:
            raise ValueError(f"out-of-range {key}")


def validate_event(event, cert, spec, *, audited_theorems=()):
    validate_cert(cert, spec, audited_theorems=audited_theorems)
    _validate(EVENT, event)
    if (event["cert_id"] != cert["cert_id"] or event["event_id"] not in cert["fallback_event_ids"]
            or any(event[k] != spec[k] for k in ("spec_id", "ag_contract_id", "discrepancy_cert_id"))
            or event["provenance_tier"] != provenance_for(spec)
            or event["fallback_action_commanded"] != spec["rta_policy"]["fallback_action"]
            or event["time_unit"] != spec["sampling_and_timing"]["time_unit"]):
        raise ValueError("unbound fallback event or action")
    primary = min(event["active_triggers"], key=PRECEDENCE.index)
    previous = event["previous_mode"]
    if (event["primary_trigger"] != primary or not hard_trigger(primary, spec["residual_monitor_config"])
            or previous == "Fallback" or primary != cert["first_fallback_trigger"]
            or (event["step_index"] == 0 and previous != "Nominal")
            or (event["step_index"] > 0 and not cert["mode_counts"][previous])
            or event["step_index"] != cert["first_fallback_step"]):
        raise ValueError("invalid latch transition or trigger precedence")
    if ("filter_box_infeasible" in event["active_triggers"]) != (
            cert["filter_summary"]["first_farkas_witness"] is not None):
        raise ValueError("infeasibility trigger and Farkas witness disagree")
    if not spec["input_dimension"] and ("cbf_filter_intervention" in event["active_triggers"]
                                        or event["previous_mode"] == "Filtered"):
        raise ValueError("monitor-only event references CBF filtering")


def validate_contract(record, *, spec=None, cert=None, **bindings):
    schema = record.get("schema") if isinstance(record, dict) else None
    if schema == SPEC:
        validate_spec(record, **bindings)
    elif schema == CERT:
        validate_cert(record, spec, **bindings)
    elif schema == EVENT:
        validate_event(record, cert, spec, **bindings)
    else:
        raise ValueError("expected a versioned M5 record")


def _index(records, key):
    result = {}
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get(key), str) or record[key] in result:
            raise ValueError(f"duplicate or missing {key}")
        result[record[key]] = record
    return result


def _resolve(records, key, field):
    if not isinstance(key, str) or key not in records:
        raise ValueError(f"unresolved {field}")
    return records[key]


def validate_run_bundle(specs, certs, fallback_events=(), *, mechanism_refs=(), discrepancy_certs=None,
                        ag_contracts=None, m4_specs=None, m4_certs=None, audited_theorems=()):
    """Supplied upstream collections are authoritative, including explicit empty lists."""
    specs = _index(specs, "spec_id")
    certs = _index(certs, "cert_id")
    events = _index(fallback_events, "event_id")
    refs = _index(mechanism_refs, "mechanism_ref_id")
    discrepancies = _index(discrepancy_certs or (), "cert_id")
    handoffs = _index(ag_contracts or (), "contract_id")
    for ref in refs.values():
        validate_m0_record("mechanism_ref@1", ref)
    for record in discrepancies.values():
        validate_m0_record("model_discrepancy_cert@1", record)
        if refs:
            _resolve(refs, record["mechanism_ref_id"], "mechanism_ref_id")
    for ag in handoffs.values():
        _validate(contracts_m4.AG, ag)
        reactor_ag_engine.check_ag_payload(ag)
    if m4_specs is not None or m4_certs is not None:
        contracts_m4.validate_run_bundle(m4_specs or (), m4_certs or (), handoffs.values(),
                                         refs.values(), audited_theorems=audited_theorems)
    for spec in specs.values():
        _validate(SPEC, spec)
        mech, dc, ag = spec["mechanism_ref_id"], spec["discrepancy_cert_id"], spec["ag_contract_id"]
        validate_spec(spec, None if mech is None else _resolve(refs, mech, "mechanism_ref_id"),
                      discrepancy_cert=None if dc is None or discrepancy_certs is None else
                      _resolve(discrepancies, dc, "discrepancy_cert_id"),
                      ag_contract=None if ag is None or ag_contracts is None else
                      _resolve(handoffs, ag, "ag_contract_id"))
    for cert in certs.values():
        spec = _resolve(specs, cert.get("spec_id"), "spec_id")
        validate_cert(cert, spec, audited_theorems=audited_theorems)
        for key in cert["fallback_event_ids"]:
            if _resolve(events, key, "event_id").get("cert_id") != cert["cert_id"]:
                raise ValueError("event belongs to another certificate")
    for event in events.values():
        cert = _resolve(certs, event.get("cert_id"), "cert_id")
        validate_event(event, cert, specs[cert["spec_id"]], audited_theorems=audited_theorems)
