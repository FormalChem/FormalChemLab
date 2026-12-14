/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: FormalChemLab contributors
-/
module

import Mathlib.Tactic.FinCases
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
public import FormalChemLab.Uncertainty.CertFoundations

/-! Stoichiometric, kinetic and mechanical guardrails. -/

@[expose] public section

noncomputable section

namespace FormalChemLab.M3

/-! ## Element and charge balance -/

theorem stoich_imbalance_refutes_balanced {m n : ℕ}
    {E : Fin m → Fin n → ℤ} {nu : Fin n → ℤ}
    (h : ∃ e, (∑ j, E e j * nu j) ≠ 0) :
    ¬ (∀ e, ∑ j, E e j * nu j = 0) := by
  obtain ⟨e, he⟩ := h
  exact fun hb => he (hb e)

private theorem positive_row_sum {n : ℕ} {a c : Fin n → ℤ}
    (ha : ∀ j, 0 ≤ a j) (hp : ∃ j, 0 < a j) (hc : ∀ j, 0 < c j) :
    0 < ∑ j, a j * c j := by
  obtain ⟨j, hj⟩ := hp
  exact Finset.sum_pos' (fun i _ => mul_nonneg (ha i) (hc i).le)
    ⟨j, Finset.mem_univ _, mul_pos hj (hc j)⟩

theorem signed_row_refutes_pos_balancing {m k : ℕ} {A : Fin m → Fin k → ℤ}
    (h : ∃ e, (∀ j, 0 ≤ A e j) ∧ ∃ j, 0 < A e j) :
    ¬ ∃ c : Fin k → ℤ, (∀ j, 0 < c j) ∧ ∀ e, ∑ j, A e j * c j = 0 := by
  obtain ⟨e, ha, hp⟩ := h
  rintro ⟨c, hc, hb⟩
  exact (positive_row_sum ha hp hc).ne' (hb e)

theorem signed_row_nonpos_refutes_pos_balancing {m k : ℕ} {A : Fin m → Fin k → ℤ}
    (h : ∃ e, (∀ j, A e j ≤ 0) ∧ ∃ j, A e j < 0) :
    ¬ ∃ c : Fin k → ℤ, (∀ j, 0 < c j) ∧ ∀ e, ∑ j, A e j * c j = 0 := by
  obtain ⟨e, ha, j, hj⟩ := h
  rintro ⟨c, hc, hb⟩
  apply signed_row_refutes_pos_balancing (A := fun i k => -A i k)
    ⟨e, fun k => neg_nonneg.mpr (ha k), j, neg_pos.mpr hj⟩
  exact ⟨c, hc, fun i => by simp [neg_mul, Finset.sum_neg_distrib, hb i]⟩

theorem row_sign_refutes_pos_balancing {m r p : ℕ}
    {ER : Fin m → Fin r → ℤ} {EP : Fin m → Fin p → ℤ}
    (h : ∃ e, (∀ i, 0 ≤ ER e i) ∧ (∀ j, EP e j ≤ 0) ∧
      ((∃ i, 0 < ER e i) ∨ (∃ j, EP e j < 0))) :
    ¬ ∃ (a : Fin r → ℤ) (b : Fin p → ℤ), (∀ i, 0 < a i) ∧ (∀ j, 0 < b j) ∧
      ∀ e, ∑ i, ER e i * a i = ∑ j, EP e j * b j := by
  obtain ⟨e, hr, hp, hstrict⟩ := h
  rintro ⟨a, b, ha, hb, heq⟩
  rcases hstrict with h | ⟨j, hj⟩
  · have hle : ∑ j, EP e j * b j ≤ 0 :=
      Finset.sum_nonpos fun j _ => mul_nonpos_of_nonpos_of_nonneg (hp j) (hb j).le
    exact (positive_row_sum hr h ha).not_ge ((heq e).trans_le hle)
  · have hge : 0 ≤ ∑ i, ER e i * a i :=
      Finset.sum_nonneg fun i _ => mul_nonneg (hr i) (ha i).le
    have hlt := positive_row_sum (a := fun i => -EP e i)
      (fun i => neg_nonneg.mpr (hp i)) ⟨j, neg_pos.mpr hj⟩ hb
    simp only [neg_mul, Finset.sum_neg_distrib, neg_pos] at hlt
    exact hlt.not_ge (hge.trans_eq (heq e))

