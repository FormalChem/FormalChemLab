"""Reproduce all three CPU cases and reconcile serialized contracts with kernel audits."""

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

# Execute in the repository namespace so sibling benchmark packages resolve normally.
if __name__ == "__main__" and not __package__:
    raise SystemExit(subprocess.call(
        [sys.executable, "-m", "benchmarks.m5_online_safety_filters.scripts.reproduce"],
        cwd=Path(__file__).resolve().parents[3],
    ))

from formalchemlab.contracts.registry import registry
from formalchemlab.core.rationals import canonical_rat as rat, parse_rat as q
from formalchemlab.engines import _lean
from formalchemlab.engines.monitoring import (
    TARGETS, ALLOWED_AXIOMS, format_axioms_audit_txt, lean_env, run_lake_build,
    ResidualMonitor, RTAAutomaton, solve_1d_box_cbf, solve_md_weighted_box_cbf, verify_kkt,
)
from formalchemlab.engines.protocols import reactor_thermal
from ..src import contracts_m5 as contracts
from ..src.case_5a_cstr_filter import _monitor_summary, _upstream, run_case_5a
from ..src.case_5b_electrolyzer_drift import run_case_5b
from ..src.case_5c_miniplant_monitor import run_case_5c
from ..src.kernel import ROOT, LEAN, OUTPUTS, FOUNDATION

REPORTS = ROOT / "reports"
CASES = {"5A": run_case_5a, "5B": run_case_5b, "5C": run_case_5c}
FIELDS = ("specs", "certs", "fallback_events")


def read_json(path):
    return json.loads(path.read_bytes())


def write_report(name, value):
    (REPORTS / name).write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n",
                                encoding="utf-8")


def preflight():
    schemas = [contracts.SPEC, contracts.CERT, contracts.EVENT]
    for name in schemas:
        schema = registry().schemas[name]
        if schema["$schema"] != "https://json-schema.org/draft/2020-12/schema" or schema["title"] != name:
            raise ValueError(f"Unexpected schema definition: {name}")
    # Use the same read-only canonical handoff as 5A, including its in-memory
    # reconstruction when the ignored M4 output directory is absent.
    upstream, m4_audit = _upstream(read_json(ROOT / "data/manifest_5a_cstr.json"))
    ref, dc, ag, spec, cert = (upstream[k][0] for k in
                              ("mechanism_refs", "discrepancy_certs", "ag_contracts", "m4_specs", "m4_certs"))
    bindings = dict(spec=spec, cert=cert, linked_m1_cert=dc, audited_theorems=m4_audit)
    contracts.validate_m0_record("mechanism_ref@1", ref)
    contracts.validate_m0_record("model_discrepancy_cert@1", dc)
    contracts.validate_m4_record(ag, **bindings)
    rejected = []
    reject(rejected, "m0.mechanism_extra", contracts.validate_m0_record, ref["schema"], dict(ref, extra=True))
    reject(rejected, "m0.discrepancy_type", contracts.validate_m0_record, dc["schema"], dict(dc, delta_bound=rat(1)))
    for field, value in (("extra", True), ("cert_id", "missing"), ("discrepancy_cert_id", "missing"),
                         ("cbf_budget", dict(ag["cbf_budget"], held_margin_K_per_min=rat(0)))):
        reject(rejected, "m4." + field, contracts.validate_m4_record, ag | {field: value}, **bindings)
    return schemas, upstream, m4_audit, rejected


def reject(rejected, label, validator, *args, **kwargs):
    try:
        validator(*args, **kwargs)
    except ValueError:
        rejected.append(label)
    else:
        raise ValueError(f"Invalid input accepted: {label}")


def case_counts(bundle):
    return {**{field: len(bundle[field]) for field in FIELDS},
            "verdicts": Counter(c["verdict"] for c in bundle["certs"]),
            "lean_status": Counter(c["lean_status"] for c in bundle["certs"])}


