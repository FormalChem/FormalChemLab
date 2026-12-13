"""Case 5A. Simulated CSTR holds with exact sampled-data decisions and Lean replay."""

import csv
import json
import math
import os
import random
import re
import statistics
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise, product
from pathlib import Path
from time import perf_counter

from . import contracts_m5 as contracts
from . import dot_q, rat_to_obj as rat, to_rat as q
from .residual_monitor import MonitorSample, ResidualMonitor
from .rta_automaton import Decision, Mode, REJECTIONS, RTAAutomaton
from .safety_filter import KKTWitness
from m1_uncertainty.src import target_c_cstr as cstr
from m1_uncertainty.src.contracts import canonical_json_sha256

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "lean/GeneratedFilterCertA.lean"
NS = "FormalChemLab.M5.CertA."
THEOREMS = {
    "5A-01": "nominalHoldSafe", "5A-02": "adversarialFilterClipSafe",
    "5A-03": "regimeBFoulingRampFallback", "5A-04": "kineticsShiftLayer1Fallback",
    "5A-05a": "dropoutFaultFallback", "5A-05b": "stuckSensorFaultFallback",
    "5A-05c": "biasFaultFallback", "5A-06": "delayFarkasInfeasibleFallback",
    "5A-07": "twoInputWeightedKktCertified",
}
LYAPUNOV = "regimeBLyapunovSylvesterCertified"
SENSOR = "T_reactor_K"
BARRIER = "thermal_runaway_365K"
SEED = 354  # Selected to exercise the manifest's simultaneous warning and alarm schedule.
SHIFT = Fraction(13, 10)
BIAS = Fraction(1)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _rtd(anchor):
    raw = (ROOT / "data" / anchor["extracted_slice_path"]).read_bytes()
    digest = sha256(raw).hexdigest()
    require(digest == anchor["extracted_slice_sha256"], "RTD digest mismatch")
    values = []
    for k, row in enumerate(csv.DictReader(raw.decode().splitlines())):
        require(q(row["time_s"]) == k * q(anchor["sampling_period_s"])
                and all(math.isfinite(float(v)) for v in row.values()), "invalid RTD row")
        values.append(q(row["reactor_temp_Tr_C"]))
    require(len(values) == anchor["valid_rows"] == 3131, "RTD length mismatch")
    diff = [y - x for x, y in pairwise(values)]
    rms = math.sqrt(statistics.mean(x*x for x in diff) / 2)
    sigma = statistics.stdev(diff) / math.sqrt(2)
    bound = q(anchor["grounded_sensor_bound_K"])
    require(q(str(round(rms, 6))) == q(anchor["measured_sigma_Tr_rms_K"])
            and q(str(round(sigma, 6))) == q(anchor["measured_sigma_Tr_stdev_K"])
            and bound == cstr.SENSOR, "RTD noise scale mismatch")
    return dict(anchor, observed_sha256=digest, rows_read=len(values),
                first_difference_rms_over_sqrt2_K=rms, sample_stdev_over_sqrt2_K=sigma,
                measured_bound_to_rms_ratio=float(bound)/rms)


def _upstream(manifest):
    m1, m4 = (manifest[k] for k in ("linked_m1_audit_ref", "linked_m4_contract_ref"))
    repo = ROOT.parents[1]
    source = json.loads((repo / m1["audit_path"]).read_bytes())["single_hold"]["contracts"]
    audit = json.loads((repo / m4["audit_path"]).read_bytes())["lean_axioms"]
    path = repo / m4["contract_path"]
    if path.exists():
        upstream = json.loads(path.read_bytes())
    else:
        # The M4 bundle is ignored by Git. Rebuild only the canonical record in memory.
        from m4_protocol_as_proof.src import case_4c_reactor_ag_handoff as case4
        metadata, digest, data, records = case4._load()
        trial = case4._compile(data["primary"], records)
        upstream, _ = case4._bundle([trial], audit, digest, metadata, source["mechanism_ref"])

    def selected(collection, key, value):
        record, = [r for r in upstream[collection] if r[key] == value]
        return [record]

    ag = selected("ag_contracts", "contract_id", m4["ag_contract_id"])
    require(canonical_json_sha256(ag[0]) == m4["contract_canonical_sha256"], "M4 handoff mismatch")
    return dict(mechanism_refs=[source["mechanism_ref"]],
                discrepancy_certs=[source["model_discrepancy_cert"]], ag_contracts=ag,
                m4_specs=selected("specs", "spec_id", m4["spec_id"]),
                m4_certs=selected("certs", "cert_id", m4["cert_id"])), audit


