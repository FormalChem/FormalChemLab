module
public import FormalChemLab.Uncertainty.CertFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith
import all FormalChemLab.Uncertainty.CertFoundations

public section
namespace FormalChemLab.M1.TargetA
set_option maxHeartbeats 2000000

private theorem tightALo :
    ((14754244859553 : ℚ) : ℝ) ≤ Real.exp ((75806379861/2500000000 : ℚ) : ℝ) ∧
    Real.exp ((75806379861/2500000000 : ℚ) : ℝ) ≤ ((14754244859554 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((75806379861/160000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 75806379861/2500000000) (r := 75806379861/160000000000) (k := 6)
    (lo_r := 16060694748250093/10000000000000000) (hi_r := 3212138949650019/2000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (14754244859553 : ℚ) ≤ (16060694748250093/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (3212138949650019/2000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (14754244859554 : ℚ)
    norm_num

private theorem tightAHi :
    ((15356458939850 : ℚ) : ℝ) ≤ Real.exp ((303625572793/10000000000 : ℚ) : ℝ) ∧
    Real.exp ((303625572793/10000000000 : ℚ) : ℝ) ≤ ((15356458939851 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((303625572793/640000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 303625572793/10000000000) (r := 303625572793/640000000000) (k := 6)
    (lo_r := 3214147431919449/2000000000000000) (hi_r := 16070737159597247/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (15356458939850 : ℚ) ≤ (3214147431919449/2000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (16070737159597247/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (15356458939851 : ℚ)
    norm_num

private theorem tightA (x : ℝ) (hx : 14754244862000 ≤ x ∧ x ≤ 15356458938000) :
    ((75806379861/2500000000 : ℚ) : ℝ) ≤ Real.log x ∧ Real.log x ≤ ((303625572793/10000000000 : ℚ) : ℝ) := by
  have lower := tightALo.2
  have upper := tightAHi.1
  have h₁ := log_enclosure_of_exp_bounds (x := 14754244862000)
    (lo := 75806379861/2500000000) (hi := 303625572793/10000000000) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have h₂ := log_enclosure_of_exp_bounds (x := 15356458938000)
    (lo := 75806379861/2500000000) (hi := 303625572793/10000000000) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have hm := log_mono_enclosure (by norm_num) hx.1 hx.2
  norm_num at h₁ h₂ ⊢
  exact ⟨h₁.1.trans hm.1, hm.2.trans h₂.2⟩

private theorem literatureALo :
    ((12465999998563 : ℚ) : ℝ) ≤ Real.exp ((150770130271/5000000000 : ℚ) : ℝ) ∧
    Real.exp ((150770130271/5000000000 : ℚ) : ℝ) ≤ ((12465999998564 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((150770130271/320000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 150770130271/5000000000) (r := 150770130271/320000000000) (k := 6)
    (lo_r := 16018459085492999/10000000000000000) (hi_r := 16018459085493/10000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (12465999998563 : ℚ) ≤ (16018459085492999/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (16018459085493/10000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (12465999998564 : ℚ)
    norm_num

private theorem literatureAHi :
    ((17645000002544 : ℚ) : ℝ) ≤ Real.exp ((76253683933/2500000000 : ℚ) : ℝ) ∧
    Real.exp ((76253683933/2500000000 : ℚ) : ℝ) ≤ ((17645000002545 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((76253683933/160000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 76253683933/2500000000) (r := 76253683933/160000000000) (k := 6)
    (lo_r := 16105657657754877/10000000000000000) (hi_r := 16105657657754879/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (17645000002544 : ℚ) ≤ (16105657657754877/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (16105657657754879/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (17645000002545 : ℚ)
    norm_num

private theorem literatureA (x : ℝ) (hx : 12466000000000 ≤ x ∧ x ≤ 17645000000000) :
    ((150770130271/5000000000 : ℚ) : ℝ) ≤ Real.log x ∧ Real.log x ≤ ((76253683933/2500000000 : ℚ) : ℝ) := by
  have lower := literatureALo.2
  have upper := literatureAHi.1
  have h₁ := log_enclosure_of_exp_bounds (x := 12466000000000)
    (lo := 150770130271/5000000000) (hi := 76253683933/2500000000) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have h₂ := log_enclosure_of_exp_bounds (x := 17645000000000)
    (lo := 150770130271/5000000000) (hi := 76253683933/2500000000) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have hm := log_mono_enclosure (by norm_num) hx.1 hx.2
  norm_num at h₁ h₂ ⊢
  exact ⟨h₁.1.trans hm.1, hm.2.trans h₂.2⟩

private theorem observedLogLo :
    ((8807399998787 : ℚ) : ℝ) ≤ Real.exp ((29806613393/1000000000 : ℚ) : ℝ) ∧
    Real.exp ((29806613393/1000000000 : ℚ) : ℝ) ≤ ((8807399998788 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((29806613393/64000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 29806613393/1000000000) (r := 29806613393/64000000000) (k := 6)
    (lo_r := 15931741297332847/10000000000000000) (hi_r := 15931741297332849/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (8807399998787 : ℚ) ≤ (15931741297332847/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (15931741297332849/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (8807399998788 : ℚ)
    norm_num

private theorem observedLogHi :
    ((10764600001078 : ℚ) : ℝ) ≤ Real.exp ((300072840887/10000000000 : ℚ) : ℝ) ∧
    Real.exp ((300072840887/10000000000 : ℚ) : ℝ) ≤ ((10764600001079 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((300072840887/640000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 300072840887/10000000000) (r := 300072840887/640000000000) (k := 6)
    (lo_r := 7990886671863963/5000000000000000) (hi_r := 1997721667965991/1250000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (10764600001078 : ℚ) ≤ (7990886671863963/5000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (1997721667965991/1250000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (10764600001079 : ℚ)
    norm_num

private theorem observedLog (x : ℝ) (hx : 8807400000000 ≤ x ∧ x ≤ 10764600000000) :
    ((29806613393/1000000000 : ℚ) : ℝ) ≤ Real.log x ∧ Real.log x ≤ ((300072840887/10000000000 : ℚ) : ℝ) := by
  have lower := observedLogLo.2
  have upper := observedLogHi.1
  have h₁ := log_enclosure_of_exp_bounds (x := 8807400000000)
    (lo := 29806613393/1000000000) (hi := 300072840887/10000000000) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have h₂ := log_enclosure_of_exp_bounds (x := 10764600000000)
    (lo := 29806613393/1000000000) (hi := 300072840887/10000000000) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have hm := log_mono_enclosure (by norm_num) hx.1 hx.2
  norm_num at h₁ h₂ ⊢
  exact ⟨h₁.1.trans hm.1, hm.2.trans h₂.2⟩

private theorem tightModel (A B T : ℝ)
    (ha : 14754244862000 ≤ A ∧ A ≤ 15356458938000)
    (hb : 901 ≤ B ∧ B ≤ 921)
    (ht : 1277 ≤ T ∧ T ≤ 1297) :
    0 < (A * Real.exp (-(B / (1 * T)))) ∧ ((18500831457/625000000 : ℚ) : ℝ) ≤ Real.log (A * Real.exp (-(B / (1 * T)))) ∧
    Real.log (A * Real.exp (-(B / (1 * T)))) ≤ ((59335754497/2000000000 : ℚ) : ℝ) := by
  have h := arrhenius_log_enclosure (R := 1) (by norm_num) ha.1 ha.2
    hb.1 hb.2 (by norm_num) (by norm_num) (by norm_num) ht.1 ht.2
  have hl := (tightA 14754244862000 ⟨le_rfl, by norm_num⟩).1
  have hu := (tightA 15356458938000 ⟨by norm_num, le_rfl⟩).2
  refine ⟨mul_pos (lt_of_lt_of_le (by norm_num) ha.1) (Real.exp_pos _), ?_, ?_⟩
  · apply le_trans _ h.1
    norm_num at hl ⊢
    linarith only [hl]
  · apply le_trans h.2
    norm_num at hu ⊢
    linarith only [hu]

private theorem literatureModel (A B T : ℝ)
    (ha : 12466000000000 ≤ A ∧ A ≤ 17645000000000)
    (hb : 720 ≤ B ∧ B ≤ 1102)
    (ht : 1277 ≤ T ∧ T ≤ 1297) :
    0 < (A * Real.exp (-(B / (1 * T)))) ∧ ((58582131983/2000000000 : ℚ) : ℝ) ≤ Real.log (A * Real.exp (-(B / (1 * T)))) ∧
    Real.log (A * Real.exp (-(B / (1 * T)))) ≤ ((149731731783/5000000000 : ℚ) : ℝ) := by
  have h := arrhenius_log_enclosure (R := 1) (by norm_num) ha.1 ha.2
    hb.1 hb.2 (by norm_num) (by norm_num) (by norm_num) ht.1 ht.2
  have hl := (literatureA 12466000000000 ⟨le_rfl, by norm_num⟩).1
  have hu := (literatureA 17645000000000 ⟨by norm_num, le_rfl⟩).2
  refine ⟨mul_pos (lt_of_lt_of_le (by norm_num) ha.1) (Real.exp_pos _), ?_, ?_⟩
  · apply le_trans _ h.1
    norm_num at hl ⊢
    linarith only [hl]
  · apply le_trans h.2
    norm_num at hu ⊢
    linarith only [hu]

private theorem translatedModel (A B T : ℝ)
    (ha : 14754244862000 ≤ A ∧ A ≤ 15356458938000)
    (hb : 3401 ≤ B ∧ B ≤ 3421)
    (ht : 1277 ≤ T ∧ T ≤ 1297) :
    0 < (A * Real.exp (-(B / (1 * T)))) ∧ ((69109042351/2500000000 : ℚ) : ℝ) ≤ Real.log (A * Real.exp (-(B / (1 * T)))) ∧
    Real.log (A * Real.exp (-(B / (1 * T)))) ≤ ((277403521907/10000000000 : ℚ) : ℝ) := by
  have h := arrhenius_log_enclosure (R := 1) (by norm_num) ha.1 ha.2
    hb.1 hb.2 (by norm_num) (by norm_num) (by norm_num) ht.1 ht.2
  have hl := (tightA 14754244862000 ⟨le_rfl, by norm_num⟩).1
  have hu := (tightA 15356458938000 ⟨by norm_num, le_rfl⟩).2
  refine ⟨mul_pos (lt_of_lt_of_le (by norm_num) ha.1) (Real.exp_pos _), ?_, ?_⟩
  · apply le_trans _ h.1
    norm_num at hl ⊢
    linarith only [hl]
  · apply le_trans h.2
    norm_num at hu ⊢
    linarith only [hu]

private theorem tightStarLo :
    ((6243700718629 : ℚ) : ℝ) ≤ Real.exp ((36828242733/1250000000 : ℚ) : ℝ) ∧
    Real.exp ((36828242733/1250000000 : ℚ) : ℝ) ≤ ((6243700718630 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((36828242733/80000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 36828242733/1250000000) (r := 36828242733/80000000000) (k := 6)
    (lo_r := 495197911235241/312500000000000) (hi_r := 15846333159527713/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (6243700718629 : ℚ) ≤ (495197911235241/312500000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (15846333159527713/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (6243700718630 : ℚ)
    norm_num

private theorem tightStarHi :
    ((8807400001429 : ℚ) : ℝ) ≤ Real.exp ((298066133933/10000000000 : ℚ) : ℝ) ∧
    Real.exp ((298066133933/10000000000 : ℚ) : ℝ) ≤ ((8807400001430 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((298066133933/640000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 298066133933/10000000000) (r := 298066133933/640000000000) (k := 6)
    (lo_r := 15931741297407527/10000000000000000) (hi_r := 15931741297407529/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (8807400001429 : ℚ) ≤ (15931741297407527/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (15931741297407529/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (8807400001430 : ℚ)
    norm_num

def envelope_H : ℚ := 8807400001430

theorem tightStar (A B T : ℝ)
    (ha : 14754244862000 ≤ A ∧ A ≤ 15356458938000)
    (hb : 901 ≤ B ∧ B ≤ 921)
    (ht : 1277 ≤ T ∧ T ≤ 1297)
    (y : ℝ) (hy : 0 < y)
    (hd : |Real.log y - Real.log (A * Real.exp (-(B / (1 * T))))| ≤ ((173420181/1250000000 : ℚ) : ℝ)) :
    ((6243700718629 : ℚ) : ℝ) ≤ y ∧ y ≤ ((envelope_H : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := tightModel A B T ha hb ht
  have h := log_discrepancy_enclosure (L_log := 36828242733/1250000000) (H_log := 298066133933/10000000000)
    hp le_rfl le_rfl hy hd hl hu (by norm_num) (by norm_num)
  have e := exp_mono_enclosure h.1 h.2
  rw [Real.exp_log hy] at e
  refine ⟨tightStarLo.1.trans e.1, e.2.trans (tightStarHi.2.trans ?_)⟩
  norm_num [envelope_H]

#print axioms tightStar

private theorem publishedZeroLo :
    ((5259546864322 : ℚ) : ℝ) ≤ Real.exp ((58582131983/2000000000 : ℚ) : ℝ) ∧
    Real.exp ((58582131983/2000000000 : ℚ) : ℝ) ≤ ((5259546864323 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((58582131983/128000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 58582131983/2000000000) (r := 58582131983/128000000000) (k := 6)
    (lo_r := 15803919819590647/10000000000000000) (hi_r := 15803919819590649/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (5259546864322 : ℚ) ≤ (15803919819590647/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (15803919819590649/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (5259546864323 : ℚ)
    norm_num

private theorem publishedZeroHi :
    ((10128216491044 : ℚ) : ℝ) ≤ Real.exp ((149731731783/5000000000 : ℚ) : ℝ) ∧
    Real.exp ((149731731783/5000000000 : ℚ) : ℝ) ≤ ((10128216491045 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((149731731783/320000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 149731731783/5000000000) (r := 149731731783/320000000000) (k := 6)
    (lo_r := 399164087685973/250000000000000) (hi_r := 15966563507438921/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (10128216491044 : ℚ) ≤ (399164087685973/250000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (15966563507438921/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (10128216491045 : ℚ)
    norm_num

theorem publishedZero (A B T : ℝ)
    (ha : 12466000000000 ≤ A ∧ A ≤ 17645000000000)
    (hb : 720 ≤ B ∧ B ≤ 1102)
    (ht : 1277 ≤ T ∧ T ≤ 1297)
    (y : ℝ) (hy : 0 < y)
    (hd : |Real.log y - Real.log (A * Real.exp (-(B / (1 * T))))| ≤ ((0 : ℚ) : ℝ)) :
    ((5259546864322 : ℚ) : ℝ) ≤ y ∧ y ≤ ((10128216491045 : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := literatureModel A B T ha hb ht
  have h := log_discrepancy_enclosure (L_log := 58582131983/2000000000) (H_log := 149731731783/5000000000)
    hp le_rfl le_rfl hy hd hl hu (by norm_num) (by norm_num)
  have e := exp_mono_enclosure h.1 h.2
  rw [Real.exp_log hy] at e
  refine ⟨publishedZeroLo.1.trans e.1, e.2.trans (publishedZeroHi.2.trans ?_)⟩
  norm_num

#print axioms publishedZero

private theorem translatedFaultLo :
    ((881491146977 : ℚ) : ℝ) ≤ Real.exp ((68762201989/2500000000 : ℚ) : ℝ) ∧
    Real.exp ((68762201989/2500000000 : ℚ) : ℝ) ≤ ((881491146978 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((68762201989/160000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 68762201989/2500000000) (r := 68762201989/160000000000) (k := 6)
    (lo_r := 15368944084607771/10000000000000000) (hi_r := 3842236021151943/2500000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (881491146977 : ℚ) ≤ (15368944084607771/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (3842236021151943/2500000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (881491146978 : ℚ)
    norm_num

private theorem translatedFaultHi :
    ((1281546074276 : ℚ) : ℝ) ≤ Real.exp ((55758176671/2000000000 : ℚ) : ℝ) ∧
    Real.exp ((55758176671/2000000000 : ℚ) : ℝ) ≤ ((1281546074277 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((55758176671/128000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 55758176671/2000000000) (r := 55758176671/128000000000) (k := 6)
    (lo_r := 15459069414498301/10000000000000000) (hi_r := 7729534707249151/5000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (1281546074276 : ℚ) ≤ (15459069414498301/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (7729534707249151/5000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (1281546074277 : ℚ)
    norm_num

theorem translatedFault (A B T : ℝ)
    (ha : 14754244862000 ≤ A ∧ A ≤ 15356458938000)
    (hb : 3401 ≤ B ∧ B ≤ 3421)
    (ht : 1277 ≤ T ∧ T ≤ 1297)
    (y : ℝ) (hy : 0 < y)
    (hd : |Real.log y - Real.log (A * Real.exp (-(B / (1 * T))))| ≤ ((173420181/1250000000 : ℚ) : ℝ)) :
    ((881491146977 : ℚ) : ℝ) ≤ y ∧ y ≤ ((1281546074277 : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := translatedModel A B T ha hb ht
  have h := log_discrepancy_enclosure (L_log := 68762201989/2500000000) (H_log := 55758176671/2000000000)
    hp le_rfl le_rfl hy hd hl hu (by norm_num) (by norm_num)
  have e := exp_mono_enclosure h.1 h.2
  rw [Real.exp_log hy] at e
  refine ⟨translatedFaultLo.1.trans e.1, e.2.trans (translatedFaultHi.2.trans ?_)⟩
  norm_num

#print axioms translatedFault

private theorem tightenedFaultLo :
    ((6692189786117 : ℚ) : ℝ) ≤ Real.exp ((73829905647/2500000000 : ℚ) : ℝ) ∧
    Real.exp ((73829905647/2500000000 : ℚ) : ℝ) ≤ ((6692189786118 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((73829905647/160000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 73829905647/2500000000) (r := 73829905647/160000000000) (k := 6)
    (lo_r := 3172703586641559/2000000000000000) (hi_r := 3965879483301949/2500000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (6692189786117 : ℚ) ≤ (3172703586641559/2000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (3965879483301949/2500000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (6692189786118 : ℚ)
    norm_num

private theorem tightenedFaultHi :
    ((8217156338313 : ℚ) : ℝ) ≤ Real.exp ((297372453209/10000000000 : ℚ) : ℝ) ∧
    Real.exp ((297372453209/10000000000 : ℚ) : ℝ) ≤ ((8217156338314 : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := ((297372453209/640000000000 : ℚ) : ℝ)) (n := 15) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := 297372453209/10000000000) (r := 297372453209/640000000000) (k := 6)
    (lo_r := 15914482618110897/10000000000000000) (hi_r := 15914482618110899/10000000000000000) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change (8217156338313 : ℚ) ≤ (15914482618110897/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6)
    norm_num
  · change (15914482618110899/10000000000000000 : ℚ) ^ ((2 : ℕ) ^ 6) ≤ (8217156338314 : ℚ)
    norm_num

theorem tightenedFault (A B T : ℝ)
    (ha : 14754244862000 ≤ A ∧ A ≤ 15356458938000)
    (hb : 901 ≤ B ∧ B ≤ 921)
    (ht : 1277 ≤ T ∧ T ≤ 1297)
    (y : ℝ) (hy : 0 < y)
    (hd : |Real.log y - Real.log (A * Real.exp (-(B / (1 * T))))| ≤ ((173420181/2500000000 : ℚ) : ℝ)) :
    ((6692189786117 : ℚ) : ℝ) ≤ y ∧ y ≤ ((8217156338314 : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := tightModel A B T ha hb ht
  have h := log_discrepancy_enclosure (L_log := 73829905647/2500000000) (H_log := 297372453209/10000000000)
    hp le_rfl le_rfl hy hd hl hu (by norm_num) (by norm_num)
  have e := exp_mono_enclosure h.1 h.2
  rw [Real.exp_log hy] at e
  refine ⟨tightenedFaultLo.1.trans e.1, e.2.trans (tightenedFaultHi.2.trans ?_)⟩
  norm_num

#print axioms tightenedFault

theorem translatedFaultRefutation (A B T : ℝ)
    (ha : 14754244862000 ≤ A ∧ A ≤ 15356458938000)
    (hb : 3401 ≤ B ∧ B ≤ 3421)
    (ht : 1277 ≤ T ∧ T ≤ 1297)
    (y : ℝ) (hy : 8807400000000 ≤ y ∧ y ≤ 10764600000000) :
    ¬ |Real.log y - Real.log (A * Real.exp (-(B / (1 * T))))| ≤ ((173420181/1250000000 : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := translatedModel A B T ha hb ht
  let obs : RatInterval := ⟨29806613393/1000000000, 300072840887/10000000000, by norm_num⟩
  let env : RatInterval := ⟨68762201989/2500000000, 55758176671/2000000000, by norm_num⟩
  have ho : obs.mem (Real.log y) := observedLog y hy
  have hs : obs.disjoint env := Or.inr (by norm_num [env, obs])
  have hn := log_discrepancy_falsification (y_m := (A * Real.exp (-(B / (1 * T))))) (δ_ln := ((173420181/1250000000 : ℚ) : ℝ))
    hp (lt_of_lt_of_le (by norm_num) hy.1) ho hs hl hu
    (by norm_num [env]) (by norm_num [env])
  exact fun hd => hn ⟨le_rfl, le_rfl, hd⟩

#print axioms translatedFaultRefutation

theorem tightenedFaultRefutation (A B T : ℝ)
    (ha : 14754244862000 ≤ A ∧ A ≤ 15356458938000)
    (hb : 901 ≤ B ∧ B ≤ 921)
    (ht : 1277 ≤ T ∧ T ≤ 1297)
    (y : ℝ) (hy : 8807400000000 ≤ y ∧ y ≤ 10764600000000) :
    ¬ |Real.log y - Real.log (A * Real.exp (-(B / (1 * T))))| ≤ ((173420181/2500000000 : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := tightModel A B T ha hb ht
  let obs : RatInterval := ⟨29806613393/1000000000, 300072840887/10000000000, by norm_num⟩
  let env : RatInterval := ⟨73829905647/2500000000, 297372453209/10000000000, by norm_num⟩
  have ho : obs.mem (Real.log y) := observedLog y hy
  have hs : obs.disjoint env := Or.inr (by norm_num [env, obs])
  have hn := log_discrepancy_falsification (y_m := (A * Real.exp (-(B / (1 * T))))) (δ_ln := ((173420181/2500000000 : ℚ) : ℝ))
    hp (lt_of_lt_of_le (by norm_num) hy.1) ho hs hl hu
    (by norm_num [env]) (by norm_num [env])
  exact fun hd => hn ⟨le_rfl, le_rfl, hd⟩

#print axioms tightenedFaultRefutation

end FormalChemLab.M1.TargetA