def check_case(key, bundle, audit):
    counts = case_counts(bundle)
    expected = {field + "_validated": counts[field] for field in FIELDS}
    expected.update(lean_verified=counts["lean_status"]["verified"], lean_theorems=len(audit["lean_axioms"]),
                    fault_injections_passed=3)
    if audit["benchmark_case"] != key or audit["counts"] != expected:
        raise ValueError(f"Inconsistent case counts: {key}")
    specs = {s["spec_id"]: s for s in bundle["specs"]}
    certs = {c["scenario_id"]: c for c in bundle["certs"]}
    events = {e["cert_id"]: e for e in bundle["fallback_events"]}
    if (len(certs) != len(bundle["certs"]) or len(events) != len(bundle["fallback_events"])
            or Counter(c["spec_id"] for c in certs.values()) != Counter(specs.keys())):
        raise ValueError(f"Invalid scenario or latch multiplicity: {key}")
    for sid, cert in certs.items():
        spec = specs[cert["spec_id"]]
        event = events.get(cert["cert_id"])
        if (spec["benchmark_case"] != key or spec["source_manifest_sha256"] != audit["source_manifest_sha256"]
                or cert["fallback_event_ids"] != ([event["event_id"]] if event else [])
                or (cert["lean_status"] == "verified" and cert["lean_theorem_name"] not in audit["lean_axioms"])):
            raise ValueError(f"Invalid case binding: {sid}")
        if key == "5A":
            row = audit["scenarios"][sid]
            decisions = [step["decision"] for step in row["trace"]]
            modes = [d["mode"] for d in decisions]
            if (any(row[k] != v for k, v in cert.items()) or row["mode_trace"] != modes
                    or Counter(modes) != Counter(cert["mode_counts"]) or modes[-1] != cert["final_mode"]
                    or row["fallback_events"] != int(bool(event))):
                raise ValueError(f"Inconsistent CSTR trace: {sid}")
            if event:
                decision = decisions[event["step_index"]]
                if (decision["mode"] != event["new_mode"] or decision["previous_mode"] != event["previous_mode"]
                        or decision["active_triggers"] != event["active_triggers"]
                        or decision["fallback_action"] != event["fallback_action_commanded"]):
                    raise ValueError(f"Inconsistent CSTR latch: {sid}")
        elif key == "5B":
            row = audit["traces"][sid]
            projection = {**cert, **cert["monitor_summary"], "fallback_events": int(bool(event))}
            if any(row[k] != projection[k] for k in row.keys() & projection.keys()):
                raise ValueError(f"Inconsistent electrolyzer trace: {sid}")
    if key == "5A":
        if audit["scenarios"].keys() != certs.keys():
            raise ValueError("Unexpected CSTR scenarios")
    elif (audit["scenarios"] != bundle["certs"] or audit["fallback_events"] != bundle["fallback_events"]
          or key == "5B" and audit["traces"].keys() != certs.keys()):
        raise ValueError(f"Case records differ from the audit: {key}")
    return counts | {"audit_counts": expected}


def run_cases(upstream):
    cases, audits = {}, {}
    combined = {field: [] for field in FIELDS}
    for key, run in CASES.items():
        print(f"[reproduce] running {key}", flush=True)
        start = perf_counter()
        result = run(run_lean=True, run_fault_injections=True)
        label = key.lower()
        bundle = read_json(ROOT / f"outputs/case_{label}/contracts_{label}.json")
        audit = read_json(REPORTS / f"m5_case{label}_audit.json")
        reused = {k: v for k, v in bundle.items() if k not in FIELDS}
        if json.loads(json.dumps(result)) != audit or reused != (upstream if key == "5A" else {}):
            raise ValueError(f"Unexpected serialized case output: {key}")
        cases[key] = check_case(key, bundle, audit)
        for field in FIELDS:
            combined[field].extend(bundle[field])
        audits[key] = audit
        print(f"[reproduce] completed {key} in {perf_counter() - start:.3f}s", flush=True)
    return cases, combined, audits


def build(targets):
    result = run_lake_build(LEAN, targets)
    stdout, stderr = result.pop("stdout_tail"), result.pop("stderr_tail")
    if result["exit_code"]:
        raise RuntimeError("\n".join(stdout + stderr))
    print(f"[reproduce] built {', '.join(targets)} in {result.pop('elapsed_sec')}s", flush=True)
    return result


def audit_lean(bundle, audits):
    foundation = _lean.public_theorems(LEAN, [FOUNDATION])
    generated = _lean.public_theorems(OUTPUTS, TARGETS[1:])
    forbidden = _lean.scan_forbidden_lean_tokens(LEAN, [FOUNDATION])
    extra = _lean.scan_forbidden_lean_tokens(OUTPUTS, TARGETS[1:])
    forbidden = {key: value + extra[key] for key, value in forbidden.items()}
    counts = [len(foundation[FOUNDATION]), *(len(generated[k]) for k in TARGETS[1:])]
    if counts != [17, 10, 5, 4]:
        raise ValueError(f"Unexpected public theorem counts: {counts}")
    audit = _lean.collect_module_axioms(LEAN, foundation, [FOUNDATION])
    deps = audit.pop("axioms")
    for key, target in zip(CASES, TARGETS[1:], strict=True):
        group = audits[key]["lean_axioms"]
        if set(group) != set(generated[target]) or deps.keys() & group.keys():
            raise ValueError(f"Inconsistent kernel dependency audit: {key}")
        deps.update(group)
        audit["stdout"] += (OUTPUTS / f"{target}.stdout").read_text()
    if len(deps) != sum(counts) or any(set(group) != ALLOWED_AXIOMS for group in deps.values()):
        raise ValueError("Unexpected theorem inventory or axiom dependencies")
    audit["theorem_counts"] = dict(zip(TARGETS, counts, strict=True))
    audit["total_theorems"] = len(deps)
    verified = {c["lean_theorem_name"] for c in bundle["certs"] if c["lean_status"] == "verified"}
    if missing := verified - deps.keys():
        raise ValueError(f"Unaudited verified certificates: {missing}")
    (REPORTS / "m5_lean_axioms_audit.txt").write_text(format_axioms_audit_txt(audit), encoding="utf-8")
    audit.pop("stdout")
    print(f"[reproduce] audited Lean dependencies in {audit.pop('elapsed_sec')}s", flush=True)
    audit.update(axiom_counts=Counter(dep for group in deps.values() for dep in group),
                 axiom_free=sum(not group for group in deps.values()), forbidden_tokens=forbidden,
                 lean_version="4.36.0", distinct_certificate_theorems=len(verified))
    return audit, deps


