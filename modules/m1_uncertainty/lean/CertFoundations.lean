/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under the Apache License, Version 2.0; see the repository LICENSE file.

Kernel-verified foundations for Module 1 (uncertainty certificates).

This file provides the reusable, fully proved building blocks that generated
certificate files (`GeneratedCertA/B/C.lean`) target:

* rational intervals with a disjointness/refutation calculus,
* linear and log-space model-discrepancy soundness plus contrapositive
  falsification,
* certified rational `Real.exp` / `Real.log` brackets built on top of
  `Real.exp_bound`, `Real.exp_nat_mul` and monotonicity, and
* domain-specific interval bridges for Arrhenius kinetics, Tafel/ohmic
  electrolysis polarization, and Gronwall / robust-CBF safety budgets.

All imports are lightweight and `mathlib` is prebuilt, so compilation stays in
the seconds range.
-/
module

public import Mathlib.Analysis.Complex.Exponential
public import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Linarith

public section

namespace FormalChemLab.M1

/-! ## 1. Rational intervals and disjointness -/

/-- A closed interval with rational endpoints and a proof that it is nonempty. -/
structure RatInterval where
  lo : ℚ
  hi : ℚ
  le : lo ≤ hi

/-- Real membership in a rational interval. -/
def RatInterval.mem (iv : RatInterval) (x : ℝ) : Prop :=
  (iv.lo : ℝ) ≤ x ∧ x ≤ (iv.hi : ℝ)

/-- Two intervals are disjoint when one lies strictly to the left of the other. -/
def RatInterval.disjoint (a b : RatInterval) : Prop :=
  a.hi < b.lo ∨ b.hi < a.lo

/-- A point in one of two disjoint intervals cannot lie in the other. -/
theorem RatInterval.not_mem_of_disjoint {a b : RatInterval} {x : ℝ}
    (hd : a.disjoint b) (ha : a.mem x) : ¬ b.mem x := by
  rintro ⟨hb1, hb2⟩
  obtain ⟨ha1, ha2⟩ := ha
  rcases hd with h | h
  · have : (a.hi : ℝ) < (b.lo : ℝ) := by exact_mod_cast h
    linarith
  · have : (b.hi : ℝ) < (a.lo : ℝ) := by exact_mod_cast h
    linarith

/-! ## 2. Linear and log-space model-discrepancy soundness and falsification

`y_m` is a point model output bracketed in `[L_m, H_m]`; `δ` (resp. `δ_ln`)
bounds the certified model-vs-truth discrepancy in linear (resp. log) space.
The enclosure theorems inflate the model bracket by the discrepancy to obtain a
sound enclosure of the truth; the falsification theorems are their
contrapositives against a disjoint observed interval. -/

/-- Linear model-discrepancy soundness: inflating the model bracket by the
certified discrepancy `δ` encloses the truth. -/
theorem linear_discrepancy_enclosure {y_m y_true δ L_m H_m : ℝ} {L H : ℚ}
    (hbracket : L_m ≤ y_m ∧ y_m ≤ H_m) (hdisc : |y_true - y_m| ≤ δ)
    (hL : (L : ℝ) ≤ L_m - δ) (hH : H_m + δ ≤ (H : ℝ)) :
    (L : ℝ) ≤ y_true ∧ y_true ≤ (H : ℝ) := by
  obtain ⟨hLm, hHm⟩ := hbracket
  rw [abs_le] at hdisc
  constructor <;> linarith [hdisc.1, hdisc.2]

/-- Linear falsification: if the observed interval is disjoint from a target
interval that the inflated model bracket is contained in, the model-plus-
discrepancy hypothesis is impossible. -/
theorem linear_discrepancy_falsification {y_m y_true δ L_m H_m : ℝ}
    {Y_obs env : RatInterval}
    (hobs : Y_obs.mem y_true) (hdisj : Y_obs.disjoint env)
    (hlo : (env.lo : ℝ) ≤ L_m - δ) (hhi : H_m + δ ≤ (env.hi : ℝ)) :
    ¬ (L_m ≤ y_m ∧ y_m ≤ H_m ∧ |y_true - y_m| ≤ δ) := by
  rintro ⟨hLm, hHm, hdisc⟩
  exact Y_obs.not_mem_of_disjoint hdisj hobs
    (linear_discrepancy_enclosure ⟨hLm, hHm⟩ hdisc hlo hhi)