def _spec(sid, manifest, digest):
    a, b = manifest["regime_a_transient_hold"], manifest["regime_b_stable_equilibrium"]
    m1, m4 = manifest["linked_m1_audit_ref"], manifest["linked_m4_contract_ref"]
    config = manifest["residual_monitor_and_rta_defaults"].copy()
    policy = config.pop("rta_policy")
    stable = sid in b["scenarios"]
    layer = b["iss_lyapunov_certificate"] if stable else a["layer1_open_loop_gronwall"]
    config.update({k: v for k, v in layer.items() if k.startswith("layer1_")})
    timing = dict(tau_min=rat(cstr.TAU), max_age_min=rat(cstr.TAU), time_unit="min",
                  max_consecutive_dropouts=0, delay_max_min=rat(0), tau_eff_max_min=rat(cstr.TAU))
    cbf = (b["cbf_parameters_1d"] if stable else a["cbf_parameters"]).copy()
    channels = [b["input_channel_1d"] if stable else a["input_channel"]]
    assumptions = []

    def assume(key, value, unit, basis):
        assumptions.append(dict(parameter=key, value=value, unit=unit, basis=basis))

    box = (b if stable else a)["domain_box"]
    for end in ("lo", "hi"):
        assume("c_a_" + end, box["c_a_mol_per_L"][end], "mol/L", "Regime B" if stable else "M1 single hold")
    if stable:
        eq = b["equilibrium"]
        assume("T_eq", eq["T_eq_K"], "K", "Regime B equilibrium")
        assume("c_a_eq", eq["c_a_eq_mol_per_L"], "mol/L", "Regime B equilibrium")
        assume("T_box", "[318,336]", "K", "Regime B interval constants, independent of M1")
    if sid in ("5A-01", "5A-03"):
        assume("noise_seed", rat(SEED), "integer", "Pinned bounded synthetic RTD noise realization")
    if sid == "5A-04":
        assume("A0_multiplier", rat(SHIFT), "ratio", "Kinetics fault during hold ending at sample 2")
    if sid == "5A-05c":
        assume("bias", rat(BIAS), "K", "Injected at sample 2")
    if sid == "5A-06":
        delay = a["scenario_5a_06_delay_farkas"]
        timing.update({k: delay[k] for k in timing if k != "time_unit"})
        cbf.update(d_x_eff=delay["d_x_eff_K"], nominal_residual_loss_tau_eff_max=
                   delay["nominal_residual_loss_tau_eff_max_K_per_min"])
        assume("pre_hold_u_prev", delay["pre_hold_input_u_prev_K"], "K", "M1 certified initial hold")
    if sid == "5A-07":
        multi = b["scenario_5a_07_2d_tc_feed"]
        channels = multi["input_channels"]
        iv = multi["interval_constants_2d"]
        cbf.update(delta_cert=iv["delta_2d_K_per_min"], d_x_eff=iv["d_x_eff_2d_K"],
                   field_lipschitz_Lf=iv["field_lipschitz_Lf_2d_per_min"],
                   lipschitz_Lx=iv["lipschitz_Lx_2d_per_min"],
                   nominal_residual_loss_tau_eff_max=iv["nominal_residual_loss_2d_K_per_min"],
                   gamma=iv["gamma_per_min"], degraded_margin_eta=iv["degraded_margin_eta"],
                   issf_delta_excess_max=iv["issf_delta_excess_max"], cbf_residual_ref=None)
        assume("reactor_volume", multi["reactor_volume_L"], "L", "Regime B two-input balance")
        assume("filter_only", True, "flag", "Single KKT point outside the equilibrium ISS sub-box")
    # The standalone mechanism has no graph digest. Its identifier is linked via the M1 record.
    return dict(schema=contracts.SPEC, spec_id=sid + "-spec", benchmark_case="5A",
                filter_domain=manifest["filter_domain"], source_manifest_sha256=digest,
                source_format=("m4_ag_contract_handoff" if sid in ("5A-01", "5A-07")
                               else "synthetic_fault_injection"),
                ag_contract_id=m4["ag_contract_id"], discrepancy_cert_id=m1["discrepancy_cert_id"],
                linked_m4_contract_ref=dict(ag_contract_id=m4["ag_contract_id"],
                    contract_path=m4["contract_path"], contract_sha256=m4["contract_canonical_sha256"]),
                linked_m1_audit_ref={k: m1[k] for k in ("discrepancy_cert_id", "audit_path", "audit_sha256")},
                mechanism_ref_id=None, graph_sha256=None, input_dimension=len(channels),
                input_channels=channels, sampling_and_timing=timing, cbf_parameters=cbf,
                residual_monitor_config=config, rta_policy=policy, assumed_runtime_parameters=assumptions)


def _check_model(manifest):
    """Bind M1's implementation to the local constants and verify the ISS sub-box."""
    model = manifest["exothermic_cstr_model"]["nominal_parameters"]
    for name, field in zip(("D", "c_in", "T_in", "A0", "Ea_over_R", "H_coeff", "U_cool"),
                           ("D_per_min", "c_in_mol_per_L", "T_in_K", "A0_per_min", "Ea_over_R_K",
                            "H_coeff_K_L_per_mol", "U_cool_per_min"), strict=True):
        require(q(model[field]) == cstr.NOM[name], f"nominal parameter mismatch: {name}")
    a, b = manifest["regime_a_transient_hold"], manifest["regime_b_stable_equilibrium"]

    def interval(box):
        return cstr.I(q(box["lo"]), q(box["hi"]))

    axes = ("c_a_mol_per_L", "T_K")
    require(tuple(interval(a["domain_box"][axis]) for axis in axes) == cstr.LOCAL[:2], "M1 domain")
    iss, eq = b["iss_lyapunov_certificate"], b["equilibrium"]
    sub = [interval(iss["contraction_sub_box"][axis]) for axis in axes]
    for axis, small, center, radius in zip(axes, sub, ("c_a_eq_mol_per_L", "T_eq_K"),
                                           ("d_iss_c_mol_per_L", "d_iss_T_K"), strict=True):
        large = interval(b["domain_box"][axis])
        x, r = q(eq[center]), q(iss[radius])
        require(large.lo < small.lo < x-r < x+r < small.hi < large.hi, "ISS ellipsoid containment")
    jac = cstr.jacobian_rows(*sub)
    bounds = iss["jacobian_interval_bounds"]
    k, r = (interval(bounds[key]) for key in ("k_per_min", "r_H_c_dk_per_min"))
    require(k.contains(jac[1][0]) and r.contains(-jac[0][1]), "Jacobian enclosure mismatch")
    corners = [(q(w["k"]), q(w["r"])) for w in iss["corner_sylvester_witnesses"]]
    require(sorted(corners) == list(product((k.lo, k.hi), (r.lo, r.hi))), "Jacobian corners")
    require([[q(x) for x in row] for row in iss["lyapunov_matrix_P"]] == [[1, 2], [2, 20]]
            and q(iss["decay_rate_lambda_per_min"]) == q("3/5") and q(iss["disturbance_gain_beta"]) == 5,
            "ISS matrix or rate mismatch")


def _advance(state, jacket, *, kinetics=1, cooling=1):
    params = tuple(map(float, (cstr.A*kinetics, cstr.E, cstr.H, cstr.U*cooling)))
    for _ in range(20):
        state = cstr.rk4_step(state, float(cstr.TAU/20), float(jacket), params)
    return state