def differential_edge_checks(specs):
    """Send exact Python results to one independent kernel reduction per case."""
    results = {}
    lines = ["""module
public import FormalChemLab.Monitoring.SafetyFilterFoundations
import all FormalChemLab.Monitoring.SafetyFilterFoundations
import all Batteries.Data.Except
public section
open FormalChemLab.M5
set_option maxHeartbeats 3000000
set_option maxRecDepth 4096
attribute [local semireducible] Rat.add Rat.mul Rat.inv Rat.sub
"""]

    def check(label, result, expression):
        results[label] = result
        lines.append(f"theorem diff_{label} : ({expression}) = true := by decide")

    def lit(value):
        return f"({q(value)})"

    def vec(xs):
        return "![" + ", ".join(map(lit, xs)) + "]"

    for label, a, b, nom, expected in [
        ("feasible", 1, 1, 2, 2), ("clamped", 1, 1, 4, 3),
        ("negative_face", -2, -3, 2, "3/2"), ("farkas", 2, 7, 2, None),
    ]:
        result = solve_1d_box_cbf(nom, 0, 3, a, b, barrier_id="edge")
        expr = f"satHalfSpace1D {lit(a)} {lit(b)} 0 3 {nom}"
        if expected is None:
            if result != dict(barrier_id="edge", phi_max=6, b_rob=7, deficit=1):
                raise ValueError(f"Unexpected Farkas witness: {result}")
            check(label, "filter_box_infeasible",
                  f'match {expr} with | .error e => e == "filter_box_infeasible" | .ok _ => false')
        else:
            if result != q(expected):
                raise ValueError(f"Incorrect projection: {label}")
            check(label, str(result), f"match {expr} with | .ok u => u == {lit(result)} | .error _ => false")

    nom, lo, hi, a, b, weights = (0, 0), (0, 0), (3, 3), (1, 1), 3, (1, 2)
    optimum = solve_md_weighted_box_cbf(nom, lo, hi, a, b, weights, barrier_id="edge")
    if optimum.u_star != (2, 1):
        raise ValueError("Unexpected weighted optimum")
    for label, witness, expected in [
        ("weighted_optimal", optimum, True),
        ("weighted_nonoptimal", optimum._replace(u_star=(1, 2)), False),
    ]:
        try:
            verify_kkt(nom, lo, hi, a, b, witness)
            valid = True
        except ValueError:
            valid = False
        if valid != expected:
            raise ValueError(f"Unexpected weighted KKT verdict: {label}")
        vectors = (a, lo, hi, weights, nom, witness.u_star, witness.mu_lo, witness.mu_hi)
        args = " ".join(map(vec, vectors))
        check(label, valid, f"checkWeightedBoxQPKKT {args} {b} {lit(witness.lam)} == {str(valid).lower()}")

    # A coarse grid makes per-component flooring visible even on the first update.
    control = next(s for s in specs if s["benchmark_case"] == "5C")
    cfg = dict(control["residual_monitor_config"], betting_mu0=rat("1/4"), betting_rounding_grid_den=10,
               betting_grid=[dict(lambda_rat=rat(x), weight_rat=rat("1/2")) for x in (1, 2)],
               betting_deadband=rat(0), betting_alpha_warn=rat("2/3"), betting_alpha_alarm=rat("1/2"),
               cusum_slack_kappa=rat(1), cusum_h_warn=rat(2), cusum_h_alarm=rat(4))
    lines.append("def cfg : MonitorConfig 2 := ⟨⟨10, 1/4, ![1, 2], ![1/2, 1/2]⟩, 0, 1, 2/3, 1/2, 2, 4⟩")
    for label, residuals, alarms in [
        ("betting_floor", [4, 4], (1, 1)), ("cusum", [-3, 3], (None, 1)), ("quiet", [0, 1], (None, None))
    ]:
        monitor = ResidualMonitor(dict(control, residual_monitor_config=cfg))
        samples = [monitor.step(residual=e, active=False) for e in residuals]
        detections, alarm_steps = [], []
        for trace, warn, alarm in (([s.wealth for s in samples], q("3/2"), 2),
                                   ([s.cusum for s in samples], 2, 4)):
            indices = [next((i for i, x in enumerate(trace) if x >= level), None) for level in (warn, alarm)]
            alarm_steps.append(indices[1])
            options = ["none" if i is None else f"some {i}" for i in indices]
            detections.append(f"⟨[{', '.join(map(lit, trace))}], {options[0]}, {options[1]}⟩")
        if tuple(alarm_steps) != alarms:
            raise ValueError(f"Unexpected detector crossings: {label}, {alarm_steps}")
        obs = ", ".join(f"⟨{lit(e)}, 6⟩" for e in residuals)
        check(label, {"wealth": [str(s.wealth) for s in samples], "cusum": [str(s.cusum) for s in samples],
                      "alarm_steps": alarm_steps},
              f"decide (replayMonitorTrace cfg [{obs}] = ({detections[0]}, {detections[1]}))")

    # Drive both supervisors from Nominal, checking each intermediate state and action.
    control = next(s for s in specs if s["spec_id"] == "5A-01-spec")
    lines.append("""def policy : Policy := ⟨0, 1/50, 20, 100, 2, 5, false, 2, 1/5, 1/2, .emergencyShutdown⟩
def advance (s : State) (w nom rhs : Rat) : Output :=
  let t : Telemetry := ⟨false, false, ⟨0, 1⟩, 0, 0, false, w, 0⟩
  stepRTA policy s (case5AInput policy s t ⟨1, rhs, 579/2, 581/2, nom⟩)""")
    trigger_names = {None: "none", "layer2_drift_warning": "some .layer2DriftWarning",
                     "cbf_filter_intervention": "some .cbfFilterIntervention",
                     "filter_box_infeasible": "some .filterBoxInfeasible"}
    for sequence in [
        [("intervention", 1, 290, "1161/4", "Filtered", 0),
         ("below_hysteresis", 1, 290, "2899/10", "Filtered", 0),
         ("dwell_pending", 1, 290, "1449/5", "Filtered", 1),
         ("dwell_recovery", 1, 290, "1449/5", "Nominal", 2)],
        [("degraded_warning", 20, 290, 289, "Degraded", 0),
         ("degraded_infeasible", 1, "581/2", "1161/4", "Fallback", 0),
         ("absorbing_latch", 1, 290, 289, "Fallback", 0)],
    ]:
        machine = RTAAutomaton(control)
        state = "⟨.nominal, 0⟩"
        for label, wealth, nominal, rhs, mode, dwell in sequence:
            decision = machine.step([nominal], [1], rhs, triggers=["layer2_drift_warning"] if wealth >= 20 else [])
            if (decision.mode, decision.clean_dwell_count) != (mode, dwell):
                raise ValueError(f"Unexpected RTA transition: {label}")
            action = (".shutdown .emergencyShutdown" if decision.fallback_action == "emergency_shutdown"
                      else f".applyInput {lit(decision.u_applied[0])}")
            lines.append(f"def out_{label} := advance {state} {wealth} {lit(nominal)} {lit(rhs)}")
            expected = f"⟨⟨.{mode.lower()}, {dwell}⟩, {action}, {trigger_names[decision.primary_trigger]}⟩"
            check(label, {"mode": mode, "dwell": dwell, "primary": decision.primary_trigger},
                  f"decide (out_{label} = {expected})")
            state = f"out_{label}.next"

    proc = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=LEAN, env=lean_env(),
                          text=True, capture_output=True, input="\n".join(lines) + "\n")
    if proc.returncode:
        raise RuntimeError(f"Lean differential check failed:\n{proc.stdout}\n{proc.stderr}")
    return {"total": len(results), "matched": len(results), "cases": results}


