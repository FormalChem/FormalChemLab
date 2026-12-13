module
public import Mathlib
public import GuardrailFoundations
import all GuardrailFoundations

set_option maxHeartbeats 3000000
public section
namespace FormalChemLab.M3.CertA

-- m3a-0-raw-exact_integer
-- C,H,N,O,charge
theorem balanced :
    let E := (![![2, 2], ![3, 3], ![3, 3], ![1, 1], ![0, 0]] : Fin 5 → Fin 2 → ℤ)
    let nu := (![-1, 1] : Fin 2 → ℤ)
    (∀ e, ∑ j, E e j * nu j = 0) := by decide

-- m3a-0-raw-affine_only
theorem arrhenius (Af Ar R T : ℝ) (hf : 0 < Af) (hr : 0 < Ar)
    (hR : 0 < R) (hT : 0 < T) :
    ((121648710234663/2500000000000) : ℝ) - (45628785803561/2000000000000) = (258450911920847/10000000000000) ∧
    Real.log ((Af * Real.exp (-((121648710234663/2500000000000) / (R * T)))) / (Ar * Real.exp (-((45628785803561/2000000000000) / (R * T))))) =
      Real.log (Af / Ar) - (258450911920847/10000000000000) / (R * T) := by
  have he : ((121648710234663/2500000000000) : ℝ) - (45628785803561/2000000000000) = (258450911920847/10000000000000) := by norm_num
  exact ⟨he, arrhenius_barrier_enthalpy_consistent hf hr hR hT he⟩

-- m3a-412-raw-exact_integer
-- C,H,N,charge
theorem chargeImbalance :
    let E := (![![2, 2], ![4, 4], ![4, 4], ![0, 1]] : Fin 4 → Fin 2 → ℤ)
    let nu := (![-1, 1] : Fin 2 → ℤ)
    ¬ (∀ e, ∑ j, E e j * nu j = 0) := by
  intro E nu
  exact stoich_imbalance_refutes_balanced (E := E) (nu := nu) ⟨3, by decide⟩

-- m3a-0-atom_drop-exact_integer
-- C,H,N,O,charge
theorem atom_drop :
    let E := (![![2, 2], ![3, 2], ![3, 3], ![1, 1], ![0, 0]] : Fin 5 → Fin 2 → ℤ)
    let nu := (![-1, 1] : Fin 2 → ℤ)
    ¬ (∀ e, ∑ j, E e j * nu j = 0) := by
  intro E nu
  exact stoich_imbalance_refutes_balanced (E := E) (nu := nu) ⟨1, by decide⟩

-- m3a-0-charge_shift-exact_integer
-- C,H,N,O,charge
theorem charge_shift :
    let E := (![![2, 2], ![3, 3], ![3, 3], ![1, 1], ![0, 1]] : Fin 5 → Fin 2 → ℤ)
    let nu := (![-1, 1] : Fin 2 → ℤ)
    ¬ (∀ e, ∑ j, E e j * nu j = 0) := by
  intro E nu
  exact stoich_imbalance_refutes_balanced (E := E) (nu := nu) ⟨4, by decide⟩

-- m3a-0-unbalanceable-exact_integer
-- C,H,N,O,charge
theorem unbalanceable :
    let er := (![![2], ![3], ![3], ![1], ![0]] : Fin 5 → Fin 1 → ℤ)
    let ep := (![![0], ![3], ![3], ![1], ![0]] : Fin 5 → Fin 1 → ℤ)
    ¬ ∃ (a : Fin 1 → ℤ) (b : Fin 1 → ℤ),
      (∀ i, 0 < a i) ∧ (∀ j, 0 < b j) ∧
      ∀ e, ∑ i, er e i * a i = ∑ j, ep e j * b j := by
  intro er ep
  exact row_sign_refutes_pos_balancing (ER := er) (EP := ep)
    ⟨0, by decide, by decide, Or.inl ⟨0, by decide⟩⟩

-- m3a-0-independent-affine_only
theorem affine (a b c : ℝ) (hc : a - b = c) :
    ((3407/75) : ℝ) - (4813/300) = (1763/60) ∧
    (let cost := barrierDistSq a b c (1074/25) (1851/100) (637/20)
     let best := barrierDistSq (3407/75) (4813/300) (1763/60) (1074/25) (1851/100) (637/20)
     cost = best + barrierDistSq a b c (3407/75) (4813/300) (1763/60) ∧ best ≤ cost ∧
       (cost = best ↔ a = (3407/75) ∧ b = (4813/300) ∧ c = (1763/60))) := by
  have hx : affineX (1074/25) (1851/100) (637/20) = (3407/75) := by norm_num [affineX]
  have hy : affineY (1074/25) (1851/100) (637/20) = (4813/300) := by norm_num [affineY]
  have hz : affineZ (1074/25) (1851/100) (637/20) = (1763/60) := by norm_num [affineZ]
  rw [← hx, ← hy, ← hz]
  exact ⟨barrier_affine_proj_feasible .., barrier_affine_proj_optimal _ _ _ a b c hc⟩

