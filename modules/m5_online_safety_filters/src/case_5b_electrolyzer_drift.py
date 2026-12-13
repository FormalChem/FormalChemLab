"""Replay Hou et al. AEM voltages (Zenodo 14868077, CC-BY-4.0) at constant load."""

import csv
import hashlib
import json
import os
import re
import subprocess
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
from time import perf_counter

from . import contracts_m5 as contracts, rat_to_obj as rat, to_rat as q
from .residual_monitor import ResidualMonitor, betting_parameters, layer1_bound
from .rta_automaton import Mode, RTAAutomaton
from .safety_filter import compute_robust_margin, solve_1d_box_cbf

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "lean" / "GeneratedFilterCertB.lean"
AUDIT = ROOT / "reports" / "m5_case5b_audit.json"
BUNDLE = ROOT / "outputs" / "case_5b" / "contracts_5b.json"
NS = "FormalChemLab.M5.CertB."
CONTROL, PRIMARY, FROZEN = "irox_add_rep1", "irox_deg_rep1", "irox_add_rep2_frozen"
START = 120
BETTING, WARNING, STUCK = "layer2_betting_alarm", "layer2_drift_warning", "stuck_sensor_fault"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _load():
    raw = (ROOT / "data/manifest_5b_aem.json").read_bytes()
    manifest = json.loads(raw)
    info = manifest["extracted_slice"]
    data = (ROOT / "data" / info["path"]).read_bytes()
    _require(hashlib.sha256(data).hexdigest() == info["sha256"], "AEM slice SHA-256 mismatch")
    rows = list(csv.DictReader(data.decode("ascii").splitlines()))
    _require(len(rows) == info["rows"] == 1200 and all(
        row["time_min"] == str(i) for i, row in enumerate(rows)), "invalid minute bins")
    split = manifest["out_of_sample_split"]
    cal = split["calibration_trace"]
    _require(cal == CONTROL + "_Ewe_mV" and split["calibration_window_min"] == [0, START - 1],
             "unexpected calibration split")
    series = {t["column"]: [Fraction(row[t["column"]]) for row in rows] for t in info["traces"]}
    _require(len(series) == info["trace_count"] == 10, "missing or duplicate voltage traces")
    base = sum(series[cal][:START]) / START
    ref = next(t for t in info["traces"] if t["column"] == cal)
    _require(base == q(ref["burnin_2h_mean_mV"]), "burn-in mean mismatch")
    for label, key in (("stabilized", "held_out_stabilized_segments"),
                       ("degrading", "degrading_evaluation_segments")):
        segments = [t["column"] + " minutes 120..1199" for t in info["traces"] if t["label"] == label]
        _require(segments == split[key] and len(segments) == 5, "unexpected evaluation split")
    return manifest, hashlib.sha256(raw).hexdigest(), series, base


def _spec(manifest, digest, base, name):
    proxy = manifest["current_derating_proxy_model"]
    cfg = manifest["residual_monitor_and_rta_config"].copy()
    policy = cfg.pop("rta_policy")
    cfg.pop("observed_max_identical_run_across_10_traces")
    return dict(
        schema=contracts.SPEC, spec_id="5B-spec-" + name, benchmark_case="5B",
        filter_domain=manifest["filter_domain"], source_manifest_sha256=digest,
        source_format="synthetic_fault_injection" if name == FROZEN else "real_electrolyzer_csv",
        ag_contract_id=None, linked_m4_contract_ref=None, discrepancy_cert_id=None,
        linked_m1_audit_ref=None, mechanism_ref_id=None, graph_sha256=None,
        input_dimension=1, input_channels=[proxy["input_channel"]],
        sampling_and_timing=manifest["sampling_and_timing"], cbf_parameters=proxy["cbf_parameters"],
        residual_monitor_config=cfg, rta_policy=policy,
        assumed_runtime_parameters=[
            dict(parameter="R_ohm", value=proxy["ohmic_slope_R_ohm_mV_per_A_cm2"],
                 unit="mV/(A/cm2)", basis="Steady-state ohmic-slope proxy. " +
                 proxy["missing_telemetry_disclosure"]),
            dict(parameter="E_base", value=rat(base), unit="mV",
                 basis="Mean of irox_add_rep1 minutes 0..119 fixed across all cells."),
        ])