theorem row_sign_opposite_refutes_pos_balancing {m r p : ℕ}
    {ER : Fin m → Fin r → ℤ} {EP : Fin m → Fin p → ℤ}
    (h : ∃ e, (∀ i, ER e i ≤ 0) ∧ (∀ j, 0 ≤ EP e j) ∧
      ((∃ i, ER e i < 0) ∨ (∃ j, 0 < EP e j))) :
    ¬ ∃ (a : Fin r → ℤ) (b : Fin p → ℤ), (∀ i, 0 < a i) ∧ (∀ j, 0 < b j) ∧
      ∀ e, ∑ i, ER e i * a i = ∑ j, EP e j * b j := by
  obtain ⟨e, hr, hp, hs⟩ := h
  rintro ⟨a, b, ha, hb, heq⟩
  exact row_sign_refutes_pos_balancing (ER := EP) (EP := ER)
    ⟨e, hp, hr, hs.symm⟩ ⟨b, a, hb, ha, fun i => (heq i).symm⟩

/-! ## Barrier and enthalpy projections -/

theorem arrhenius_barrier_enthalpy_consistent {Af Ar Eaf Ear dH R T : ℝ}
    (hf : 0 < Af) (hr : 0 < Ar) (hR : 0 < R) (hT : 0 < T) (hH : Eaf - Ear = dH) :
    Real.log ((Af * Real.exp (-(Eaf / (R * T)))) / (Ar * Real.exp (-(Ear / (R * T))))) =
      Real.log (Af / Ar) - dH / (R * T) := by
  rw [Real.log_div (by positivity) (by positivity), Real.log_mul hf.ne' (Real.exp_pos _).ne',
    Real.log_mul hr.ne' (Real.exp_pos _).ne', Real.log_exp, Real.log_exp,
    Real.log_div hf.ne' hr.ne', ← hH]
  field_simp [hR.ne', hT.ne']
  ring

def affineX (x_hat y_hat z_hat : ℝ) : ℝ := (2 * x_hat + y_hat + z_hat) / 3
def affineY (x_hat y_hat z_hat : ℝ) : ℝ := (x_hat + 2 * y_hat - z_hat) / 3
def affineZ (x_hat y_hat z_hat : ℝ) : ℝ := (x_hat - y_hat + 2 * z_hat) / 3

def barrierDistSq (x y z u v t : ℝ) : ℝ := (x - u) ^ 2 + (y - v) ^ 2 + (z - t) ^ 2

theorem barrier_affine_proj_feasible (x_hat y_hat z_hat : ℝ) :
    affineX x_hat y_hat z_hat - affineY x_hat y_hat z_hat = affineZ x_hat y_hat z_hat := by
  unfold affineX affineY affineZ
  ring

private theorem barrier_minimum {x y z u v t cost best extra : ℝ}
    (hi : cost = best + barrierDistSq x y z u v t + extra) (he : 0 ≤ extra)
    (same : x = u → y = v → z = t → cost = best) :
    best ≤ cost ∧ (cost = best ↔ x = u ∧ y = v ∧ z = t) := by
  unfold barrierDistSq at hi
  have hx := sq_nonneg (x - u)
  have hy := sq_nonneg (y - v)
  have hz := sq_nonneg (z - t)
  refine ⟨by linarith, ?_, fun ⟨h, k, l⟩ => same h k l⟩
  intro h
  exact ⟨sub_eq_zero.mp (sq_eq_zero_iff.mp (by linarith : (x - u) ^ 2 = 0)),
    sub_eq_zero.mp (sq_eq_zero_iff.mp (by linarith : (y - v) ^ 2 = 0)),
    sub_eq_zero.mp (sq_eq_zero_iff.mp (by linarith : (z - t) ^ 2 = 0))⟩

theorem barrier_affine_proj_optimal (x_hat y_hat z_hat : ℝ) (x y z : ℝ) (hz : x - y = z) :
    let u := affineX x_hat y_hat z_hat
    let v := affineY x_hat y_hat z_hat
    let t := affineZ x_hat y_hat z_hat
    let cost := barrierDistSq x y z x_hat y_hat z_hat
    let best := barrierDistSq u v t x_hat y_hat z_hat
    cost = best + barrierDistSq x y z u v t ∧ best ≤ cost ∧
      (cost = best ↔ x = u ∧ y = v ∧ z = t) := by
  intro u v t cost best
  have hi : cost = best + barrierDistSq x y z u v t := by
    dsimp [cost, best, u, v, t, barrierDistSq, affineX, affineY, affineZ]
    rw [← hz]
    ring
  refine ⟨hi, barrier_minimum (extra := 0) (hi.trans (add_zero _).symm) le_rfl ?_⟩
  intro hx hy ht
  dsimp [cost, best]
  rw [hx, hy, ht]

