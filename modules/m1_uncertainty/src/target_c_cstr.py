"""Reproduce the one-hold CSTR comparison and the full-domain obstruction."""

import json
import math
import os
import re
import subprocess
import tempfile
from fractions import Fraction as Q
from functools import cache
from itertools import product
from pathlib import Path

from .contracts import canonical_json_sha256, evaluate_empirical_verdict, validate_bundle
from .gronwall import trajectory_bound, verify_cbf_budget
from .intervals import Interval as I, outward_round
from .transcendentals import exp_interval

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "lean"
REPORTS = ROOT / "reports"
MANIFEST = json.loads((ROOT / "data/manifest_c.json").read_text())
SPEC = MANIFEST["benchmark_assumptions"]
NOM = {key: Q(value) for key, value in MANIFEST["nominal"].items()}
WIDTH = {key: Q(value) for key, value in MANIFEST["assumed_relative_half_widths"].items()}
D, CIN, TIN = (NOM[key] for key in ("D", "c_in", "T_in"))
A, E, H, U = (NOM[key] for key in ("A0", "Ea_over_R", "H_coeff", "U_cool"))
C0, T0, TC = map(Q, SPEC["reference"])
D0, SENSOR, DU = (Q(SPEC[key + "_bound_K"]) for key in ("initial", "sensor", "actuator"))
TAU, GAMMA, TMAX = Q(SPEC["sampling_period_min"]), Q(SPEC["gamma_per_min"]), Q(365)
FULL = tuple(I(*iv) for iv in SPEC["operating_box"])
LOCAL = tuple(I(*iv) for iv in SPEC["single_hold_box"])
SCALE = Q(SPEC["single_hold_scale"])
APPLIED = I(TC - DU, TC + DU)
POINT = I.point
GRID = 10**8


def upper(value):
    return Q(math.ceil(value * GRID), GRID)


def magnitude(iv):
    return max(-iv.lo, iv.hi)


@cache
def exponential(arg):
    return outward_round(exp_interval(arg)[0], 10**26)


def parameters(scale):
    return {key: value * (1 + I(-1, 1) * WIDTH.get(key, 0) * scale)
            for key, value in NOM.items()}


def field(c, t, u, p):
    rate = p["A0"] * exponential(-p["Ea_over_R"] / t) * c
    return (D * (CIN - c) - rate,
            D * (TIN - t) + p["H_coeff"] * rate - p["U_cool"] * (t - u))


def discrepancy(box, p):
    # Factor out the common nominal rate to preserve exact cancellation at scale zero.
    c, t, u = box
    rate = A * exponential(-E / t) * c
    ratio = p["A0"] / A * exponential((E - p["Ea_over_R"]) / t)
    dc = H * rate * (1 - ratio)
    dt = rate * (p["H_coeff"] * ratio - H) - (p["U_cool"] - U) * (t - u)
    return upper(max(magnitude(dc), magnitude(dt)))


def jacobian_rows(c, t):
    # Coordinates (H*c, T). k'(T) increases for E > 2*T, by differentiation.
    if not 0 < t.lo <= t.hi < E / 2:
        raise ValueError("outside the monotone derivative range")
    k = A * exponential(-E / t)
    dk = I(k.lo * E / t.lo**2, k.hi * E / t.hi**2)
    return ((-D - k, -H * c * dk), (k, H * c * dk - D - U))


def constants(box):
    row_c, row_t = jacobian_rows(*box[:2])
    lf = max(sum(map(magnitude, row)) for row in (row_c, row_t))
    lx = magnitude(row_t[0]) + magnitude(row_t[1] + GAMMA)
    return upper(lf), upper(lx), U


def residual(c, t, u, p):
    return GAMMA * (TMAX - t) - field(c, t, u, p)[1]


REF = outward_round(residual(POINT(C0), POINT(T0), POINT(TC), parameters(0)), GRID)
HOT = {k: POINT(iv.lo if k in ("Ea_over_R", "U_cool") else iv.hi)
       for k, iv in parameters(1).items()}


