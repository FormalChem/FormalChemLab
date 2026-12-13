"""Case 5C. Exact empirical replay of the operating_point_001 distillation runs."""

import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter

from . import contracts_m5 as contracts, rat_to_obj as obj, to_rat as q
from .residual_monitor import MonitorSample, ResidualMonitor, layer1_bound
from .rta_automaton import Decision, Mode, RTAAutomaton

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "lean/GeneratedFilterCertC.lean"
NS = "FormalChemLab.M5.CertC."
TRAIN = "train_normal_experiment_001"
TEST = "test_anormal_experiment_001"
BANKS = ("heater_tracking", "column_thermal_parity", "mass_balance_parity", "pressure_margin")
DROP_STEPS = range(10, 12)
LAYER1 = "layer1_discrepancy_breach"
DROPOUT = "dropout_or_staleness_exceeded"
ACTION = "emergency_feed_reduction_shutdown"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def seconds(clock):
    h, m, s = map(int, clock.split(":"))
    return 3600*h + 60*m + s


def _load():
    raw = (ROOT / "data/manifest_5c_miniplant.json").read_bytes()
    manifest = json.loads(raw)
    provenance = manifest["dataset_provenance"]
    files = provenance["extracted_files"]
    require(set(files) == {f"{stem}.{ext}" for stem in (TRAIN, TEST) for ext in ("csv", "yaml")},
            "unexpected set of raw files")
    data = {}
    for name, entry in files.items():
        content = (ROOT / "data/raw/case_5c" / name).read_bytes()
        require(sha256(content).hexdigest() == entry["sha256"] and len(content) == entry["bytes"],
                f"source mismatch: {name}")
        data[name] = content.decode("ascii").splitlines()

    counts = provenance["row_and_column_counts"]
    period = q(counts["sampling_period_s"])
    require(period == 60*q(manifest["sampling_and_timing"]["tau_min"]) == 30, "sampling mismatch")

    def read(stem):
        header, *records = csv.reader(data[stem + ".csv"])
        key = stem.split("_experiment")[0]
        require(len(records) == counts[key + "_rows"] and len(set(header)) == counts[key + "_columns"],
                "unexpected CSV shape")
        # The train file repeats A103 and M103. As in the manifest calibration,
        # read the last occurrence (zero-based columns 72 and 73).
        if stem == TRAIN:
            require([i for i, k in enumerate(header) if k in ("A103", "M103")] == [33, 37, 72, 73]
                    and header[72:74] == ["A103", "M103"], "unexpected duplicated channels")
        rows = [dict(zip(header, record, strict=True)) for record in records]
        start = seconds(rows[0]["Time"])
        for i, row in enumerate(rows):
            require(seconds(row["Time"]) == start + i*period, "irregular sample time")
        return rows

    train, test = read(TRAIN), read(TEST)
    label = "Label (common/all)"
    runs = counts["test_anormal_contiguous_runs_0idx"]
    indices = [i for i, r in enumerate(test) if r[label] == "1"]
    require(len(train) == 158 and len(test) == 216 and all(r[label] == "0" for r in train)
            and len(indices) == 89 and runs == [[68, 148], [205, 212]]
            and indices == [i for a, b in runs for i in range(a, b+1)], "unexpected anomaly labels")
    # Only read top-level fault times, excluding nested PerturbationMode fields.
    yaml = data[TEST + ".yaml"]
    windows = [line.split("'")[1] for line in yaml if line.startswith(("    hasBeginning: '", "    hasEnd: '"))]
    windows = list(zip(windows[::2], windows[1::2], strict=True))
    require("AnomalyReasons: No anomaly" in data[TRAIN + ".yaml"] and len(windows) == len(runs)
            and all(begin <= test[a]["Time"] <= test[b]["Time"] <= end
                    for (begin, end), (a, b) in zip(windows, runs)), "YAML and CSV labels disagree")
    return manifest, sha256(raw).hexdigest(), train, test, windows


def _raw(row, previous, banks):
    heater = max(abs(q(row[t + "_Temperature"]) - q(row[t + "_SetPoint"])) for t in ("TH101", "TH201"))
    thermal = q(row["T212"]) - q(row["T210"]) - q(banks[BANKS[1]]["ref_diff_C"])
    mass = 0 if previous is None else (
        (q(row["A103"]) - q(previous["A103"])) / q(banks[BANKS[2]]["dt_h"]) - q(row["M103"]))
    pressure = q(row["PIC101"]) - q(banks[BANKS[3]]["nominal_pressure_mbar"])
    return tuple(map(abs, (heater, thermal, mass, pressure)))


