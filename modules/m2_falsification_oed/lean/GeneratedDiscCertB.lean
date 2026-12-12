module
public import CertFoundations
import all CertFoundations
public import DiscriminationFoundations
import all DiscriminationFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M2.CaseB
open FormalChemLab.M1 FormalChemLab.M2

set_option autoImplicit false

-- Python supplies the enclosures. The kernel checks consequences of these endpoints.
-- PEMWE at 2 A/cm^2, 60 C. Units are V per cell.
def voltageObs : RatInterval := ⟨9722419354838707/5000000000000000, 9732419354838707/5000000000000000, by norm_num⟩
def M1 : RatInterval := ⟨94790613/50000000, 95941323/50000000, by norm_num⟩
def transport : RatInterval := ⟨189751681/100000000, 193727101/100000000, by norm_num⟩
def M3 : RatInterval := ⟨193451901/100000000, 7830197/4000000, by norm_num⟩
def alphaObs : RatInterval := ⟨793348057/1000000000, 422397507/500000000, by norm_num⟩
def orderObs : RatInterval := ⟨338928739/500000000, 887786617/1000000000, by norm_num⟩
def borateAlpha : RatInterval := ⟨1037283213/1000000000, 59246327/50000000, by norm_num⟩
def alphaVT : RatInterval := ⟨1, 1, by norm_num⟩
def alphaVH : RatInterval := ⟨1, 1, by norm_num⟩
def orderVT : RatInterval := ⟨1, 1, by norm_num⟩
def orderVH : RatInterval := ⟨3/2, 3/2, by norm_num⟩
def orderEC : RatInterval := ⟨0, 1, by norm_num⟩

theorem pemGap : 2 * (1/1000 : ℚ) < intervalGap M1 M3 := by
  norm_num [intervalGap, M1, M3, max_def]

theorem pemSeparation :
    ∀ y : ℝ, (∀ z : ℝ, |z - y| ≤ 1/1000 → ¬ M1.mem z) ∨
      (∀ z : ℝ, |z - y| ≤ 1/1000 → ¬ M3.mem z) := by
  simpa using guaranteed_single_experiment_falsification (by norm_num) pemGap

theorem pemBracket : voltageObs.disjoint M1 ∨ voltageObs.disjoint M3 :=
  guaranteed_bracket_falsification (by norm_num [voltageObs]) pemGap

theorem refuteM1 (m y : ℝ) (hy : voltageObs.mem y) :
    ¬ (95040613/50000000 ≤ m ∧ m ≤ 95691323/50000000 ∧ |y - m| ≤ 1/200) := by
  apply linear_discrepancy_falsification (env := M1) hy
  · norm_num [RatInterval.disjoint, voltageObs, M1]
  · norm_num [M1]
  · norm_num [M1]

theorem refuteM2 (m y : ℝ) (hy : voltageObs.mem y) :
    ¬ (190251681/100000000 ≤ m ∧ m ≤ 193227101/100000000 ∧ |y - m| ≤ 1/200) := by
  apply linear_discrepancy_falsification (env := transport) hy
  · norm_num [RatInterval.disjoint, voltageObs, transport]
  · norm_num [transport]
  · norm_num [transport]

theorem consistentM3 :
    ¬ voltageObs.disjoint M3 ∧
    ∃ m y : ℝ, voltageObs.mem y ∧ 193951901/100000000 ≤ m ∧ m ≤ 7810197/4000000 ∧ |y-m| ≤ 1/200 := by
  constructor
  · norm_num [RatInterval.disjoint, voltageObs, M3]
  · refine ⟨9727419354838707/5000000000000000, 9727419354838707/5000000000000000, ?_⟩
    norm_num [RatInterval.mem, voltageObs]

-- The two symmetric half-coverage signatures coincide on the first channel.
theorem tafelCollision : intervalGap alphaVT alphaVH = 0 := by
  norm_num [intervalGap, alphaVT, alphaVH, max_def]

theorem noTafelWitness : ¬ (2 * (51446957/2000000000 : ℚ) < intervalGap alphaVT alphaVH) := by
  rw [tafelCollision]
  norm_num

