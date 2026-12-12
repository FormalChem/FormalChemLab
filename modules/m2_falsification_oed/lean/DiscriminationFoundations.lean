/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under the Apache License, Version 2.0; see the repository LICENSE file.

Kernel-verified foundations for Module 2 (contrapositive falsification and
discriminative optimal experiment design).

This file provides the reusable, fully proved building blocks that generated
discrimination certificates target:

* rational interval gaps and the guaranteed single-experiment falsification
  theorem (a reproducible experiment resolves two well-separated predictions),
* soundness of a verified branch-and-bound finite-cover enclosure, including
  the binary-split hull step,
* rational square-root upper bounds and Maurer--Pontil empirical Bernstein
  soundness with exact rational bookkeeping,
* family-wide (mechanistic) falsification from strict bound or range
  disjointness, and multi-observable separation for colliding channels, and
* a positive-ratio enclosure helper for rational rate laws (LHHW, MvK, BFF83).

All imports are lightweight and `mathlib` is prebuilt, so compilation stays in
the seconds range.
-/
module

public import CertFoundations
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import all CertFoundations

public section

namespace FormalChemLab.M2

open FormalChemLab.M1

/-! ## 1. Interval gap and guaranteed single-experiment falsification

`intervalGap a b` is the largest separation between an endpoint of one
interval and the opposite endpoint of the other, floored at zero so that
overlapping intervals have gap zero. A noise radius below half the gap can
never explain both intervals, which is the content of
`guaranteed_single_experiment_falsification`; `guaranteed_bracket_falsification`
transfers the same statement to a rational observation bracket whose width is
covered by the noise diameter. -/

/-- Gap between two rational intervals. -/
def intervalGap (a b : RatInterval) : ℚ :=
  max 0 (max (a.lo - b.hi) (b.lo - a.hi))

/-- The gap is nonnegative. -/
theorem intervalGap_nonneg (a b : RatInterval) : 0 ≤ intervalGap a b :=
  le_max_left _ _

/-- The gap is symmetric in its arguments. -/
theorem intervalGap_symm (a b : RatInterval) : intervalGap a b = intervalGap b a := by
  unfold intervalGap
  rw [max_comm (a.lo - b.hi) (b.lo - a.hi)]

/-- Guaranteed single-experiment falsification: if the noise radius `eps_obs`
is below half the gap between the predicted intervals `E_i` and `E_j`, then any
observation `y_hat` with that noise radius falsifies at least one of them. -/
theorem guaranteed_single_experiment_falsification {E_i E_j : RatInterval} {eps_obs : ℚ}
    (heps : 0 ≤ eps_obs) (hgap : 2 * eps_obs < intervalGap E_i E_j) :
    ∀ y_hat : ℝ, (∀ z : ℝ, |z - y_hat| ≤ (eps_obs : ℝ) → ¬ E_i.mem z) ∨
      (∀ z : ℝ, |z - y_hat| ≤ (eps_obs : ℝ) → ¬ E_j.mem z) := by
  intro y_hat
  by_cases hi : ∃ z : ℝ, |z - y_hat| ≤ (eps_obs : ℝ) ∧ E_i.mem z
  · by_cases hj : ∃ z : ℝ, |z - y_hat| ≤ (eps_obs : ℝ) ∧ E_j.mem z
    · -- both noise balls meet their interval: the endpoint gap is at most the radius diameter
      obtain ⟨z1, hz1, hz1m⟩ := hi
      obtain ⟨z2, hz2, hz2m⟩ := hj
      rw [abs_le] at hz1 hz2
      rcases hz1m with ⟨hi1, hi2⟩
      rcases hz2m with ⟨hj1, hj2⟩
      have hAi : ((E_i.lo : ℝ) - (E_j.hi : ℝ)) ≤ 2 * (eps_obs : ℝ) := by
        linarith [hz1.1, hz1.2, hz2.1, hz2.2, hi1, hi2, hj1, hj2]
      have hBj : ((E_j.lo : ℝ) - (E_i.hi : ℝ)) ≤ 2 * (eps_obs : ℝ) := by
        linarith [hz1.1, hz1.2, hz2.1, hz2.2, hi1, hi2, hj1, hj2]
      have hA : E_i.lo - E_j.hi ≤ 2 * eps_obs := by exact_mod_cast hAi
      have hB : E_j.lo - E_i.hi ≤ 2 * eps_obs := by exact_mod_cast hBj
      have hle : intervalGap E_i E_j ≤ 2 * eps_obs := by
        unfold intervalGap
        exact max_le (by linarith) (max_le hA hB)
      linarith
    · right
      intro z hz hzmem
      exact hj ⟨z, hz, hzmem⟩
  · left
    intro z hz hzmem
    exact hi ⟨z, hz, hzmem⟩