def reach(scale, initial):
    # Strict Picard inclusion excludes a first exit. Smoothness on T > 0
    # then gives existence for the hold. No invariance of the full box is assumed.
    p = parameters(scale)
    start = I(-initial, initial)
    origin = C0 + start / H, T0 + start
    state = LOCAL[:2]
    for _ in range(6):
        slope = field(*state, APPLIED, p)
        image = tuple(outward_round(x + I(0, TAU) * v, GRID)
                      for x, v in zip(origin, slope, strict=True))
        if not all(b.lo < x.lo and x.hi < b.hi
                   for b, x in zip(LOCAL[:2], image, strict=True)):
            raise ValueError("hold escapes the comparison domain")
        state = image
    return state


def reference_loss(model):
    # d/dt residual(x_model(t), TC) with nominal dynamics at the applied input.
    dc, dt = field(*model, APPLIED, parameters(0))
    k, jtt = jacobian_rows(*model)[1]
    slope = -k * H * dc - (jtt + GAMMA) * dt
    return upper(max(0, -TAU * slope.lo))


@cache
def growth(lf):
    # Use the same compact upper endpoint in Python and the Lean replay.
    return outward_round(exp_interval(POINT(lf * TAU))[0], 10**15).hi


def budget(box, delta, initial=D0):
    lf, lx, lu = constants(box)
    e = growth(lf)
    dx = upper(initial * e + delta * (e - 1) / lf + SENSOR)
    if dx < trajectory_bound(initial, delta, lf, TAU, SENSOR):
        raise ArithmeticError("rounded tube does not enclose the comparison")
    cost = lx * dx + lu * DU
    return dict(delta=delta, d0=initial, Lf=lf, Lx=lx, Lu=lu, dX=dx, dU=DU,
                cost=cost, slack=REF.lo - cost,
                passes=verify_cbf_budget(lx, dx, lu, DU, REF.lo))


def exp_lemma(name, x, grid):
    _, endpoints = exp_interval(POINT(x))
    w = endpoints["hi"]
    r, k, n = w["r"], w["k"], w["terms"] + 1
    base = outward_round(w["r_iv"], 10**22)
    bound = outward_round(base ** (2**k), grid)
    return f"""private theorem {name} :
    (({bound.lo} : ℚ) : ℝ) ≤ Real.exp (({x} : ℚ) : ℝ) ∧
    Real.exp (({x} : ℚ) : ℝ) ≤ (({bound.hi} : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := (({r} : ℚ) : ℝ)) (n := {n})
    (by norm_num) (by norm_num)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine FormalChemLab.M1.exp_enclosure_of_small_pow (x := {x}) (r := {r}) (k := {k})
    (lo_r := {base.lo}) (hi_r := {base.hi}) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change ({bound.lo} : ℚ) ≤ ({base.lo} : ℚ) ^ ((2 : ℕ) ^ {k})
    norm_num
  · change ({base.hi} : ℚ) ^ ((2 : ℕ) ^ {k}) ≤ ({bound.hi} : ℚ)
    norm_num

"""


def tube_lemma(name, b):
    lf, delta, dx = b["Lf"], b["delta"], b["dX"]
    return exp_lemma(name + "Exp", lf * TAU, 10**15) + f"""theorem {name} :
    ({D0} : ℝ) * Real.exp ({lf} * ({TAU})) +
      ({delta}) / ({lf}) * (Real.exp ({lf} * ({TAU})) - 1) + ({SENSOR}) ≤ {dx} := by
  have he : Real.exp (({lf} : ℝ) * ({TAU})) ≤ {growth(lf)} := by
    have h := {name}Exp.2
    norm_num at h ⊢
    exact h
  have h := FormalChemLab.M1.gronwall_budget_pos_upper (d0 := {D0}) (δ := {delta})
    (Lf := {lf}) (τ := {TAU}) (by norm_num) (by norm_num) (by norm_num) (by norm_num) he
  exact (add_le_add_left h _).trans (by norm_num)

#print axioms {name}

"""