def spec_checks(specs, upstream, rejected):
    a, stable, delayed, multi, b, c = (specs[k] for k in
        ("5A-01-spec", "5A-03-spec", "5A-06-spec", "5A-07-spec", "5B-spec-irox_add_rep1", "spec-5C-heldout"))
    zero, one, negative = rat(0), rat(1), rat(-1)

    def bad(label, base, **changes):
        reject(rejected, "spec." + label, contracts.validate_spec, base | changes)

    def change(base, field, values):
        for key, value in values.items():
            bad(f"{base['spec_id']}.{field}.{key}", base, **{field: base[field] | {key: value}})

    bad("extra", b, extra=True)
    bad("domain", a, filter_domain=b["filter_domain"])
    bad("source", c, source_format=b["source_format"])
    bad("binary_float", b, input_dimension=1.0)
    for key, link in (("ag_contract_id", "linked_m4_contract_ref"),
                      ("discrepancy_cert_id", "linked_m1_audit_ref")):
        bad(key + ".missing", a, **{key: None, link: None})
        bad(key + ".null_id", a, **{key: None})
        bad(key + ".null_link", a, **{link: None})
        change(a, link, {key: "missing"})
    bad("mechanism_only", a, mechanism_ref_id="ExothermicCSTR")
    bad("graph_only", b, graph_sha256="0" * 64)
    ref, = upstream["mechanism_refs"]
    linked = dict(b, mechanism_ref_id=ref["mechanism_ref_id"], graph_sha256="0" * 64)
    reject(rejected, "spec.graph_mismatch", contracts.validate_spec, linked, ref)
    change(a, "linked_m1_audit_ref", {"audit_sha256": "0" * 64})
    change(a, "rta_policy", {"fallback_action": "emergency_current_shutdown", "dwell_steps_k": 0,
                             "hysteresis_margin_eta": zero, "fallback_is_absorbing": False})
    bad("missing_pre_hold", delayed, assumed_runtime_parameters=delayed["assumed_runtime_parameters"][:-1])
    bad("missing_equilibrium", stable, assumed_runtime_parameters=[])
    bad("dimension", b, input_dimension=2)
    bad("duplicate_channel", multi, input_channels=multi["input_channels"][:1] * 2)
    bad("monitor_cbf", c, cbf_parameters=b["cbf_parameters"])
    bad("monitor_channels", c, input_dimension=1, input_channels=b["input_channels"])
    for spec in (a, b):
        case = spec["benchmark_case"]
        bad(case + ".missing_cbf", spec, cbf_parameters=None)
        bad(case + ".empty_channels", spec, input_dimension=0, input_channels=[])
        other = b if spec is a else a
        change(spec, "cbf_parameters", {k: other["cbf_parameters"][k]
                                       for k in ("delta_unit", "state_unit", "ceiling_unit")})
    for base, edits in [
        (a, {"u_min": rat(279), "u_max": rat(371), "certified_u_min": rat(289),
             "certified_u_max": rat(291), "lipschitz_Lu": zero, "actuator_bound": zero}),
        (b, {"u_min": one, "u_max": one, "certified_u_min": rat(3), "qp_weight": zero,
             "lipschitz_Lu": negative, "actuator_bound": negative, "unit": "unknown"}),
    ]:
        for key, value in edits.items():
            bad(base["benchmark_case"] + ".channel." + key, base,
                input_channels=[base["input_channels"][0] | {key: value}])
    bad("feed_unit", multi, input_channels=[multi["input_channels"][0], dict(multi["input_channels"][1], unit="K")])
    change(b, "sampling_and_timing", {"tau_min": zero, "delay_max_min": rat(2), "max_age_min": rat(2),
                                      "max_consecutive_dropouts": -1, "tau_eff_max_min": rat(2)})
    bad("negative_delay", b, sampling_and_timing=dict(b["sampling_and_timing"], delay_max_min=negative,
                                                     tau_eff_max_min=zero))
    bad("period", a, sampling_and_timing=dict(a["sampling_and_timing"], tau_min=one,
                                              max_age_min=one, tau_eff_max_min=one))
    for key in ("gamma", "tc_ref", "d0", "d_x_m1", "sensor_bound", "field_lipschitz_Lf",
                "lipschitz_Lx", "nominal_residual_loss_m1", "delta_cert", "cbf_residual_ref",
                "cbf_margin", "held_margin", "certified_box_floor", "certified_box_ceiling",
                "safety_envelope_ceiling"):
        cbf = a["cbf_parameters"]
        bad("m1." + key, a, cbf_parameters=cbf | {key: rat(q(cbf[key]) + 1)})
    for key, base in (("d_x_eff", "d_x_m1"), ("nominal_residual_loss_tau_eff_max", "nominal_residual_loss_m1")):
        for label, spec, value in [("below", a, zero), ("above_single_hold", a, one),
                                    ("unchanged_extended", delayed, a["cbf_parameters"][base])]:
            bad(f"{key}.{label}", spec, cbf_parameters=spec["cbf_parameters"] | {key: value})
    change(stable, "cbf_parameters", {"tc_ref": rat(290), "d_x_m1": zero, "nominal_residual_loss_m1": zero,
                                     "certified_box_floor": rat(317), "certified_box_ceiling": rat(337)})
    change(b, "cbf_parameters", {"issf_delta_excess_max": rat(11), "degraded_margin_eta": zero,
                                 "certified_box_ceiling": rat(2600), "gamma": zero,
                                 "nominal_residual_loss_tau_eff_max": negative, "d_x_eff": negative,
                                 "lipschitz_Lx": negative, "sensor_bound": negative, "d0": negative})
    bad("negative_issf", b, cbf_parameters=dict(b["cbf_parameters"], issf_delta_excess_max=negative))
    monitor = "residual_monitor_config"
    for spec in (a, stable, b, c):
        other = b if spec["benchmark_case"] == "5A" else a
        change(spec, monitor, {key: other[monitor][key] for key in
                               ("layer1_bound_mode", "layer1_bound_basis", "layer1_unit",
                                "stuck_sensor_window_k", "stuck_sensor_active_channels")})
    change(a, monitor, {"layer1_delta_cert": zero, "layer1_noise_margin": zero, "betting_deadband": rat("1/2")})
    change(stable, monitor, {"layer1_delta_cert": zero, "layer1_noise_margin": zero})
    change(b, monitor, {"layer1_delta_cert": one, "layer1_noise_margin": negative, "betting_deadband": rat(220),
                        "betting_rounding_grid_den": 0, "betting_mu0": one, "betting_alpha_alarm": rat("1/20"),
                        "betting_alpha_warn": one, "cusum_slack_kappa": negative, "cusum_h_alarm": rat(2000),
                        "cusum_h_warn": zero})
    change(c, monitor, {"betting_deadband": negative, "layer1_delta_cert": negative,
                        "betting_mu0": zero, "betting_alpha_alarm": zero})
    grid = b[monitor]["betting_grid"]
    for label, edits in (("sum", {"weight_rat": one}), ("weight", {"weight_rat": zero}),
                         ("lambda_limit", {"lambda_rat": rat(200)}), ("negative_lambda", {"lambda_rat": negative})):
        bad("betting_grid." + label, b, residual_monitor_config=dict(b[monitor], betting_grid=[grid[0] | edits, *grid[1:]]))