def _calibrate(manifest, train):
    split = manifest["chronological_holdout_split"]
    require(split["calibration_rows_inclusive_0idx"] == [0, 94]
            and split["held_out_validation_rows_inclusive_0idx"] == [95, 157], "unexpected split")
    rows = train[:95]
    banks = manifest["sensor_residual_banks"]
    reference = median(q(r["T212"]) - q(r["T210"]) for r in rows)
    require(reference == q(banks[BANKS[1]]["ref_diff_C"])
            and q(banks[BANKS[2]]["dt_h"]) == Fraction(1, 120)
            and q(banks[BANKS[3]]["nominal_pressure_mbar"]) == 960, "baseline mismatch")
    raw = [_raw(r, rows[i-1] if i else None, banks) for i, r in enumerate(rows)]
    maxima = dict(zip(BANKS, map(max, zip(*raw))))
    scales = tuple(q(banks[k]["sigma_cal"]) for k in BANKS)
    require(scales == (q("0.8"), 5, 250, q("0.5")), "unexpected calibration scales")
    for k, scale in zip(BANKS, scales):
        require(round(maxima[k], 2) == q(banks[k]["cal_max_raw"]) and maxima[k] <= 5*scale,
                f"calibration mismatch: {k}")
    # Bound normal peer-sensor motion during a quantized temperature plateau.
    k = manifest["residual_monitor_and_rta_config"]["stuck_sensor_window_k"]
    band = max(_span(w, peer) for i in range(k, len(rows)+1) for w in [rows[i-k:i]]
               for channel, peer in (("T210", "T212"), ("T212", "T210")) if not _span(w, channel))
    return scales, band, dict(rows=[0, 94], ref_diff_C=obj(reference), peer_motion_band_C=obj(band),
                              exact_max_raw={k: obj(v) for k, v in maxima.items()},
                              manifest_max_decimal_places=2, banks=banks)


def _span(window, channel):
    values = [q(row[channel]) for row in window]
    return max(values) - min(values)


def _stuck(window, band):
    """Use channel-specific activity because M203 is absent in the normal file."""
    if len(window) < window.maxlen:
        return ()
    stuck = []
    if not _span(window, "PIC101"):
        stuck.append("PIC101_mbar")
    if "M203" in window[-1] and q(window[-1]["M203"]) and not _span(window, "M203"):
        stuck.append("M203_kg_per_h")
    for channel, peer in (("T210", "T212"), ("T212", "T210")):
        if not _span(window, channel) and (_span(window, peer) == 0 or _span(window, peer) > band):
            stuck.append(channel + "_C")
    return tuple(stuck)


def _spec(manifest, digest, scenario, band):
    cfg = manifest["residual_monitor_and_rta_config"]
    fields = contracts.get_validator(contracts.SPEC).schema["properties"]["residual_monitor_config"]["required"]
    require(cfg["rta_policy"]["fallback_action"] == ACTION and manifest["monitor_only"], "policy mismatch")
    return dict(schema=contracts.SPEC, spec_id="spec-" + scenario, benchmark_case="5C",
                filter_domain=manifest["filter_domain"], source_manifest_sha256=digest,
                source_format="synthetic_fault_injection" if scenario == "FI-5C-2" else "real_miniplant_csv",
                ag_contract_id=None, linked_m4_contract_ref=None, discrepancy_cert_id=None,
                linked_m1_audit_ref=None, mechanism_ref_id=None, graph_sha256=None,
                input_dimension=0, input_channels=[], cbf_parameters=None,
                sampling_and_timing=manifest["sampling_and_timing"], rta_policy=cfg["rta_policy"],
                residual_monitor_config={k: cfg[k] for k in fields},
                assumed_runtime_parameters=[
                    dict(parameter="control_domain", value="miniplant_multichannel_monitor",
                         unit="identifier", basis="Monitor-only replay"),
                    dict(parameter="temperature_peer_motion_band", value=obj(band), unit="C",
                         basis="Maximum peer range during a flat calibration window. Joint freezes always count."),
                    dict(parameter="flow_activity", value="M203 present and nonzero", unit="condition",
                         basis=cfg["stuck_sensor_empirical_disclosure"])])