def emit(full, local, loss, model):
    lx, dx, delta = local["Lx"], local["dX"], local["delta"]
    lo, hi = model[1].lo, model[1].hi
    a, e, h, u = (HOT[key].lo for key in ("A0", "Ea_over_R", "H_coeff", "U_cool"))
    return ("""module
public import CertFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M1.TargetC
set_option maxHeartbeats 3000000

""" + exp_lemma("referenceExp", -E / T0, 10**26) + f"""noncomputable def reference : ℝ :=
  {GAMMA} * ({TMAX} - {T0}) - ({D} * ({TIN} - {T0}) +
    ({H}) * {A} * Real.exp (-{E} / {T0}) * ({C0}) - ({U}) * ({T0} - {TC}))

theorem referenceBounds : {REF.lo} ≤ reference ∧ reference ≤ {REF.hi} := by
  have h := referenceExp
  norm_num [reference] at h ⊢
  constructor <;> linarith only [h]

#print axioms referenceBounds

""" + exp_lemma("hotExp", -e / T0, 10**26) + f"""-- Admissible parameter corner at the original reference, with zero input error.
theorem hotCornerNegative :
    ({GAMMA} : ℝ) * ({TMAX} - {T0}) - ({D} * ({TIN} - {T0}) +
      ({h}) * {a} * Real.exp (-({e}) / {T0}) * ({C0}) - ({u}) * ({T0} - {TC})) < 0 := by
  have lower := hotExp.1
  norm_num at lower ⊢
  linarith only [lower]

#print axioms hotCornerNegative

""" + tube_lemma("fullTube", full) + tube_lemma("localTube", local) + f"""-- The declared full-box constants fail even at the initial error floor.
theorem fullBudgetRejected (dx : ℝ) (hx : ({D0} : ℝ) + ({SENSOR}) ≤ dx) :
    reference < ({full['Lx']}) * dx + ({U}) * ({DU}) := by
  linarith only [referenceBounds.2, hx]

#print axioms fullBudgetRejected

theorem fullTemperatureEnvelope (model actual : ℝ)
    (hm : {lo} ≤ model ∧ model ≤ {hi})
    (ht : |actual - model| ≤ {full['dX']}) :
    {lo - full['dX']} ≤ actual ∧ actual ≤ {hi + full['dX']} ∧ actual ≤ {TMAX} := by
  rw [abs_le] at ht
  refine ⟨?_, ?_, ?_⟩ <;> linarith only [hm, ht]

#print axioms fullTemperatureEnvelope

-- Separate one-hold domain and parameter box. The ODE enclosure and
-- Lipschitz estimates are external hypotheses, checked by interval arithmetic.
noncomputable def tubeRadius : ℝ := {dx}

theorem localBudget : ({lx}) * tubeRadius + ({U}) * ({DU}) ≤ reference := by
  exact le_trans (by norm_num [tubeRadius]) referenceBounds.1

#print axioms localBudget

theorem robustResidual (res dx du : ℝ)
    (hres : |res - reference| ≤ ({lx}) * dx + ({U}) * du)
    (hx : dx ≤ tubeRadius) (hu : du ≤ {DU}) : 0 ≤ res :=
  FormalChemLab.M1.robust_cbf_budget_nonneg (by norm_num) (by norm_num)
    hres hx hu localBudget

#print axioms robustResidual

-- Account separately for the moving nominal state and direct plant mismatch.
theorem heldResidual (res base dx du : ℝ)
    (hbase : reference - ({loss}) ≤ base)
    (hres : base - res ≤ ({lx}) * dx + ({U}) * du + ({delta}))
    (hx : dx ≤ tubeRadius) (hu : du ≤ {DU}) : 0 ≤ res := by
  unfold tubeRadius at hx
  linarith only [referenceBounds.1, hbase, hres, hx, hu]

#print axioms heldResidual

theorem temperatureEnvelope (model actual : ℝ)
    (hm : {lo} ≤ model ∧ model ≤ {hi})
    (ht : |actual - model| ≤ tubeRadius) :
    {lo - dx} ≤ actual ∧ actual ≤ {hi + dx} ∧ actual ≤ {TMAX} := by
  rw [abs_le] at ht
  unfold tubeRadius at ht
  refine ⟨?_, ?_, ?_⟩ <;> linarith only [hm, ht]

#print axioms temperatureEnvelope
end FormalChemLab.M1.TargetC
""")