/-- Log-space model-discrepancy soundness: with a positive model bracket and a
certified log-space discrepancy `δ_ln`, the inflated log bracket encloses
`Real.log y_true`. -/
theorem log_discrepancy_enclosure {y_m y_true δ_ln L_m H_m : ℝ} {l_lo l_hi L_log H_log : ℚ}
    (hLm_pos : 0 < L_m) (hLm : L_m ≤ y_m) (hHm : y_m ≤ H_m) (_hy_pos : 0 < y_true)
    (hdisc : |Real.log y_true - Real.log y_m| ≤ δ_ln)
    (hl_lo : (l_lo : ℝ) ≤ Real.log L_m) (hl_hi : Real.log H_m ≤ (l_hi : ℝ))
    (hL : (L_log : ℝ) ≤ (l_lo : ℝ) - δ_ln) (hH : (l_hi : ℝ) + δ_ln ≤ (H_log : ℝ)) :
    (L_log : ℝ) ≤ Real.log y_true ∧ Real.log y_true ≤ (H_log : ℝ) := by
  have hym_pos : 0 < y_m := lt_of_lt_of_le hLm_pos hLm
  have hlog_lo : Real.log L_m ≤ Real.log y_m := Real.log_le_log hLm_pos hLm
  have hlog_hi : Real.log y_m ≤ Real.log H_m := Real.log_le_log hym_pos hHm
  rw [abs_le] at hdisc
  constructor <;> linarith [hdisc.1, hdisc.2]

/-- Log-space falsification, the contrapositive of `log_discrepancy_enclosure`
against a disjoint observed log interval. -/
theorem log_discrepancy_falsification {y_m y_true δ_ln L_m H_m : ℝ} {l_lo l_hi : ℚ}
    {Y_log_obs env_log : RatInterval}
    (hLm_pos : 0 < L_m) (hy_pos : 0 < y_true)
    (hobs : Y_log_obs.mem (Real.log y_true)) (hdisj : Y_log_obs.disjoint env_log)
    (hl_lo : (l_lo : ℝ) ≤ Real.log L_m) (hl_hi : Real.log H_m ≤ (l_hi : ℝ))
    (hlo : (env_log.lo : ℝ) ≤ (l_lo : ℝ) - δ_ln)
    (hhi : (l_hi : ℝ) + δ_ln ≤ (env_log.hi : ℝ)) :
    ¬ (L_m ≤ y_m ∧ y_m ≤ H_m ∧ |Real.log y_true - Real.log y_m| ≤ δ_ln) := by
  rintro ⟨hLm, hHm, hdisc⟩
  exact Y_log_obs.not_mem_of_disjoint hdisj hobs
    (log_discrepancy_enclosure hLm_pos hLm hHm hy_pos hdisc hl_lo hl_hi hlo hhi)

/-! ## 3. Certified rational `Real.exp` / `Real.log` brackets

These lemmas let a generated certificate verify a rational `exp`/`log` point
bound in a few `norm_num` lines: evaluate the truncated Taylor sum at a
range-reduced argument, bound the remainder with `exp_bound_small`, then lift
through squaring (`exp_enclosure_of_small_pow`) and the `exp`/`log` adjunction
(`log_enclosure_of_exp_bounds`). -/

/-- Truncated exponential Taylor series with rational coefficients. -/
def expPartialSum (r : ℚ) (n : ℕ) : ℚ :=
  ∑ j ∈ Finset.range n, r ^ j / (Nat.factorial j : ℚ)