def schema_checks(bundle, upstream, audited, rejected, ramp_trace):
    """Start each negative control from a record validated in this run."""
    specs = {s["spec_id"]: s for s in bundle["specs"]}
    certs = {c["scenario_id"]: c for c in bundle["certs"]}
    events = {e["event_id"]: e for e in bundle["fallback_events"]}
    spec_checks(specs, upstream, rejected)
    nominal, filtered, rejected_cert, latched, multi, held = (certs[sid] for sid in
        ("5A-01", "5A-02", "5A-04", "5A-06", "5A-07", "5C-heldout"))
    event = events[latched["fallback_event_id"]]
    spec = specs[latched["spec_id"]]
    zero, one = rat(0), rat(1)
    # The real ramp eventually latches. Its pre-alarm prefix is a separate
    # schema control with no claim of a kernel proof for that shorter trace.
    ramp = certs["5A-03"]
    n = ramp["first_fallback_step"]
    monitor = ResidualMonitor(specs[ramp["spec_id"]])
    samples = [monitor.step(residual=row["monitor"]["residual"], active=False) for row in ramp_trace[:n]]
    prefix_summary = json.loads(json.dumps(_monitor_summary(samples, monitor.config), default=rat))
    degraded = dict(ramp, cert_id="degraded-control", verdict="certified_degraded", final_mode="Degraded",
                    steps_evaluated=n, mode_counts=dict(ramp["mode_counts"], Fallback=0),
                    fallback_latched=False, fallback_event_id=None, fallback_event_ids=[],
                    first_fallback_step=None, first_fallback_trigger=None, lean_status="not_run", lean_theorem_name=None,
                    monitor_summary=prefix_summary)
    controls = (nominal, filtered, degraded, latched, rejected_cert)
    verdicts = sorted(c["verdict"] for c in controls)
    if len(set(verdicts)) != 5:
        raise ValueError("Missing verdict control")
    for cert in controls:
        contracts.validate_cert(cert, specs[cert["spec_id"]], audited_theorems=audited)

    def bad_cert(label, base, **values):
        reject(rejected, "cert." + label, contracts.validate_cert, base | values, specs[base["spec_id"]],
               audited_theorems=audited)

    def bad_event(label, **values):
        reject(rejected, "event." + label, contracts.validate_event, event | values, latched, spec,
               audited_theorems=audited)

    for label, value in (("unreduced", dict(num=2, den=4)), ("zero_denominator", dict(num=1, den=0)),
                         ("binary_float", dict(num=1.0, den=1))):
        reject(rejected, "spec.rational." + label, contracts.validate_spec,
               dict(spec, rta_policy=dict(spec["rta_policy"], hysteresis_margin_eta=value)))
        bad_cert(label, nominal, monitor_summary=dict(nominal["monitor_summary"], max_abs_residual=value))
        bad_event(label, rational_evidence={"reading": value})
    for field, value in (("extra", True), ("spec_id", "missing"), ("filter_domain", held["filter_domain"]),
                         ("steps_evaluated", 6), ("absorbing_latch_preserved", False),
                         ("hysteresis_dwell_preserved", False), ("lean_theorem_name", None),
                         ("lean_status", "not_run"), ("final_mode", "Filtered")):
        bad_cert(field, nominal, **{field: value})
    bad_cert("unaudited", nominal, lean_theorem_name="missing")
    for cert in (nominal, latched, held, certs["irox_add_rep2_frozen"]):
        bad_cert("provenance." + cert["scenario_id"], cert, provenance_tier=(
            "real_experimental_time_series" if cert is nominal else "simulated_benchmark"))
    for cert in (nominal, filtered, degraded):
        label = cert["verdict"]
        for key, value in (("fallback_event_id", "stray"), ("fallback_event_ids", ["stray"]),
                           ("fallback_latched", True), ("first_fallback_step", 0),
                           ("first_fallback_trigger", "domain_box_exit")):
            bad_cert(label + "." + key, cert, **{key: value})
        target = specs[cert["spec_id"]]
        stray = dict(event, spec_id=cert["spec_id"], cert_id=cert["cert_id"], provenance_tier=cert["provenance_tier"])
        reject(rejected, label + ".emitted_event", contracts.validate_run_bundle, [target], [cert], [stray],
               audited_theorems=audited)
    bad_cert("nominal_with_filter", nominal, mode_counts=filtered["mode_counts"])
    for cert in (filtered, degraded):
        bad_cert(cert["verdict"] + ".nominal_only", cert, final_mode="Nominal",
                 mode_counts=dict(Nominal=cert["steps_evaluated"], Filtered=0, Degraded=0, Fallback=0))
    for cert in (latched, rejected_cert):
        for key, value in (("first_fallback_step", cert["steps_evaluated"]), ("fallback_event_id", None),
                           ("fallback_event_ids", []), ("fallback_latched", False), ("final_mode", "Nominal"),
                           ("first_fallback_trigger", "layer2_drift_warning")):
            bad_cert(cert["verdict"] + "." + key, cert, **{key: value})
    bad_cert("fallback_layer1", latched, first_fallback_trigger="layer1_discrepancy_breach")
    bad_cert("rejected_infeasible", rejected_cert, first_fallback_trigger="filter_box_infeasible")
    bad_cert("soft_cusum", rejected_cert, first_fallback_trigger="layer2_cusum_alarm")
    bad_cert("monitor_filter", held, mode_counts=dict(held["mode_counts"], Nominal=62, Filtered=1),
             verdict="certified_filtered")
    bad_cert("monitor_stats", held, filter_summary=dict(held["filter_summary"], interventions_count=1))
    summary = held["monitor_summary"]
    banks = summary["per_channel_max_abs_residuals"]
    for key in sorted(contracts.BANKS):
        bad_cert("missing." + key, held, monitor_summary=dict(summary, per_channel_max_abs_residuals={
            k: v for k, v in banks.items() if k != key}))
    bad_cert("max_residual", held, monitor_summary=dict(summary, max_abs_residual=zero))
    bad_cert("alarm_range", held, monitor_summary=dict(summary, cusum_alarm_step=held["steps_evaluated"]))
    filt = multi["filter_summary"]
    sample = filt["kkt_witness_sample"]
    for key in ("a_vec", "u_nom", "u_star", "qp_weights", "mu_lo", "mu_hi"):
        bad_cert("kkt.length." + key, multi, filter_summary=dict(filt, kkt_witness_sample=sample | {key: sample[key][:1]}))
    for label, edits in (("stationarity", dict(lambda_star=zero)), ("dual", dict(lambda_star=rat(-1))),
                         ("weights", dict(qp_weights=[one, one])), ("primal", dict(b_rob=one)),
                         ("complementarity", dict(b_rob=rat(q(sample["b_rob"]) - 1))),
                         ("box_complementarity", dict(mu_lo=[one, sample["mu_lo"][1]], mu_hi=[one, zero]))):
        bad_cert("kkt." + label, multi, filter_summary=dict(filt, kkt_witness_sample=sample | edits))
    filt = latched["filter_summary"]
    witness = filt["first_farkas_witness"]
    for field, value in (("barrier_id", " "), ("deficit", zero), ("phi_max", one), ("a_vec", []),
                         ("step_index", 0), ("b_rob", witness["phi_max"])):
        bad_cert("farkas." + field, latched, filter_summary=dict(filt, first_farkas_witness=witness | {field: value}))
    bad_cert("farkas.missing_id", latched, filter_summary=dict(filt, first_farkas_witness={
        k: v for k, v in witness.items() if k != "barrier_id"}))
    bad_cert("farkas.missing", latched, filter_summary=dict(filt, first_farkas_witness=None, infeasible_count=0))
    for key, value in (("extra", True), ("event_id", "missing"), ("cert_id", "missing"), ("spec_id", "missing"),
                       ("ag_contract_id", None), ("discrepancy_cert_id", None), ("previous_mode", "Fallback"),
                       ("new_mode", "Degraded"), ("step_index", 0), ("latch_engaged", False),
                       ("recalibration_required", False), ("fallback_action_commanded", "emergency_current_shutdown"),
                       ("provenance_tier", "simulated_benchmark"), ("time_unit", "s"),
                       ("active_triggers", ["filter_box_infeasible", "domain_box_exit"])):
        bad_event(key, **{key: value})
    small = dict(specs=[spec], certs=[latched], fallback_events=[event], **upstream)
    contracts.validate_run_bundle(**small, audited_theorems=audited)
    for field, records in small.items():
        for label, replacement in (("duplicate", records * 2), ("unresolved", [])):
            reject(rejected, label + "." + field, contracts.validate_run_bundle,
                   **(small | {field: replacement}), audited_theorems=audited)
    reject(rejected, "unresolved.event_parent", contracts.validate_run_bundle,
           **(small | {"fallback_events": [dict(event, cert_id="missing")]}), audited_theorems=audited)
    positive = Counter(r["schema"] for records in (bundle | upstream).values() for r in records)
    positive[contracts.CERT] += 1
    return {"positive_records": sum(positive.values()), "positive_by_schema": positive,
            "positive_verdicts": verdicts, "additional_controls": [degraded["cert_id"]],
            "negative_checks": len(rejected), "rejected": rejected}