def scenario(box, scale):
    return budget(box, discrepancy(box, parameters(scale)))


def rk4_step(z, dt, u, kinetics):
    """Independent binary64 dynamics, with the two balances in physical units."""
    a, e, h, cooling = kinetics

    def rhs(state):
        c, t = state
        rate = a * math.exp(-e / t) * c
        return (float(D) * (float(CIN) - c) - rate,
                float(D) * (float(TIN) - t) + h * rate - cooling * (t - u))

    def step(k, fraction):
        return tuple(x + dt * fraction * v for x, v in zip(z, k))

    k1 = rhs(z)
    k2 = rhs(step(k1, 0.5))
    k3 = rhs(step(k2, 0.5))
    k4 = rhs(step(k3, 1))
    return tuple(x + dt * (a1 + 2*a2 + 2*a3 + a4) / 6
                 for x, a1, a2, a3, a4 in zip(z, k1, k2, k3, k4))


def simulate(scale, b):
    steps = 100
    dt = float(TAU) / steps
    p = parameters(scale)
    corners = [(p[k].lo, p[k].hi) for k in WIDTH]
    nominal = tuple(float(NOM[k]) for k in WIDTH)
    d0, lf, delta = map(float, (D0, b["Lf"], b["delta"]))
    radii = [d0 * math.exp(lf * j * dt) + delta * math.expm1(lf * j * dt) / lf
             for j in range(steps + 1)]
    samples = []
    peak, worst, max_ratio = -math.inf, 0., 0.
    for u in (APPLIED.lo, APPLIED.hi):
        # Both ODEs see the same applied jacket. Input error enters the
        # residual and the reference drift bound, never the parameter delta.
        model = [(float(C0), float(T0))]
        for _ in range(steps):
            model.append(rk4_step(model[-1], dt, float(u), nominal))
        for theta in product(*corners):
            kin = tuple(map(float, theta))
            for sc, st in product((-1, 1), repeat=2):
                initial = C0 + sc * D0 / H, T0 + st * D0
                z = tuple(map(float, initial))
                for j, (c, t) in enumerate(model):
                    # At t=0 the corner distance is exact before float conversion.
                    err = d0 if j == 0 else max(float(H) * abs(c - z[0]), abs(t - z[1]))
                    peak = max(peak, z[1])
                    worst = max(worst, err)
                    max_ratio = max(max_ratio, err / radii[j])
                    if err > radii[j] + 1e-11 or z[1] > TMAX:
                        raise ArithmeticError("RK4 sample outside the tube or safe set")
                    if j < steps:
                        z = rk4_step(z, dt, float(u), kin)
                samples.append(dict(theta=dict(zip(WIDTH, map(str, theta))),
                                    initial=list(map(str, initial)), jacket=str(u),
                                    c_A=z[0], T=z[1]))
    ends = sorted(samples, key=lambda item: item["T"])
    return dict(uncertainty_type="simulated_benchmark", trajectories=len(samples),
                steps_per_trajectory=steps, peak_T_K=peak, max_norm_error_K=worst,
                max_error_to_tube_ratio=max_ratio, comparison_tolerance_K=1e-11,
                terminal_extrema=[ends[0], ends[-1]])


def bounds(iv, unit):
    return dict(lower=str(iv.lo), upper=str(iv.hi), unit=unit)


def domain(box):
    return dict(c_A=bounds(box[0], "mol/L"), T=bounds(box[1], "K"),
                T_c=bounds(box[2], "K"))


def observations(tag, sim):
    source = MANIFEST["trajectory_source"]
    records = []
    for j, sample in enumerate(sim["terminal_extrema"]):
        c, t = map(Q, sample["initial"])
        conditions = domain((POINT(c), POINT(t), POINT(sample["jacket"])))
        conditions["time"] = bounds(POINT(TAU), "min")
        value = Q(str(sample["T"]))
        records.append(dict(
            schema="observable_observation@1", observation_id=f"{tag}-terminal-{j}",
            quantity="T", operating_conditions=conditions,
            value_lower=str(value - SENSOR), value_upper=str(value + SENSOR), unit="K",
            data_sha256=canonical_json_sha256(sample), source=source["method"],
            **{k: source[k] for k in ("uncertainty_type", "bound_interpretation",
                                      "coverage_factor", "dataset_doi", "dataset_license")}))
    return records