/-- Remainder bound for the rational Taylor sum on `|r| ≤ 1/2`, specialised from
`Real.exp_bound`. The clean `2 * |r|^n / n!` shape is what the certificate
`norm_num` calls target. -/
theorem exp_bound_small {r : ℚ} {n : ℕ} (hn : 0 < n) (hr : |r| ≤ 1 / 2) :
    |Real.exp (r : ℝ) - (expPartialSum r n : ℝ)| ≤
      (2 : ℝ) * |(r : ℝ)| ^ n / (Nat.factorial n : ℝ) := by
  have hxcast : |(r : ℝ)| ≤ 1 := by
    have hcast : ((|r| : ℚ) : ℝ) ≤ ((1 / 2 : ℚ) : ℝ) := by exact_mod_cast hr
    rw [Rat.cast_abs] at hcast
    push_cast at hcast
    linarith
  have hb := Real.exp_bound hxcast hn
  have hsum : ((expPartialSum r n : ℚ) : ℝ)
      = ∑ m ∈ Finset.range n, (r : ℝ) ^ m / (Nat.factorial m : ℝ) := by
    unfold expPartialSum
    push_cast
    rfl
  rw [hsum]
  refine le_trans hb ?_
  have hfac : (0 : ℝ) < (Nat.factorial n : ℝ) := by exact_mod_cast Nat.factorial_pos n
  have hn' : 1 ≤ n := hn
  have hn1 : (1 : ℝ) ≤ (n : ℝ) := by exact_mod_cast hn'
  have hpow : (0 : ℝ) ≤ |(r : ℝ)| ^ n := by positivity
  rw [mul_comm (2 : ℝ), mul_div_assoc]
  apply mul_le_mul_of_nonneg_left _ hpow
  rw [div_le_div_iff₀ (mul_pos hfac (by linarith)) hfac]
  push_cast
  nlinarith [hfac, hn1, mul_nonneg hfac.le (by linarith : (0 : ℝ) ≤ (n : ℝ) - 1)]

/-- Lift a bracket for `exp r` through `k` squarings to a bracket for
`exp (2^k * r)`, using `Real.exp_nat_mul` and monotonicity of `pow` on the
nonnegative reals. This is the range-reduction replay step. -/
theorem exp_enclosure_of_small_pow {x r lo_r hi_r lo hi : ℚ} {k : ℕ}
    (hx : x = (2 ^ k : ℚ) * r) (hlo_nonneg : 0 ≤ lo_r)
    (hr_lo : (lo_r : ℝ) ≤ Real.exp (r : ℝ)) (hr_hi : Real.exp (r : ℝ) ≤ (hi_r : ℝ))
    (hlo : lo ≤ lo_r ^ (2 ^ k)) (hhi : hi_r ^ (2 ^ k) ≤ hi) :
    (lo : ℝ) ≤ Real.exp (x : ℝ) ∧ Real.exp (x : ℝ) ≤ (hi : ℝ) := by
  have hexp : Real.exp (x : ℝ) = Real.exp (r : ℝ) ^ (2 ^ k) := by
    have hcast : (x : ℝ) = ((2 ^ k : ℕ) : ℝ) * (r : ℝ) := by
      rw [hx]; push_cast; ring
    rw [hcast, Real.exp_nat_mul]
  have hlo_r_cast : (0 : ℝ) ≤ (lo_r : ℝ) := by exact_mod_cast hlo_nonneg
  have hlo' : ((lo_r : ℝ)) ^ (2 ^ k) ≤ Real.exp (r : ℝ) ^ (2 ^ k) :=
    pow_le_pow_left₀ hlo_r_cast hr_lo _
  have hhi' : Real.exp (r : ℝ) ^ (2 ^ k) ≤ ((hi_r : ℝ)) ^ (2 ^ k) :=
    pow_le_pow_left₀ (le_trans hlo_r_cast hr_lo) hr_hi _
  have hlo_cast : (lo : ℝ) ≤ ((lo_r : ℝ)) ^ (2 ^ k) := by exact_mod_cast hlo
  have hhi_cast : ((hi_r : ℝ)) ^ (2 ^ k) ≤ (hi : ℝ) := by exact_mod_cast hhi
  rw [hexp]
  exact ⟨le_trans hlo_cast hlo', le_trans hhi' hhi_cast⟩

/-- Turn a pair of certified `exp` brackets for the endpoints into a `log`
bracket for the point, via the `exp`/`log` adjunction. -/
theorem log_enclosure_of_exp_bounds {x lo hi : ℚ} (hx : 0 < (x : ℝ))
    (hlo : Real.exp (lo : ℝ) ≤ (x : ℝ)) (hhi : (x : ℝ) ≤ Real.exp (hi : ℝ)) :
    (lo : ℝ) ≤ Real.log (x : ℝ) ∧ Real.log (x : ℝ) ≤ (hi : ℝ) := by
  constructor
  · rw [Real.le_log_iff_exp_le hx]; exact hlo
  · rw [Real.log_le_iff_le_exp hx]; exact hhi

/-- Monotone endpoint lift for `exp`: order on rational endpoints transfers to a
bracket for `exp` of a real point between them. -/
theorem exp_mono_enclosure {x : ℝ} {lo hi : ℚ}
    (hlo : (lo : ℝ) ≤ x) (hhi : x ≤ (hi : ℝ)) :
    Real.exp (lo : ℝ) ≤ Real.exp x ∧ Real.exp x ≤ Real.exp (hi : ℝ) :=
  ⟨Real.exp_le_exp.2 hlo, Real.exp_le_exp.2 hhi⟩