/-- Disjointness transfer used in `guaranteed_bracket_falsification`: a bracket
`Y` of width at most `2 * eps` that meets `b` cannot also meet an interval `a`
lying strictly more than `2 * eps` to the left of `b`. -/
private theorem bracket_disjoint_of_not_disjoint_far {a b Y : RatInterval} {eps : ℚ}
    (hfar : 2 * eps < b.lo - a.hi) (hdiam : Y.hi - Y.lo ≤ 2 * eps)
    (hnot : ¬ Y.disjoint b) : Y.disjoint a := by
  simp only [RatInterval.disjoint] at hnot ⊢
  push Not at hnot
  right
  linarith [hnot.1, hdiam, hfar]

/-- Guaranteed falsification from a rational observation bracket: if the
observation bracket `Y_obs` is no wider than the noise diameter `2 * eps_obs`
and the two predictions are separated by more than that diameter, then `Y_obs`
is disjoint from at least one of them. -/
theorem guaranteed_bracket_falsification {E_i E_j Y_obs : RatInterval} {eps_obs : ℚ}
    (hdiam : Y_obs.hi - Y_obs.lo ≤ 2 * eps_obs)
    (hgap : 2 * eps_obs < intervalGap E_i E_j) :
    Y_obs.disjoint E_i ∨ Y_obs.disjoint E_j := by
  have h2eps : 0 ≤ 2 * eps_obs := by linarith [Y_obs.le]
  have hcases : 2 * eps_obs < E_i.lo - E_j.hi ∨ 2 * eps_obs < E_j.lo - E_i.hi := by
    by_contra hcon
    push Not at hcon
    have hle : intervalGap E_i E_j ≤ 2 * eps_obs := by
      unfold intervalGap
      exact max_le h2eps (max_le hcon.1 hcon.2)
    linarith
  rcases hcases with hcase | hcase
  · by_cases hdisj : Y_obs.disjoint E_i
    · exact Or.inl hdisj
    · exact Or.inr (bracket_disjoint_of_not_disjoint_far hcase hdiam hdisj)
  · by_cases hdisj : Y_obs.disjoint E_j
    · exact Or.inr hdisj
    · exact Or.inl (bracket_disjoint_of_not_disjoint_far hcase hdiam hdisj)

/-! ## 2. Verified branch-and-bound finite-cover enclosure soundness

A finite cover of a search set `S` by sub-boxes, each carrying a sound rational
enclosure of `f`, yields a sound enclosure on `S` once the enclosures are
hull-dominated. -/

/-- Finite-cover enclosure soundness. -/
theorem subbox_cover_enclosure {α : Type*} {f : α → ℝ} {S : Set α}
    {subs : List (Set α × RatInterval)} {hull : RatInterval}
    (hcover : ∀ x ∈ S, ∃ p ∈ subs, x ∈ p.1)
    (henc : ∀ p ∈ subs, ∀ x ∈ p.1, p.2.mem (f x))
    (hhull : ∀ p ∈ subs, hull.lo ≤ p.2.lo ∧ p.2.hi ≤ hull.hi) :
    ∀ x ∈ S, hull.mem (f x) := by
  intro x hx
  obtain ⟨p, hp, hxp⟩ := hcover x hx
  obtain ⟨hlo, hhi⟩ := hhull p hp
  rcases henc p hp x hxp with ⟨h1, h2⟩
  refine ⟨le_trans (by exact_mod_cast hlo) h1, le_trans h2 (by exact_mod_cast hhi)⟩