def _barrier(c, t, spec):
    """Lower-enclose the reference CBF before forming an exact affine half-space."""
    cbf = spec["cbf_parameters"]
    a, ref = [-cstr.U], [q(cbf["tc_ref"])]
    if spec["input_dimension"] == 2:
        volume = q(next(x["value"] for x in spec["assumed_runtime_parameters"]
                        if x["parameter"] == "reactor_volume"))
        a.append((t - cstr.TIN) / volume)
        ref.append(cstr.D * volume)
    residual = cstr.residual(cstr.POINT(c), cstr.POINT(t), cstr.POINT(ref[0]), cstr.parameters(0))
    lower = -cstr.upper(-residual.lo)
    return a, dot_q(a, ref) - lower


@dataclass
class Step:
    k: int
    decision: Decision
    monitor: MonitorSample | None = None
    concentration: Fraction | None = None
    temperature: Fraction | None = None
    reading: Fraction | None = None
    prediction: Fraction | None = None
    nominal: tuple = ()
    a: tuple = ()
    robust: Fraction | None = None
    cooling_fraction: Fraction | None = None
    held_jacket: Fraction | None = None
    counterfactual: bool = False


def _simulate(sid, spec, manifest):
    a, b = manifest["regime_a_transient_hold"], manifest["regime_b_stable_equilibrium"]
    monitor, rta = ResidualMonitor(spec), RTAAutomaton(spec)
    cfg = spec["cbf_parameters"]
    stable = sid in b["scenarios"]
    eq = b["equilibrium"]
    if sid == "5A-07":
        multi = b["scenario_5a_07_2d_tc_feed"]
        point = multi["reference_kkt_test_point"]
        c, t = q(point["c_a_mol_per_L"]), q(point["T_K"])
        nominal = tuple(map(q, point["u_nom"]))
        coeff, rhs = _barrier(c, t, spec)
        require(rta.margin == q(multi["interval_constants_2d"]["M_total_2d_K_per_min"]), "2D budget")
        decision = rta.step(nominal, coeff, b_nom=rhs, state_value=t, barrier_id=BARRIER)
        return [Step(0, decision, concentration=c, temperature=t, nominal=nominal,
                     a=tuple(coeff), robust=rhs+rta.margin)]

    ramp = b["scenario_5a_03_ua_degradation_ramp"]
    schedule = a["layer1_open_loop_gronwall"]["step_schedule"]
    steps = ramp["steps"] if stable else len(schedule)
    initial = ((q(eq["c_a_eq_mol_per_L"]), q(eq["T_eq_K"])) if stable else
               (q(a["initial_state"]["c_a_mol_per_L"]), q(a["initial_state"]["T_K"])))
    plant = predictor = tuple(map(float, initial))
    box = (b if stable else a)["domain_box"]
    lo, hi = (q(box["c_a_mol_per_L"][end]) for end in ("lo", "hi"))
    previous = q(a["pre_hold_input_u_prev_K"])
    if sid == "5A-06":
        delay = a["scenario_5a_06_delay_farkas"]
        require(rta.margin == q(delay["M_total_2tau_K_per_min"])
                and previous == q(delay["pre_hold_input_u_prev_K"])
                and q(delay["nominal_residual_loss_picard_3sub_K_per_min"])
                <= q(cfg["nominal_residual_loss_tau_eff_max"]), "delay budget")
    elif not stable:
        require(q(cfg["cbf_residual_ref"]) - rta.margin == q(cfg["held_margin"]) > 0, "M1 margin")
    rng = random.Random(SEED)
    sigma = float(q(manifest["real_plant_rtd_noise_anchor"]["measured_sigma_Tr_rms_K"]))
    trace = []
    for k in range(steps):
        shadow = rta.latched
        if shadow and not stable:
            trace.append(Step(k, rta.step()))
            continue
        c, t = (q(str(round(x, 10))) for x in plant)
        pred = initial[1] if stable else q(str(round(predictor[1], 10)))
        reading = t
        if sid in ("5A-01", "5A-03"):
            bound = q(cfg["sensor_bound"])
            noise = max(-bound, min(bound, q(str(round(rng.gauss(0, sigma), 6)))))
            reading = round(t, 6) + noise
        if sid == "5A-05b":
            reading = initial[1]
        if sid == "5A-05c" and k == 2:
            reading += BIAS
        if sid == "5A-05a" and k == 2:
            sample = monitor.step(dropped=True)
            trace.append(Step(k, rta.step(monitor=sample), sample, c, t, prediction=pred))
            continue
        sample = monitor.step(readings={SENSOR: reading}, measurement=reading, prediction=pred,
                              discretization_error=0 if stable else schedule[k]["eps_disc_K"])
        if not stable:
            require(cstr.upper(sample.bound) == q(schedule[k]["delta1_k_K"]), "Gronwall schedule")
        nominal = (q(370) if sid == "5A-02" and k < 3 else q(cfg["tc_ref"]),)
        cooling = 1 - q(ramp["u_cool_linear_decay_end_fraction"])*k/(steps-1) if stable else q(1)
        # A hard telemetry failure preempts projection. After shutdown the ramp continues
        # only as a counterfactual detector replay, with no control issued by the RTA.
        if shadow or "layer1_discrepancy_breach" in sample.triggers or sample.stuck_channels:
            decision = rta.step(monitor=sample, state_value=reading, domain_box_exit=not lo <= c <= hi)
            row = Step(k, decision, sample, c, t, reading, pred, counterfactual=shadow)
        else:
            coeff, rhs = _barrier(c, reading, spec)
            decision = rta.step(nominal, coeff, b_nom=rhs, monitor=sample, state_value=reading,
                                domain_box_exit=not lo <= c <= hi, barrier_id=BARRIER)
            row = Step(k, decision, sample, c, t, reading, pred, nominal, tuple(coeff), rhs+rta.margin)
        row.cooling_fraction = cooling
        trace.append(row)
        if rta.latched and not stable:
            continue
        jacket = previous if sid == "5A-06" else (decision.u_applied or nominal)[0]
        if not rta.latched:
            row.held_jacket = jacket
            previous = decision.u_applied[0]
        plant = _advance(plant, jacket, kinetics=SHIFT if sid == "5A-04" and k == 1 else 1,
                         cooling=cooling)
        if not stable:
            predictor = _advance(predictor, jacket)
    return trace