structure BarrierConeKKT (x_hat y_hat z_hat x_star y_star z_star mu_x mu_y : ℝ) : Prop where
  hz_star : x_star - y_star = z_star
  hx_star : 0 ≤ x_star
  hy_star : 0 ≤ y_star
  hmu_x_def : mu_x = 2 * x_star - y_star - (x_hat + z_hat)
  hmu_y_def : mu_y = -x_star + 2 * y_star - (y_hat - z_hat)
  hmu_x_nonneg : 0 ≤ mu_x
  hmu_y_nonneg : 0 ≤ mu_y
  hcs_x : mu_x * x_star = 0
  hcs_y : mu_y * y_star = 0

theorem barrier_cone_kkt_optimal {x_hat y_hat z_hat x_star y_star z_star mu_x mu_y : ℝ}
    (hz_star : x_star - y_star = z_star) (hx_star : 0 ≤ x_star) (hy_star : 0 ≤ y_star)
    (hmu_x_def : mu_x = 2 * x_star - y_star - (x_hat + z_hat))
    (hmu_y_def : mu_y = -x_star + 2 * y_star - (y_hat - z_hat))
    (hmu_x_nonneg : 0 ≤ mu_x) (hmu_y_nonneg : 0 ≤ mu_y)
    (hcs_x : mu_x * x_star = 0) (hcs_y : mu_y * y_star = 0)
    (x y z : ℝ) (hz : x - y = z) (hx : 0 ≤ x) (hy : 0 ≤ y) :
    let cost := barrierDistSq x y z x_hat y_hat z_hat
    let best := barrierDistSq x_star y_star z_star x_hat y_hat z_hat
    cost = best + barrierDistSq x y z x_star y_star z_star + 2 * (mu_x * x + mu_y * y) ∧
      best ≤ cost ∧ (cost = best ↔ x = x_star ∧ y = y_star ∧ z = z_star) := by
  intro cost best
  have hk : BarrierConeKKT x_hat y_hat z_hat x_star y_star z_star mu_x mu_y :=
    ⟨hz_star, hx_star, hy_star, hmu_x_def, hmu_y_def, hmu_x_nonneg, hmu_y_nonneg, hcs_x, hcs_y⟩
  have hi : cost = best + barrierDistSq x y z x_star y_star z_star +
      2 * (mu_x * x + mu_y * y) := by
    dsimp [cost, best, barrierDistSq]
    rw [← hz, ← hk.hz_star]
    have hc : mu_x * x_star + mu_y * y_star = 0 := by rw [hk.hcs_x, hk.hcs_y, add_zero]
    rw [← sub_zero (mu_x * x + mu_y * y), ← hc, hk.hmu_x_def, hk.hmu_y_def]
    ring
  have he := add_nonneg (mul_nonneg hk.hmu_x_nonneg hx) (mul_nonneg hk.hmu_y_nonneg hy)
  refine ⟨hi, barrier_minimum hi (mul_nonneg (by norm_num) he) ?_⟩
  intro h k l
  dsimp [cost, best]
  rw [h, k, l]

theorem barrier_cone_region_sound_1 {x_hat y_hat z_hat : ℝ}
    (hx : 0 ≤ affineX x_hat y_hat z_hat) (hy : 0 ≤ affineY x_hat y_hat z_hat) :
    BarrierConeKKT x_hat y_hat z_hat (affineX x_hat y_hat z_hat) (affineY x_hat y_hat z_hat)
      (affineZ x_hat y_hat z_hat) 0 0 := by
  refine ⟨barrier_affine_proj_feasible .., hx, hy, ?_, ?_, le_rfl, le_rfl, zero_mul _, zero_mul _⟩
  all_goals unfold affineX affineY; ring

theorem barrier_cone_region_sound_2 {x_hat y_hat z_hat : ℝ}
    (hx : affineX x_hat y_hat z_hat < 0) (hq : 0 < y_hat - z_hat) :
    BarrierConeKKT x_hat y_hat z_hat 0 ((y_hat - z_hat) / 2) (-((y_hat - z_hat) / 2))
      (-3 / 2 * affineX x_hat y_hat z_hat) 0 := by
  refine ⟨zero_sub _, le_rfl, by linarith, ?_, by ring, ?_, le_rfl, mul_zero _, zero_mul _⟩
  · unfold affineX
    ring
  · linarith