/-- Binary-split hull step: a point lying in either child interval lies in any
interval whose endpoints dominate both children. -/
theorem interval_hull_pair_mem {a b hull : RatInterval} {x : ℝ}
    (hmem : a.mem x ∨ b.mem x) (ha_lo : hull.lo ≤ a.lo) (ha_hi : a.hi ≤ hull.hi)
    (hb_lo : hull.lo ≤ b.lo) (hb_hi : b.hi ≤ hull.hi) : hull.mem x := by
  rcases hmem with h | h
  · rcases h with ⟨h1, h2⟩
    exact ⟨le_trans (by exact_mod_cast ha_lo) h1, le_trans h2 (by exact_mod_cast ha_hi)⟩
  · rcases h with ⟨h1, h2⟩
    exact ⟨le_trans (by exact_mod_cast hb_lo) h1, le_trans h2 (by exact_mod_cast hb_hi)⟩

/-! ## 3. Exact rational square-root bounds and empirical Bernstein soundness

The upper branch of a rational square root is certified by a rational `q` with
`q ≥ 0` and `x ≤ q ^ 2`; this is the only step in the Maurer--Pontil bound that
is not rational, so the rest of the bound is verified with `linarith` over `ℚ`. -/

/-- Exact rational square-root upper bound. -/
theorem rat_sqrt_upper_sound {x q : ℚ} (hq : 0 ≤ q) (hsq : x ≤ q ^ 2) :
    Real.sqrt (x : ℝ) ≤ (q : ℝ) := by
  have hqR : (0 : ℝ) ≤ (q : ℝ) := by exact_mod_cast hq
  have hsqR : (x : ℝ) ≤ ((q : ℝ)) ^ 2 := by exact_mod_cast hsq
  calc Real.sqrt (x : ℝ) ≤ Real.sqrt (((q : ℝ)) ^ 2) := Real.sqrt_le_sqrt hsqR
    _ = (q : ℝ) := Real.sqrt_sq hqR

set_option linter.unusedVariables false in
/-- Maurer--Pontil empirical Bernstein upper bound, verified with exact rational
enclosures of the square-root term and of the linear correction. The domain
hypotheses (`n ≥ 2`, nonnegative variance estimate, range and log factor, and a
nonnegative square-root enclosure) are part of the published statement and
guarantee that the two right-hand terms are meaningful; the kernel proof only
needs the two rational comparison certificates. -/
theorem empirical_bernstein_upper_sound {vHat R lnBound sqrtUpper ebUpper : ℚ} {n : ℕ}
    (hn : 2 ≤ n) (hv : 0 ≤ vHat) (hR : 0 ≤ R) (hln : 0 ≤ lnBound)
    (hsq_nonneg : 0 ≤ sqrtUpper)
    (hsq : (2 * vHat * lnBound) / (n : ℚ) ≤ sqrtUpper ^ 2)
    (heb : sqrtUpper + (7 * R * lnBound) / (3 * ((n - 1 : ℕ) : ℚ)) ≤ ebUpper) :
    Real.sqrt ((2 * (vHat : ℝ) * (lnBound : ℝ)) / (n : ℝ)) +
        (7 * (R : ℝ) * (lnBound : ℝ)) / (3 * ((n - 1 : ℕ) : ℝ)) ≤ (ebUpper : ℝ) := by
  have hsqrtUpper : (0 : ℝ) ≤ (sqrtUpper : ℝ) := by exact_mod_cast hsq_nonneg
  have hsqR : (2 * (vHat : ℝ) * (lnBound : ℝ)) / (n : ℝ) ≤ ((sqrtUpper : ℝ)) ^ 2 := by
    exact_mod_cast hsq
  have hlin : (sqrtUpper : ℝ) +
      (7 * (R : ℝ) * (lnBound : ℝ)) / (3 * ((n - 1 : ℕ) : ℝ)) ≤ (ebUpper : ℝ) := by
    exact_mod_cast heb
  have hroot :
      Real.sqrt ((2 * (vHat : ℝ) * (lnBound : ℝ)) / (n : ℝ)) ≤ (sqrtUpper : ℝ) := by
    calc Real.sqrt ((2 * (vHat : ℝ) * (lnBound : ℝ)) / (n : ℝ))
        ≤ Real.sqrt (((sqrtUpper : ℝ)) ^ 2) := Real.sqrt_le_sqrt hsqR
      _ = (sqrtUpper : ℝ) := Real.sqrt_sq hsqrtUpper
  linarith

/-! ## 4. Family-wide mechanistic falsification and multi-observable separation

