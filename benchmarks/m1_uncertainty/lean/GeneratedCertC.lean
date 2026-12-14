module
public import FormalChemLab.Uncertainty.CertFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M1.TargetC
set_option maxHeartbeats 3000000

private theorem referenceExp :
    ((987480547071389/50000000000000000000000000 : ℚ) : ℝ) ≤ Real.exp ((-1750/71 : ℚ) : ℝ) ∧
    Real.exp ((-1750/71 : ℚ) : ℝ) ≤ ((1974961094142779/100000000000000000000000000 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((-875/2272 : ℚ) : ℝ)) (n := 19)
    (by norm_num) (by norm_num)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine FormalChemLab.M1.exp_enclosure_of_small_pow (x := -1750/71) (r := -875/2272) (k := 6)
    (lo_r := 6803667830186500827823/10000000000000000000000) (hi_r := 425229239386656301739/625000000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (987480547071389/50000000000000000000000000 : ℚ) ≤ (6803667830186500827823/10000000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (425229239386656301739/625000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (1974961094142779/100000000000000000000000000 : ℚ)
    norm_num

noncomputable def reference : ℝ :=
  2 * (365 - 355) - (1 * (350 - 355) +
    (50000/239) * 72000000000 * Real.exp (-8750 / 355) * (1/2) - (500/239) * (355 - 290))

theorem referenceBounds : 1224142387/100000000 ≤ reference ∧ reference ≤ 306035597/25000000 := by
  have h := referenceExp
  norm_num [reference] at h ⊢
  constructor <;> linarith only [h]

#print axioms referenceBounds

private theorem hotExp :
    ((1037378951516527/50000000000000000000000000 : ℚ) : ℝ) ≤ Real.exp ((-3493/142 : ℚ) : ℝ) ∧
    Real.exp ((-3493/142 : ℚ) : ℝ) ≤ ((414951580606611/20000000000000000000000000 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((-3493/9088 : ℚ) : ℝ)) (n := 19)
    (by norm_num) (by norm_num)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine FormalChemLab.M1.exp_enclosure_of_small_pow (x := -3493/142) (r := -3493/9088) (k := 6)
    (lo_r := 6808910350133199771477/10000000000000000000000) (hi_r := 3404455175066599885739/5000000000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (1037378951516527/50000000000000000000000000 : ℚ) ≤ (6808910350133199771477/10000000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (3404455175066599885739/5000000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (414951580606611/20000000000000000000000000 : ℚ)
    norm_num

-- Admissible parameter corner at the original reference, with zero input error.
theorem hotCornerNegative :
    (2 : ℝ) * (365 - 355) - (1 * (350 - 355) +
      (51500/239) * 73440000000 * Real.exp (-(17465/2) / 355) * (1/2) - (475/239) * (355 - 290)) < 0 := by
  have lower := hotExp.1
  norm_num at lower ⊢
  linarith only [lower]

#print axioms hotCornerNegative

private theorem fullTubeExp :
    ((269107178706767/125000000000000 : ℚ) : ℝ) ≤ Real.exp ((239623749/312500000 : ℚ) : ℝ) ∧
    Real.exp ((239623749/312500000 : ℚ) : ℝ) ≤ ((2152857429654137/1000000000000000 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((239623749/625000000 : ℚ) : ℝ)) (n := 14)
    (by norm_num) (by norm_num)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine FormalChemLab.M1.exp_enclosure_of_small_pow (x := 239623749/312500000) (r := 239623749/625000000) (k := 1)
    (lo_r := 7336309408779962913499/5000000000000000000000) (hi_r := 917038676097495406711/625000000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (269107178706767/125000000000000 : ℚ) ≤ (7336309408779962913499/5000000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 1)
    norm_num
  · change (917038676097495406711/625000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 1) ≤ (2152857429654137/1000000000000000 : ℚ)
    norm_num

theorem fullTube :
    (1/5 : ℝ) * Real.exp (239623749/6250000 * (1/50)) +
      (20802683/312500) / (239623749/6250000) * (Real.exp (239623749/6250000 * (1/50)) - 1) + (3/10) ≤ 34153169/12500000 := by
  have he : Real.exp ((239623749/6250000 : ℝ) * (1/50)) ≤ 2152857429654137/1000000000000000 := by
    have h := fullTubeExp.2
    norm_num at h ⊢
    exact h
  have h := FormalChemLab.M1.gronwall_budget_pos_upper (d0 := 1/5) (δ := 20802683/312500)
    (Lf := 239623749/6250000) (τ := 1/50) (by norm_num) (by norm_num) (by norm_num) (by norm_num) he
  exact (add_le_add_left h _).trans (by norm_num)

#print axioms fullTube

private theorem localTubeExp :
    ((267772106625713/200000000000000 : ℚ) : ℝ) ≤ Real.exp ((1459094519/5000000000 : ℚ) : ℝ) ∧
    Real.exp ((1459094519/5000000000 : ℚ) : ℝ) ≤ ((669430266564283/500000000000000 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((1459094519/5000000000 : ℚ) : ℝ)) (n := 13)
    (by norm_num) (by norm_num)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine FormalChemLab.M1.exp_enclosure_of_small_pow (x := 1459094519/5000000000) (r := 1459094519/5000000000) (k := 0)
    (lo_r := 13388605331285650937/10000000000000000000) (hi_r := 2677721066257130330383/2000000000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (267772106625713/200000000000000 : ℚ) ≤ (13388605331285650937/10000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 0)
    norm_num
  · change (2677721066257130330383/2000000000000000000000 : ℚ) ^ ((2 : ℕ) ^ 0) ≤ (669430266564283/500000000000000 : ℚ)
    norm_num

theorem localTube :
    (1/5 : ℝ) * Real.exp (1459094519/100000000 * (1/50)) +
      (127180493/100000000) / (1459094519/100000000) * (Real.exp (1459094519/100000000 * (1/50)) - 1) + (3/10) ≤ 11946171/20000000 := by
  have he : Real.exp ((1459094519/100000000 : ℝ) * (1/50)) ≤ 669430266564283/500000000000000 := by
    have h := localTubeExp.2
    norm_num at h ⊢
    exact h
  have h := FormalChemLab.M1.gronwall_budget_pos_upper (d0 := 1/5) (δ := 127180493/100000000)
    (Lf := 1459094519/100000000) (τ := 1/50) (by norm_num) (by norm_num) (by norm_num) (by norm_num) he
  exact (add_le_add_left h _).trans (by norm_num)

#print axioms localTube

-- The declared full-box constants fail even at the initial error floor.
theorem fullBudgetRejected (dx : ℝ) (hx : (1/5 : ℝ) + (3/10) ≤ dx) :
    reference < (906193741/25000000) * dx + (500/239) * (1/2) := by
  linarith only [referenceBounds.2, hx]

#print axioms fullBudgetRejected

theorem fullTemperatureEnvelope (model actual : ℝ)
    (hm : 355 ≤ model ∧ model ≤ 17761133663/50000000)
    (ht : |actual - model| ≤ 34153169/12500000) :
    4403346831/12500000 ≤ actual ∧ actual ≤ 17897746339/50000000 ∧ actual ≤ 365 := by
  rw [abs_le] at ht
  refine ⟨?_, ?_, ?_⟩ <;> linarith only [hm, ht]

#print axioms fullTemperatureEnvelope

-- Separate one-hold domain and parameter box. The ODE enclosure and
-- Lipschitz estimates are external hypotheses, checked by interval arithmetic.
noncomputable def tubeRadius : ℝ := 11946171/20000000

theorem localBudget : (624944749/50000000) * tubeRadius + (500/239) * (1/2) ≤ reference := by
  exact le_trans (by norm_num [tubeRadius]) referenceBounds.1

#print axioms localBudget

theorem robustResidual (res dx du : ℝ)
    (hres : |res - reference| ≤ (624944749/50000000) * dx + (500/239) * du)
    (hx : dx ≤ tubeRadius) (hu : du ≤ 1/2) : 0 ≤ res :=
  FormalChemLab.M1.robust_cbf_budget_nonneg (by norm_num) (by norm_num)
    hres hx hu localBudget

#print axioms robustResidual

-- Account separately for the moving nominal state and direct plant mismatch.
theorem heldResidual (res base dx du : ℝ)
    (hbase : reference - (44778843/50000000) ≤ base)
    (hres : base - res ≤ (624944749/50000000) * dx + (500/239) * du + (127180493/100000000))
    (hx : dx ≤ tubeRadius) (hu : du ≤ 1/2) : 0 ≤ res := by
  unfold tubeRadius at hx
  linarith only [referenceBounds.1, hbase, hres, hx, hu]

#print axioms heldResidual

theorem temperatureEnvelope (model actual : ℝ)
    (hm : 355 ≤ model ∧ model ≤ 17761133663/50000000)
    (ht : |actual - model| ≤ tubeRadius) :
    7088053829/20000000 ≤ actual ∧ actual ≤ 35581998181/100000000 ∧ actual ≤ 365 := by
  rw [abs_le] at ht
  unfold tubeRadius at ht
  refine ⟨?_, ?_, ?_⟩ <;> linarith only [hm, ht]

#print axioms temperatureEnvelope
end FormalChemLab.M1.TargetC