def _event(spec, name, sample, decision, voltage):
    k = sample.step_index
    return dict(
        schema=contracts.EVENT, event_id="5B-event-" + name, spec_id=spec["spec_id"],
        cert_id="5B-cert-" + name, ag_contract_id=None, discrepancy_cert_id=None,
        provenance_tier=contracts.provenance_for(spec), step_index=k,
        timestamp=rat(START + k), time_unit="min", previous_mode=decision.previous_mode,
        new_mode=decision.mode, active_triggers=list(decision.active_triggers),
        primary_trigger=decision.primary_trigger, latch_engaged=decision.latch_engaged,
        fallback_action_commanded=decision.fallback_action, recalibration_required=True,
        rational_evidence=dict(Ewe_mV=rat(voltage), residual_mV=rat(sample.residual),
                               bound_mV=rat(sample.bound), betting_wealth=rat(sample.wealth),
                               cusum_mV=rat(sample.cusum), score=rat(sample.score)),
        symbolic_evidence=dict(channel="Ewe_mV", scenario=name),
        summary=f"{decision.primary_trigger} at minute {START + k} latched current shutdown.")


def _replay(spec, name, label, values, base, slope, current):
    monitor, rta = ResidualMonitor(spec), RTAAutomaton(spec)
    cfg, cbf = monitor.config, spec["cbf_parameters"]
    ceiling = q(cbf["safety_envelope_ceiling"])
    modes, hits = Counter(), Counter()
    first, events, margins = {}, [], []
    max_e = max_w = max_c = Fraction()
    for k, voltage in enumerate(values):
        # Continue monitoring the recorded constant-load series after simulated shutdown.
        sample = monitor.step(readings={"Ewe_mV": voltage}, measurement=voltage, prediction=base)
        max_e, max_w, max_c = (max(max_e, abs(sample.residual)), max(max_w, sample.wealth),
                               max(max_c, sample.cusum))
        conditions = {
            "betting_warn": sample.wealth >= 1 / q(cfg["betting_alpha_warn"]),
            "betting_alarm": BETTING in sample.triggers,
            "cusum_warn": sample.cusum >= q(cfg["cusum_h_warn"]),
            "cusum_alarm": "layer2_cusum_alarm" in sample.triggers,
            "layer1_breach": "layer1_discrepancy_breach" in sample.triggers,
            "stuck": bool(sample.stuck_channels),
        }
        for key, active in conditions.items():
            if active:
                first.setdefault(key, k)
                hits[key] += 1
        # AC4 and Lean Warning include the warning threshold even at a hard alarm.
        warning = conditions["betting_warn"] or conditions["cusum_warn"]
        hits["warning"] += warning
        hits["alarm"] += conditions["betting_alarm"] or conditions["cusum_alarm"]
        # V + R*(j - j_recorded) + margin <= ceiling.
        decision = rta.step([current], [-slope], b_nom=voltage - ceiling - slope * current,
                            monitor=sample, state_value=voltage, barrier_id="voltage_ceiling",
                            triggers=(WARNING,) if warning else ())
        modes[decision.mode] += 1
        if decision.latch_engaged:
            events.append(_event(spec, name, sample, decision, voltage))
        if events:
            _require(decision.mode == Mode.Fallback and decision.u_applied is None and
                     decision.fallback_action == "emergency_current_shutdown", "broken fallback latch")
        else:
            # No recovery transition occurs on the pinned traces.
            _require(decision.mode == (Mode.Degraded if warning else Mode.Nominal)
                     and decision.u_applied == (current,) and decision.previous_mode in
                     (Mode.Nominal, decision.mode), "unexpected control or dwell transition")
            margins.append(-slope * current - decision.b_active)
            _require(margins[-1] >= 0, "negative active margin")
    expected = [STUCK] if name == FROZEN else [BETTING, WARNING]
    if name == FROZEN or label == "degrading":
        _require(len(events) == 1 and events[0]["active_triggers"] == expected and
                 events[0]["primary_trigger"] == expected[0], "incorrect trigger precedence")
        alarm = events[0]["step_index"]
        if name == FROZEN:
            _require(first["stuck"] == alarm == 4 and hits["stuck"] == 1, "invalid stuck window")
        else:
            _require(first["betting_alarm"] == alarm < first["cusum_alarm"] and
                     alarm < first.get("layer1_breach", len(values)), "late betting alarm")
    else:
        _require(not first and not events and modes[Mode.Nominal] == len(values),
                 "false detection on " + name)
    event = events[0] if events else {}

    def lead_to(key):
        return first[key] - first["betting_alarm"] if key in first and "betting_alarm" in first else None

    monitor_summary = dict(
        max_abs_residual=rat(max_e), per_channel_max_abs_residuals={"Ewe_mV": rat(max_e)},
        max_betting_wealth=rat(max_w), max_cusum_stat=rat(max_c),
        layer1_breach_count=hits["layer1_breach"], stuck_sensor_faults_count=hits["stuck"],
        max_consecutive_dropouts_observed=0,
        **{key + "_step": first.get(key) for key in
           ("betting_warn", "betting_alarm", "cusum_warn", "cusum_alarm")})
    cert = dict(
        schema=contracts.CERT, cert_id="5B-cert-" + name, spec_id=spec["spec_id"],
        scenario_id=name, filter_domain=spec["filter_domain"], provenance_tier=contracts.provenance_for(spec),
        verdict="certified_fallback_latched" if events else "certified_nominal",
        steps_evaluated=len(values), final_mode=rta.mode, fallback_latched=rta.latched,
        mode_counts={mode.value: modes[mode] for mode in Mode}, monitor_summary=monitor_summary,
        filter_summary=dict(interventions_count=0, infeasible_count=0, box_violation_count=0,
                            min_cbf_margin_observed=rat(min(margins)), kkt_witness_sample=None,
                            first_farkas_witness=None),
        fallback_event_id=event.get("event_id"), fallback_event_ids=[e["event_id"] for e in events],
        first_fallback_step=event.get("step_index"), first_fallback_trigger=event.get("primary_trigger"),
        absorbing_latch_preserved=True, hysteresis_dwell_preserved=True,
        lean_theorem_name=None, lean_status="not_run")
    stats = dict(label=label, verdict=cert["verdict"], mode_counts=cert["mode_counts"],
                 warning_steps=hits["warning"], alarm_steps=hits["alarm"],
                 betting_warn_step=first.get("betting_warn"), betting_alarm_step=first.get("betting_alarm"),
                 first_fallback_step=event.get("step_index"), fallback_events=len(events),
                 first_fallback_min=START + event["step_index"] if events else None,
                 alarm_wealth=event.get("rational_evidence", {}).get("betting_wealth") if name != FROZEN else None,
                 cusum_alarm_step=first.get("cusum_alarm"), layer1_breach_step=first.get("layer1_breach"),
                 lead_to_layer1_min=lead_to("layer1_breach"),
                 lead_to_cusum_min=lead_to("cusum_alarm"))
    return cert, events, stats


