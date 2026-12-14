/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: FormalChemLab contributors
-/
import Chemlib.Electrochemistry.TafelIdentifiability.Foundations
import Chemlib.Electrochemistry.TafelIdentifiability.AssumptionLedger
import Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds
import Chemlib.Electrochemistry.TafelIdentifiability.NonUniqueness
import Chemlib.Electrochemistry.TafelIdentifiability.ECModel
import Chemlib.Electrochemistry.TafelIdentifiability.VHModel
import Chemlib.Electrochemistry.TafelIdentifiability.VTModel
import Chemlib.Electrochemistry.TafelIdentifiability.FrumkinModel
import Chemlib.Electrochemistry.ButlerVolmer

/-! Transfer observed bounds under explicit derivative coverage hypotheses. -/

namespace FormalChemLab.Bridge

open Chemlib.Electrochemistry
open Chemlib.Electrochemistry.TafelIdentifiability
open Foundations ECModel VHModel VTModel FrumkinModel MultistepModel

/-- Exact-rational enclosure for an experimental apparent transfer coefficient. -/
structure AlphaBracket where
  lo : Rat
  hi : Rat
  h_valid : lo ≤ hi

/-- Membership predicate stating that a real value lies inside the rational bracket. -/
def AlphaBracket.contains (b : AlphaBracket) (x : ℝ) : Prop :=
  (b.lo : ℝ) ≤ x ∧ x ≤ (b.hi : ℝ)

/-- Transfer the threshold to the covered real observation. -/
theorem rat_bracket_lower_le_real
    (b : AlphaBracket) (h_ge_one : (1 : Rat) ≤ b.lo)
    {α_obs : ℝ} (h_cover : b.contains α_obs) :
    (1 : ℝ) ≤ α_obs := by
  have valid : (b.lo : ℝ) ≤ (b.hi : ℝ) := Rat.cast_le.mpr b.h_valid
  have h : (1 : ℝ) ≤ (b.lo : ℝ) := by
    simpa only [Rat.cast_one] using
      (show ((1 : Rat) : ℝ) ≤ (b.lo : ℝ) from Rat.cast_le.mpr h_ge_one)
  rw [← min_eq_left h_cover.2]
  exact le_trans h (le_min h_cover.1 valid)

/-- Bridge theorem 1: rational lower bound `1 ≤ b.lo` falsifies `singleStepBVForward`. -/
theorem rat_bracket_falsifies_singleStepBVForward
    (b : AlphaBracket) (h_ge_one : (1 : Rat) ≤ b.lo)
    {j : ℝ → ℝ} {f η : ℝ} (hf : 0 < f)
    (h_cover : b.contains (apparentAlpha f j η)) :
    ∀ k0 β : ℝ, 0 < k0 → 0 < β → β < 1 →
      apparentAlpha f j η ≠ apparentAlpha f (bvForward k0 β f) η :=
  EvidenceBounds.falsify_singleStepBVForward_of_alpha_ge_one hf
    (rat_bracket_lower_le_real b h_ge_one h_cover)

/-- Bridge theorem 2: rational lower bound `1 ≤ b.lo` falsifies `ecIrrev2`. -/
theorem rat_bracket_falsifies_ecIrrev2
    (b : AlphaBracket) (h_ge_one : (1 : Rat) ≤ b.lo)
    {α_obs : ℝ} (h_cover : b.contains α_obs)
    (p : ECParams) {c : ℝ} (hc : 0 < c) (η : ℝ) :
    α_obs ≠ apparentAlpha p.f (ecIrrev2Current p c) η :=
  EvidenceBounds.falsify_ecIrrev2_of_alpha_ge_one
    (rat_bracket_lower_le_real b h_ge_one h_cover) p hc η

private theorem lower_two (b : AlphaBracket) (h : (2 : Rat) ≤ b.lo)
    {x : ℝ} (hx : b.contains x) : 2 ≤ x := by
  exact le_trans (by exact_mod_cast h : (2 : ℝ) ≤ b.lo) hx.1

theorem rat_bracket_falsifies_vhIrrev2 (b : AlphaBracket) (h : (2 : Rat) ≤ b.lo)
    {x : ℝ} (h_cover : b.contains x) (p : VHParams) {c : ℝ} (hc : 0 < c) (η : ℝ) :
    x ≠ apparentAlpha p.f (vhIrrev2Current p c) η :=
  EvidenceBounds.falsify_vhIrrev2_of_alpha_ge_two (lower_two b h h_cover) p hc η