theorem orderGap : 2 * (209929139/2000000000 : ℚ) < intervalGap orderVT orderVH := by
  norm_num [intervalGap, orderVT, orderVH, max_def]

theorem orderSeparation :
    ∀ _a r : ℝ, (∀ z : ℝ, |z - r| ≤ 209929139/2000000000 → ¬ orderVT.mem z) ∨
      (∀ z : ℝ, |z - r| ≤ 209929139/2000000000 → ¬ orderVH.mem z) := by
  simpa using multi_observable_separates_pair (by norm_num) orderGap

theorem orderECSeparation :
    2 * (209929139/2000000000 : ℚ) < intervalGap orderEC orderVH := by
  norm_num [intervalGap, orderEC, orderVH, max_def]

-- Conditional on the low five-step NiFeB bracket, including the duplicate trace.
theorem borateFamily {P : Type*} (alpha : P → ℝ) (h : ∀ p, alpha p < 1) :
    ∀ p y, borateAlpha.mem y → y ≠ alpha p :=
  family_falsify_of_strict_upper_bound h (by norm_num [borateAlpha])

theorem singleStepBVForward (beta y : ℝ) (hb : 0 < beta) (hu : beta < 1)
    (hy : borateAlpha.mem y) : y ≠ beta :=
  borateFamily (fun b : {b : ℝ // 0 < b ∧ b < 1} => b.val)
    (fun b => b.property.2) ⟨beta, hb, hu⟩ y hy

-- a = c*k1p and b = k1m in the irreversible EC expression.
theorem irreversibleEC (a b kc beta y : ℝ) (ha : 0 < a) (hb : 0 < b)
    (hk : 0 < kc) (hu : beta < 1) (hy : borateAlpha.mem y) :
    y ≠ (b + kc * beta) / (a + b + kc) := by
  have h : (b + kc * beta) / (a + b + kc) < 1 := by
    apply (div_lt_one (by linarith : 0 < a + b + kc)).2
    linarith [mul_lt_mul_of_pos_left hu hk]
  exact borateFamily (fun x : {x : ℝ // x < 1} => x.val)
    (fun x => x.property) ⟨_, h⟩ y hy

theorem exclude_alphaVT {P : Type*} (f : P → ℝ) (h : ∀ p, alphaVT.mem (f p)) :
    ∀ p y, alphaObs.mem y → y ≠ f p :=
  family_falsify_of_range_disjoint h (by norm_num [RatInterval.disjoint, alphaObs, alphaVT])

theorem exclude_alphaVH {P : Type*} (f : P → ℝ) (h : ∀ p, alphaVH.mem (f p)) :
    ∀ p y, alphaObs.mem y → y ≠ f p :=
  family_falsify_of_range_disjoint h (by norm_num [RatInterval.disjoint, alphaObs, alphaVH])

theorem exclude_orderVT {P : Type*} (f : P → ℝ) (h : ∀ p, orderVT.mem (f p)) :
    ∀ p y, orderObs.mem y → y ≠ f p :=
  family_falsify_of_range_disjoint h (by norm_num [RatInterval.disjoint, orderObs, orderVT])

theorem exclude_orderVH {P : Type*} (f : P → ℝ) (h : ∀ p, orderVH.mem (f p)) :
    ∀ p y, orderObs.mem y → y ≠ f p :=
  family_falsify_of_range_disjoint h (by norm_num [RatInterval.disjoint, orderObs, orderVH])

#print axioms pemGap
#print axioms pemSeparation
#print axioms pemBracket
#print axioms refuteM1
#print axioms refuteM2
#print axioms consistentM3
#print axioms tafelCollision
#print axioms noTafelWitness
#print axioms orderGap
#print axioms orderSeparation
#print axioms orderECSeparation
#print axioms borateFamily
#print axioms singleStepBVForward
#print axioms irreversibleEC
#print axioms exclude_alphaVT
#print axioms exclude_alphaVH
#print axioms exclude_orderVT
#print axioms exclude_orderVH

end FormalChemLab.M2.CaseB