def _num(x):
    return f"({q(x)})"


def _vec(xs):
    return "![" + ", ".join(map(_num, xs)) + "]"


_HEADER = """module
public import SafetyFilterFoundations
import all SafetyFilterFoundations
import all Batteries.Data.Except

open FormalChemLab.M5
attribute [local semireducible] Rat.add Rat.mul Rat.inv Rat.sub

namespace FormalChemLab.M5.CertA
@[expose] public section
set_option maxHeartbeats 2000000
set_option maxRecDepth 4096

def policy (reserve : Rat) : Policy :=
  ⟨0, 1/50, 20, 100, 2, 5, false, 2, 1/5, reserve, .emergencyShutdown⟩

def normal : State := ⟨.nominal, 0⟩
def policyA := policy (1/2)
def policyB := policy 2

def telemetry (e limit wealth cusum : Rat) (drops : Nat := 0) (stuck : Bool := false) :
    Telemetry := ⟨false, false, ⟨e, limit⟩, drops, drops / (50 : Rat), stuck, wealth, cusum⟩

def requestA (b nom : Rat) : ScalarRequest := ⟨-500/239, b, 579/2, 581/2, nom⟩
def requestB (b : Rat) : ScalarRequest := ⟨-500/239, b, 599/2, 601/2, 300⟩

def safeHold (p : Policy) (s : State) (t : Telemetry) (r : ScalarRequest)
    (u : Rat) (next : State) (trigger : Option Trigger) : Prop :=
  stepRTA p s (case5AInput p s t r) = ⟨next, .applyInput u, trigger⟩ ∧
  satHalfSpace1D r.a (activeBound p s t r) r.lo r.hi r.nom = .ok u ∧
  ∀ H : ThermalHold, InDomain H →
    HoldEvidence H r.a (activeBound p s t r) r.lo r.hi u →
    ∀ x ∈ H.window, H.dx x ≤ H.budget.dx ∧ 0 ≤ 365 - H.temp x

private theorem holdProof {p : Policy} {s : State} {t : Telemetry} {r : ScalarRequest}
    {u : Rat} {next : State} {trigger : Option Trigger}
    (step : stepRTA p s (case5AInput p s t r) = ⟨next, .applyInput u, trigger⟩)
    (sat : satHalfSpace1D r.a (activeBound p s t r) r.lo r.hi r.nom = .ok u) :
    safeHold p s t r u next trigger := by
  refine ⟨step, sat, fun H dom ev x hx => ?_⟩
  have h := single_step_tube_and_barrier_sound sat dom ev x hx
  exact ⟨h.1, h.2.1⟩

def shutdown (p : Policy) (s : State) (i : RTAInput) (cause : Trigger) : Prop :=
  let o := stepRTA p s i
  o.primary = some cause ∧ o.action = .shutdown .emergencyShutdown ∧
  o.next.mode = .fallback ∧ ∀ xs, (runRTA p o.next xs).latched = true

private theorem shutdownProof {p : Policy} {s : State} {i : RTAInput} {cause : Trigger}
    (hard : Hard p i) (reason : primaryTrigger p i = some cause)
    (action : p.fallbackAction = .emergencyShutdown) : shutdown p s i cause := by
  obtain ⟨h, _, a, r, _⟩ := infeasibility_or_breach_implies_fallback s hard
  exact ⟨r.trans reason, by rw [a, action], h, fun xs => (fallback_is_absorbing_latch p h xs).2.1⟩

def faultInput (t : Telemetry) : RTAInput := ⟨t, false, false, 0, 0, false⟩

def P : Lyapunov2 := ⟨1, 2, 20⟩

-- Q = -(J' P + P J + 2 * rate * P) in the scaled concentration coordinates.
def corner (k r minor determinant : Rat) : Bool :=
  let a := -1 - k
  let b := -r
  let c := k
  let d := r - 1 - 500/239
  let rate : Rat := 3/5
  let x := -2 * (P.p*a + P.q*c + rate*P.p)
  let y := -(P.p*b + P.q*d + P.q*a + P.r*c + 2*rate*P.q)
  let z := -2 * (P.q*b + P.r*d + rate*P.r)
  decide (x = minor ∧ x*z-y*y = determinant ∧ 0 < minor ∧ 0 < determinant)

def betting : Betting 5 := ⟨1000000, 1/20, ![1, 2, 4, 8, 12], fun _ => 1/5⟩

structure Ledger where
  components : Fin 5 → Rat
  cusum : Rat

def replay (old new : Ledger) (t : Telemetry) : Bool :=
  let o := t.observation
  decide (|o.residual| < o.tolerance ∧
    (∀ j, betting.update old.components (score (1/10) o) j = new.components j) ∧
    betting.mix new.components = t.wealth ∧
    cusumStep (1/5) old.cusum o.residual = new.cusum ∧ new.cusum = t.cusum)
"""


def _theorem(name, items):
    statements, proofs = zip(*items)
    proof = proofs[0] if len(items) == 1 else "⟨" + ",\n    ".join(proofs) + "⟩"
    return f"theorem {name} :\n    " + " ∧\n    ".join(f"({stmt})" for stmt in statements) + " := by\n  exact " + proof


def _lyapunov(iss):
    items = [("0 < P.p ∧ 0 < P.det ∧ P.det = 16", "by decide")]
    for witness in iss["corner_sylvester_witnesses"]:
        args = " ".join(_num(witness[key]) for key in ("k", "r", "Q_00", "det_Q"))
        items.append((f"corner {args} = true", "by decide"))
    radius, bound, delta = map(_num, (iss["ellipsoid_radius_R"], iss["d_iss_T_K"],
                                     iss["delta_eq_total_K_per_min"]))
    items += [("P.p + 2*P.q + P.r = 5^2 ∧ P.p / P.det = (1/4)^2 ∧ P.r / P.det ≤ (9/8)^2", "by decide"),
              (f"({radius} * (9/8) / {_num(cstr.H)} : Rat) = {_num(iss['d_iss_c_mol_per_L'])}", "by decide"),
              (f"(5 / (3/5) * {delta} : Rat) = {radius}", "by decide"),
              (f"({radius} / 4 + 3/10 : Rat) = {_num(iss['delta1_iss_K'])}", "by decide"),
              (f"({radius} / 4 : Rat) = {bound}", "by decide"),
              ("(336 + 2/2 : Rat) ≤ 365", "by decide")]
    return _theorem(LYAPUNOV, items)