def bundle(tag, box, scale, b, model, obs, status):
    upstream = MANIFEST["upstream"]
    required = (["localTube", "localBudget", "robustResidual", "heldResidual",
                 "temperatureEnvelope"] if tag == "single_hold" else
                ["fullTube", "fullTemperatureEnvelope", "fullBudgetRejected", "hotCornerNegative"])
    mechanism = dict(
        schema="mechanism_ref@1", mechanism_ref_id="ExothermicCSTR",
        source_type="standalone_literature", family="catalytic_reactor",
        name="Non-isothermal exothermic CSTR", graph_sha256=None, spec_sha256=None,
        module_prefix=None, equation_sha256=canonical_json_sha256(MANIFEST["equations"]),
        required_theorems=["FormalChemLab.M1.TargetC." + name for name in required],
        sibling_repo_ref=upstream["repository"] + "@" + upstream["revision"] +
        "/" + upstream["definition"], screen_status="not_applicable", cert_status=status)
    params = []
    for key, iv in parameters(scale).items():
        provenance = "Nominal benchmark, references 1 and 2 in manifest_c.json"
        if key in WIDTH:
            provenance += f". Assumed relative half-width {WIDTH[key]} times {scale}"
        params.append(dict(
            schema="parameter_interval@1", mechanism_ref_id=mechanism["mechanism_ref_id"],
            graph_sha256=None, parameter=key, **bounds(iv, MANIFEST["units"][key]),
            basis="assumed" if key in WIDTH else "literature", provenance=provenance))
    env = model[1] + I(-b["dX"], b["dX"])
    cert = dict(
        schema="model_discrepancy_cert@1", cert_id="cstr-" + tag,
        mechanism_ref_id=mechanism["mechanism_ref_id"],
        input_digests=dict(mechanism_ref_sha256=canonical_json_sha256(mechanism),
                           parameter_intervals_sha256=canonical_json_sha256(params),
                           observations_sha256=canonical_json_sha256(obs)),
        observation_ids=[o["observation_id"] for o in obs], domain=domain(box),
        delta_bound=str(b["delta"]), delta_semantics="vector_field_bound",
        delta_space="linear", envelope_L=str(env.lo), envelope_H=str(env.hi),
        initial_bound_d0=str(D0), trajectory_bound_dX=str(b["dX"]),
        input_bound_dU=str(DU), lipschitz_Lx=str(b["Lx"]), lipschitz_Lu=str(U),
        checker_backend="lean4_rat", lean_certificate_path="lean/GeneratedCertC.lean",
        proof_status=status, empirical_verdict=evaluate_empirical_verdict(env, obs))
    validate_bundle(mechanism, params, obs, cert)
    return dict(mechanism_ref=mechanism, parameter_intervals=params,
                observations=obs, model_discrepancy_cert=cert)


def sweep(box, obs, model, locked):
    lf, lx, lu = constants(box)
    e = growth(lf)
    allowable_dx = Q(math.floor((REF.lo - lu * DU) / lx * GRID), GRID)
    limit = (allowable_dx - SENSOR - D0 * e) * lf / (e - 1)
    cases = [(s, scenario(box, s)) for s in (0, SCALE, Q(1, 10), Q(1, 4), Q(1, 2), 1, 2)]
    if limit >= 0:
        cases.extend((None, budget(box, d)) for d in (limit, limit + Q(1, 10000)))
    baseline = model[1].width() + 2 * cases[0][1]["dX"]
    rows = []
    for s, b in cases:
        env = model[1] + I(-b["dX"], b["dX"])
        covered = sum(evaluate_empirical_verdict(env, [o]) == "consistent" for o in obs)
        rows.append(dict(scale=s, **b, observation_coverage=Q(covered, len(obs)) if obs else None,
                         common_width=env.width(), baseline_width=baseline,
                         incremental_width=env.width() - baseline))
    return dict(delta_max=limit if limit >= 0 else None,
                first_rejected_probe=limit + Q(1, 10000) if limit >= 0 else 0,
                criterion="Rounded Gronwall and nominal residual budget only",
                by_delta=rows, by_initial_error=[
                    budget(box, locked["delta"], d)
                    for d in (0, Q(1, 10), D0, Q(2, 5))])