# The control proof composes zero-score blocks, then bounds every rounded
# balance by induction. No precomputed wealth is trusted at block boundaries.
_HEADER = """module

public import SafetyFilterFoundations
import all SafetyFilterFoundations
import all Batteries.Data.Except

public section
namespace FormalChemLab.M5.CertB
set_option autoImplicit false
set_option maxHeartbeats 3000000
attribute [local semireducible] Rat.add Rat.mul Rat.inv

-- Zenodo 14868077, CC-BY-4.0. Voltage literals are hundredths of a mV.
def cfg : MonitorConfig 4 :=
  ⟨⟨1000000, 1/200, ![1/4, 1/2, 1, 2], fun _ => 1/4⟩, 115, 115, 1/20, 1/100, 2000, 8000⟩
def obs (v : ℕ) : Observation := ⟨v / (100 : ℚ) + -(BASELINE), 220⟩
def quiet (v : ℕ) : Bool :=
  decide (score cfg.deadband (obs v) = 0 ∧ cusumStep cfg.kappa 0 (obs v).residual = 0)

private theorem quietBounds (xs : List ℕ) (h : xs.all quiet = true)
    (w : Fin 4 → ℚ) (hw : ∀ j, 0 ≤ w j ∧ w j ≤ 1) :
    (∀ x ∈ (scanUpdates cfg.betting.update w ((xs.map obs).map (score cfg.deadband))).map
      cfg.betting.mix, x ≤ 1) ∧
    (∀ x ∈ replayCusum cfg.kappa ((xs.map obs).map Observation.residual), x = 0) := by
  induction xs generalizing w with
  | nil => simp [scanUpdates, replayCusum]
  | cons v vs ih =>
    rw [List.all_cons, Bool.and_eq_true] at h
    obtain ⟨hz, hc⟩ := of_decide_eq_true h.1
    let u := cfg.betting.update w 0
    have hu : ∀ j, 0 ≤ u j ∧ u j ≤ 1 := by
      intro j
      have hj : 0 ≤ cfg.betting.bet j ∧ cfg.betting.bet j < 1 / cfg.betting.mean := by
        fin_cases j <;> decide
      have hm : 0 < cfg.betting.mean := by decide
      have hb := bet_bounds (G := cfg.betting.grid) (by decide) hm hj.1 hj.2 (hw j).1
        (le_refl (0 : ℚ))
      refine ⟨hb.1, hb.2.2.trans (le_trans ?_ (hw j).2)⟩
      exact mul_le_of_le_one_right (hw j).1
        (by simpa using mul_nonpos_of_nonneg_of_nonpos hj.1 (neg_nonpos.mpr hm.le))
    have mix : cfg.betting.mix u ≤ 1 := by
      simp only [Betting.mix, dot, Fin.sum_univ_succ, Finset.univ_eq_empty, Finset.sum_empty]
      change 1/4 * u 0 + (1/4 * u 1 + (1/4 * u 2 + (1/4 * u 3 + 0))) ≤ 1
      linarith [(hu 0).2, (hu 1).2, (hu 2).2, (hu 3).2]
    obtain ⟨bw, bc⟩ := ih h.2 u hu
    simp only [List.map_cons, hz, replayCusum, scanUpdates, hc, List.forall_mem_cons]
    exact ⟨⟨mix, bw⟩, trivial, bc⟩

private theorem noAlarm (xs : List ℕ) (h : xs.all quiet = true) :
    let d := replayMonitorTrace cfg (xs.map obs)
    d.1.warning = none ∧ d.1.alarm = none ∧ d.2.warning = none ∧ d.2.alarm = none := by
  obtain ⟨bw, bc⟩ := quietBounds xs h (fun _ => 1) (fun _ => ⟨zero_le_one, le_rfl⟩)
  obtain ⟨_, _, _, _, w, a, c, d⟩ := ratBetting_and_cusum_trace_replay_sound cfg (xs.map obs)
  exact ⟨w.1.mpr (fun x hx => lt_of_le_of_lt (bw x hx) (by decide)),
         a.1.mpr (fun x hx => lt_of_le_of_lt (bw x hx) (by decide)),
         c.1.mpr (fun x hx => lt_of_eq_of_lt (bc x hx) (by decide)),
         d.1.mpr (fun x hx => lt_of_eq_of_lt (bc x hx) (by decide))⟩

"""