/-- Monotone endpoint lift for `log` on the positive reals. -/
theorem log_mono_enclosure {x lo hi : ℝ} (hlo_pos : 0 < lo)
    (hlo : lo ≤ x) (hhi : x ≤ hi) :
    Real.log lo ≤ Real.log x ∧ Real.log x ≤ Real.log hi := by
  have hx_pos : 0 < x := lt_of_lt_of_le hlo_pos hlo
  exact ⟨Real.log_le_log hlo_pos hlo, Real.log_le_log hx_pos hhi⟩

/-! ## 4. Domain-specific monotonicity and control bridges -/

/-! ### Target A: Arrhenius rate in log space

With `k = A * exp(-(Ea / (R * T)))`, `log k = log A - Ea / (R * T)`. On the
positive domain `Ea / (R * T)` increases in `Ea` and decreases in `T`, so the
log-rate is enclosed by combining the extreme endpoints. -/
theorem arrhenius_log_enclosure {A A_lo A_hi Ea Ea_lo Ea_hi R T T_lo T_hi : ℝ}
    (hA_lo_pos : 0 < A_lo) (hA_lo : A_lo ≤ A) (hA_hi : A ≤ A_hi)
    (hEa_lo : Ea_lo ≤ Ea) (hEa_hi : Ea ≤ Ea_hi) (hEa_lo_nonneg : 0 ≤ Ea_lo)
    (hR_pos : 0 < R) (hT_lo_pos : 0 < T_lo) (hT_lo : T_lo ≤ T) (hT_hi : T ≤ T_hi) :
    Real.log A_lo - Ea_hi / (R * T_lo)
        ≤ Real.log (A * Real.exp (-(Ea / (R * T))))
      ∧ Real.log (A * Real.exp (-(Ea / (R * T))))
        ≤ Real.log A_hi - Ea_lo / (R * T_hi) := by
  have hA_pos : 0 < A := lt_of_lt_of_le hA_lo_pos hA_lo
  have hT_pos : 0 < T := lt_of_lt_of_le hT_lo_pos hT_lo
  have hRT_lo_pos : 0 < R * T_lo := mul_pos hR_pos hT_lo_pos
  have hRT_pos : 0 < R * T := mul_pos hR_pos hT_pos
  have hRT_hi_pos : 0 < R * T_hi := mul_pos hR_pos (lt_of_lt_of_le hT_pos hT_hi)
  have hEa_nonneg : 0 ≤ Ea := le_trans hEa_lo_nonneg hEa_lo
  -- rewrite the log of the product
  have hlog : Real.log (A * Real.exp (-(Ea / (R * T))))
      = Real.log A - Ea / (R * T) := by
    rw [Real.log_mul (ne_of_gt hA_pos) (Real.exp_ne_zero _), Real.log_exp]
    ring
  rw [hlog]
  -- bound log A
  have hlogA_lo : Real.log A_lo ≤ Real.log A := Real.log_le_log hA_lo_pos hA_lo
  have hlogA_hi : Real.log A ≤ Real.log A_hi := Real.log_le_log hA_pos hA_hi
  -- bound the ratio Ea / (R * T) from both sides
  -- numerator monotone up, denominator (via T) monotone up => ratio bounded
  have hRT_le : R * T_lo ≤ R * T := by nlinarith [hR_pos, hT_lo]
  have hRT_le' : R * T ≤ R * T_hi := by nlinarith [hR_pos, hT_hi]
  -- lower endpoint of ratio: Ea_lo / (R * T_hi) ≤ Ea / (R * T)
  have hratio_lo : Ea_lo / (R * T_hi) ≤ Ea / (R * T) :=
    div_le_div₀ hEa_nonneg hEa_lo hRT_pos hRT_le'
  -- upper endpoint of ratio: Ea / (R * T) ≤ Ea_hi / (R * T_lo)
  have hratio_hi : Ea / (R * T) ≤ Ea_hi / (R * T_lo) :=
    div_le_div₀ (le_trans hEa_nonneg hEa_hi) hEa_hi hRT_lo_pos hRT_le
  constructor <;> linarith

/-! ### Target B: electrolysis Tafel + ohmic polarization