def rollup_faults(audits, bundle):
    synthetic, real, tamper = "synthetic_fault_injection", "real_data_detection", "lean_kernel_tamper"
    fallback, rejection = "certified_fallback_latched", "rejected_assumption_violation"
    expected = {
        "FI-5A-1": (synthetic, "5A-04", 2, rejection, ["layer1_discrepancy_breach"]),
        "FI-5A-2": (synthetic, "5A-06", 1, fallback, ["filter_box_infeasible"]),
        "FI-5B-1": (real, "irox_deg_rep1", 8, fallback, ["layer2_betting_alarm", "layer2_drift_warning"]),
        "FI-5B-2": (synthetic, "irox_add_rep2_frozen", 4, fallback, ["stuck_sensor_fault"]),
        "FI-5C-1": (real, "FI-5C-1", 103, rejection, ["layer1_discrepancy_breach"]),
        "FI-5C-2": (synthetic, "FI-5C-2", 10, fallback, ["dropout_or_staleness_exceeded"]),
    }
    certs = {c["scenario_id"]: c for c in bundle["certs"]}
    events = {e["event_id"]: e for e in bundle["fallback_events"]}
    records, exits = {}, {}
    for key, audit in audits.items():
        group = audit["fault_injections"]
        if len(group) != 3 or {r["id"] for r in group} != {f"FI-{key}-{i}" for i in range(1, 4)}:
            raise ValueError(f"Incomplete fault injections: {key}")
        for record in group:
            name = record["id"]
            if name.endswith("-3"):
                code = record["exit_code"]
                if (record["category"] != tamper or record["verdict"] != "lean_kernel_rejection"
                        or type(code) is not int or code != 1):
                    raise ValueError(f"Unexpected Lean rejection: {name}")
                exits[name] = code
            else:
                category, sid, step, verdict, triggers = expected[name]
                cert = certs[sid]
                event = events[cert["fallback_event_id"]]
                if (record["category"] != category or record.get("scenario_id", name) != sid
                        or record["step_index"] != step or record["active_triggers"] != triggers
                        or record["primary_trigger"] != triggers[0] or record["verdict"] != verdict
                        or cert["verdict"] != verdict or cert["lean_status"] != "verified"
                        or any(record[k] != event[k] for k in ("step_index", "active_triggers", "primary_trigger",
                                                                "provenance_tier", "fallback_action_commanded"))):
                    raise ValueError(f"Fault evidence differs from the pinned latch: {name}")
            records[name] = record
    counts = {"total": len(records), "passed": sum(r["passed"] is True for r in records.values()),
              "categories": Counter(r["category"] for r in records.values()), "tamper_exit_codes": exits}
    if counts["total"] != 9 or counts["passed"] != 9 or len(exits) != 3:
        raise ValueError(f"Incomplete fault evidence: {counts}")
    write_report("m5_fault_injection.json", {**counts, "records": records})
    return counts