def _scalar_lean(sid, rows, spec):
    defs, items = [], []
    ramp = sid == "5A-03"
    policy = "policyB" if ramp else "policyA"
    tag = "case" + sid[3:] + "_"
    state, count = "normal", 0
    if ramp:
        defs.append("def initialLedger : Ledger := ⟨fun _ => 1, 0⟩")
        old = "initialLedger"
        items.append(("0 < P.p ∧ 0 < P.det ∧ P.det = 16", LYAPUNOV + ".1"))
    for row in rows:
        m, d = row.monitor, row.decision
        if m is None:
            break
        prefix = tag + str(row.k)
        t, req = prefix + "T", prefix + "Q"
        e = m.residual or 0
        tol = (m.bound if ramp else cstr.upper(m.bound)) if m.bound else 0
        stuck = str(bool(m.stuck_channels)).lower()
        defs.append(f"def {t} := telemetry {_num(e)} {_num(tol)} {_num(m.wealth)} "
                    f"{_num(m.cusum)} {m.consecutive_dropouts} {stuck}")
        if ramp:
            ledger = prefix + "L"
            defs.append(f"def {ledger} : Ledger := ⟨{_vec(m.components)}, {_num(m.cusum)}⟩")
            items.append((f"replay {old} {ledger} {t} = true", "by decide"))
            old = ledger
            if row.counterfactual:
                continue
        inp = f"(faultInput {t})"
        if row.robust is not None:
            request = "requestB " + _num(row.robust) if ramp else (
                f"requestA {_num(row.robust)} {_num(row.nominal[0])}")
            defs.append(f"def {req} := {request}")
            inp = f"(case5AInput {policy} {state} {t} {req})"
        if d.latch_engaged:
            cause = "".join(w.title() for w in d.primary_trigger.split("_"))
            cause = cause[0].lower() + cause[1:]
            items.append((f"shutdown {policy} {state} {inp} .{cause}",
                          "shutdownProof (by decide) (by decide) rfl"))
            if ramp:
                items.append((f"100 ≤ {t}.wealth ∧ 2 ≤ {t}.cusum ∧ {t}.cusum < 5", "by decide"))
            elif sid in ("5A-04", "5A-05c"):
                tube = tol - cstr.SENSOR
                meas, pred = map(_num, (row.reading, row.prediction))
                items.append((f"(∀ truth : ℝ, ¬ (|truth - {pred}| ≤ {_num(tube)} ∧ "
                              f"|{meas} - truth| ≤ 3/10))",
                              "fun truth => layer1_discrepancy_breach_refutes_model (by norm_num) truth"))
            elif sid == "5A-05b":
                readings = [_num(r.reading) for r in rows[:3]]
                items.append((f"({readings[0]} : Rat) = {readings[1]} ∧ "
                              f"({readings[1]} : Rat) = {readings[2]} ∧ {t}.stuck = true", "by decide"))
            elif sid == "5A-06":
                w = d.witness
                defs.append(f"def delayDeficit : Rat := {_num(w['deficit'])}")
                defs.append(f"def delayPhi : Rat := phiMax ![{req}.a] ![{req}.lo] ![{req}.hi]")
                cbf = spec["cbf_parameters"]
                pre = _num(rows[0].held_jacket)
                lx, dx, dx_eff, loss, extended, delta, ref, held = (
                    _num(cbf[key]) for key in ("lipschitz_Lx", "d_x_m1", "d_x_eff",
                    "nominal_residual_loss_m1", "nominal_residual_loss_tau_eff_max",
                    "delta_cert", "cbf_residual_ref", "held_margin"))
                defs.append(f"def delayMargin : Rat := {lx}*{dx_eff} + 500/239/2 + {extended} + {delta}")
                items += [
                    (f"({ref} - ({lx}*{dx} + 500/239/2 + {loss} + {delta}) : Rat) = {held} ∧ "
                     f"(0 : Rat) < {held} ∧ case06_0Q.robust = case06_0Q.a * {pre} - {ref} + delayMargin",
                     "by decide"),
                    ("(∀ t : ℝ, 0 ≤ t → t ≤ 1/25 → t ∈ Set.Icc (0 : ℝ) (1/50) ∨ "
                     "t ∈ Set.Icc (1/50 : ℝ) (1/50 + 1/50))",
                     "by intro t h h'; rcases le_total t (1/50) with h₁ | h₁; "
                     "exact Or.inl ⟨h, h₁⟩; exact Or.inr ⟨h₁, by linarith⟩"),
                    ("(290 : Rat) ∈ Set.Icc (579/2) (581/2) ∧ (1/50 + 1/50 : Rat) = 1/25",
                     "by norm_num"),
                    (f"delayPhi = {_num(w['phi_max'])} ∧ {req}.robust - delayPhi = delayDeficit ∧ "
                     "0 < delayDeficit", "by decide"),
                    (f"(¬ ∃ u : Fin 1 → Rat, (∀ j, ![{req}.lo] j ≤ u j ∧ u j ≤ ![{req}.hi] j) ∧ "
                     f"{req}.robust ≤ dot ![{req}.a] u)",
                     "(satHalfSpace_infeasible_iff (by decide)).mp (by decide)")]
            continue
        trigger = {None: "none", "layer2_drift_warning": "(some .layer2DriftWarning)",
                   "cbf_filter_intervention": "(some .cbfFilterIntervention)"}[d.primary_trigger]
        # Lean counts all clean steps. Python reports dwell only during recovery.
        count = count + 1 if not d.active_triggers and dot_q(row.a, row.nominal)-row.robust >= q("1/5") else 0
        nxt = f"⟨.{d.mode.lower()}, {count}⟩"
        items.append((f"safeHold {policy} {state} {t} {req} {_num(d.u_applied[0])} {nxt} {trigger}",
                      "holdProof (by decide) (by decide)"))
        if d.mode == Mode.Degraded:
            items.append((f"20 ≤ {t}.wealth ∧ {t}.wealth < 100 ∧ "
                          f"activeBound {policy} {state} {t} {req} = {req}.robust + 2", "by decide"))
        state = nxt
    return "\n".join(defs) + "\n\n" + _theorem(THEOREMS[sid], items)