@dataclass(frozen=True)
class Frame:
    index: int
    time: str
    banks: tuple
    pressure: Fraction | None
    stuck: tuple
    sample: MonitorSample
    decision: Decision


def _replay(spec, rows, start, scales, band, banks, drops=()):
    monitor, rta = ResidualMonitor(spec), RTAAutomaton(spec)
    window = deque(maxlen=monitor.config["stuck_sensor_window_k"])
    ceiling = q(banks["pressure_margin"]["hard_pressure_ceiling_mbar"])
    trace = []
    previous = rows[start-1] if start else None
    for i in range(start, len(rows)):
        row, guards = rows[i], []
        if i-start in drops:
            window.clear()
            previous, pressure, residuals, stuck = None, None, (), ()
            sample = monitor.step(dropped=True)
        else:
            pressure = q(row["PIC101"])
            if pressure >= ceiling:
                guards.append("safety_envelope_breach")
            window.append(row)
            stuck = _stuck(window, band)
            if stuck:
                guards.append("stuck_sensor_fault")
            residuals = tuple(x / s for x, s in zip(_raw(row, previous, banks), scales, strict=True))
            previous = row
            # The shared watchdog assumes one activity flag for all channels.
            # Apply the per-channel activity rules above before the RTA step.
            sample = monitor.step(residual=max(residuals), active=False)
        decision = rta.step(monitor=sample, triggers=guards)
        require(decision.mode in (Mode.Nominal, Mode.Fallback)
                and (decision.previous_mode != Mode.Fallback or rta.latched)
                and decision.fallback_action == (ACTION if rta.latched else None), "unexpected RTA transition")
        trace.append(Frame(i, row["Time"], residuals, pressure, stuck, sample, decision))
    return trace


def _summary(trace, cfg):
    def first(key, threshold):
        return next((f.sample.step_index for f in trace if getattr(f.sample, key) >= threshold), None)

    peaks = {k: max(f.banks[i] for f in trace if f.banks) for i, k in enumerate(BANKS)}
    return dict(max_abs_residual=obj(max(peaks.values())),
                per_channel_max_abs_residuals={k: obj(v) for k, v in peaks.items()},
                layer1_breach_count=sum(LAYER1 in f.sample.triggers for f in trace),
                max_betting_wealth=obj(max(f.sample.wealth for f in trace)),
                betting_warn_step=first("wealth", 1/q(cfg["betting_alpha_warn"])),
                betting_alarm_step=first("wealth", 1/q(cfg["betting_alpha_alarm"])),
                max_cusum_stat=obj(max(f.sample.cusum for f in trace)),
                cusum_warn_step=first("cusum", q(cfg["cusum_h_warn"])),
                cusum_alarm_step=first("cusum", q(cfg["cusum_h_alarm"])),
                max_consecutive_dropouts_observed=max(f.sample.consecutive_dropouts for f in trace),
                stuck_sensor_faults_count=sum(bool(f.stuck) for f in trace))