def citations():
    bib = read_json(ROOT / "data/bib_resolution.json")
    groups = {"crossref": "doi", "arxiv": "arxiv_id", "zenodo": "doi", "github": "repository", "isbn": "isbn"}
    sizes = {k: len(bib[k]) for k in groups}
    ids = [(field, r[field].casefold()) for k, field in groups.items() for r in bib[k]]
    resolved = sum(r["status"] == "resolved" for k in groups for r in bib[k])
    expected = dict(total_records=25, resolved_records=25, unresolved_records=0,
                    **{k + "_resolved": size for k, size in sizes.items()})
    if (len(ids) != 25 or len(set(ids)) != 25 or resolved != 25 or bib["summary"] != expected
            or not all(identifier for _, identifier in ids)):
        raise ValueError("Incomplete or unresolved citations")
    return {"source": "data/bib_resolution.json", "total": len(ids), "resolved": resolved, **sizes}


def hygiene():
    if (ROOT / "tests").exists():
        raise ValueError("Forbidden tests/ directory present on disk")
    disk_logs = [
        p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.log")
        if not set(p.relative_to(ROOT).parts) & {".venv", ".lake", "outputs"}
    ]
    if disk_logs:
        raise ValueError(f"Forbidden log files on disk: {disk_logs}")
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."], cwd=ROOT,
    ).decode().split("\0")
    cjk = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\U00020000-\U000323af]")
    local = re.compile(r"(?<![\w./-])(?:/(?:Users|home|var|tmp|opt|private)/|[A-Z]:[\\/]|file:[/])", re.I)
    slices = {}
    paths = set(filter(None, paths))
    for name in sorted(paths):
        path = ROOT / name
        if name.startswith(("outputs/", "tests/")) or name.endswith(".log"):
            raise ValueError(f"Unexpected repository artifact: {name}")
        if name.startswith("data/raw/"):
            slices[name] = path.stat().st_size
            if slices[name] > 300_000:
                raise ValueError(f"Raw slice exceeds 300 KB: {name}")
        text = name + "\n" + path.read_text(encoding="utf-8")
        if cjk.search(text) or local.search(text):
            raise ValueError(f"CJK or local absolute path: {name}")
    packages = read_json(LEAN / "lake-manifest.json")["packages"]
    for package in packages:
        if package["type"] != "git" or not package["url"].startswith("https://"):
            raise ValueError(f"Unexpected Lake dependency: {package['name']}")
    if not slices:
        raise ValueError("Missing raw slices")
    return {"files_scanned": len(paths), "slice_bytes": slices, "max_slice_bytes": max(slices.values()),
            "slice_cap_bytes": 300_000, "cjk": 0, "local_paths": 0, "outputs": 0, "tests": 0, "logs": 0,
            "lake_packages": Counter(p["type"] for p in packages)}