def _kkt_lean(row, spec):
    w = row.decision.witness
    defs = []
    for name, xs in (("a", row.a), ("nom", row.nominal), ("u", w.u_star),
                     ("weights", w.qp_weights), ("ml", w.mu_lo), ("mh", w.mu_hi),
                     ("lo", [ch["certified_u_min"] for ch in spec["input_channels"]]),
                     ("hi", [ch["certified_u_max"] for ch in spec["input_channels"]])):
        defs.append(f"def {name} : Fin 2 → Rat := {_vec(xs)}")
    defs.extend([f"def rhs : Rat := {_num(row.robust)}", f"def multiplier : Rat := {_num(w.lam)}"])
    return "\n".join(defs) + """

theorem twoInputWeightedKktCertified :
    checkWeightedBoxQPKKT a lo hi weights nom u ml mh rhs multiplier = true ∧
    ((∀ i, lo i ≤ u i ∧ u i ≤ hi i) ∧ rhs ≤ dot a u) ∧
    ∀ v : Fin 2 → Rat, (∀ i, lo i ≤ v i ∧ v i ≤ hi i) → rhs ≤ dot a v →
      cost weights nom u ≤ cost weights nom v ∧ (v ≠ u → cost weights nom u < cost weights nom v) := by
  have check : checkWeightedBoxQPKKT a lo hi weights nom u ml mh rhs multiplier = true := by decide
  exact ⟨check, boxQP_kkt_optimality_sound check⟩"""


def _generate(manifest, specs, traces):
    iss = manifest["regime_b_stable_equilibrium"]["iss_lyapunov_certificate"]
    pieces = [_HEADER, _lyapunov(iss)]
    for sid, rows in traces.items():
        pieces.append(_kkt_lean(rows[0], specs[sid]) if sid == "5A-07" else _scalar_lean(sid, rows, specs[sid]))
    pieces.append("end\nend FormalChemLab.M5.CertA")
    names = [NS + name for name in [LYAPUNOV, *THEOREMS.values()]]
    pieces.append("\n".join("#print axioms " + name for name in names))
    LEAN.write_text("\n\n".join(pieces) + "\n")
    return names


def _monitor_summary(samples, config):
    def crossing(field, level):
        return next((m.step_index for m in samples if getattr(m, field) >= level), None)

    maximum = max((abs(m.residual) for m in samples if m.residual is not None), default=q(0))
    return dict(max_abs_residual=maximum, per_channel_max_abs_residuals={SENSOR: maximum} if samples else {},
                layer1_breach_count=sum("layer1_discrepancy_breach" in m.triggers for m in samples),
                max_betting_wealth=max((m.wealth for m in samples), default=q(0)),
                betting_warn_step=crossing("wealth", 1/q(config["betting_alpha_warn"])),
                betting_alarm_step=crossing("wealth", 1/q(config["betting_alpha_alarm"])),
                max_cusum_stat=max((m.cusum for m in samples), default=q(0)),
                cusum_warn_step=crossing("cusum", q(config["cusum_h_warn"])),
                cusum_alarm_step=crossing("cusum", q(config["cusum_h_alarm"])),
                max_consecutive_dropouts_observed=max((m.consecutive_dropouts for m in samples), default=0),
                stuck_sensor_faults_count=sum(bool(m.stuck_channels) for m in samples))


def _event(spec, cert_id, row):
    d, m = row.decision, row.monitor
    timing = spec["sampling_and_timing"]
    evidence = dict(c_a_mol_per_L=row.concentration, T_K=row.temperature,
                    wealth=m.wealth, cusum=m.cusum, consecutive_dropouts=q(m.consecutive_dropouts))
    symbols = dict(stuck_channels=m.stuck_channels)
    if m.residual is not None:
        evidence.update(measurement=row.reading, prediction=row.prediction,
                        residual=m.residual, layer1_bound=m.bound)
    if isinstance(d.witness, dict):
        symbols["barrier_id"] = d.witness["barrier_id"]
        evidence.update({k: d.witness[k] for k in ("phi_max", "b_rob", "deficit")})
    return dict(schema=contracts.EVENT, event_id=cert_id + "-event", cert_id=cert_id,
                spec_id=spec["spec_id"], ag_contract_id=spec["ag_contract_id"],
                discrepancy_cert_id=spec["discrepancy_cert_id"], provenance_tier=contracts.provenance_for(spec),
                step_index=row.k, timestamp=row.k*q(timing["tau_min"]), time_unit=timing["time_unit"],
                previous_mode=d.previous_mode, new_mode=d.mode, active_triggers=d.active_triggers,
                primary_trigger=d.primary_trigger, latch_engaged=d.latch_engaged,
                fallback_action_commanded=d.fallback_action, recalibration_required=True,
                rational_evidence=evidence, symbolic_evidence=symbols, summary=d.primary_trigger)