def _records(scenario, spec, trace, theorem, audited):
    tier = contracts.provenance_for(spec)
    cert_id = "cert-" + scenario
    events = []
    tau = q(spec["sampling_and_timing"]["tau_min"])
    for f in trace:
        d, sample = f.decision, f.sample
        if not d.latch_engaged:
            continue
        evidence = dict(csv_row=obj(f.index), wealth=obj(sample.wealth), cusum=obj(sample.cusum),
                        dropouts=obj(sample.consecutive_dropouts), age_min=obj(sample.consecutive_dropouts*tau))
        if f.banks:
            evidence.update({k: obj(v) for k, v in zip(BANKS, f.banks)})
            evidence.update(residual=obj(sample.residual), bound=obj(sample.bound), PIC101_mbar=obj(f.pressure))
        events.append(dict(schema=contracts.EVENT, event_id="event-" + scenario, spec_id=spec["spec_id"],
                           cert_id=cert_id, ag_contract_id=None, discrepancy_cert_id=None, provenance_tier=tier,
                           step_index=sample.step_index, timestamp=obj(sample.step_index*tau), time_unit="min",
                           previous_mode=d.previous_mode, new_mode=d.mode, active_triggers=list(d.active_triggers),
                           primary_trigger=d.primary_trigger, latch_engaged=d.latch_engaged,
                           fallback_action_commanded=d.fallback_action, rational_evidence=evidence,
                           symbolic_evidence=dict(csv_time=f.time), recalibration_required=True,
                           summary=f"{d.primary_trigger} at row {f.index}, {f.time}"))
    event = events[0] if events else {}
    trigger = event.get("primary_trigger")
    verdict = {None: "certified_nominal", LAYER1: "rejected_assumption_violation",
               DROPOUT: "certified_fallback_latched"}[trigger]
    name = NS + theorem
    cert = dict(schema=contracts.CERT, cert_id=cert_id, spec_id=spec["spec_id"], scenario_id=scenario,
                filter_domain=spec["filter_domain"], provenance_tier=tier, verdict=verdict,
                steps_evaluated=len(trace), final_mode=trace[-1].decision.mode,
                fallback_latched=trace[-1].decision.mode == Mode.Fallback,
                mode_counts={m.value: sum(f.decision.mode == m for f in trace) for m in Mode},
                filter_summary=dict(interventions_count=0, infeasible_count=0, box_violation_count=0,
                                    min_cbf_margin_observed=None, kkt_witness_sample=None, first_farkas_witness=None),
                monitor_summary=_summary(trace, spec["residual_monitor_config"]),
                fallback_event_id=event.get("event_id"), fallback_event_ids=[e["event_id"] for e in events],
                first_fallback_step=event.get("step_index"), first_fallback_trigger=trigger,
                absorbing_latch_preserved=True, hysteresis_dwell_preserved=True,
                lean_theorem_name=name if name in audited else None,
                lean_status="verified" if name in audited else "not_run")
    return cert, events


# A chunk starts from the preceding proved state, including all four rounded
# balances. No detector state or first crossing is reset at a proof boundary.
_HEADER = """module

public import SafetyFilterFoundations
import all SafetyFilterFoundations

public section
namespace FormalChemLab.M5.CertC
set_option autoImplicit false
set_option maxHeartbeats 4000000
set_option maxRecDepth 4096
attribute [local semireducible] Rat.add Rat.mul Rat.inv Rat.sub

-- Normalized heater, temperature, mass, and pressure residuals in CSV order.
structure Four where
  a : Rat
  b : Rat
  c : Rat
  d : Rat
  deriving DecidableEq

structure Reading where
  banks : Four
  pressure : Rat
  stuck : Bool

structure Replay where
  n : Nat
  balances : Four
  cusum : Rat
  peaks : Four
  drops : Nat
  first : Option (Nat × RTAInput)
  mode : Mode
  wealthWarn : Option Nat
  wealthAlarm : Option Nat
  cusumWarn : Option Nat
  cusumAlarm : Option Nat
  deriving DecidableEq

def initial : Replay :=
  ⟨0, ⟨1, 1, 1, 1⟩, 0, ⟨0, 0, 0, 0⟩, 0, none, .nominal, none, none, none, none⟩

def crossing (old : Option Nat) (k : Nat) (level value : Rat) : Option Nat :=
  if level ≤ value then old.or (some k) else old

"""