theorem rat_bracket_falsifies_vtSteady (b : AlphaBracket) (h : (2 : Rat) ≤ b.lo)
    {x : ℝ} (h_cover : b.contains x) (p : VTParams) {c : ℝ} (hc : 0 < c) (η : ℝ) :
    x ≠ apparentAlpha p.f (vtSteadyCurrent p c) η :=
  EvidenceBounds.falsify_vtSteady_of_alpha_ge_two (lower_two b h h_cover) p hc η

theorem rat_ec_window (p : ECParams) {c η : ℝ} {ε : ℚ} (hc : 0 < c)
    (h : AssumptionLedger.ECQuasiEquilibriumLowCov p c η ε) :
    |apparentAlpha p.f (ecIrrev2Current p c) η - 1| ≤ ε :=
  AssumptionLedger.tafel_60_from_ec_assumptions p hc h

theorem rat_reaction_order_separates_temkinVH (p : FrumkinParams)
    {k2p0 kT c η : ℝ} (hk2 : 0 < k2p0) (hkT : 0 < kT) (hc : 0 < c)
    (ht : frumkinTheta p c η = 1 / 2) (hγ : p.γ = 1 / 2) :
    reactionOrder (frumkinVHCurrent p k2p0 (1 / 2)) c η = 3 / 2 ∧
    reactionOrder (frumkinVTCurrent p kT) c η = 1 ∧
    ∀ (e : ECParams) (c' : ℝ), 0 < c' → ∀ x, reactionOrder (ecIrrev2Current e) c' x < 1 :=
  EvidenceBounds.reactionOrder_separates_temkinVH_from_ec_and_temkinVT p hk2 hkT hc ht hγ

open NonUniqueness

theorem exact_120_three_way_collision {f : ℝ} (hf : 0 < f) :
    let p := temkinParams hf
    let jk := ecIrrev2Current (ecTransportParams hf) 1
    AtAlpha f (bvForward 1 (1 / 2) f) 0 (1 / 2) ∧
    AtAlpha f (frumkinECCurrent p 1 1) (5 / f) (1 / 2) ∧
    apparentAlpha f jk (5 / f) = 3 / 4 ∧ 0 < ecLimitingCurrent hf ∧
    AtAlpha f (kouteckyLevichCurrent jk (ecLimitingCurrent hf)) (5 / f) (1 / 2) :=
  NonUniqueness.exact_120_three_way_collision hf

theorem exact_60_three_way_collision {f : ℝ} (hf : 0 < f) :
    let p := temkinParams hf
    AtAlpha f (vtQECurrent 1 1 1 f) 0 1 ∧
    AtAlpha f (frumkinVTCurrent p 1 1) (5 / f) 1 ∧
    AtAlpha f (frumkinVHCurrent p 1 (1 / 2) 1) (5 / f) 1 :=
  NonUniqueness.exact_60_three_way_collision hf

theorem exact_40_three_way_collision {f : ℝ} (hf : 0 < f) :
    let p := twoStateCollisionParams hf 1 one_pos 1 (by norm_num)
    let v := vhCollisionParams hf
    AtAlpha f (vtQECurrent 1 (1 / 3) 1 f) 0 (3 / 2) ∧
    AtAlpha f (twoStateMultistepCurrent p 1) 0 (3 / 2) ∧
    AtAlpha f (vhIrrev2Current v 1) 0 (3 / 2) ∧
    vhK1m v 0 / (vhK1p v 0 + vhK1m v 0 + vhK2p v 0) = 3 / 4 :=
  NonUniqueness.exact_40_three_way_collision hf

theorem vhDuality_apparentAlpha_eq (f M : ℝ) (hf : 0 < f) (hM : 1 < M)
    (c : ℝ) (hc : 0 < c) (η : ℝ) :
    apparentAlpha f (vhSteadyCurrent (vhDualityVolmer f M hf hM) c) η =
      apparentAlpha f (vhSteadyCurrent (vhDualityHeyrovskySat f M hf hM) c) η :=
  NonUniqueness.vhDuality_apparentAlpha_eq f M hf hM c hc η

end FormalChemLab.Bridge