`E(j) = Erev + b * ln(j / j0) + j * Rohm`. With `j0_hi ≤ j_lo` the current
ratio satisfies `j / j0 ≥ 1`, so the logarithmic overpotential is nonnegative
and every term is bracketed monotonically. -/
theorem polarization_enclosure
    {Erev Erev_lo Erev_hi b b_lo b_hi j0 j0_lo j0_hi j j_lo j_hi
      Rohm Rohm_lo Rohm_hi : ℝ}
    (hErev_lo : Erev_lo ≤ Erev) (hErev_hi : Erev ≤ Erev_hi)
    (hb_lo_nonneg : 0 ≤ b_lo) (hb_lo : b_lo ≤ b) (hb_hi : b ≤ b_hi)
    (hj0_lo_pos : 0 < j0_lo) (hj0_lo : j0_lo ≤ j0) (hj0_hi : j0 ≤ j0_hi)
    (hj_lo_pos : 0 < j_lo) (hj_lo : j_lo ≤ j) (hj_hi : j ≤ j_hi)
    (hratio_ge_one : j0_hi ≤ j_lo)
    (hRohm_lo_nonneg : 0 ≤ Rohm_lo) (hRohm_lo : Rohm_lo ≤ Rohm) (hRohm_hi : Rohm ≤ Rohm_hi) :
    Erev_lo + b_lo * Real.log (j_lo / j0_hi) + j_lo * Rohm_lo
        ≤ Erev + b * Real.log (j / j0) + j * Rohm
      ∧ Erev + b * Real.log (j / j0) + j * Rohm
        ≤ Erev_hi + b_hi * Real.log (j_hi / j0_lo) + j_hi * Rohm_hi := by
  have hj0_pos : 0 < j0 := lt_of_lt_of_le hj0_lo_pos hj0_lo
  have hj_pos : 0 < j := lt_of_lt_of_le hj_lo_pos hj_lo
  have hj0_hi_pos : 0 < j0_hi := lt_of_lt_of_le hj0_pos hj0_hi
  have hj0_lo_le_hi : j0_lo ≤ j0_hi := le_trans hj0_lo hj0_hi
  -- current ratio endpoints (both ≥ 1)
  have hratio_lo_pos : 0 < j_lo / j0_hi := div_pos hj_lo_pos hj0_hi_pos
  have hr_lo : j_lo / j0_hi ≤ j / j0 := div_le_div₀ hj_pos.le hj_lo hj0_pos hj0_hi
  have hr_hi : j / j0 ≤ j_hi / j0_lo :=
    div_le_div₀ (le_trans hj_pos.le hj_hi) hj_hi hj0_lo_pos hj0_lo
  -- log of the ratio: nonneg at the lower endpoint, monotone across
  have hlog_lo_nonneg : 0 ≤ Real.log (j_lo / j0_hi) := by
    apply Real.log_nonneg
    rw [le_div_iff₀ hj0_hi_pos, one_mul]
    exact hratio_ge_one
  have hlog_lo : Real.log (j_lo / j0_hi) ≤ Real.log (j / j0) :=
    Real.log_le_log hratio_lo_pos hr_lo
  have hlog_hi : Real.log (j / j0) ≤ Real.log (j_hi / j0_lo) :=
    Real.log_le_log (div_pos hj_pos hj0_pos) hr_hi
  have hlog_mid_nonneg : 0 ≤ Real.log (j / j0) := le_trans hlog_lo_nonneg hlog_lo
  -- Tafel term: product of nonnegatives, bracketed on both factors
  have htafel_lo : b_lo * Real.log (j_lo / j0_hi) ≤ b * Real.log (j / j0) :=
    mul_le_mul hb_lo hlog_lo hlog_lo_nonneg (le_trans hb_lo_nonneg hb_lo)
  have htafel_hi : b * Real.log (j / j0) ≤ b_hi * Real.log (j_hi / j0_lo) :=
    mul_le_mul hb_hi hlog_hi hlog_mid_nonneg (le_trans hb_lo_nonneg (le_trans hb_lo hb_hi))
  -- ohmic term: product of nonnegatives
  have hohm_lo : j_lo * Rohm_lo ≤ j * Rohm :=
    mul_le_mul hj_lo hRohm_lo hRohm_lo_nonneg hj_pos.le
  have hohm_hi : j * Rohm ≤ j_hi * Rohm_hi :=
    mul_le_mul hj_hi hRohm_hi (le_trans hRohm_lo_nonneg hRohm_lo) (le_trans hj_pos.le hj_hi)
  constructor <;> linarith