_STEP = """
def advance (s : Replay) (packet : Option Reading) : Replay :=
  let x := packet.getD ⟨⟨0, 0, 0, 0⟩, 0, false⟩
  let r := x.banks
  let e := max (max r.a r.b) (max r.c r.d)
  let o : Observation := ⟨e, tolerance⟩
  let z := score config.deadband o
  let b := config.betting
  let update := betStep b.grid b.mean
  let w := s.balances
  let u : Four := if packet.isNone then w else
    ⟨update (b.bet 0) w.a z, update (b.bet 1) w.b z,
     update (b.bet 2) w.c z, update (b.bet 3) w.d z⟩
  let wealth := b.weight 0 * u.a + b.weight 1 * u.b + b.weight 2 * u.c + b.weight 3 * u.d
  let c := if packet.isNone then s.cusum else cusumStep config.kappa s.cusum e
  let drops := if packet.isNone then s.drops + 1 else 0
  let i : RTAInput := ⟨⟨decide (ceiling ≤ x.pressure), false, o, drops, drops * tau,
                         x.stuck, wealth, c⟩, false, false, 0, 0, false⟩
  let out := stepRTA policy ⟨s.mode, 0⟩ i
  let first := if out.primary.isSome then s.first.or (some (s.n, i)) else s.first
  let p := s.peaks
  ⟨s.n+1, u, c, ⟨max p.a r.a, max p.b r.b, max p.c r.c, max p.d r.d⟩,
   drops, first, out.next.mode,
   crossing s.wealthWarn s.n policy.wealthWarn wealth,
   crossing s.wealthAlarm s.n policy.wealthAlarm wealth,
   crossing s.cusumWarn s.n policy.cusumWarn c,
   crossing s.cusumAlarm s.n policy.cusumAlarm c⟩

def Latched (i : RTAInput) : Prop :=
  ∀ s : State, ∀ rest : List RTAInput,
    let next := (stepRTA policy s i).next
    (runRTA policy next rest).mode = .fallback ∧
    (runRTA policy next rest).latched = true ∧
    ∀ j, (stepRTA policy (runRTA policy next rest) j).action =
      .shutdown .emergencyFeedReductionShutdown

private theorem latch {i : RTAInput} (h : Hard policy i) : Latched i := by
  intro s rest
  exact fallback_is_absorbing_latch policy (s := (stepRTA policy s i).next)
    (infeasibility_or_breach_implies_fallback s h).1 rest
"""


def _rat(value):
    return str(q(value))


def _four(values):
    return "⟨" + ", ".join(map(_rat, values)) + "⟩"


def _config(spec, banks):
    cfg, timing = spec["residual_monitor_config"], spec["sampling_and_timing"]
    grid = cfg["betting_grid"]
    stakes, weights = ("![" + ", ".join(_rat(x[k]) for x in grid) + "]" for k in ("lambda_rat", "weight_rat"))
    return f"""def tolerance : Rat := {layer1_bound(spec, 0)}
def ceiling : Rat := {_rat(banks["pressure_margin"]["hard_pressure_ceiling_mbar"])}
def tau : Rat := {_rat(timing["tau_min"])}
def config : MonitorConfig 4 :=
  ⟨⟨{cfg["betting_rounding_grid_den"]}, {_rat(cfg["betting_mu0"])}, {stakes}, {weights}⟩,
   {_rat(cfg["betting_deadband"])}, {_rat(cfg["cusum_slack_kappa"])}, {_rat(cfg["betting_alpha_warn"])}, {_rat(cfg["betting_alpha_alarm"])}, {_rat(cfg["cusum_h_warn"])}, {_rat(cfg["cusum_h_alarm"])}⟩
def policy : Policy :=
  ⟨{timing["max_consecutive_dropouts"]}, {_rat(timing["max_age_min"])}, config.alphaWarn⁻¹, config.alphaAlarm⁻¹, config.cusumWarn,
   config.cusumAlarm, {str(cfg["cusum_triggers_hard_fallback"]).lower()}, {spec["rta_policy"]["dwell_steps_k"]}, {_rat(spec["rta_policy"]["hysteresis_margin_eta"])}, 0, .emergencyFeedReductionShutdown⟩
"""


def _checkpoint(trace, spec, name):
    summary = _summary(trace, spec["residual_monitor_config"])
    peaks = _four(summary["per_channel_max_abs_residuals"].values())
    last = trace[-1]
    s = last.sample
    first = next((f for f in trace if f.decision.latch_engaged), None)
    hit = "none" if first is None else f"some ({first.sample.step_index}, {name}Input)"
    indices = ", ".join("none" if summary[k] is None else f"some {summary[k]}" for k in
                        ("betting_warn_step", "betting_alarm_step", "cusum_warn_step", "cusum_alarm_step"))
    return (f"⟨{len(trace)}, {_four(s.components)}, {s.cusum}, {peaks}, "
            f"{s.consecutive_dropouts}, {hit}, .{last.decision.mode.lower()}, {indices}⟩")