theorem barrier_cone_region_sound_3 {x_hat y_hat z_hat : ℝ}
    (hy : affineY x_hat y_hat z_hat < 0) (hp : 0 < x_hat + z_hat) :
    BarrierConeKKT x_hat y_hat z_hat ((x_hat + z_hat) / 2) 0 ((x_hat + z_hat) / 2)
      0 (-3 / 2 * affineY x_hat y_hat z_hat) := by
  refine ⟨sub_zero _, by linarith, le_rfl, by ring, ?_, le_rfl, ?_, zero_mul _, mul_zero _⟩
  · unfold affineY
    ring
  · linarith

theorem barrier_cone_region_sound_4 {x_hat y_hat z_hat : ℝ}
    (hp : x_hat + z_hat ≤ 0) (hq : y_hat - z_hat ≤ 0) :
    BarrierConeKKT x_hat y_hat z_hat 0 0 0 (-(x_hat + z_hat)) (-(y_hat - z_hat)) := by
  exact ⟨sub_zero _, le_rfl, le_rfl, by ring, by ring, neg_nonneg.mpr hp, neg_nonneg.mpr hq,
    mul_zero _, mul_zero _⟩

/-! ## Orthogonal projections on finite arrays -/

private theorem projection_of_orthogonal {n : ℕ} {cost best gap mixed : Fin n → ℝ}
    {same : Fin n → Prop}
    (hexpand : ∀ i, cost i = best i + gap i - 2 * mixed i)
    (horth : ∑ i, mixed i = 0)
    (hgap : ∀ i, 0 ≤ gap i) (hzero : ∀ i, gap i = 0 ↔ same i) :
    (∑ i, cost i) = (∑ i, best i) + (∑ i, gap i) ∧
    (∑ i, best i) ≤ (∑ i, cost i) ∧ ((∑ i, cost i) = (∑ i, best i) ↔ ∀ i, same i) := by
  have hi : (∑ i, cost i) = (∑ i, best i) + ∑ i, gap i := by
    simp_rw [hexpand, Finset.sum_sub_distrib, Finset.sum_add_distrib, ← Finset.mul_sum,
      horth, mul_zero, sub_zero]
  refine ⟨hi, hi.symm ▸ ?_, ?_⟩
  · exact le_add_of_nonneg_right (Finset.sum_nonneg fun i _ => hgap i)
  · rw [hi, add_eq_left, Finset.sum_eq_zero_iff_of_nonneg (fun i _ => hgap i)]
    simp only [Finset.mem_univ, forall_const, hzero]

private theorem sum_pairing_zero {n m : ℕ} {M : Fin n → Fin m → ℝ} {v : Fin n → ℝ}
    (hv : ∀ j, ∑ i, M i j * v i = 0) (a : Fin m → ℝ) :
    ∑ i, v i * (∑ j, M i j * a j) = 0 := by
  simp_rw [Finset.mul_sum, ← mul_assoc, mul_comm (v _) (M _ _)]
  rw [Finset.sum_comm]
  simp_rw [← Finset.sum_mul, hv, zero_mul, Finset.sum_const_zero]