def _records(sid, spec, rows, audited):
    modes = [r.decision.mode for r in rows]
    margins, events, farkas, kkt = [], [], [], []
    controls = spec["input_channels"]
    cert_id = sid + "-cert"
    dwell = spec["rta_policy"]["dwell_steps_k"]
    for row in rows:
        d = row.decision
        if d.latch_engaged:
            events.append(_event(spec, cert_id, row))
        if events:
            require(d.mode == Mode.Fallback and d.fallback_action == "emergency_shutdown"
                    and d.u_applied is None, f"{sid} latch broken")
        if d.mode == Mode.Nominal and d.previous_mode != Mode.Nominal:
            clean = rows[row.k+1-dwell:row.k+1]
            require(len(clean) == dwell and all(not r.decision.active_triggers and
                    dot_q(r.a, r.nominal)-r.robust >= q(spec["rta_policy"]["hysteresis_margin_eta"])
                    for r in clean), f"{sid} dwell broken")
        if d.u_applied:
            require(all(q(ch["certified_u_min"]) <= u <= q(ch["certified_u_max"])
                        for ch, u in zip(controls, d.u_applied, strict=True)), f"{sid} input box")
            margins.append(dot_q(row.a, d.u_applied) - d.b_active)
            require(margins[-1] >= 0, f"{sid} negative CBF slack")
        w = d.witness
        if isinstance(w, KKTWitness):
            kkt.append(dict(step_index=row.k, u_nom=row.nominal, a_vec=row.a, b_rob=d.b_active,
                            lambda_star=w.lam, u_star=w.u_star, mu_lo=w.mu_lo, mu_hi=w.mu_hi,
                            qp_weights=w.qp_weights))
        elif w is not None:
            farkas.append(dict(step_index=row.k, **w))
    require(len(events) <= 1, f"{sid} duplicate latch")
    event = events[0] if events else {}
    trigger = event.get("primary_trigger")
    if events:
        verdict = "rejected_assumption_violation" if trigger in REJECTIONS else "certified_fallback_latched"
    else:
        verdict = "certified_filtered" if Mode.Filtered in modes else "certified_nominal"
    summary = dict(interventions_count=sum("cbf_filter_intervention" in r.decision.active_triggers for r in rows),
                   infeasible_count=len(farkas), box_violation_count=0, min_cbf_margin_observed=min(margins),
                   kkt_witness_sample=kkt[0] if kkt else None, first_farkas_witness=farkas[0] if farkas else None)
    samples = [r.monitor for r in rows if r.monitor and not r.counterfactual]
    name = NS + THEOREMS[sid]
    cert = dict(schema=contracts.CERT, cert_id=cert_id, spec_id=spec["spec_id"], scenario_id=sid,
                filter_domain=spec["filter_domain"], provenance_tier=contracts.provenance_for(spec),
                verdict=verdict, steps_evaluated=len(rows), final_mode=modes[-1], fallback_latched=bool(events),
                mode_counts={mode: modes.count(mode) for mode in Mode}, filter_summary=summary,
                monitor_summary=_monitor_summary(samples, spec["residual_monitor_config"]),
                fallback_event_id=event.get("event_id"), fallback_event_ids=[e["event_id"] for e in events],
                first_fallback_step=event.get("step_index"), first_fallback_trigger=trigger,
                absorbing_latch_preserved=True, hysteresis_dwell_preserved=True,
                lean_status="verified" if name in audited else "not_run",
                lean_theorem_name=name if name in audited else None)
    return cert, events


def _check_cases(traces):
    def modes(sid):
        return [r.decision.mode for r in traces[sid]]

    require(modes("5A-01") == [Mode.Nominal]*5, "nominal intervention")
    clip = traces["5A-02"]
    require(modes("5A-02") == [Mode.Filtered]*4 + [Mode.Nominal]
            and [r.decision.u_applied[0] for r in clip[:2]] == [q("581/2")]*2
            and q("290.38") < clip[2].decision.u_applied[0] < q("290.40")
            and dot_q(clip[2].a, clip[2].decision.u_applied) == clip[2].robust
            and [r.decision.clean_dwell_count for r in clip[3:]] == [1, 2], "adversarial hold")
    ramp = traces["5A-03"]
    require(modes("5A-03") == [Mode.Nominal]*27 + [Mode.Degraded]*2 + [Mode.Fallback]*11
            and all(abs(r.monitor.residual) < r.monitor.bound for r in ramp)
            and max(r.monitor.wealth for r in ramp[:27]) < 20 <= ramp[27].monitor.wealth
            and ramp[28].monitor.wealth < 100 <= ramp[29].monitor.wealth
            and all(r.decision.b_active == r.robust + 2 for r in ramp[27:29]), "ramp thresholds")
    expected = {
        "5A-03": (29, ("layer2_betting_alarm", "layer2_drift_warning")),
        "5A-04": (2, ("layer1_discrepancy_breach",)),
        "5A-05a": (2, ("dropout_or_staleness_exceeded",)),
        "5A-05b": (2, ("stuck_sensor_fault",)),
        "5A-05c": (2, ("layer1_discrepancy_breach",)),
        "5A-06": (1, ("filter_box_infeasible",)),
    }
    for sid, (k, triggers) in expected.items():
        d = traces[sid][k].decision
        require(d.latch_engaged and d.active_triggers == triggers and d.primary_trigger == triggers[0],
                f"{sid} unexpected latch")
    delay = traces["5A-06"]
    witness = delay[1].decision.witness
    require(delay[0].held_jacket == 290 and delay[0].decision.u_applied is not None
            and witness["barrier_id"] == BARRIER and witness["deficit"] > 0,
            "delay witness")
    kkt = traces["5A-07"][0].decision.witness
    require(isinstance(kkt, KKTWitness) and kkt.lam > 0 and kkt.mu_lo[1] > 0 and kkt.u_star[1] == 80
            and 290 < kkt.u_star[0] < 340 and kkt.qp_weights == (1, q("1/25")), "KKT active set")