_ALARM = """
def policy : Policy := ⟨0, 1, 20, 100, 2000, 8000, false, 2, 5, 10, .emergencyCurrentShutdown⟩

def replayInput (v : ℕ) (w c : ℚ) (stuck : Bool) : RTAInput :=
  let voltage := (v : ℚ) / 100
  let slack := 2650 - voltage - 192
  let b := -500 - slack + (if policy.wealthWarn ≤ w then policy.reserve else 0)
  let u := satHalfSpace1D (-250) b (1/2) 2 2
  ⟨⟨decide (2650 ≤ voltage), decide (voltage < 2000 ∨ 2500 < voltage),
    obs v, 0, 0, stuck, w, c⟩, u.toOption.isNone, u != .ok 2, slack, u.toOption.getD 0, false⟩

def inputs (vs : List ℕ) : List RTAInput :=
  let d := replayMonitorTrace cfg (vs.map obs)
  (vs.zip (d.1.trace.zip d.2.trace)).map fun (v, w, c) => replayInput v w c false

def alarmReplay := replayMonitorTrace cfg (alarmWindow.map obs)

theorem degradingIroxBettingAlarmCertified :
    alarmReplay.1.warning = some 6 ∧ alarmReplay.1.alarm = some 8 ∧
    alarmReplay.1.trace[8]? = some (401219397/4000000) ∧
    (100 : ℚ) ≤ 401219397/4000000 ∧ alarmReplay.2.alarm = none ∧
    alarmWindow.all (fun v => decide (|(obs v).residual| ≤ 220)) = true := by decide +kernel

def shutdown (xs : List RTAInput) := runRTA policy ⟨.nominal, 0⟩ xs

def Latched (s : State) : Prop :=
  ∀ tail : List RTAInput, (runRTA policy s tail).mode = .fallback ∧
    (runRTA policy s tail).latched = true ∧ ∀ i, (stepRTA policy (runRTA policy s tail) i).action =
      .shutdown .emergencyCurrentShutdown

theorem degradingIroxFallbackLatched :
    alarmReplay.1.alarm = some 8 ∧
    (shutdown ((inputs alarmWindow).take 8)).mode = .degraded ∧
    (inputs alarmWindow).getLast?.map (primaryTrigger policy) = some (some .layer2BettingAlarm) ∧
    Latched (shutdown (inputs alarmWindow)) := by
  refine ⟨degradingIroxBettingAlarmCertified.2.1, by decide +kernel, by decide +kernel, ?_⟩
  exact fallback_is_absorbing_latch policy (by decide +kernel)

-- Offline projection on minute 812. This command was never applied to the cell.
theorem deratingFilterProjectionCertified :
    satHalfSpace1D (-250) (2479 - 2650 - 250 * 2 + 192) (1/2) 2 2 = .ok (479/250) ∧
    (∀ j : ℚ, 1/2 ≤ j → j ≤ 2 → -479 ≤ -250 * j →
        (479/250 - 2)^2 ≤ (j - 2)^2) := by
  have h : satHalfSpace1D (-250) (-479) (1/2) 2 2 = .ok (479/250) := by decide +kernel
  exact ⟨by decide +kernel, (satHalfSpace1D_sound h).2.2.2⟩
"""