theorem cycle_proj_pythagorean_optimal {n m : ℕ} {w : Fin n → ℝ} {C : Fin n → Fin m → ℝ}
    {x_hat x_star : Fin n → ℝ} {lam : Fin m → ℝ}
    (hw : ∀ r, 0 < w r) (hfeas : ∀ c, ∑ r, C r c * x_star r = 0)
    (hkkt : ∀ r, w r * (x_hat r - x_star r) = ∑ c, C r c * lam c)
    (y : Fin n → ℝ) (hy : ∀ c, ∑ r, C r c * y r = 0) :
    let cost := ∑ r, w r * (y r - x_hat r) ^ 2
    let best := ∑ r, w r * (x_star r - x_hat r) ^ 2
    cost = best + (∑ r, w r * (y r - x_star r) ^ 2) ∧ best ≤ cost ∧
      (cost = best ↔ ∀ r, y r = x_star r) := by
  intro cost best
  refine projection_of_orthogonal
    (mixed := fun r => (y r - x_star r) * (w r * (x_hat r - x_star r))) ?_ ?_ ?_ ?_
  · intro r
    ring
  · simp_rw [hkkt]
    apply sum_pairing_zero (M := C) (v := fun r => y r - x_star r) _ lam
    intro c
    simp_rw [mul_sub, Finset.sum_sub_distrib, hy, hfeas, sub_self]
  · exact fun r => mul_nonneg (hw r).le (sq_nonneg _)
  · intro r
    simp [(hw r).ne', sub_eq_zero]

theorem cycle_violation_witness {n m : ℕ} {C : Fin n → Fin m → ℝ} {x_hat : Fin n → ℝ}
    (h : ∃ c, (∑ r, C r c * x_hat r) ≠ 0) :
    ¬ (∀ c, ∑ r, C r c * x_hat r = 0) := by
  obtain ⟨c, hc⟩ := h
  exact fun hb => hc (hb c)

theorem stoich_cycle_orthogonality_of_ker {ns n m : ℕ}
    {S : Fin ns → Fin n → ℝ} {C : Fin n → Fin m → ℝ}
    (hker : ∀ s c, ∑ r, S s r * C r c = 0) (g : Fin ns → ℝ) :
    ∀ c, ∑ r, C r c * (∑ s, S s r * g s) = 0 :=
  fun c => sum_pairing_zero (M := fun r s => S s r) (v := fun r => C r c)
    (fun s => hker s c) g

/-! ## Three-dimensional force and torque balance -/

abbrev Vec3 := Fin 3 → ℝ

def dot3 (a b : Vec3) : ℝ := a 0 * b 0 + a 1 * b 1 + a 2 * b 2
def normSq3 (a : Vec3) : ℝ := dot3 a a

def cross3 (a b : Vec3) : Vec3 :=
  ![a 1 * b 2 - a 2 * b 1, a 2 * b 0 - a 0 * b 2, a 0 * b 1 - a 1 * b 0]

theorem cross3_dot_swap (b r v : Vec3) : dot3 (cross3 b r) v = dot3 b (cross3 r v) := by
  simp [dot3, cross3]
  ring

theorem cross3_add_left (a b c : Vec3) : cross3 (a + b) c = cross3 a c + cross3 b c := by
  funext k
  fin_cases k <;> simp [cross3] <;> ring

theorem cross3_add_right (a b c : Vec3) : cross3 a (b + c) = cross3 a b + cross3 a c := by
  funext k
  fin_cases k <;> simp [cross3] <;> ring

theorem cross3_sub_left (a b c : Vec3) : cross3 (a - b) c = cross3 a c - cross3 b c := by
  funext k
  fin_cases k <;> simp [cross3] <;> ring

theorem cross3_sub_right (a b c : Vec3) : cross3 a (b - c) = cross3 a b - cross3 a c := by
  funext k
  fin_cases k <;> simp [cross3] <;> ring

theorem cross3_sum_left {N : ℕ} (u : Fin N → Vec3) (v : Vec3) :
    cross3 (∑ i, u i) v = ∑ i, cross3 (u i) v := by
  funext k
  fin_cases k <;> simp [cross3, Finset.sum_apply, Finset.sum_mul, Finset.sum_sub_distrib]

theorem cross3_sum_right {N : ℕ} (u : Vec3) (v : Fin N → Vec3) :
    cross3 u (∑ i, v i) = ∑ i, cross3 u (v i) := by
  funext k
  fin_cases k <;> simp [cross3, Finset.sum_apply, Finset.mul_sum, Finset.sum_sub_distrib]

theorem rigid_body_torque_origin_invariant {N : ℕ} {R F : Fin N → Vec3} {Rbar : Vec3}
    (hforce : ∀ k, ∑ i, F i k = 0)
    (htorque : ∀ k, ∑ i, cross3 (fun j => R i j - Rbar j) (F i) k = 0)
    (O : Vec3) : ∀ k, ∑ i, cross3 (fun j => R i j - O j) (F i) k = 0 := by
  have hsum : ∑ i, F i = 0 := by
    funext k
    rw [Finset.sum_apply, hforce]
    rfl
  have hshift (i : Fin N) : (fun j => R i j - O j) =
      (fun j => R i j - Rbar j) + (Rbar - O) := by
    funext j
    simp
  intro k
  simp_rw [hshift, cross3_add_left, Pi.add_apply, Finset.sum_add_distrib, htorque, zero_add]
  rw [← Finset.sum_apply, ← cross3_sum_right, hsum]
  fin_cases k <;> simp [cross3]

private theorem dot3_sum_zero {N : ℕ} (a : Vec3) (v : Fin N → Vec3)
    (h : ∀ k, ∑ i, v i k = 0) : ∑ i, dot3 a (v i) = 0 := by
  simp [dot3, Finset.sum_add_distrib, ← Finset.mul_sum, h]

private theorem normSq3_eq_sum (a : Vec3) : normSq3 a = ∑ k, (a k) ^ 2 := by
  simp [normSq3, dot3, Fin.sum_univ_three, sq]

private theorem normSq3_expand (u v w : Vec3) :
    normSq3 (u - w) = normSq3 (v - w) + normSq3 (u - v) - 2 * dot3 (w - v) (u - v) := by
  simp only [normSq3, dot3, Pi.sub_apply]
  ring

theorem rigid_body_proj_pythagorean_optimal {N : ℕ} {Rtilde F_hat F_star : Fin N → Vec3}
    {a_star b_star : Vec3}
    (hforce : ∀ k, ∑ i, F_star i k = 0)
    (htorque : ∀ k, ∑ i, cross3 (Rtilde i) (F_star i) k = 0)
    (hkkt : ∀ i k, F_hat i k - F_star i k = a_star k + cross3 b_star (Rtilde i) k)
    (G : Fin N → Vec3) (hGforce : ∀ k, ∑ i, G i k = 0)
    (hGtorque : ∀ k, ∑ i, cross3 (Rtilde i) (G i) k = 0) :
    let cost := ∑ i, normSq3 (fun k => G i k - F_hat i k)
    let best := ∑ i, normSq3 (fun k => F_star i k - F_hat i k)
    cost = best + (∑ i, normSq3 (fun k => G i k - F_star i k)) ∧ best ≤ cost ∧
      (cost = best ↔ ∀ i k, G i k = F_star i k) := by
  intro cost best
  let v (i : Fin N) := G i - F_star i
  have hv : ∀ k, ∑ i, v i k = 0 := by
    intro k
    simp [v, Finset.sum_sub_distrib, hGforce, hforce]
  have ht : ∀ k, ∑ i, cross3 (Rtilde i) (v i) k = 0 := by
    intro k
    simp [v, cross3_sub_right, Finset.sum_sub_distrib, hGtorque, htorque]
  refine projection_of_orthogonal (gap := fun i => normSq3 (v i))
    (mixed := fun i => dot3 (F_hat i - F_star i) (v i))
    (fun i => normSq3_expand (G i) (F_star i) (F_hat i)) ?_ ?_ ?_
  · have hdot (i : Fin N) : dot3 (F_hat i - F_star i) (v i) =
        dot3 a_star (v i) + dot3 b_star (cross3 (Rtilde i) (v i)) := by
      rw [← cross3_dot_swap]
      simp only [dot3, Pi.sub_apply, hkkt]
      ring
    simp_rw [hdot, Finset.sum_add_distrib, dot3_sum_zero a_star v hv,
      dot3_sum_zero b_star (fun i => cross3 (Rtilde i) (v i)) ht, zero_add]
  · intro i
    rw [normSq3_eq_sum]
    exact Finset.sum_nonneg fun _ _ => sq_nonneg _
  · intro i
    rw [normSq3_eq_sum, Finset.sum_eq_zero_iff_of_nonneg (fun _ _ => sq_nonneg _)]
    simp [v, sub_eq_zero]

/-! ## Sample-local rejection witnesses -/

theorem path_work_exceeds_bound_refutes {W_trap E_L E_0 eps : ℝ}
    (h : |W_trap + (E_L - E_0)| > eps) : ¬ (|W_trap + (E_L - E_0)| ≤ eps) :=
  h.not_ge

theorem loop_work_exceeds_bound_refutes {W_loop eps : ℝ}
    (h : |W_loop| > eps) : ¬ (|W_loop| ≤ eps) :=
  h.not_ge

theorem antisym_jacobian_nonzero_refutes_conservative {d : ℕ} {J : Fin d → Fin d → ℝ}
    (h : ∃ a b, J a b - J b a ≠ 0) : ¬ (∀ a b, J a b = J b a) := by
  obtain ⟨a, b, hab⟩ := h
  exact fun hs => hab (sub_eq_zero.mpr (hs a b))

theorem pair_coupled_antisym_norm_pos {gamma normSq_u normSq_v dot_uv : ℝ}
    (hg : gamma ≠ 0) (h : dot_uv ^ 2 < normSq_u * normSq_v) :
    0 < 2 * gamma ^ 2 * (normSq_u * normSq_v - dot_uv ^ 2) :=
  mul_pos (mul_pos (by norm_num) (sq_pos_of_ne_zero hg)) (sub_pos.mpr h)

end FormalChemLab.M3

end
