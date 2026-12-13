"""Standalone Mathlib certificates for a supplied rational model enclosure.

The model-specific proof supplies membership in the declared model interval.
The generated theorems prove discrepancy propagation independently of Python.
"""

from fractions import Fraction
from pathlib import Path

from .contracts import validate_contract
from .intervals import Interval, format_rat, outward_round, parse_rat
from .transcendentals import exp_point_enclosure, ln_interval


def _real(q: Fraction) -> str:
    return f"(({format_rat(q)} : ℚ) : ℝ)"


def _header(model: Interval, envelope: Interval, **constants) -> str:
    imports = ["Mathlib.Analysis.SpecialFunctions.Log.Basic", "Mathlib.Tactic.Linarith",
               "Mathlib.Tactic.NormNum"]
    if "rate" in constants:
        imports.append("Mathlib.Analysis.ODE.Gronwall")
    values = dict(modelLo=model.lo, modelHi=model.hi, lower=envelope.lo,
                  upper=envelope.hi, **constants)
    definitions = [f"def {name} : ℚ := {format_rat(q)}" for name, q in values.items()]
    return "\n".join([*(f"import {name}" for name in imports), "",
                      "set_option autoImplicit false", "set_option maxHeartbeats 2000000",
                      "namespace GeneratedCert", "", *definitions, "", ""])


def _exp_proof(name: str, x: Fraction, terms: int) -> str:
    """Replay the reduced Taylor sum in Lean, then use monotonicity of powers."""
    if x == 0:
        return f"""private theorem {name} :
    (1 : ℝ) ≤ Real.exp {_real(x)} ∧ Real.exp {_real(x)} ≤ 1 := by norm_num

"""
    _, witness = exp_point_enclosure(x, terms)
    r = _real(witness["r"])
    power = 2 ** witness["k"]
    n = witness["terms"] + 1
    lo, hi = map(_real, (witness["r_iv"].lo, witness["r_iv"].hi))
    return f"""private theorem {name} :
    {lo} ^ {power} ≤ Real.exp {_real(x)} ∧ Real.exp {_real(x)} ≤ {hi} ^ {power} := by
  have h := Real.exp_bound (x := {r}) (by norm_num) (n := {n}) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  have hred : {lo} ≤ Real.exp {r} ∧ Real.exp {r} ≤ {hi} := by
    norm_num
    constructor <;> linarith only [h]
  rw [show {_real(x)} = (({power} : ℕ) : ℝ) * {r} by norm_num, Real.exp_nat_mul]
  exact ⟨pow_le_pow_left₀ (by norm_num) hred.1 _, pow_le_pow_left₀
    (Real.exp_pos _).le hred.2 _⟩

"""


def _footer(theorem: str, observation: Interval | None) -> str:
    result = f"\n#print axioms {theorem}\n"
    if observation is not None:
        result += f"""
theorem refute (P : Prop) (y : ℝ)
    (hobs : {_real(observation.lo)} ≤ y ∧ y ≤ {_real(observation.hi)})
    (hforward : P → (lower : ℝ) ≤ y ∧ y ≤ upper) : ¬P := by
  intro hp
  have h := hforward hp
  norm_num [lower, upper] at hobs h
  linarith

#print axioms refute
"""
    return result + "\nend GeneratedCert\n"


_LINEAR = """theorem observable_linear (model y : ℝ)
    (hm : (modelLo : ℝ) ≤ model ∧ model ≤ modelHi)
    (hd : |y - model| ≤ (delta : ℝ)) :
    (lower : ℝ) ≤ y ∧ y ≤ upper := by
  rw [abs_le] at hd
  norm_num [modelLo, modelHi, lower, upper, delta] at *
  constructor <;> linarith
"""