def _generate(scenarios, banks):
    lines = [_HEADER, _config(scenarios[0][1], banks), _STEP]
    names = []
    for (scenario, spec, trace, theorem), name in zip(scenarios, ("heldout", "anormal", "synthetic")):
        fault = next((f for f in trace if f.decision.latch_engaged), None)
        if fault:
            s = fault.sample
            age = s.consecutive_dropouts*q(spec["sampling_and_timing"]["tau_min"])
            lines.append(f"""
def {name}Input : RTAInput :=
  ⟨⟨false, false, ⟨{s.residual or 0}, tolerance⟩, {s.consecutive_dropouts}, {age}, false,
     {s.wealth}, {s.cusum}⟩, false, false, 0, 0, false⟩""")
        previous = "initial"
        chunks = []
        for start in range(0, len(trace), 8):
            frames = trace[start:start+8]
            chunk = f"{name}Rows{start}"
            chunks.append(chunk)
            checkpoint = f"{name}After{start+len(frames)}"
            packets = ["none" if not f.banks else
                       f"some ⟨{_four(f.banks)}, {f.pressure}, {str(bool(f.stuck)).lower()}⟩" for f in frames]
            lines.append(f"\ndef {chunk} : List (Option Reading) := [\n  " + ",\n  ".join(packets) + "]")
            lines.append(f"def {checkpoint} : Replay :=\n  {_checkpoint(trace[:start+len(frames)], spec, name)}")
            lines.append(f"private theorem {chunk}Checked :\n  {chunk}.foldl advance {previous} = {checkpoint} := by decide +kernel")
            previous = checkpoint
        lines.append(f"\ndef {name}Trace : List (List (Option Reading)) :=\n  [" + ", ".join(chunks) + "]")
        lines.append(f"def {name}Result := {name}Trace.foldl (fun s xs => xs.foldl advance s) initial")
        lines.append(f"private theorem {name}Checked : {name}Result = {previous} := by")
        lines.append(f"  simp only [{name}Result, {name}Trace, List.foldl_cons, List.foldl_nil,\n    " +
                     ", ".join(k+"Checked" for k in chunks) + "]")
        names.append(theorem)
        peaks = _four(_summary(trace, spec["residual_monitor_config"])["per_channel_max_abs_residuals"].values())
        conclusion = (f"{name}Result.n = {len(trace)} ∧ {name}Result.peaks = {peaks} ∧\n"
                      f"    {name}Result.mode = .{trace[-1].decision.mode.lower()} ∧ ")
        if not fault:
            lines.append(f"\ntheorem {theorem} :\n    {conclusion}{name}Result.first = none := by\n"
                         f"  rw [{name}Checked]\n  decide +kernel")
            continue
        trigger = "layer1DiscrepancyBreach" if scenario == "FI-5C-1" else "dropoutOrStalenessExceeded"
        condition = (f"tolerance < {name}Input.observation.residual" if scenario == "FI-5C-1"
                     else f"policy.maxDrops < {name}Input.drops")
        lines.append(f"""
theorem {theorem} :
    {conclusion}
    {name}Result.first = some ({fault.sample.step_index}, {name}Input) ∧
    {condition} ∧ ¬ Warning policy {name}Input.toTelemetry ∧
    primaryTrigger policy {name}Input = some .{trigger} ∧
    Hard policy {name}Input{'' if scenario == 'FI-5C-1' else ' ∧ Latched syntheticInput'} := by
  rw [{name}Checked]""")
        if scenario == "FI-5C-1":
            names.append("anormalRunFallbackLatched")
            lines.append("""  decide +kernel

theorem anormalRunFallbackLatched : Latched anormalInput :=
  latch anormalRunLayer1BreachCertified.2.2.2.2.2.2.2""")
        else:
            lines.append("  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, latch (by decide +kernel)⟩ <;> decide +kernel")
    lines.extend("#print axioms " + name for name in names)
    lines.append("end FormalChemLab.M5.CertC\n")
    LEAN.write_text("\n".join(lines))
    return [NS + name for name in names]


def _scenarios(run_fault_injections):
    manifest, digest, train, test, windows = _load()
    scales, band, calibration = _calibrate(manifest, train)
    banks = manifest["sensor_residual_banks"]
    scenarios = []
    for scenario, rows, start, drops, theorem in (
            ("5C-heldout", train, 95, (), "heldoutNormalNoFallback"),
            ("FI-5C-1", test, 0, (), "anormalRunLayer1BreachCertified"),
            ("FI-5C-2", train, 95, DROP_STEPS, "syntheticMultiSensorFaultCertified")):
        if drops and not run_fault_injections:
            continue
        spec = _spec(manifest, digest, scenario, band)
        trace = _replay(spec, rows, start, scales, band, banks, drops)
        scenarios.append((scenario, spec, trace, theorem))
    return manifest, digest, windows, calibration, scenarios