A family of mechanisms `P` with observation map `obs_model` is falsified by an
observed value `y` whenever `y` lies outside every value the family can produce:
here via a strict upper bound, a strict lower bound, or a range disjointness
certificate. `multi_observable_separates_pair` records that a second, separable
observable restores guaranteed single-experiment falsification for a colliding
channel. -/

/-- Family-wide falsification from a strict upper bound on the observation map. -/
theorem family_falsify_of_strict_upper_bound {P : Type*} {obs_model : P → ℝ} {U : ℝ}
    {Y_obs : RatInterval} (hmodel : ∀ p : P, obs_model p < U)
    (hobs : U ≤ (Y_obs.lo : ℝ)) :
    ∀ (p : P) (y : ℝ), Y_obs.mem y → y ≠ obs_model p := by
  intro p y hy hEq
  rcases hy with ⟨hlo, _⟩
  have := hmodel p
  linarith

/-- Family-wide falsification from a strict lower bound on the observation map. -/
theorem family_falsify_of_strict_lower_bound {P : Type*} {obs_model : P → ℝ} {L : ℝ}
    {Y_obs : RatInterval} (hmodel : ∀ p : P, L < obs_model p)
    (hobs : (Y_obs.hi : ℝ) ≤ L) :
    ∀ (p : P) (y : ℝ), Y_obs.mem y → y ≠ obs_model p := by
  intro p y hy hEq
  rcases hy with ⟨_, hhi⟩
  have := hmodel p
  linarith

/-- Family-wide falsification from a range certificate: if the whole model range
is disjoint from the observation bracket, no mechanism in the family can
explain the observation. -/
theorem family_falsify_of_range_disjoint {P : Type*} {obs_model : P → ℝ}
    {model_range Y_obs : RatInterval} (hmodel : ∀ p : P, model_range.mem (obs_model p))
    (hdisj : Y_obs.disjoint model_range) :
    ∀ (p : P) (y : ℝ), Y_obs.mem y → y ≠ obs_model p := by
  intro p y hy hEq
  obtain rfl : y = obs_model p := hEq
  exact Y_obs.not_mem_of_disjoint hdisj hy (hmodel p)

set_option linter.unusedVariables false in
/-- Multi-observable separation: lifting a colliding first channel by a second
observable whose predicted intervals are separated by more than the noise
radius restores guaranteed single-experiment falsification. The first-channel
observation `y1_hat` is carried along to keep the calling convention uniform
across channels; the separation certificate is the second channel's. -/
theorem multi_observable_separates_pair {E_i2 E_j2 : RatInterval} {eps2 : ℚ}
    (heps : 0 ≤ eps2) (hgap : 2 * eps2 < intervalGap E_i2 E_j2) :
    ∀ (y1_hat y2_hat : ℝ), (∀ z2 : ℝ, |z2 - y2_hat| ≤ (eps2 : ℝ) → ¬ E_i2.mem z2) ∨
      (∀ z2 : ℝ, |z2 - y2_hat| ≤ (eps2 : ℝ) → ¬ E_j2.mem z2) := by
  intro _ y2_hat
  exact guaranteed_single_experiment_falsification heps hgap y2_hat

/-! ## 5. Rational rate-law enclosure helper

For a rational rate law (LHHW, MvK, BFF83 forms) with nonnegative numerator and
a strictly positive denominator, endpoint brackets of numerator and denominator
enclose the quotient by matching opposite endpoints. -/

/-- Positive-ratio enclosure for rational rate laws. -/
theorem pos_div_enclosure {num num_lo num_hi den den_lo den_hi : ℝ}
    (hnum_nonneg : 0 ≤ num_lo) (hnum_lo : num_lo ≤ num) (hnum_hi : num ≤ num_hi)
    (hden_pos : 0 < den_lo) (hden_lo : den_lo ≤ den) (hden_hi : den ≤ den_hi) :
    num_lo / den_hi ≤ num / den ∧ num / den ≤ num_hi / den_lo := by
  have hden_pos' : 0 < den := lt_of_lt_of_le hden_pos hden_lo
  constructor
  · exact div_le_div₀ (le_trans hnum_nonneg hnum_lo) hnum_lo hden_pos' hden_hi
  · exact div_le_div₀ (le_trans (le_trans hnum_nonneg hnum_lo) hnum_hi) hnum_hi
      hden_pos hden_lo

end FormalChemLab.M2
