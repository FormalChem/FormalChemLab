module

public import Mathlib.Basic.Real.Basic

/-! Closed rational intervals and their real interpretation. -/

@[expose] public section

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

end FormalChemLab.M1