/-! ### Target C: Gronwall deviation budget and robust-CBF residual margin

The Gronwall bound `d0 * exp(Lf τ) + (δ / Lf) * (exp(Lf τ) - 1)` is replaced by
a certified rational upper bound on `exp(Lf τ)`. The expanding (`Lf > 0`) and
contracting (`Lf < 0`) cases differ in which exponential endpoint maximises the
`δ / Lf` term, since that coefficient flips sign. -/

/-- Expanding case (`Lf > 0`): both the `d0` and the shift term grow with
`exp(Lf τ)`, so the certified upper bracket `e_hi` on the exponential yields an
upper bound on the whole budget. -/
theorem gronwall_budget_pos_upper {d0 δ Lf τ e_hi : ℝ}
    (hd0 : 0 ≤ d0) (hδ : 0 ≤ δ) (hLf : 0 < Lf) (_hτ : 0 ≤ τ)
    (he_hi : Real.exp (Lf * τ) ≤ e_hi) :
    d0 * Real.exp (Lf * τ) + (δ / Lf) * (Real.exp (Lf * τ) - 1)
      ≤ d0 * e_hi + (δ / Lf) * (e_hi - 1) := by
  have hshift_nonneg : 0 ≤ δ / Lf := div_nonneg hδ hLf.le
  have h1 : d0 * Real.exp (Lf * τ) ≤ d0 * e_hi := mul_le_mul_of_nonneg_left he_hi hd0
  have h2 : (δ / Lf) * (Real.exp (Lf * τ) - 1) ≤ (δ / Lf) * (e_hi - 1) :=
    mul_le_mul_of_nonneg_left (by linarith) hshift_nonneg
  linarith

/-- Contracting case (`Lf < 0`): the shift coefficient `δ / Lf` is nonpositive,
so the second term is maximised by the *lower* exponential bracket `e_lo`, while
the `d0` term still uses the upper bracket `e_hi`. -/
theorem gronwall_budget_neg_upper {d0 δ Lf τ e_lo e_hi : ℝ}
    (hd0 : 0 ≤ d0) (hδ : 0 ≤ δ) (hLf : Lf < 0) (_hτ : 0 ≤ τ)
    (he_lo : e_lo ≤ Real.exp (Lf * τ)) (he_hi : Real.exp (Lf * τ) ≤ e_hi) :
    d0 * Real.exp (Lf * τ) + (δ / Lf) * (Real.exp (Lf * τ) - 1)
      ≤ d0 * e_hi + (δ / Lf) * (e_lo - 1) := by
  have hshift_nonpos : δ / Lf ≤ 0 := div_nonpos_of_nonneg_of_nonpos hδ hLf.le
  have h1 : d0 * Real.exp (Lf * τ) ≤ d0 * e_hi := mul_le_mul_of_nonneg_left he_hi hd0
  -- decreasing the exponential argument increases (δ/Lf) * (· - 1) when δ/Lf ≤ 0
  have h2 : (δ / Lf) * (Real.exp (Lf * τ) - 1) ≤ (δ / Lf) * (e_lo - 1) :=
    mul_le_mul_of_nonpos_left (by linarith) hshift_nonpos
  linarith

/-- Robust control-barrier residual margin, mirroring the control-paper lemma
`robust_cbf_residual_nonneg_of_lipschitz`: a Lipschitz residual perturbation
bounded by the worst-case state/input deviations stays nonnegative when the
reference residual dominates that budget. -/
theorem robust_cbf_budget_nonneg {res res_ref Lx Lu dx du dX dU : ℝ}
    (hLx : 0 ≤ Lx) (hLu : 0 ≤ Lu)
    (hres : |res - res_ref| ≤ Lx * dx + Lu * du)
    (hdx : dx ≤ dX) (hdu : du ≤ dU)
    (hmargin : Lx * dX + Lu * dU ≤ res_ref) : 0 ≤ res := by
  rw [abs_le] at hres
  have hx : Lx * dx ≤ Lx * dX := mul_le_mul_of_nonneg_left hdx hLx
  have hu : Lu * du ≤ Lu * dU := mul_le_mul_of_nonneg_left hdu hLu
  linarith [hres.1]

end FormalChemLab.M1