-- m3a-0-independent-nonnegative_cone
theorem coneRegion1 :
    BarrierConeKKT (1074/25) (1851/100) (637/20) (3407/75) (4813/300) (1763/60) (0) (0) ∧
    ∀ a b c : ℝ, a - b = c → 0 ≤ a → 0 ≤ b →
      let cost := barrierDistSq a b c (1074/25) (1851/100) (637/20)
      let best := barrierDistSq (3407/75) (4813/300) (1763/60) (1074/25) (1851/100) (637/20)
      best ≤ cost ∧ (cost = best ↔ a = (3407/75) ∧ b = (4813/300) ∧ c = (1763/60)) := by
  have hk : BarrierConeKKT (1074/25) (1851/100) (637/20) (3407/75) (4813/300) (1763/60) (0) (0) := by
    have h := barrier_cone_region_sound_1 (x_hat := (1074/25)) (y_hat := (1851/100)) (z_hat := (637/20))
      (by norm_num [affineX, affineY]) (by norm_num [affineX, affineY])
    norm_num [affineX, affineY, affineZ] at h ⊢
    exact h
  refine ⟨hk, ?_⟩
  intro a b c hc ha hb
  exact (barrier_cone_kkt_optimal hk.hz_star hk.hx_star hk.hy_star hk.hmu_x_def hk.hmu_y_def
    hk.hmu_x_nonneg hk.hmu_y_nonneg hk.hcs_x hk.hcs_y a b c hc ha hb).2

-- m3a-5134-low_reverse-nonnegative_cone
theorem coneRegion3 :
    BarrierConeKKT (3357/50) (-249/50) (1728/25) (6813/100) (0) (6813/100) (0) (597/100) ∧
    ∀ a b c : ℝ, a - b = c → 0 ≤ a → 0 ≤ b →
      let cost := barrierDistSq a b c (3357/50) (-249/50) (1728/25)
      let best := barrierDistSq (6813/100) (0) (6813/100) (3357/50) (-249/50) (1728/25)
      best ≤ cost ∧ (cost = best ↔ a = (6813/100) ∧ b = (0) ∧ c = (6813/100)) := by
  have hk : BarrierConeKKT (3357/50) (-249/50) (1728/25) (6813/100) (0) (6813/100) (0) (597/100) := by
    have h := barrier_cone_region_sound_3 (x_hat := (3357/50)) (y_hat := (-249/50)) (z_hat := (1728/25))
      (by norm_num [affineX, affineY]) (by norm_num [affineX, affineY])
    norm_num [affineX, affineY, affineZ] at h ⊢
    exact h
  refine ⟨hk, ?_⟩
  intro a b c hc ha hb
  exact (barrier_cone_kkt_optimal hk.hz_star hk.hx_star hk.hy_star hk.hmu_x_def hk.hmu_y_def
    hk.hmu_x_nonneg hk.hmu_y_nonneg hk.hcs_x hk.hcs_y a b c hc ha hb).2

-- m3a-5134-reverse_direction-nonnegative_cone
theorem coneRegion2 :
    BarrierConeKKT (-249/50) (3357/50) (-1728/25) (0) (6813/100) (-6813/100) (597/100) (0) ∧
    ∀ a b c : ℝ, a - b = c → 0 ≤ a → 0 ≤ b →
      let cost := barrierDistSq a b c (-249/50) (3357/50) (-1728/25)
      let best := barrierDistSq (0) (6813/100) (-6813/100) (-249/50) (3357/50) (-1728/25)
      best ≤ cost ∧ (cost = best ↔ a = (0) ∧ b = (6813/100) ∧ c = (-6813/100)) := by
  have hk : BarrierConeKKT (-249/50) (3357/50) (-1728/25) (0) (6813/100) (-6813/100) (597/100) (0) := by
    have h := barrier_cone_region_sound_2 (x_hat := (-249/50)) (y_hat := (3357/50)) (z_hat := (-1728/25))
      (by norm_num [affineX, affineY]) (by norm_num [affineX, affineY])
    norm_num [affineX, affineY, affineZ] at h ⊢
    exact h
  refine ⟨hk, ?_⟩
  intro a b c hc ha hb
  exact (barrier_cone_kkt_optimal hk.hz_star hk.hx_star hk.hy_star hk.hmu_x_def hk.hmu_y_def
    hk.hmu_x_nonneg hk.hmu_y_nonneg hk.hcs_x hk.hcs_y a b c hc ha hb).2

-- m3a-1689-scaled_tenth-nonnegative_cone
theorem coneRegion4 :
    BarrierConeKKT (-351/100) (-403/100) (38/25) (0) (0) (0) (199/100) (111/20) ∧
    ∀ a b c : ℝ, a - b = c → 0 ≤ a → 0 ≤ b →
      let cost := barrierDistSq a b c (-351/100) (-403/100) (38/25)
      let best := barrierDistSq (0) (0) (0) (-351/100) (-403/100) (38/25)
      best ≤ cost ∧ (cost = best ↔ a = (0) ∧ b = (0) ∧ c = (0)) := by
  have hk : BarrierConeKKT (-351/100) (-403/100) (38/25) (0) (0) (0) (199/100) (111/20) := by
    have h := barrier_cone_region_sound_4 (x_hat := (-351/100)) (y_hat := (-403/100)) (z_hat := (38/25))
      (by norm_num [affineX, affineY]) (by norm_num [affineX, affineY])
    norm_num [affineX, affineY, affineZ] at h ⊢
    exact h
  refine ⟨hk, ?_⟩
  intro a b c hc ha hb
  exact (barrier_cone_kkt_optimal hk.hz_star hk.hx_star hk.hy_star hk.hmu_x_def hk.hmu_y_def
    hk.hmu_x_nonneg hk.hmu_y_nonneg hk.hcs_x hk.hcs_y a b c hc ha hb).2

#print axioms balanced
#print axioms arrhenius
#print axioms chargeImbalance
#print axioms atom_drop
#print axioms charge_shift
#print axioms unbalanceable
#print axioms affine
#print axioms coneRegion1
#print axioms coneRegion3
#print axioms coneRegion2
#print axioms coneRegion4

end FormalChemLab.M3.CertA