def main():
    start = perf_counter()
    REPORTS.mkdir(exist_ok=True)
    schemas, upstream, m4_audit, rejected = preflight()
    summary = {"foundations_build": build([FOUNDATION])}
    summary["cases"], bundle, audits = run_cases(upstream)
    summary["lean_build"] = dict(targets=[FOUNDATION, *TARGETS[1:]], exit_code=0)
    summary["lean_audit"], deps = audit_lean(bundle, audits)
    audited = m4_audit | deps
    contracts.validate_run_bundle(**bundle, **upstream, audited_theorems=audited)
    counts = case_counts(bundle)
    counts["total"] = sum(counts[k] for k in FIELDS)
    counts["reused"] = {k: len(v) for k, v in upstream.items()}
    counts["validated_including_reused"] = counts["total"] + sum(counts["reused"].values())
    summary["contracts"] = counts
    checks = schema_checks(bundle, upstream, audited, rejected, audits["5A"]["scenarios"]["5A-03"]["trace"])
    summary["schema_checks"] = {"meta_schemas": schemas, **checks}
    print("[reproduce] running Python-vs-Lean differential edge checks", flush=True)
    summary["differential_checks"] = differential_edge_checks(bundle["specs"])
    summary["fault_injections"] = rollup_faults(audits, bundle)
    summary["citations"] = citations()
    # Count the summary on the first run too, then verify the actual serialized file.
    summary["hygiene"] = hygiene()
    if not (REPORTS / "m5_summary.json").exists():
        summary["hygiene"]["files_scanned"] += 1
    write_report("m5_summary.json", summary)
    if hygiene() != summary["hygiene"]:
        raise ValueError("Repository inventory changed during summary generation")
    print(f"[reproduce] validated {counts['validated_including_reused']} contracts, "
          f"{checks['positive_records']} positive records, {checks['negative_checks']} rejections, "
          f"{summary['lean_audit']['total_theorems']} theorems, "
          f"{summary['differential_checks']['matched']} differential matches, "
          f"{summary['fault_injections']['passed']}/9 AC4, {summary['citations']['resolved']}/25 citations, "
          f"{summary['hygiene']['files_scanned']} files, max raw {summary['hygiene']['max_slice_bytes']} bytes "
          f"in {perf_counter() - start:.3f}s")


if __name__ == "__main__":
    with reactor_thermal.use_reference(contracts.reference()):
        main()
