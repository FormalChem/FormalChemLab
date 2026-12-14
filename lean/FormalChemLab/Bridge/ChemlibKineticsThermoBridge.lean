/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: FormalChemLab contributors
-/
import FormalChemLab.Uncertainty.CertFoundations
import FormalChemLab.Guardrails.GuardrailFoundations
import Chemlib.Kinetics.ArrheniusLaw
import Chemlib.Kinetics.DetailedBalance
import Chemlib.Foundations.Stoichiometry
import Chemlib.Foundations.Farkas
import Chemlib.Thermodynamics.OpenThermodynamics
import Chemlib.ChemicalEngineering.Reactors

/-! Rational enclosures and witnesses for kinetic and thermodynamic constraints. -/

namespace FormalChemLab.Bridge

open Chemlib.Kinetics.ArrheniusLaw Chemlib.Kinetics.DetailedBalance
open Chemlib.Foundations.Stoichiometry Chemlib.Foundations.Farkas
open Chemlib.Thermodynamics Chemlib.ChemicalEngineering.Reactors

theorem rat_arrhenius_log_enclosure (a e t : M1.RatInterval) {A E T R : ℝ}
    (ha : 0 < a.lo) (he : 0 ≤ e.lo) (ht : 0 < t.lo) (hr : 0 < R)
    (hA : a.mem A) (hE : e.mem E) (hT : t.mem T) :
    0 < arrhenius A E R T ∧
    Real.log a.lo - e.hi / (R * t.lo) ≤ Real.log (arrhenius A E R T) ∧
    Real.log (arrhenius A E R T) ≤ Real.log a.hi - e.lo / (R * t.hi) := by
  have pos : (0 : ℝ) < a.lo := by exact_mod_cast ha
  exact ⟨arrhenius_pos (pos.trans_le hA.1), M1.arrhenius_log_enclosure pos hA.1 hA.2
    hE.1 hE.2 (by exact_mod_cast he) hr (by exact_mod_cast ht) hT.1 hT.2⟩

theorem rat_arrhenius_range (t : M1.RatInterval) {A E R T : ℝ}
    (ha : 0 < A) (he : 0 < E) (hr : 0 < R) (ht : 0 < t.lo) (h : t.mem T) :
    arrhenius A E R t.lo ≤ arrhenius A E R T ∧ arrhenius A E R T ≤ arrhenius A E R t.hi := by
  have pos : (0 : ℝ) < t.lo := by exact_mod_cast ht
  have mono := (arrhenius_strictMonoOn_of_pos ha he hr).monotoneOn
  have hp := pos.trans_le h.1
  exact ⟨mono pos hp h.1, mono hp (hp.trans_le h.2) h.2⟩

theorem stoich_imbalance_refutes_conservation {m n k : ℕ}
    (E : ElementMatrix (Fin m) (Fin n)) (S : StoichMatrix (Fin n) (Fin k)) (r : Fin k)
    (h : ∃ e, (∑ j, E e j * S j r) ≠ 0) : E * S ≠ 0 := by
  intro hz
  exact M3.stoich_imbalance_refutes_balanced (nu := fun j => S j r) (E := E) h
    (fun e => (elementBalanced_iff_mul_eq_zero E S).mpr hz e r)

theorem signed_row_dual_witness {m n : ℕ} (A : Matrix (Fin m) (Fin n) ℤ)
    (h : ∃ e, (∀ j, 0 ≤ A e j) ∧ ∃ j, 0 < A e j) :
    ∃ y : Fin m → ℝ, (∀ j, 0 ≤ ((A.map Int.cast).transpose.mulVec y) j) ∧
      ∃ j, 0 < ((A.map Int.cast).transpose.mulVec y) j := by
  by_contra hn
  obtain ⟨k, hk, he⟩ := (stiemke_int A).mpr hn
  exact M3.signed_row_refutes_pos_balancing (A := A) h
    ⟨fun j => k j, fun j => show (0 : ℤ) < (k j : ℤ) by exact_mod_cast hk j, he⟩

theorem rat_triangle_balance {q : ℚ} (hq : 0 < q) :
    (∃ x, Balanced triangle (triangleRates q (by exact_mod_cast hq)) x) ↔ q = 6 := by
  rw [exists_balanced_iff_productCycle, triangle_product_iff]
  norm_num [triangleRates]
  exact_mod_cast (eq_comm : (6 : ℚ) = q ↔ q = 6)

theorem rat_wegscheider_closed_loop {X Y R : Type*} [Fintype X] [Fintype Y] [Fintype R]
    {N : OpenStoichiometry X Y R} {K : PositiveKinetics X R}
    (L : LocalDetailedBalance N K) (A : ActivityKinetics N K) (hd : K.domain.Nonempty)
    (c : R → ℚ) (hx : blockFlux N.nuX (fun r => c r) = 0)
    (hy : blockFlux N.nuY (fun r => c r) = 0)
    (he : ∑ r, (c r : ℝ) * (N.nuElectron r : ℝ) = 0) :
    ∑ r, (c r : ℝ) * Real.log (A.kForward r / A.kReverse r) = 0 :=
  wegscheider_closed_loop L A hd (fun r => c r) hx hy he

theorem rat_residence_time (b : M1.RatInterval) (hlo : 0 < b.lo) (hhi : b.hi < 1)
    {X k : ℝ} (hx : b.mem X) (hk : 0 < k) {N : ℕ} (hn : 1 ≤ N) :
    tauPFRFirstOrder k X < tauNCSTRFirstOrder k N X :=
  tauPFRFirstOrder_lt_tauNCSTRFirstOrder hk
    ⟨lt_of_lt_of_le (by exact_mod_cast hlo) hx.1, lt_of_le_of_lt hx.2 (by exact_mod_cast hhi)⟩ hn

theorem rat_semenov_no_steady (b : M1.RatInterval) (h : semenovCrit < b.lo)
    {ψ : ℝ} (hp : b.mem ψ) (θ : ℝ) : θ < ψ * Real.exp θ :=
  semenov_no_steady_of_gt (h.trans_le hp.1) θ

end FormalChemLab.Bridge