_FAULT = """
def frozenInputs : List RTAInput :=
  (inputs frozen).zipIdx.map fun (i, k) =>
    { i with stuck := decide (5 ≤ k + 1) && (frozen.take (k+1)).all (· == frozen.headD 0) }

theorem stuckSensorFaultCertified :
    frozen.length = 5 ∧ (shutdown (frozenInputs.take 4)).mode = .nominal ∧
    frozenInputs.getLast?.map (primaryTrigger policy) = some (some .stuckSensorFault) ∧
    Latched (shutdown frozenInputs) := by
  refine ⟨by decide, by decide +kernel, by decide +kernel, ?_⟩
  exact fallback_is_absorbing_latch policy (by decide +kernel)
"""


def _literal(values):
    _require(all((v * 100).denominator == 1 for v in values), "unexpected voltage precision")
    return str([int(v * 100) for v in values])


def _emit(series, frozen, spec, base):
    cfg, cbf = spec["residual_monitor_config"], spec["cbf_parameters"]
    mean, grid, stakes, weights = betting_parameters(cfg)
    channel, policy = spec["input_channels"][0], spec["rta_policy"]
    # The concrete proof below specializes the four component inequalities
    # and the policy to the locked manifest. Refuse any unbound parameters.
    _require((mean, grid, stakes, weights) ==
             (Fraction(1, 200), 1000000, (Fraction(1, 4), Fraction(1, 2), 1, 2),
              (Fraction(1, 4),) * 4), "unexpected mixture")
    _require((layer1_bound(spec, 0), q(cfg["betting_deadband"]), q(cfg["cusum_slack_kappa"]),
              1 / q(cfg["betting_alpha_warn"]), 1 / q(cfg["betting_alpha_alarm"]),
              q(cfg["cusum_h_warn"]), q(cfg["cusum_h_alarm"]), cfg["cusum_triggers_hard_fallback"])
             == (220, 115, 115, 20, 100, 2000, 8000, False), "unexpected detector thresholds")
    _require((q(channel["certified_u_min"]), q(channel["certified_u_max"]),
              q(cbf["certified_box_floor"]), q(cbf["certified_box_ceiling"]),
              q(cbf["safety_envelope_ceiling"]), q(cbf["degraded_margin_eta"]),
              policy["dwell_steps_k"], q(policy["hysteresis_margin_eta"]),
              spec["sampling_and_timing"]["max_consecutive_dropouts"],
              q(spec["sampling_and_timing"]["max_age_min"]))
             == (Fraction(1, 2), 2, 2000, 2500, 2650, 10, 2, 5, 0, 1), "unexpected RTA policy")
    parts = [_HEADER.replace("BASELINE", str(base))]
    control = series[CONTROL + "_Ewe_mV"][START:]
    chunks = []
    for k in range(0, len(control), 20):
        block = f"control{k}"
        chunks.append(block)
        parts.append(f"def {block} : List ℕ := {_literal(control[k:k+20])}\n"
                     f"private theorem {block}Quiet : {block}.all quiet = true := by decide +kernel\n")
    parts.append("\ndef control := " + " ++\n  ".join(chunks) + "\n")
    parts.append("""
theorem stabilizedControlNoAlarm :
    let d := replayMonitorTrace cfg (control.map obs)
    d.1.warning = none ∧ d.1.alarm = none ∧ d.2.warning = none ∧ d.2.alarm = none := by
  apply noAlarm
  simp only [control, List.all_append, Bool.and_true, """ +
                 ",\n    ".join(b + "Quiet" for b in chunks) + "]\n")
    window = series[PRIMARY + "_Ewe_mV"][START:START+9]
    parts.extend([f"\ndef alarmWindow : List ℕ := {_literal(window)}\n", _ALARM])
    if frozen:
        parts.extend([f"\ndef frozen : List ℕ := {_literal(frozen[:5])}\n", _FAULT])
    source = "".join(parts)
    names = re.findall(r"^theorem (\w+)", source, re.M)
    source += "\n" + "".join(f"#print axioms {n}\n" for n in names)
    source += "\nend FormalChemLab.M5.CertB\n"
    LEAN.write_text(source)
    return names