_LOG = """theorem observable_log (model y : ℝ)
    (hm : (modelLo : ℝ) ≤ model ∧ model ≤ modelHi)
    (hy : 0 < y) (hd : |Real.log y - Real.log model| ≤ (delta : ℝ)) :
    ((logLo : ℝ) - delta ≤ Real.log y ∧ Real.log y ≤ (logHi : ℝ) + delta) ∧
    ((lower : ℝ) ≤ y ∧ y ≤ upper) := by
  have hp : (0 : ℝ) < modelLo := by norm_num [modelLo]
  have hmpos := hp.trans_le hm.1
  have hlo : (logLo : ℝ) ≤ Real.log model := by
    apply (Real.le_log_iff_exp_le hmpos).2
    apply le_trans _ hm.1
    unfold logLo modelLo
    exact logLowerExp.2.trans (by norm_num)
  have hhi : Real.log model ≤ (logHi : ℝ) := by
    apply (Real.log_le_iff_le_exp hmpos).2
    apply le_trans hm.2
    unfold logHi modelHi
    exact le_trans (by norm_num) logUpperExp.1
  rw [abs_le] at hd
  refine ⟨⟨by linarith, by linarith⟩, ?_, ?_⟩
  · have h : model * Real.exp (-(delta : ℝ)) ≤ y := by
      have e := Real.exp_le_exp.mpr (show Real.log model + -(delta : ℝ) ≤ Real.log y by linarith)
      rwa [Real.exp_add, Real.exp_log hmpos, Real.exp_log hy] at e
    apply le_trans _ h
    apply le_trans _ (mul_le_mul_of_nonneg_right hm.1 (Real.exp_pos _).le)
    rw [show -(delta : ℝ) = NEG_DELTA by norm_num [delta]]
    exact le_trans (by norm_num [lower, modelLo]) (mul_le_mul_of_nonneg_left expMinus.1 hp.le)
  · have h : y ≤ model * Real.exp (delta : ℝ) := by
      have e := Real.exp_le_exp.mpr (show Real.log y ≤ Real.log model + delta by linarith)
      rwa [Real.exp_add, Real.exp_log hmpos, Real.exp_log hy] at e
    apply le_trans h
    apply le_trans (mul_le_mul_of_nonneg_right hm.2 (Real.exp_pos _).le)
    unfold delta
    exact (mul_le_mul_of_nonneg_left expPlus.2 (hmpos.trans_le hm.2).le).trans
      (by norm_num [upper, modelHi])
"""


def emit_observable_residual(model: Interval, delta: Fraction, envelope: Interval,
                             *, delta_space: str = "linear", terms: int = 12,
                             observation: Interval | None = None) -> str:
    """Emit a forward theorem, optionally with a disjoint observation refutation."""
    delta = parse_rat(delta)
    if delta < 0:
        raise ValueError("negative discrepancy")
    if delta_space == "linear":
        return _header(model, envelope, delta=delta) + _LINEAR + _footer(
            "observable_linear", observation)
    if delta_space != "log" or model.lo <= 0:
        raise ValueError("expected linear space or log space with a positive model")
    # Independently check the log enclosure by inverting exp. Give the auxiliary
    # log witnesses one grid step of slack, leaving the supplied envelope intact.
    grid = 10**12
    logs = outward_round(ln_interval(model)[0], grid)
    a, b = logs.lo - Fraction(1, grid), logs.hi + Fraction(1, grid)
    return (_header(model, envelope, delta=delta, logLo=a, logHi=b)
            + _exp_proof("logLowerExp", a, 16) + _exp_proof("logUpperExp", b, 16)
            + _exp_proof("expMinus", -delta, terms) + _exp_proof("expPlus", delta, terms)
            + _LOG.replace("NEG_DELTA", _real(-delta)) + _footer("observable_log", observation))


_VECTOR = """theorem cbf_budget :
    stateLip * stateBound + inputLip * inputBound ≤ residualRef := by
  norm_num [stateLip, stateBound, inputLip, inputBound, residualRef]

#print axioms cbf_budget

theorem vector_field_bound (f f' : ℝ → ℝ) (t model y residual : ℝ)
    (hc : ContinuousOn f (Set.Icc 0 (period : ℝ)))
    (hd : ∀ s ∈ Set.Ico 0 (period : ℝ), HasDerivWithinAt f (f' s) (Set.Ici s) s)
    (h0 : f 0 ≤ initial)
    (hcomp : ∀ s ∈ Set.Ico 0 (period : ℝ), f' s ≤ (rate : ℝ) * f s + delta)
    (ht : t ∈ Set.Icc 0 (period : ℝ))
    (hm : (modelLo : ℝ) ≤ model ∧ model ≤ modelHi)
    (hproj : |y - model| ≤ f t)
    (hlip : (residualRef : ℝ) - residual ≤
      (stateLip : ℝ) * (f t + sensor) + (inputLip : ℝ) * inputBound) :
    f t ≤ gronwallBound initial rate delta t ∧
    f t + (sensor : ℝ) ≤ stateBound ∧
    ((lower : ℝ) ≤ y ∧ y ≤ upper) ∧ 0 ≤ residual := by
  have hg := le_gronwallBound_of_liminf_deriv_right_le hc
    (fun s hs _ hr => (hd s hs).liminf_right_slope_le hr) h0 hcomp t ht
  rw [sub_zero] at hg
  have hx := (add_le_add_left hg (sensor : ℝ)).trans (tube t ht)
  refine ⟨hg, hx, ?_, ?_⟩
  · rw [abs_le] at hproj
    norm_num [sensor, stateBound, modelLo, modelHi, lower, upper] at hx hm ⊢
    constructor <;> linarith only [hproj, hm, hx]
  · have hbudget : (stateLip : ℝ) * stateBound + (inputLip : ℝ) * inputBound ≤ residualRef := by
      exact_mod_cast cbf_budget
    have hs := mul_le_mul_of_nonneg_left hx (show (0 : ℝ) ≤ stateLip by norm_num [stateLip])
    linarith only [hs, hlip, hbudget]
"""