def negative_checks(full, local, sensitivity):
    # Translate the entire activation-temperature interval, then exhibit a
    # specific violating point. A large upper bound alone cannot refute delta.
    shifted = parameters(1)
    shifted["Ea_over_R"] -= 500
    witness = parameters(0)
    witness["Ea_over_R"] -= 500
    args = POINT(C0), POINT(T0), POINT(TC)
    difference = field(*args, witness)[1] - field(*args, parameters(0))[1]
    if difference.lo <= full["delta"]:
        raise ArithmeticError("translation did not violate the locked bound")
    probe = budget(LOCAL, sensitivity["first_rejected_probe"])
    if probe["passes"] or probe["cost"] <= REF.hi or not local["passes"]:
        raise ArithmeticError("critical budget probe inconclusive")
    return dict(translated_box=dict(Ea_over_R=shifted["Ea_over_R"], shift_K=-500,
                                    witness="nominal center translated at reference state",
                                    mismatch_K_per_min=outward_round(difference, GRID),
                                    locked_delta=full["delta"], rejected=True),
                inflated_delta=dict(**probe, rejected=True))


def lean_check(source, local):
    env = dict(os.environ)
    env["PATH"] = str(Path.home() / ".elan/bin") + os.pathsep + env.get("PATH", "")

    def run(path):
        return subprocess.run(["lake", "env", "lean", str(path)], cwd=LEAN, env=env,
                              capture_output=True, text=True)

    path = LEAN / "GeneratedCertC.lean"
    path.write_text(source)
    ok = run(path.name)
    if ok.returncode:
        raise RuntimeError(ok.stdout + ok.stderr)
    lines = ok.stdout.splitlines()
    if (len(lines) != source.count("#print axioms") or
            any(not re.fullmatch(r"'FormalChemLab\.M1\.TargetC\.\w+' depends on axioms: "
                                 r"\[propext, Classical.choice, Quot.sound\]", s) for s in lines)
            or re.search(r"\b(sorry|native_decide)\b", source)):
        raise RuntimeError("unexpected proof audit output: " + ok.stdout)
    (REPORTS / "target_c_axioms.txt").write_text(ok.stdout)
    bad_dx = local["dX"] + 1
    altered = source.replace(f"tubeRadius : ℝ := {local['dX']}",
                             f"tubeRadius : ℝ := {bad_dx}")
    if altered == source or verify_cbf_budget(local["Lx"], bad_dx, U, DU, REF.hi):
        raise ArithmeticError("invalid tamper probe")
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / path.name
        bad.write_text(altered)
        rejection = run(bad)
    line = source[:source.index("  exact le_trans (by norm_num [tubeRadius])")].count("\n") + 1
    if rejection.returncode == 0 or not re.search(
            rf"GeneratedCertC\.lean:{line}:\d+: error:", rejection.stdout + rejection.stderr):
        raise RuntimeError("expected localBudget failure: " + rejection.stdout + rejection.stderr)
    return (dict(command="lake env lean GeneratedCertC.lean", cwd="lean",
                 toolchain=(LEAN / "lean-toolchain").read_text().strip(),
                 exit_code=ok.returncode, axioms_file="reports/target_c_axioms.txt",
                 audited_theorems=len(lines)),
            dict(tampered_dX=bad_dx, failed_theorem="localBudget", line=line,
                 exit_code=rejection.returncode, python_rejected=True, rejected=True))


def encode(value):
    if isinstance(value, Q):
        return str(value)
    if isinstance(value, I):
        return dict(lower=str(value.lo), upper=str(value.hi))
    raise TypeError(type(value))