def _lean(*args):
    env = dict(os.environ, PATH=str(Path.home() / ".elan/bin") + os.pathsep + os.environ["PATH"])
    return subprocess.run(["lake", *args], cwd=LEAN.parent, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def _verify(names, inject):
    _require(not re.search(r"\b(sorry|axiom|native_decide)\b", LEAN.read_text()), "unsafe Lean source")
    build = _lean("build", LEAN.stem)
    _require(build.returncode == 0, build.stdout)
    result = _lean("env", "lean", LEAN.name)
    _require(result.returncode == 0, result.stdout)
    audited = {}
    for name in names:
        full = NS + name
        hit = re.search(r"'" + re.escape(full) + r"' depends on axioms:\s*\[([^]]*)\]", result.stdout)
        _require(hit, "missing axiom audit for " + full)
        deps = [s.strip() for s in hit[1].split(",")]
        _require(set(deps) <= {"propext", "Classical.choice", "Quot.sound"}, "unexpected dependencies")
        audited[full] = deps
    tamper = {"status": "not_run"}
    if inject:
        source = LEAN.read_text()
        claim = "alarmReplay.1.trace[8]? = some (401219397/4000000)"
        _require(source.count(claim) == 1, "missing alarm claim")
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / LEAN.name
            copy.write_text(source.replace(claim, claim.replace("401219397", "401219398")))
            rejected = _lean("env", "lean", str(copy))
        _require(rejected.returncode == 1 and "error" in rejected.stdout and
                 "decide" in rejected.stdout, "expected Lean rejection of altered wealth: " + rejected.stdout)
        tamper = dict(status="passed", verdict="lean_kernel_rejection", exit_code=rejected.returncode,
                      change="Increased step 8 wealth numerator by one at denominator 4000000.")
    return audited, tamper


def _projection(spec, voltage, slope, current):
    cbf, channel = spec["cbf_parameters"], spec["input_channels"][0]
    margin = compute_robust_margin(spec)
    rhs = voltage - q(cbf["safety_envelope_ceiling"]) - slope * current + margin
    projected = solve_1d_box_cbf(current, channel["certified_u_min"], channel["certified_u_max"],
                                 -slope, rhs, barrier_id="voltage_ceiling")
    _require((voltage, slope, current, margin, rhs, projected) ==
             (2479, 250, 2, 192, -479, Fraction(479, 250)), "unexpected offline projection")
    return dict(trace=PRIMARY, time_min=812, voltage_mV=rat(voltage), margin_mV=rat(margin),
                b_rob=rat(rhs), nominal_A_cm2=rat(current), projected_A_cm2=rat(projected),
                scope="Offline steady-state ohmic-slope proxy after latch. No physical actuation.")


def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n")


def run_case_5b(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    manifest, digest, series, base = _load()
    info = manifest["extracted_slice"]
    proxy = manifest["current_derating_proxy_model"]
    source = manifest["dataset_provenance"]
    slope = q(proxy["ohmic_slope_R_ohm_mV_per_A_cm2"])
    current = q(source["operating_conditions"]["current_density_A_per_cm2"])
    traces = {col.removesuffix("_Ewe_mV"): values[START:] for col, values in series.items()}
    labels = {t["column"].removesuffix("_Ewe_mV"): t["label"] for t in info["traces"]}
    if run_fault_injections:
        labels[FROZEN] = "synthetic_freeze"
        frozen = traces["irox_add_rep2"].copy()
        frozen[:5] = [frozen[0]] * 5
        traces[FROZEN] = frozen
    specs, certs, events, stats = [], [], [], {}
    for name, values in traces.items():
        spec = _spec(manifest, digest, base, name)
        cert, latches, stats[name] = _replay(spec, name, labels[name], values, base, slope, current)
        specs.append(spec)
        certs.append(cert)
        events.extend(latches)
    primary = stats[PRIMARY]
    _require(primary["betting_alarm_step"] == 8 and primary["betting_warn_step"] == 6 and
             q(primary["alarm_wealth"]) == Fraction(401219397, 4000000) >= 100 and
             primary["layer1_breach_step"] == 223 and primary["cusum_alarm_step"] == 115,
             "FI-5B-1 alarm window mismatch")
    projection = _projection(specs[0], series[PRIMARY + "_Ewe_mV"][812], slope, current)
    names = _emit(series, traces.get(FROZEN), specs[0], base)
    audited, tamper = {}, {"status": "not_run", "verdict": "not_run"}
    if run_lean:
        audited, tamper = _verify(names, run_fault_injections)
    bindings = {CONTROL: "stabilizedControlNoAlarm", PRIMARY: "degradingIroxFallbackLatched",
                FROZEN: "stuckSensorFaultCertified"}
    for cert in certs:
        name = cert["scenario_id"]
        theorem = NS + bindings.get(name, "")
        if theorem in audited:
            cert.update(lean_status="verified", lean_theorem_name=theorem)
        stats[name].update(lean_status=cert["lean_status"], lean_theorem_name=cert["lean_theorem_name"])
    bundle = dict(specs=specs, certs=certs, fallback_events=events)
    contracts.validate_run_bundle(**bundle, audited_theorems=audited)
    checks = []
    for key, name in (("FI-5B-1", PRIMARY), ("FI-5B-2", FROZEN)):
        if name not in traces or not run_fault_injections:
            continue
        event = next(e for e in events if e["cert_id"] == "5B-cert-" + name)
        _require(stats[name]["verdict"] == "certified_fallback_latched", "unexpected AC4 verdict")
        checks.append(dict(id=key, passed=True, scenario_id=name, verdict=stats[name]["verdict"],
                           category="real_data_detection" if name == PRIMARY else "synthetic_fault_injection",
                           provenance_tier=event["provenance_tier"],
                           fallback_action_commanded=event["fallback_action_commanded"],
                           active_triggers=event["active_triggers"], primary_trigger=event["primary_trigger"],
                           step_index=event["step_index"], timestamp_min=event["timestamp"],
                           rational_evidence=event["rational_evidence"], fallback_events=1,
                           lead_to_cusum_min=stats[name]["lead_to_cusum_min"],
                           lead_to_layer1_min=stats[name]["lead_to_layer1_min"]))
    if run_fault_injections:
        checks.append(dict(id="FI-5B-3", category="lean_kernel_tamper", passed=tamper["status"] == "passed",
                           **tamper))
    stable = [s for s in stats.values() if s["label"] == "stabilized"]
    degrading = [s for s in stats.values() if s["label"] == "degrading"]
    counts = dict(specs_validated=len(specs), certs_validated=len(certs),
                  fallback_events_validated=len(events), lean_theorems=len(audited),
                  lean_verified=sum(c["lean_status"] == "verified" for c in certs),
                  fault_injections_passed=sum(f["passed"] for f in checks))
    audit = dict(
        benchmark_case="5B", counts=counts, doi=source["doi"], paper_doi=source["paper_doi"], license=source["license"],
        csv_sha256=info["sha256"], source_manifest_sha256=digest, rows=info["rows"],
        split=manifest["out_of_sample_split"], baseline_mV=rat(base),
        step_index="Zero-based from minute 120. Event timestamps use original minutes.",
        comparison_scope="Recorded constant-load monitoring continues after simulated shutdown. "
                         "Null crossing times indicate thresholds not reached by minute 1199.",
        monitor_config=manifest["residual_monitor_and_rta_config"],
        cross_system_reference=manifest["cross_system_m1_reference"],
        current_derating_proxy_model=proxy, projection=projection, traces=stats,
        stabilized=dict(traces=len(stable), steps=sum(s["mode_counts"]["Nominal"] for s in stable),
                        false_warnings=sum(s["warning_steps"] for s in stable),
                        false_alarms=sum(s["alarm_steps"] for s in stable),
                        fallback_events=sum(s["fallback_events"] for s in stable)),
        degrading=dict(traces=len(degrading), betting_first=sum(s["betting_alarm_step"] is not None
                                                               for s in degrading),
                       fallback_events=sum(s["fallback_events"] for s in degrading),
                       observed_layer1_breaches=sum(s["layer1_breach_step"] is not None for s in degrading)),
        contract_bundle=str(BUNDLE.relative_to(ROOT)), scenarios=certs, fallback_events=events,
        fault_injections=checks, lean_axioms=audited, lean=dict(
            status="verified" if audited else "not_run",
            toolchain=(LEAN.parent / "lean-toolchain").read_text().strip(),
            cert_counts=dict(Counter(c["lean_status"] for c in certs)),
            scope="Control full 1080-step non-alarm, primary through first alarm, frozen window "
                  "when enabled, absorbing suffixes and offline projection. Later crossings use Python."))
    if run_fault_injections:
        checks[1].update(source_trace="irox_add_rep2", freeze_window_min=[120, 124],
                         identical_active_samples=5)
    _write(BUNDLE, bundle)
    _write(AUDIT, audit)
    return audit


if __name__ == "__main__":
    started = perf_counter()
    result = run_case_5b()
    print(json.dumps(result["counts"], sort_keys=True))
    print(f"Case 5B completed in {perf_counter() - started:.3f} s")