def _lake(*args):
    env = dict(os.environ, PATH=str(Path.home() / ".elan/bin") + os.pathsep + os.environ["PATH"])
    return subprocess.run(["lake", *args], cwd=LEAN.parent, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def _verify(names):
    require(not re.search(r"\b(sorry|axiom|native_decide)\b", LEAN.read_text()), "unsafe Lean declaration")
    for args in (("build", LEAN.stem), ("env", "lean", LEAN.name)):
        result = _lake(*args)
        if result.returncode:
            raise RuntimeError(result.stdout)
    audited = {}
    for name, deps in re.findall(r"'([^']+)' depends on axioms:\s*\[([^\]]*)\]", result.stdout):
        values = [x.strip() for x in deps.split(",") if x.strip()]
        require(set(values) <= {"propext", "Classical.choice", "Quot.sound"}, f"unexpected axioms for {name}")
        audited[name] = values
    for name in re.findall(r"'([^']+)' does not depend on any axioms", result.stdout):
        audited[name] = []
    require(set(names) == set(audited), "incomplete theorem audit")
    return audited


def _tamper(run_lean):
    record = dict(id="FI-5C-3", category="lean_kernel_tamper", passed=False, verdict="not_run")
    if not run_lean:
        return record
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(shutil.copy(LEAN, directory))
        text = copy.read_text()
        target = "tolerance < anormalInput.observation.residual"
        require(text.count(target) == 1, "ambiguous tamper target")
        copy.write_text(text.replace(target, "144 < anormalInput.observation.residual"))
        result = _lake("env", "lean", str(copy))
        if result.returncode != 1 or "decide" not in result.stdout or "error" not in result.stdout:
            raise RuntimeError(f"unexpected tamper result {result.returncode}: {result.stdout}")
    return dict(record, passed=True, verdict="lean_kernel_rejection", exit_code=result.returncode,
                tampered_threshold=obj(144))


def _check_replays(manifest, windows, scenarios, bundle):
    normal, anomaly = bundle["certs"][:2]
    require(normal["verdict"] == "certified_nominal" and normal["steps_evaluated"] == 63
            and normal["mode_counts"]["Nominal"] == 63 and not normal["fallback_event_ids"]
            and normal["provenance_tier"] == "real_experimental_time_series", "held-out false fallback")
    events = bundle["fallback_events"]
    require(len(events) == len(scenarios) - 1, "unexpected fallback count")
    checks = []
    expectations = (
            ("real_data_detection", "real_experimental_time_series",
             LAYER1, 103, "rejected_assumption_violation"),
            ("synthetic_fault_injection", "synthetic_fault_over_real_data",
             DROPOUT, DROP_STEPS.start, "certified_fallback_latched"))
    for cert, event, expected in zip(bundle["certs"][1:], events, expectations[:len(events)], strict=True):
        category, tier, trigger, step, verdict = expected
        require(cert["fallback_event_ids"] == [event["event_id"]] and cert["verdict"] == verdict
                and cert["provenance_tier"] == event["provenance_tier"] == tier
                and cert["mode_counts"]["Fallback"] == cert["steps_evaluated"] - step
                and event["active_triggers"] == [trigger] and event["primary_trigger"] == trigger
                and event["step_index"] == step and event["fallback_action_commanded"] == ACTION,
                f"unexpected latch: {cert['scenario_id']}")
        checks.append(dict(id=cert["scenario_id"], category=category, passed=True, verdict=verdict,
                           **{k: event[k] for k in ("active_triggers", "primary_trigger", "provenance_tier",
                                                    "step_index", "fallback_action_commanded")}))
    cfg = manifest["residual_monitor_and_rta_config"]
    pin = cfg["verified_first_layer1_crossing_test_anormal"]
    trace = scenarios[1][2]
    f = trace[anomaly["first_fallback_step"]]
    a, b = manifest["dataset_provenance"]["row_and_column_counts"]["test_anormal_contiguous_runs_0idx"][0]
    begin, end = windows[0]
    require(a <= f.index <= b and begin <= f.time <= end and f.index == pin["row_index_0idx"]
            and f.time == pin["timestamp"] and BANKS[f.banks.index(max(f.banks))] == pin["dominant_bank"]
            and f.pressure < q(manifest["sensor_residual_banks"]["pressure_margin"]["hard_pressure_ceiling_mbar"])
            and f.sample.triggers == (LAYER1,), "first breach outside the recorded anomaly")
    checks[0].update(timestamp=f.time, csv_row=f.index, dominant_bank=pin["dominant_bank"],
                     csv_label_latency_s=seconds(f.time)-seconds(trace[a].time),
                     yaml_latency_s=seconds(f.time)-seconds(begin), evidence=events[0]["rational_evidence"])
    if len(events) == 1:
        return checks
    timing = manifest["sampling_and_timing"]
    burst = bundle["certs"][2]["monitor_summary"]["max_consecutive_dropouts_observed"]
    require(burst == len(DROP_STEPS) > timing["max_consecutive_dropouts"]
            and burst*q(timing["tau_min"]) > q(timing["max_age_min"])
            and all(not scenarios[0][2][i].decision.active_triggers for i in DROP_STEPS),
            "dropout did not exceed both limits on otherwise clean rows")
    checks[1].update(csv_rows=[scenarios[2][2][i].index for i in DROP_STEPS],
                     consecutive_dropouts=burst, max_age_observed_min=obj(burst*q(timing["tau_min"])))
    return checks


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def run_case_5c(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    manifest, digest, windows, calibration, scenarios = _scenarios(run_fault_injections)
    names = _generate(scenarios, manifest["sensor_residual_banks"])
    audited = _verify(names) if run_lean else {}
    bundle = dict(specs=[], certs=[], fallback_events=[])
    for scenario, spec, trace, theorem in scenarios:
        cert, events = _records(scenario, spec, trace, theorem, audited)
        bundle["specs"].append(spec)
        bundle["certs"].append(cert)
        bundle["fallback_events"].extend(events)
    contracts.validate_run_bundle(**bundle, audited_theorems=audited)
    checks = _check_replays(manifest, windows, scenarios, bundle)
    injections = checks + [_tamper(run_lean)] if run_fault_injections else []
    counts = dict(specs_validated=len(bundle["specs"]), certs_validated=len(bundle["certs"]),
                  fallback_events_validated=len(bundle["fallback_events"]),
                  lean_verified=sum(c["lean_status"] == "verified" for c in bundle["certs"]),
                  lean_theorems=len(audited), fault_injections_passed=sum(x["passed"] for x in injections))
    provenance = manifest["dataset_provenance"]
    bundle_path = "outputs/case_5c/contracts_5c.json"
    report = dict(benchmark_case="5C", control_domain="miniplant_multichannel_monitor", counts=counts,
                  source_manifest_sha256=digest, doi=provenance["doi"], license=provenance["license"],
                  downsampling=provenance["downsampling"], verified_files=provenance["extracted_files"],
                  csv_counts=provenance["row_and_column_counts"], yaml_windows=windows,
                  normal_duplicate_columns="Last A103/M103 pair at zero-based columns 72/73.",
                  calibration=calibration, holdout=manifest["chronological_holdout_split"],
                  contract_bundle=bundle_path, physical_units=manifest["physical_unit_provenance"],
                  monitor_config=scenarios[0][1]["residual_monitor_config"],
                  heldout_false_fallbacks=len(bundle["certs"][0]["fallback_event_ids"]),
                  comparison_scope="Continue monitoring recorded data after simulated fallback. "
                                   "Event times are minutes from replay start. CSV indices are zero-based.",
                  lean=dict(status="verified" if audited else "not_run",
                            scope="Exact normalized bank traces, detector recurrence, first trigger and latch. "
                                  "Python verifies the source CSVs, normalization, labels and sensor activity."),
                  watchdog_activity=scenarios[0][1]["assumed_runtime_parameters"],
                  scenarios=bundle["certs"], fallback_events=bundle["fallback_events"],
                  fault_injections=injections, lean_axioms=audited)
    _write(ROOT / bundle_path, bundle)
    _write(ROOT / "reports/m5_case5c_audit.json", report)
    return report


if __name__ == "__main__":
    started = perf_counter()
    result = run_case_5c()
    print(json.dumps(result["counts"], sort_keys=True))
    print(f"Case 5C completed in {perf_counter()-started:.3f} s")