def _tube_proof(d0: Fraction, delta: Fraction, rate: Fraction, tau: Fraction,
                terms: int) -> str:
    statement = """private theorem tube (t : ℝ) (ht : t ∈ Set.Icc 0 (period : ℝ)) :
    gronwallBound initial rate delta t + (sensor : ℝ) ≤ stateBound := by
"""
    if not delta and (not rate or not d0):
        return statement.replace("(ht :", "(_ht :") + """  norm_num [gronwallBound, rate, initial, delta, sensor, stateBound]

"""
    if not rate:
        return statement + """  have h := ht.2
  norm_num [gronwallBound, rate, period, initial, delta, sensor, stateBound] at h ⊢
  linarith only [h]

"""
    # The sign of d0 * rate + delta fixes the direction over the whole period.
    if rate > 0 or d0 * rate + delta > 0:
        proof = _exp_proof("expEnd", rate * tau, terms)
        left, right = "(rate : ℝ) * t", _real(rate * tau)
        comparison = "(Real.exp_le_exp.mpr harg).trans expEnd.2"
        if rate < 0:
            left, right = right, left
            comparison = "expEnd.1.trans (Real.exp_le_exp.mpr harg)"
        endpoint = f"""  have time := ht.2
  have harg : {left} ≤ {right} := by
    norm_num [period, rate] at time ⊢
    linarith only [time]
  have h := {comparison}
"""
    else:
        proof = ""
        endpoint = """  have h := Real.exp_le_one_iff.mpr
    (mul_nonpos_of_nonpos_of_nonneg (show (rate : ℝ) ≤ 0 by norm_num [rate]) ht.1)
"""
    return proof + statement + endpoint + """  rw [gronwallBound_of_K_ne_0 (by norm_num [rate])]
  norm_num [-Real.exp_le_one_iff, -Real.one_le_exp_iff, rate, initial, delta, sensor, stateBound] at h ⊢
  linarith only [h]

"""


def emit_vector_field_bound(model: Interval, delta: Fraction, envelope: Interval, *,
                            d0: Fraction, Lf: Fraction, tau: Fraction, dX: Fraction,
                            dU: Fraction, Lx: Fraction, Lu: Fraction, residual_ref: Fraction,
                            measurement_error: Fraction = Fraction(0), terms: int = 12,
                            observation: Interval | None = None) -> str:
    """Use a scalar differential comparison for state error and a unit projection."""
    d0, delta, Lf, tau, dX, dU, Lx, Lu, sensor = map(
        parse_rat, (d0, delta, Lf, tau, dX, dU, Lx, Lu, measurement_error))
    if min(d0, delta, tau, dX, dU, Lx, Lu, sensor) < 0:
        raise ValueError("negative time, error budget or residual Lipschitz constant")
    return (_header(model, envelope, initial=d0, delta=delta, rate=Lf, period=tau,
                    stateBound=dX, inputBound=dU, stateLip=Lx, inputLip=Lu,
                    residualRef=residual_ref, sensor=sensor)
            + _tube_proof(d0, delta, Lf, tau, terms) + _VECTOR
            + _footer("vector_field_bound", observation))


def emit_certificate(cert: dict, model: Interval, *, Lf: Fraction | None = None,
                     tau: Fraction | None = None, residual_ref: Fraction | None = None,
                     measurement_error: Fraction = Fraction(0), terms: int = 12,
                     observation: Interval | None = None) -> str:
    """Render the locked certificate. The caller records actual checker status."""
    validate_contract(cert)
    if cert["schema"] != "model_discrepancy_cert@1":
        raise ValueError("expected model_discrepancy_cert@1")
    envelope = Interval(Fraction(cert["envelope_L"]), Fraction(cert["envelope_H"]))
    delta = Fraction(cert["delta_bound"])
    if cert["delta_semantics"] == "observable_residual":
        return emit_observable_residual(model, delta, envelope, delta_space=cert["delta_space"],
                                        terms=terms, observation=observation)
    if cert["delta_space"] != "linear" or None in (Lf, tau, residual_ref):
        raise ValueError("vector certificates require linear discrepancy, Lf, tau and residual_ref")
    return emit_vector_field_bound(
        model, delta, envelope, d0=Fraction(cert["initial_bound_d0"]), Lf=Lf, tau=tau,
        dX=Fraction(cert["trajectory_bound_dX"]), dU=Fraction(cert["input_bound_dU"]),
        Lx=Fraction(cert["lipschitz_Lx"]), Lu=Fraction(cert["lipschitz_Lu"]),
        residual_ref=residual_ref, measurement_error=measurement_error, terms=terms,
        observation=observation)


def write_certificate(path: Path, cert: dict, model: Interval, **kwargs) -> None:
    Path(path).write_text(emit_certificate(cert, model, **kwargs), encoding="utf-8")