def main():
    REPORTS.mkdir(exist_ok=True)
    model = reach(0, 0)
    loss = reference_loss(model)
    full, local = scenario(FULL, 1), scenario(LOCAL, SCALE)
    margin = local["slack"] - loss - local["delta"]
    if full["passes"] or margin < 0 or not FULL[2].contains(APPLIED):
        raise ArithmeticError("inconsistent domain or safety verdict")
    corner = POINT(FULL[0].hi), POINT(FULL[1].hi)
    slope = jacobian_rows(*corner)[1][1] + GAMMA
    outflow = field(*corner, POINT(TC), parameters(0))[1]
    hot = residual(POINT(C0), POINT(T0), POINT(TC), HOT)
    slope_floor = -upper(-slope.lo)
    if hot.hi >= 0 or outflow.lo <= 0 or slope_floor * (D0 + SENSOR) <= REF.hi:
        raise ArithmeticError("inconclusive full-domain obstruction")
    audit = dict(
        target="C", manifest="data/manifest_c.json", assumptions=SPEC,
        residual_ref_K_per_min=REF, applied_jacket_K=APPLIED,
        nominal_hold_enclosure=model, nominal_residual_loss_K_per_min=loss,
        full_domain_obstruction=dict(
            corner=[FULL[0].hi, FULL[1].hi, TC],
            outward_dT_dt=outward_round(outflow, GRID),
            abs_temperature_partial_lower=slope_floor,
            minimum_budget_from_temperature_alone=slope_floor * (D0 + SENSOR),
            hot_corner_parameters={k: v.lo for k, v in HOT.items()},
            hot_corner_residual_at_reference=outward_round(hot, GRID),
            forward_invariant=False, nonnegative_delta_feasible=False),
        scope=dict(
            interval="Jacobian, discrepancy, Picard inclusion and reference drift",
            kernel="Exponential and scalar bounds, full budget rejection, hot corner, conditional envelopes and local residual",
            simulation="Binary64 RK4 at corners. Coverage compares the two simulated terminal extrema.",
            hold="Same applied input for both trajectories. No multi-hold invariance claim."))
    for tag, box, scale, b in (("full", FULL, 1, full), ("single_hold", LOCAL, SCALE, local)):
        state = reach(scale, D0)
        if state[1].hi > TMAX:
            raise ArithmeticError("one-hold state bound exceeds temperature limit")
        sim = simulate(scale, b)
        obs = observations(tag, sim)
        audit[tag] = dict(
            scale=scale, budget=b, exp_Lf_tau_upper=growth(b["Lf"]),
            true_hold_enclosure=state, rk4=sim, sensitivity=sweep(box, obs, model, b),
            held_margin_with_drift_and_mismatch=b["slack"] - loss - b["delta"],
            contracts=bundle(tag, box, scale, b, model, obs, "not_run"))
    faults = negative_checks(full, local, audit["single_hold"]["sensitivity"])
    audit["lean"], faults["tampered_lean"] = lean_check(emit(full, local, loss, model), local)
    audit["fault_injection"] = faults
    for tag, box, scale, b in (("full", FULL, 1, full), ("single_hold", LOCAL, SCALE, local)):
        obs = audit[tag]["contracts"]["observations"]
        audit[tag]["contracts"] = bundle(tag, box, scale, b, model, obs, "verified")
        print(f"{tag}: delta={float(b['delta']):.8f} dX={float(b['dX']):.8f} "
              f"cost={float(b['cost']):.8f} ref_lower={float(REF.lo):.8f} "
              f"CBF={b['passes']} RK4_peak={audit[tag]['rk4']['peak_T_K']:.8f}")
    path = REPORTS / "target_c_audit.json"
    path.write_text(json.dumps(audit, indent=2, default=encode, allow_nan=False) + "\n")
    print(f"local delta_max={float(audit['single_hold']['sensitivity']['delta_max']):.8f} "
          f"held_margin={float(margin):.8f} Lean={audit['lean']['exit_code']} "
          f"tampered={faults['tampered_lean']['exit_code']} faults_rejected={len(faults)}")


if __name__ == "__main__":
    main()
