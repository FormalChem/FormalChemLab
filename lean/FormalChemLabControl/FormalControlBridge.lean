/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: FormalChemLab contributors
-/
import FormalChemLab
import ControlPaperLib.DigitalImplementation.ExactZOHDiscretization
import ControlPaperLib.Safety.HighOrderCBF
import ControlPaperLib.Stability.LyapunovAndISS

/-! Conditional local hold, barrier and discrete stability certificates. -/

namespace FormalChemLab.Bridge

open ControlPaperLib.Foundations ControlPaperLib.DigitalImplementation
open ControlPaperLib.Safety ControlPaperLib.Stability
open Matrix Set

/-- The exact step is for the linear surrogate. The plant needs a separate
trajectory error bound and a tube contained in the safe set throughout the hold. -/
theorem rat_zoh_local_hold {n m : ℕ} (A : Matrix (Fin n) (Fin n) ℝ)
    (B : Matrix (Fin n) (Fin m) ℝ) (u : Fin m → ℝ) (phase : M4.PhaseSpec)
    (clock : M5.Timing) {dt L radius : ℚ}
    (dwell : phase.endTime - phase.startTime = dt) (period : clock.tau = dt)
    (x y : ℝ → Fin n → ℝ) (safe : Set (Fin n → ℝ))
    (linear : ∀ t ∈ Icc 0 clock.tau,
      HasDerivWithinAt y (A *ᵥ y t + B *ᵥ u) (Icc 0 clock.tau) t)
    (initial : y 0 = x 0)
    (remainder : ∀ t ∈ Icc 0 clock.tau, ‖x t - y t‖ ≤ (L : ℝ) * t)
    (budget : L * dt ≤ radius) (lip : 0 ≤ L)
    (tube : ∀ t ∈ Icc 0 clock.tau, ∀ z, ‖z - y t‖ ≤ (radius : ℝ) → z ∈ safe) :
    ‖x clock.tau - (zohMatrixA A clock.tau *ᵥ x 0 + zohMatrixB A B clock.tau *ᵥ u)‖ ≤
      (radius : ℝ) ∧
    ∀ t ∈ Icc 0 ((phase.endTime - phase.startTime : ℚ) : ℝ), x t ∈ safe := by
  have bound (t : ℝ) (ht : t ∈ Icc 0 clock.tau) : ‖x t - y t‖ ≤ (radius : ℝ) := by
    refine (remainder t ht).trans ((mul_le_mul_of_nonneg_left ht.2 ?_).trans ?_)
    · exact_mod_cast lip
    · rw [period]
      exact_mod_cast budget
  have hz := exact_zoh_step_formula A B (a := 0) clock.period.le u y (by simpa using linear)
  rw [zero_add, initial] at hz
  rw [← hz, dwell, ← period]
  exact ⟨bound _ ⟨clock.period.le, le_rfl⟩, fun t ht => tube t ht _ (bound t ht)⟩

/-- Every accepted rational command must cover the top residual between samples. -/
theorem rat_filtered_hocbf {r : ℕ} {γ : Fin r → ℝ} {ψ : Fin (r + 1) → ℝ → ℝ}
    (chain : IsLinearHOCBFChain r γ ψ) (init : ∀ k : Fin r, 0 ≤ ψ k.castSucc 0)
    {a b lo hi nom u : ℕ → ℚ}
    (sat : ∀ k, M5.satHalfSpace1D (a k) (b k) (lo k) (hi k) (nom k) = .ok (u k))
    {dt : ℚ} (period : 0 < dt)
    (cover : ∀ k : ℕ, ∀ t ∈ Ico ((k : ℝ) * dt) ((k + 1 : ℝ) * dt),
      ((a k * u k - b k : ℚ) : ℝ) ≤ ψ (Fin.last r) t) :
    ∀ k : Fin (r + 1), ∀ t ≥ 0, 0 ≤ ψ k t := by
  refine hocbf_chain_nonneg chain ?_ init
  intro t ht
  have hp : (0 : ℝ) < dt := by exact_mod_cast period
  let k := ⌊t / (dt : ℝ)⌋₊
  have lower : (k : ℝ) * dt ≤ t := (le_div_iff₀ hp).mp (Nat.floor_le (div_nonneg ht hp.le))
  have upper : t < (k + 1 : ℝ) * dt := (div_lt_iff₀ hp).mp (Nat.lt_floor_add_one _)
  have residual := sub_nonneg.mpr (M5.satHalfSpace1D_sound (sat k)).2.2.1
  exact le_trans (by exact_mod_cast residual) (cover k t ⟨lower, upper⟩)

theorem rat_discrete_iss {E W : Type*} [NormedAddCommGroup E]
    {f : E → ℝ → W → E} {V : E → ℝ} {x : ℕ → E} {w : ℕ → W} {a : E}
    {u : ℕ → ℝ} {α β : ℝ} {ρ γ B : ℚ}
    (hα : 0 < α) (hβ : 0 < β) (hr : 0 ≤ ρ) (hc : ρ < 1) (hg : 0 ≤ γ)
    (energy : ∀ z, α * ‖z‖ ^ 2 ≤ V z ∧ V z ≤ β * ‖z‖ ^ 2)
    (step : ∀ z v d, V (f z v d) ≤ (ρ : ℝ) * V z + (γ : ℝ) * ‖v‖ ^ 2)
    (sol : IsDiscreteSolution f a u w x) (inputs : ∀ k, ‖u k‖ ≤ (B : ℝ)) :
    ∀ k : ℕ, α * ‖x k‖ ^ 2 ≤ (ρ : ℝ) ^ k * (β * ‖a‖ ^ 2) +
      (γ : ℝ) * (B : ℝ) ^ 2 / (1 - (ρ : ℝ)) :=
  (discrete_iss_ultimate_bound hα hβ (by exact_mod_cast hr) (by exact_mod_cast hc)
    (by exact_mod_cast hg) energy step sol inputs).1

end FormalChemLab.Bridge