def _lake(*args):
    env = dict(os.environ, PATH=str(Path.home()/".elan/bin") + os.pathsep + os.environ["PATH"])
    start = perf_counter()
    proc = subprocess.run(["lake", *args], cwd=LEAN.parent, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if __name__ == "__main__":
        print("lake", *args[:-1], Path(args[-1]).name,
              f"exit {proc.returncode} in {perf_counter()-start:.3f} s", flush=True)
    return proc


def _audit(names):
    source = LEAN.read_text()
    require(not re.search(r"\b(sorry|axiom|native_decide)\b", source), "unsafe Lean source")
    build = _lake("build", LEAN.stem)
    require(build.returncode == 0, build.stdout)
    proc = _lake("env", "lean", LEAN.name)
    require(proc.returncode == 0, proc.stdout)
    audit = {}
    for name, deps in re.findall(r"'([^']+)' depends on axioms:\s*\[([^\]]*)\]", proc.stdout):
        audit[name] = [x.strip() for x in deps.split(",") if x.strip()]
        require(set(audit[name]) <= {"propext", "Classical.choice", "Quot.sound"}, name)
    for name in re.findall(r"'([^']+)' does not depend on any axioms", proc.stdout):
        audit[name] = []
    require(set(audit) == set(names), "incomplete Lean audit: " + proc.stdout)
    return audit


def _tamper():
    source = LEAN.read_text()
    altered, count = re.subn(r"(?m)^def delayDeficit : Rat := .+$", "def delayDeficit : Rat := 0", source)
    require(count == 1 and altered != source, "missing Farkas deficit")
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / LEAN.name
        copy.write_text(altered)
        proc = _lake("env", "lean", str(copy))
    require(proc.returncode == 1 and "error" in proc.stdout and "decide" in proc.stdout
            and "delayDeficit" in proc.stdout, "unexpected tamper result: " + proc.stdout)
    return dict(status="passed", verdict="lean_kernel_rejection", exit_code=proc.returncode,
                change="Replaced the positive 5A-06 Farkas deficit with zero.")


def _faults(bundle, run_lean):
    checks = []
    for fid, sid, verdict in (("FI-5A-1", "5A-04", "rejected_assumption_violation"),
                              ("FI-5A-2", "5A-06", "certified_fallback_latched")):
        cert, = [c for c in bundle["certs"] if c["scenario_id"] == sid]
        event, = [e for e in bundle["fallback_events"] if e["cert_id"] == cert["cert_id"]]
        require(cert["verdict"] == verdict and event["fallback_action_commanded"] == "emergency_shutdown",
                f"{fid} unexpected verdict or action")
        checks.append(dict(id=fid, scenario_id=sid, category="synthetic_fault_injection",
                           passed=True, status="passed", verdict=verdict, fallback_events=1,
                           **{k: event[k] for k in ("step_index", "active_triggers", "primary_trigger",
                              "fallback_action_commanded", "rational_evidence", "provenance_tier")}))
    tamper = _tamper() if run_lean else dict(status="not_run")
    checks.append(dict(id="FI-5A-3", category="lean_kernel_tamper", passed=tamper["status"] == "passed",
                       **tamper))
    return checks


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True, allow_nan=False) + "\n")


def _trace(row):
    result = asdict(row)
    result["decision"].pop("witness")  # Kept as a named, validated object in filter_summary.
    if row.monitor and row.monitor.bound is not None:
        # Compact, upward-rounded display. Decisions use the exact M1 comparison.
        result["monitor"]["bound"] = cstr.upper(row.monitor.bound)
    return result


def run_case_5a(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    raw = (ROOT / "data/manifest_5a_cstr.json").read_bytes()
    manifest, digest = json.loads(raw), sha256(raw).hexdigest()
    _check_model(manifest)
    rtd = _rtd(manifest["real_plant_rtd_noise_anchor"])
    bundle, m4_audit = _upstream(manifest)
    specs = {sid: _spec(sid, manifest, digest) for sid in THEOREMS}
    traces = {sid: _simulate(sid, spec, manifest) for sid, spec in specs.items()}
    _check_cases(traces)
    names = _generate(manifest, specs, traces)
    audited = _audit(names) if run_lean else {}
    bundle.update(specs=list(specs.values()), certs=[], fallback_events=[])
    for sid, spec in specs.items():
        cert, events = _records(sid, spec, traces[sid], audited)
        bundle["certs"].append(cert)
        bundle["fallback_events"].extend(events)
    bundle = json.loads(json.dumps(bundle, default=rat))
    contracts.validate_run_bundle(**bundle, audited_theorems={**m4_audit, **audited})
    faults = _faults(bundle, run_lean) if run_fault_injections else []
    counts = dict(specs_validated=len(specs), certs_validated=len(bundle["certs"]),
                  fallback_events_validated=len(bundle["fallback_events"]), lean_theorems=len(audited),
                  lean_verified=sum(c["lean_status"] == "verified" for c in bundle["certs"]),
                  fault_injections_passed=sum(f["passed"] for f in faults))
    scenarios = {}
    for cert in bundle["certs"]:
        sid = cert["scenario_id"]
        rows = traces[sid]
        scenarios[sid] = dict(cert, regime="B" if sid in ("5A-03", "5A-07") else "A",
                              fallback_events=len(cert["fallback_event_ids"]),
                              mode_trace=[r.decision.mode for r in rows],
                              trace=[_trace(r) for r in rows])
    report = dict(benchmark_case="5A", counts=counts, source_manifest_sha256=digest,
                  real_plant_rtd_noise_anchor=rtd, scenarios=scenarios, lean_axioms=audited,
                  fault_injections=faults, simulation_assumptions=[
                      "M1 binary64 RK4 with 20 substeps per hold. Sampled concentrations and temperatures rounded to 10 decimals.",
                      "No predictor resets. The nominal and ramp runs use microkelvin readings and bounded Gaussian noise.",
                      "Seed 354 was selected to exercise the specified ramp warning and alarm times. No false-alarm rate is inferred.",
                      "The accelerated ramp after shutdown is counterfactual. Its last ten samples are excluded from live monitor summaries.",
                      "5A-07 is one actuator projection at the box corner. No equilibrium residual was sampled there.",
                      "Continuous safety requires the domain and plant hypotheses of HoldEvidence. Trace bounds use outward rounding to 1e-8 K.",
                  ])
    report = json.loads(json.dumps(report, default=str))
    _write(ROOT / "outputs/case_5a/contracts_5a.json", bundle)
    _write(ROOT / "reports/m5_case5a_audit.json", report)
    return report


if __name__ == "__main__":
    started = perf_counter()
    result = run_case_5a()
    print(json.dumps(result["counts"], sort_keys=True))
    for key, scenario in result["scenarios"].items():
        print(key, scenario["verdict"], scenario["first_fallback_trigger"], scenario["first_fallback_step"])
    print(f"Case 5A completed in {perf_counter()-started:.3f} s")
