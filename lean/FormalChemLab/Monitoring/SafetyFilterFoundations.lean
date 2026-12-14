/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: FormalChemLab contributors
-/
module

public import Mathlib.MeasureTheory.Function.ConditionalExpectation.PullOut
public import Mathlib.Probability.Martingale.OptionalStopping
public import Mathlib.Analysis.Real.Sqrt
public import Mathlib.Analysis.SpecialFunctions.ExpDeriv
public import Mathlib.Analysis.Calculus.Deriv.MeanValue
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.FieldSimp
public import FormalChemLab.Protocol.ProtocolFoundations

/-! Safety filters, monitoring and fallback policies. -/

namespace FormalChemLab.M5

@[expose] public section

/-! ## Exact actuator projections -/

def lower (a b lo : ℚ) := if 0 < a then max lo (b / a) else lo
def upper (a b hi : ℚ) := if a < 0 then min hi (b / a) else hi

def satHalfSpace1D (a b lo hi nom : ℚ) : Except String ℚ :=
  if (a = 0 → b ≤ 0) ∧ lower a b lo ≤ upper a b hi then
    .ok (min (upper a b hi) (max (lower a b lo) nom))
  else .error "filter_box_infeasible"

private theorem interval_iff {a b lo hi v : ℚ} (hz : a = 0 → b ≤ 0) :
    lower a b lo ≤ v ∧ v ≤ upper a b hi ↔ lo ≤ v ∧ v ≤ hi ∧ b ≤ a * v := by
  rcases lt_trichotomy a 0 with h | h | h
  · simp only [lower, upper, ite_eq_left h, ite_eq_right h.not_gt, le_min_iff, le_div_iff_of_neg h,
      mul_comm v a]
  · subst a
    simp [lower, upper, hz rfl]
  · simp only [lower, upper, ite_eq_left h, ite_eq_right h.not_gt, max_le_iff, div_le_iff₀ h,
      mul_comm v a]
    tauto

private theorem clip_opt {l r x v : ℚ} (hl : l ≤ v) (hr : v ≤ r) :
    (min r (max l x) - x) ^ 2 ≤ (v - x) ^ 2 := by
  rcases le_total x l with h | h
  · rw [max_eq_left h, min_eq_right (hl.trans hr)]
    exact pow_le_pow_left₀ (sub_nonneg.mpr h) (by linarith) 2
  rw [max_eq_right h]
  rcases le_total x r with hx | hx
  · simpa [min_eq_right hx] using sq_nonneg (v - x)
  rw [min_eq_left hx, ← neg_sq, neg_sub, ← neg_sq (v - x), neg_sub]
  exact pow_le_pow_left₀ (sub_nonneg.mpr hx) (sub_le_sub_left hr _) 2

theorem satHalfSpace1D_sound {a b lo hi nom u : ℚ}
    (h : satHalfSpace1D a b lo hi nom = .ok u) :
    lo ≤ u ∧ u ≤ hi ∧ b ≤ a * u ∧
      ∀ v : ℚ, lo ≤ v → v ≤ hi → b ≤ a * v → (u - nom) ^ 2 ≤ (v - nom) ^ 2 := by
  unfold satHalfSpace1D at h
  split at h
  next hs =>
    cases h
    obtain ⟨hl, hr, hb⟩ := (interval_iff hs.1).mp
      ⟨le_min hs.2 (le_max_left _ nom), min_le_left _ _⟩
    refine ⟨hl, hr, hb, fun v vl vr vb => ?_⟩
    exact (interval_iff hs.1 |>.mpr ⟨vl, vr, vb⟩).elim clip_opt
  next => contradiction

variable {m : ℕ}

def dot (a u : Fin m → ℚ) : ℚ := ∑ i, a i * u i

def phiMax (a lo hi : Fin m → ℚ) : ℚ := ∑ i, max (a i * lo i) (a i * hi i)

theorem satHalfSpace_infeasible_iff {a lo hi : Fin m → ℚ} {b : ℚ}
    (h : ∀ i, lo i ≤ hi i) :
    phiMax a lo hi < b ↔ ¬ ∃ u : Fin m → ℚ, (∀ i, lo i ≤ u i ∧ u i ≤ hi i) ∧ b ≤ dot a u := by
  constructor
  · rintro hlt ⟨u, hu, hb⟩
    refine hlt.not_ge (hb.trans (Finset.sum_le_sum fun i _ => ?_))
    rcases le_total 0 (a i) with ha | ha
    · exact le_max_of_le_right (mul_le_mul_of_nonneg_left (hu i).2 ha)
    · exact le_max_of_le_left (mul_le_mul_of_nonpos_left (hu i).1 ha)
  intro hno
  by_contra! hb
  refine hno ⟨fun i => if 0 ≤ a i then hi i else lo i, fun i => ?_, hb.trans ?_⟩
  · dsimp only
    split <;> simp [h i]
  apply Finset.sum_le_sum
  intro i _
  dsimp only
  split
  next ha => exact max_le (mul_le_mul_of_nonneg_left (h i) ha) le_rfl
  next ha => exact max_le le_rfl (mul_le_mul_of_nonpos_left (h i) (le_of_not_ge ha))

def cost (w nom u : Fin m → ℚ) : ℚ := ∑ i, w i * (u i - nom i) ^ 2

def checkWeightedBoxQPKKT (a lo hi w nom u ml mh : Fin m → ℚ) (b lam : ℚ) : Bool :=
  decide (0 ≤ lam ∧ b ≤ dot a u ∧ lam * (dot a u - b) = 0 ∧
    ∀ i, 0 < w i ∧ lo i ≤ u i ∧ u i ≤ hi i ∧ 0 ≤ ml i ∧ 0 ≤ mh i ∧
      w i * (u i - nom i) - lam * a i - ml i + mh i = 0 ∧
      ml i * (u i - lo i) = 0 ∧ mh i * (hi i - u i) = 0)

theorem boxQP_kkt_optimality_sound {a lo hi w nom u ml mh : Fin m → ℚ} {b lam : ℚ}
    (hc : checkWeightedBoxQPKKT a lo hi w nom u ml mh b lam = true) :
    ((∀ i, lo i ≤ u i ∧ u i ≤ hi i) ∧ b ≤ dot a u) ∧
    ∀ v : Fin m → ℚ, (∀ i, lo i ≤ v i ∧ v i ≤ hi i) → b ≤ dot a v →
      cost w nom u ≤ cost w nom v ∧ (v ≠ u → cost w nom u < cost w nom v) := by
  simp only [checkWeightedBoxQPKKT, decide_eq_true_eq] at hc
  obtain ⟨hl, hu, hs, hk⟩ := hc
  refine ⟨⟨fun i => ⟨(hk i).2.1, (hk i).2.2.1⟩, hu⟩, fun v hv hb => ?_⟩
  have expansion : cost w u v + 2 * lam * (dot a v - dot a u) ≤ cost w nom v - cost w nom u := by
    unfold dot cost
    rw [← Finset.sum_sub_distrib, Finset.mul_sum, ← Finset.sum_add_distrib,
      ← Finset.sum_sub_distrib]
    refine Finset.sum_le_sum fun i _ => ?_
    obtain ⟨_, _, _, hml, hmh, stat, cl, ch⟩ := hk i
    linarith only [congrArg (fun z => z * (v i - u i)) stat, cl, ch,
      mul_nonneg hml (sub_nonneg.mpr (hv i).1), mul_nonneg hmh (sub_nonneg.mpr (hv i).2)]
  have dual : 0 ≤ 2 * lam * (dot a v - dot a u) := by
    linarith only [hs, mul_nonneg hl (sub_nonneg.mpr hb)]
  have nn (i : Fin m) : 0 ≤ w i * (v i - u i) ^ 2 :=
    mul_nonneg (hk i).1.le (sq_nonneg _)
  constructor
  · have h : 0 ≤ cost w u v := Finset.sum_nonneg fun i _ => nn i
    linarith
  intro hne
  obtain ⟨i, hi'⟩ := Function.ne_iff.mp hne
  have h : 0 < cost w u v := Finset.sum_pos' (fun j _ => nn j)
    ⟨i, Finset.mem_univ _, mul_pos (hk i).1 (sq_pos_of_ne_zero (sub_ne_zero.mpr hi'))⟩
  linarith


/-! ## Continuous-time comparison and delay coverage -/

open Set

private theorem comparison {f : ℝ → ℝ} {s t g c : ℝ} (hst : s ≤ t)
    (hd : ∀ r ∈ Icc s t, DifferentiableAt ℝ f r)
    (hr : ∀ r ∈ Icc s t, 0 ≤ deriv f r + g * (f r + c)) :
    Real.exp (g * s) * (f s + c) ≤ Real.exp (g * t) * (f t + c) := by
  let F (r : ℝ) := Real.exp (g * r) * (f r + c)
  have d (r : ℝ) (h : r ∈ Icc s t) :
      HasDerivAt F (Real.exp (g * r) * (deriv f r + g * (f r + c))) r := by
    convert (((hasDerivAt_id' r).const_mul g).exp.mul
      ((hd r h).hasDerivAt.add_const c)) using 1
    ring
  have mono : MonotoneOn F (Icc s t) := by
    apply monotoneOn_of_deriv_nonneg (convex_Icc s t)
    · exact fun r h => (d r h).continuousAt.continuousWithinAt
    · exact fun r h => (d r (interior_subset h)).differentiableAt.differentiableWithinAt
    intro r h
    rw [(d r (interior_subset h)).deriv]
    exact mul_nonneg (Real.exp_pos _).le (hr r (interior_subset h))
  exact mono (left_mem_Icc.mpr hst) (right_mem_Icc.mpr hst) hst

private theorem barrier {f : ℝ → ℝ} {s t g c : ℝ} (h0 : 0 ≤ f s + c)
    (hd : ∀ r ∈ Icc s t, DifferentiableAt ℝ f r)
    (hr : ∀ r ∈ Icc s t, 0 ≤ deriv f r + g * (f r + c)) :
    ∀ r ∈ Icc s t, 0 ≤ f r + c := by
  intro r h
  have sub : Icc s r ⊆ Icc s t := fun _ hx => ⟨hx.1, hx.2.trans h.2⟩
  have hle := comparison h.1 (fun x hx => hd x (sub hx)) (fun x hx => hr x (sub hx))
  exact nonneg_of_mul_nonneg_right ((mul_nonneg (Real.exp_pos _).le h0).trans hle)
    (Real.exp_pos _)

theorem issf_inflated_set_invariance {h : ℝ → ℝ} {s t g excess cap reserve boxHi safe : ℝ}
    (hg : 0 < g) (he : 0 ≤ excess) (hc : excess ≤ cap) (hr : cap ≤ reserve)
    (clearance : boxHi + cap / g ≤ safe)
    (h0 : -(excess / g) ≤ h s)
    (hd : ∀ r ∈ Icc s t, DifferentiableAt ℝ h r)
    (hflow : ∀ r ∈ Icc s t, -excess ≤ deriv h r + g * h r) :
    0 ≤ cap ∧ excess ≤ reserve ∧ ∀ r ∈ Icc s t,
      -(excess / g) ≤ h r ∧ boxHi - h r ≤ safe := by
  have inv := barrier (f := h) (g := g) (c := excess / g) (by linarith) hd
    (fun r hx => by rw [mul_add, mul_div_cancel₀ _ hg.ne']; linarith [hflow r hx])
  refine ⟨he.trans hc, hc.trans hr, fun r hx => ?_⟩
  constructor <;> linarith [inv r hx, div_le_div_of_nonneg_right hc hg.le]

structure Timing where
  tau : ℝ
  delay : ℝ
  maxDelay : ℝ
  drops : ℕ
  period : 0 < tau
  delayNonneg : 0 ≤ delay
  delayLe : delay ≤ maxDelay
  maxLe : maxDelay ≤ tau

noncomputable def Timing.horizon (p : Timing) : ℝ := (p.drops + 1 : ℝ) * p.tau + p.maxDelay

private theorem hold_le (p : Timing) {k : ℕ} (h : k ≤ p.drops) :
    (k + 1 : ℝ) * p.tau + p.delay ≤ p.horizon :=
  add_le_add (mul_le_mul_of_nonneg_right (by exact_mod_cast Nat.succ_le_succ h) p.period.le)
    p.delayLe

structure Margin (m : ℕ) where
  lx : ℚ
  lu : Fin m → ℚ
  du : Fin m → ℚ
  dxBase : ℚ
  dx : ℚ
  lossBase : ℚ
  loss : ℚ
  delta : ℚ
  lxPos : 0 ≤ lx
  luPos : ∀ i, 0 ≤ lu i
  dxLe : dxBase ≤ dx
  lossLe : lossBase ≤ loss

def Margin.total (q : Margin m) : ℚ := q.lx * q.dx + dot q.lu q.du + q.loss + q.delta

/-- The nominal residual along the reference can lose at most loss.
The plant discrepancy and the state/input perturbation are separate. -/
structure ResidualBounds (q : Margin m) (sample res dx : ℝ) : Prop where
  bounds : ∃ (ref model : ℝ) (du : Fin m → ℝ),
    sample - ref ≤ q.loss ∧ |res - model| ≤ q.delta ∧
    |model - ref| ≤ q.lx * dx + ∑ i, (q.lu i : ℝ) * du i ∧ ∀ i, du i ≤ q.du i

theorem zoh_delay_mr_cbf_step_sound {p : Timing} {s : ℝ} {q : Margin m}
    {a u : Fin m → ℚ} {drift : ℚ} {res dx : ℝ → ℝ}
    (hfilter : -drift + q.total ≤ dot a u)
    (htube : ∀ t ∈ Icc (s + p.delay) (s + p.horizon), dx t ≤ q.dx)
    (hpert : ∀ t ∈ Icc (s + p.delay) (s + p.horizon),
      ResidualBounds q (↑(drift + dot a u : ℚ)) (res t) (dx t)) :
    (∀ t ∈ Icc (s + p.delay) (s + p.horizon), 0 ≤ res t) ∧
    (∀ k : ℕ, k ≤ p.drops → ∀ t ∈ Icc (s + p.delay) (s + ((k + 1 : ℝ) * p.tau + p.delay)),
      0 ≤ res t) := by
  suffices h : ∀ t ∈ Icc (s + p.delay) (s + p.horizon), 0 ≤ res t from
    ⟨h, fun _ hk t ht => h t ⟨ht.1, ht.2.trans (by gcongr; exact hold_le p hk)⟩⟩
  intro t ht
  obtain ⟨ref, model, du, loss, disc, lip, hdu⟩ := (hpert t ht).bounds
  have hsum : ∑ i, (q.lu i : ℝ) * du i ≤ (dot q.lu q.du : ℝ) := by
    simp only [dot, Rat.cast_sum, Rat.cast_mul]
    exact Finset.sum_le_sum fun i _ => mul_le_mul_of_nonneg_left (hdu i)
      (by exact_mod_cast q.luPos i)
  have hm : (q.lx : ℝ) * q.dx + (dot q.lu q.du : ℝ) + q.loss + q.delta ≤
      ↑(drift + dot a u : ℚ) := by
    unfold Margin.total at hfilter
    exact_mod_cast (show q.lx * q.dx + dot q.lu q.du + q.loss + q.delta ≤ drift + dot a u
      by linarith)
  have tri := (abs_sub_le (res t) model ref).trans (add_le_add disc lip)
  refine M1.robust_cbf_budget_nonneg (res_ref := ref) (Lx := q.lx) (by exact_mod_cast q.lxPos)
    (Lu := 1) zero_le_one ?_ (htube t ht)
    (add_le_add_right hsum (q.delta : ℝ)) ?_ <;> linarith

/-- The pre-hold handles the first delay. Each subsequent sample may skip
up to the certified number of packets. Only the realized subinterval is used. -/
theorem zoh_delay_mr_cbf_multi_step_sound {p : Timing} {h : ℝ → ℝ} {g : ℝ}
    {sample : ℕ → ℝ} {miss : ℕ → ℕ} (start : sample 0 = 0)
    (next : ∀ k, sample (k + 1) = sample k + (miss k + 1 : ℝ) * p.tau)
    (bounded : ∀ k, miss k ≤ p.drops) (init : 0 ≤ h 0)
    (pre : ∀ t ∈ Ioc 0 p.delay, 0 ≤ h t)
    (steps : ∀ k, ∀ t ∈ Icc (sample k + p.delay) (sample k + p.horizon),
      DifferentiableAt ℝ h t ∧ 0 ≤ deriv h t + g * h t) :
    ∀ t : ℝ, 0 ≤ t → 0 ≤ h t := by
  have span (k : ℕ) : p.tau ≤ (miss k + 1 : ℝ) * p.tau := by
    nlinarith [mul_nonneg (Nat.cast_nonneg (α := ℝ) (miss k)) p.period.le]
  have cover (k : ℕ) : ∀ t ∈ Icc 0 (sample k + p.delay), 0 ≤ h t := by
    induction k with
    | zero =>
      rw [start, zero_add]
      intro t ht
      exact ht.1.eq_or_lt.elim (fun e => e ▸ init) (fun e => pre t ⟨e, ht.2⟩)
    | succ k ih =>
      intro t ht
      rcases le_total t (sample k + p.delay) with he | he
      · exact ih t ⟨ht.1, he⟩
      have nonneg : 0 ≤ sample k + p.delay := by
        have hs (j : ℕ) : 0 ≤ sample j := by
          induction j with
          | zero => exact start.ge
          | succ j hj => rw [next]; exact add_nonneg hj (p.period.le.trans (span j))
        exact add_nonneg (hs k) p.delayNonneg
      have hb := barrier (f := h) (g := g) (c := 0)
        (by simpa using ih _ ⟨nonneg, le_rfl⟩)
        (fun x hx => (steps k x hx).1) (fun x hx => by simpa using (steps k x hx).2)
      have hend := ht.2
      rw [next] at hend
      simpa using hb t ⟨he, by linarith [hold_le p (bounded k)]⟩
  intro t ht
  obtain ⟨k, hk⟩ := exists_nat_gt (t / p.tau)
  have grow : (k : ℝ) * p.tau ≤ sample k := by
    clear hk
    induction k with
    | zero => simp [start]
    | succ j ih => rw [next, Nat.cast_succ]; linarith [span j]
  exact cover k t ⟨ht, by linarith [(div_lt_iff₀ p.period).mp hk, p.delayNonneg]⟩


/-- A local hold certificate. All plant estimates are conditional on box
membership and the executed command. There is no box invariance premise. -/
structure ThermalHold where
  timing : Timing
  s : ℝ
  budget : Margin 1
  domain : M1.RatInterval
  concentration : M1.RatInterval
  temp : ℝ → ℝ
  ca : ℝ → ℝ
  dx : ℝ → ℝ
  d0 : ℝ
  lf : ℝ
  expHi : ℝ
  gamma : ℝ
  drift : ℚ

noncomputable def ThermalHold.window (H : ThermalHold) :=
  Icc (H.s + H.timing.delay) (H.s + H.timing.horizon)

noncomputable def ThermalHold.h (H : ThermalHold) (t : ℝ) := 365 - H.temp t

def InDomain (H : ThermalHold) : Prop :=
  (H.domain.mem (H.temp H.s) ∧ H.concentration.mem (H.ca H.s)) ∧
  ∀ t ∈ H.window, H.concentration.mem (H.ca t) ∧
    H.domain.mem (H.temp t - H.budget.dx) ∧ H.domain.mem (H.temp t + H.budget.dx)

structure HoldEvidence (H : ThermalHold) (a b lo hi u : ℚ) : Prop where
  initial : 0 ≤ H.h (H.s + H.timing.delay)
  d0Pos : 0 ≤ H.d0
  deltaPos : 0 ≤ H.budget.delta
  lfPos : 0 < H.lf
  gammaPos : 0 < H.gamma
  expBound : Real.exp (H.lf * H.timing.horizon) ≤ H.expHi
  radius : H.d0 * H.expHi + (H.budget.delta / H.lf) * (H.expHi - 1) ≤ H.budget.dx
  tightened : -H.drift + H.budget.total ≤ b
  plant : InDomain H → lo ≤ u → u ≤ hi → ∀ t ∈ H.window,
    DifferentiableAt ℝ H.h t ∧
    H.dx t ≤ H.d0 * Real.exp (H.lf * (t - H.s)) +
      (H.budget.delta / H.lf) * (Real.exp (H.lf * (t - H.s)) - 1) ∧
    ResidualBounds H.budget (↑(H.drift + a * u : ℚ))
      (deriv H.h t + H.gamma * H.h t) (H.dx t)

theorem single_step_tube_and_barrier_sound {H : ThermalHold} {a b lo hi nom u : ℚ}
    (sat : satHalfSpace1D a b lo hi nom = .ok u) (dom : InDomain H)
    (ev : HoldEvidence H a b lo hi u) :
    ∀ t ∈ H.window, H.dx t ≤ H.budget.dx ∧ 0 ≤ 365 - H.temp t ∧
      DifferentiableAt ℝ H.h t ∧ 0 ≤ deriv H.h t + H.gamma * H.h t := by
  obtain ⟨hl, hu, hb, _⟩ := satHalfSpace1D_sound sat
  have hp := ev.plant dom hl hu
  have tube (t : ℝ) (ht : t ∈ H.window) : H.dx t ≤ H.budget.dx := by
    have ht0 : 0 ≤ t - H.s := by linarith [ht.1, H.timing.delayNonneg]
    have he : Real.exp (H.lf * (t - H.s)) ≤ H.expHi :=
      (Real.exp_le_exp.mpr (mul_le_mul_of_nonneg_left (by linarith [ht.2]) ev.lfPos.le)).trans
        ev.expBound
    exact (hp t ht).2.1.trans ((M1.gronwall_budget_pos_upper (δ := H.budget.delta) ev.d0Pos
      (by exact_mod_cast ev.deltaPos) ev.lfPos ht0 he).trans ev.radius)
  have hres := (zoh_delay_mr_cbf_step_sound (p := H.timing) (s := H.s)
    (q := H.budget) (a := fun _ => a) (u := fun _ => u) (drift := H.drift)
    (res := fun t => deriv H.h t + H.gamma * H.h t)
    (by simpa [dot] using ev.tightened.trans hb) tube
    (fun t ht => by simpa [dot] using (hp t ht).2.2)).1
  have hi' := barrier (f := H.h) (g := H.gamma) (c := 0)
    (by simpa using ev.initial) (fun t ht => (hp t ht).1)
    (fun t ht => by simpa using hres t ht)
  exact fun t ht => ⟨tube t ht, by simpa [ThermalHold.h] using hi' t ht,
    (hp t ht).1, hres t ht⟩

/-! ## Quadratic ISS and deterministic discrepancy -/

structure Lyapunov2 where
  p : ℚ
  q : ℚ
  r : ℚ

def Lyapunov2.det (P : Lyapunov2) := P.p * P.r - P.q ^ 2

noncomputable def Lyapunov2.V (P : Lyapunov2) (x y : ℝ) : ℝ :=
  P.p * x ^ 2 + 2 * P.q * x * y + P.r * y ^ 2

noncomputable def Lyapunov2.alpha₂ (P : Lyapunov2) : ℝ := P.p + (P.r : ℝ)
noncomputable def Lyapunov2.alpha₁ (P : Lyapunov2) : ℝ := P.det / P.alpha₂

private theorem quadratic_bounds {P : Lyapunov2} (hp : 0 < P.p) (hd : 0 < P.det) :
    0 < P.alpha₁ ∧ 0 < P.alpha₂ ∧ ∀ x y : ℝ,
      P.alpha₁ * (x ^ 2 + y ^ 2) ≤ P.V x y ∧ P.V x y ≤ P.alpha₂ * (x ^ 2 + y ^ 2) := by
  have hr : 0 < P.r := pos_of_mul_pos_right (by unfold Lyapunov2.det at hd; nlinarith) hp.le
  have ht : 0 < P.alpha₂ := by unfold Lyapunov2.alpha₂; exact_mod_cast add_pos hp hr
  have ha : 0 < P.alpha₁ := div_pos (by exact_mod_cast hd) ht
  have lower (x y : ℝ) : P.alpha₁ * (x ^ 2 + y ^ 2) ≤ P.V x y := by
    rw [Lyapunov2.alpha₁, div_mul_eq_mul_div, div_le_iff₀ ht]
    simp only [Lyapunov2.V, Lyapunov2.alpha₂, Lyapunov2.det, Rat.cast_sub, Rat.cast_pow,
      Rat.cast_mul]
    linarith only [sq_nonneg ((P.p : ℝ) * x + P.q * y),
      sq_nonneg ((P.q : ℝ) * x + P.r * y)]
  refine ⟨ha, ht, fun x y => ⟨lower x y, ?_⟩⟩
  have hn := (mul_nonneg ha.le (add_nonneg (sq_nonneg y) (sq_nonneg (-x)))).trans
    (lower y (-x))
  unfold Lyapunov2.V Lyapunov2.alpha₂ at *
  linarith only [hn]

/-- The decay inequality is a local plant obligation. The norm squared is
written in coordinates. The radius includes the initial transient. -/
theorem iss_lyapunov_ultimate_bound_sound {P : Lyapunov2} {x y : ℝ → ℝ}
    {rate gain B radius : ℝ} (hp : 0 < P.p) (hdet : 0 < P.det)
    (hl : 0 < rate) (hg : 0 ≤ gain) (hr : 0 ≤ radius)
    (bound : P.alpha₂ * (x 0 ^ 2 + y 0 ^ 2) + gain / rate * B ^ 2 ≤ P.alpha₁ * radius ^ 2)
    (diff : ∀ t ≥ 0, DifferentiableAt ℝ (fun r => P.V (x r) (y r)) t)
    (decay : ∀ t ≥ 0, deriv (fun r => P.V (x r) (y r)) t +
      rate * P.V (x t) (y t) ≤ gain * B ^ 2) :
    0 < P.alpha₁ ∧ (∀ a b : ℝ, 0 < a ^ 2 + b ^ 2 → 0 < P.V a b) ∧
    ∀ t ≥ 0, P.alpha₁ * (x t ^ 2 + y t ^ 2) ≤
      Real.exp (-rate * t) * (P.alpha₂ * (x 0 ^ 2 + y 0 ^ 2)) + gain / rate * B ^ 2 ∧
      Real.sqrt (x t ^ 2 + y t ^ 2) ≤ radius := by
  obtain ⟨ha, hb, quad⟩ := quadratic_bounds hp hdet
  refine ⟨ha, fun a b h => (mul_pos ha h).trans_le (quad a b).1, fun t ht => ?_⟩
  let V (r : ℝ) := P.V (x r) (y r)
  let c := gain / rate * B ^ 2
  have hc : 0 ≤ c := mul_nonneg (div_nonneg hg hl.le) (sq_nonneg _)
  have hx : rate * c = gain * B ^ 2 := by unfold c; rw [← mul_assoc, mul_div_cancel₀ _ hl.ne']
  have comp := comparison (f := fun r => -V r) (g := rate) (c := c) ht
    (fun r h => (diff r h.1).neg) (fun r h => by
      rw [deriv.fun_neg]
      change 0 ≤ -deriv V r + rate * (-V r + c)
      have d : deriv V r + rate * V r ≤ gain * B ^ 2 := decay r h.1
      linarith)
  rw [mul_zero, Real.exp_zero, one_mul] at comp
  have mul := mul_le_mul_of_nonneg_left comp (inv_nonneg.mpr (Real.exp_pos (rate*t)).le)
  rw [← mul_assoc _ (Real.exp _), inv_mul_cancel₀ (Real.exp_pos _).ne', one_mul,
    ← Real.exp_neg, ← neg_mul] at mul
  have init := (quad (x 0) (y 0)).2
  have pos := Real.exp_pos (-rate * t)
  have est : P.alpha₁ * (x t ^ 2 + y t ^ 2) ≤
      Real.exp (-rate * t) * (P.alpha₂ * (x 0 ^ 2 + y 0 ^ 2)) + c := by
    apply (quad (x t) (y t)).1.trans
    unfold V at mul
    linarith only [mul, mul_nonneg pos.le hc, mul_le_mul_of_nonneg_left init pos.le]
  refine ⟨est, (Real.sqrt_le_iff).mpr ⟨hr, le_of_mul_le_mul_left ?_ ha⟩⟩
  have he : Real.exp (-rate * t) ≤ 1 := Real.exp_le_one_iff.mpr (by nlinarith)
  exact est.trans ((add_le_add_left (mul_le_of_le_one_left
    (mul_nonneg hb.le (add_nonneg (sq_nonneg _) (sq_nonneg _))) he) c).trans bound)

theorem layer1_discrepancy_breach_refutes_model {meas model tube noise : ℝ}
    (breach : tube + noise < |meas - model|) (truth : ℝ) :
    ¬ (|truth - model| ≤ tube ∧ |meas - truth| ≤ noise) := by
  rintro ⟨h, e⟩
  linarith [abs_sub_le meas truth model]


/-! ## Finite-horizon sequential inference -/

open MeasureTheory Filter
open scoped MeasureTheory ProbabilityTheory

section Probability

variable {Ω : Type*} [inst : MeasurableSpace Ω] {μ : Measure Ω} [IsProbabilityMeasure μ]
  {F : Filtration ℕ inst}

theorem ville_maximal_ineq_v436 {M : ℕ → Ω → ℝ}
    (hs : Supermartingale M F μ) (hn : ∀ k ω, 0 ≤ M k ω)
    (n : ℕ) {a : ℝ} (ha : 0 < a) :
    a * μ.real {ω | ∃ k ≤ n, a ≤ M k ω} ≤ ∫ ω, M 0 ω ∂μ := by
  let τ : Ω → WithTop ℕ := fun ω => ↑(hittingBtwn M (Ici a) 0 n ω : ℕ)
  have stop : IsStoppingTime F τ :=
    hs.stronglyAdapted.adapted.isStoppingTime_hittingBtwn measurableSet_Ici
  have upperBound : ∀ ω, τ ω ≤ (n : WithTop ℕ) :=
    fun ω => WithTop.coe_le_coe.mpr (hittingBtwn_le ω)
  have lowerBound : (fun _ : Ω => ((0 : ℕ) : WithTop ℕ)) ≤ τ :=
    fun _ => WithTop.coe_le_coe.mpr (Nat.zero_le _)
  have opt := hs.neg.expected_stoppedValue_mono (isStoppingTime_const F 0) stop
    lowerBound upperBound
  change (∫ ω, -M 0 ω ∂μ) ≤ ∫ ω, -(stoppedValue M τ ω) ∂μ at opt
  rw [integral_neg, integral_neg, neg_le_neg_iff] at opt
  have integr := integrable_stoppedValue ℕ stop hs.integrable upperBound
  have nn : 0 ≤ᵐ[μ] stoppedValue M τ := ae_of_all _ fun ω => hn _ ω
  refine le_trans ?_ ((mul_meas_ge_le_integral_of_nonneg nn integr a).trans opt)
  apply mul_le_mul_of_nonneg_left _ ha.le
  refine measureReal_mono ?_ (measure_ne_top _ _)
  rintro ω ⟨k, hk, hit⟩
  exact stoppedValue_hittingBtwn_mem (u := M) (s := Ici a) (n := 0) (m := n)
    ⟨k, ⟨Nat.zero_le _, hk⟩, hit⟩

def gridFloor (G : ℕ) (x : ℚ) : ℚ := Rat.divInt ((G : ℚ) * x).floor G

def betStep (G : ℕ) (mean bet wealth z : ℚ) : ℚ :=
  gridFloor G (wealth * (1 + bet * (z + -mean)))

private theorem floor_bounds {G : ℕ} (hG : 0 < G) {x : ℚ} (hx : 0 ≤ x) :
    0 ≤ gridFloor G x ∧ (gridFloor G x).den ∣ G ∧ gridFloor G x ≤ x := by
  have hg : 0 < (G : ℚ) := by exact_mod_cast hG
  have eq : gridFloor G x = (⌊(G : ℚ) * x⌋ : ℚ) / G := by
    rw [gridFloor, Rat.divInt_eq_div, Int.cast_natCast]
    rfl
  refine ⟨?_, ?_, ?_⟩
  · rw [eq]
    exact div_nonneg (by exact_mod_cast Int.floor_nonneg.mpr (mul_nonneg hg.le hx)) hg.le
  · exact_mod_cast Rat.den_dvd ((G : ℚ) * x).floor (G : ℤ)
  · rw [eq, div_le_iff₀ hg, mul_comm x]
    exact Int.floor_le _

private theorem bet_bounds {G : ℕ} {mean bet w z : ℚ}
    (hG : 0 < G) (hm : 0 < mean) (hb : 0 ≤ bet) (hlt : bet < 1 / mean)
    (hw : 0 ≤ w) (hz : 0 ≤ z) :
    0 ≤ betStep G mean bet w z ∧ (betStep G mean bet w z).den ∣ G ∧
      betStep G mean bet w z ≤ w * (1 + bet * (z + -mean)) :=
  floor_bounds hG (mul_nonneg hw (by nlinarith [(lt_div_iff₀ hm).mp hlt]))

noncomputable def asReal (f : Ω → ℚ) (ω : Ω) : ℝ := f ω

omit inst in
private theorem real_meas {m : MeasurableSpace Ω} {f : Ω → ℚ}
    (h : Measurable[m] f) : Measurable[m] (asReal f) :=
  (measurable_of_countable (fun x : ℚ => (x : ℝ))).comp h

omit inst in
private theorem bet_meas {m : MeasurableSpace Ω} {w z : Ω → ℚ}
    (hw : Measurable[m] w) (hz : Measurable[m] z) (G : ℕ) (mean bet : ℚ) :
    Measurable[m] (fun ω => betStep G mean bet (w ω) (z ω)) :=
  (measurable_of_countable (fun x : ℚ × ℚ => betStep G mean bet x.1 x.2)).comp
    (hw.prodMk hz)

/-- Only the score's conditional mean is assumed. The pull-out step uses
predictability of prior wealth. Neither independence nor an exact factor
expectation is required. -/
theorem floored_supermartingale_step {G : ℕ} {mean bet : ℚ}
    {w z : Ω → ℚ} {m : MeasurableSpace Ω} (hm : m ≤ inst)
    (hG : 0 < G) (hmean : 0 < mean) (hb : 0 ≤ bet) (hlt : bet < 1 / mean)
    (hw : ∀ ω, 0 ≤ w ω) (hwm : Measurable[m] w) (hwi : Integrable (asReal w) μ)
    (hz : ∀ ω, z ω ∈ Icc (0 : ℚ) 1) (hzm : Measurable[inst] z)
    (null : μ[asReal z | m] ≤ᵐ[μ] fun _ => (mean : ℝ)) :
    let u := fun ω => betStep G mean bet (w ω) (z ω)
    (∀ ω, 0 ≤ u ω ∧ (u ω).den ≤ G ∧ u ω ≤ w ω * (1 + bet * (z ω + -mean))) ∧
    Integrable (asReal u) μ ∧ μ[asReal u | m] ≤ᵐ[μ] asReal w := by
  intro u
  have point (ω : Ω) := bet_bounds hG hmean hb hlt (hw ω) (hz ω).1
  have pos (ω : Ω) : 0 ≤ asReal w ω := by unfold asReal; exact_mod_cast hw ω
  have score (ω : Ω) : asReal z ω ∈ Icc (0 : ℝ) 1 :=
    by unfold asReal; exact ⟨by exact_mod_cast (hz ω).1, by exact_mod_cast (hz ω).2⟩
  have zi : Integrable (asReal z) μ :=
    (integrable_const (1 : ℝ)).mono' (real_meas hzm).aestronglyMeasurable
      (ae_of_all _ fun ω => by rw [Real.norm_eq_abs, abs_of_nonneg (score ω).1]; exact (score ω).2)
  let c : Ω → ℝ := fun _ => 1 - (bet : ℝ) * mean
  let f := c + (bet : ℝ) • asReal z
  have ci : Integrable c μ := integrable_const _
  have bi := zi.const_mul (bet : ℝ)
  have fi : Integrable f μ := ci.add bi
  have bp : 0 ≤ (bet : ℝ) := by exact_mod_cast hb
  have prod : Integrable (asReal w * f) μ := by
    refine hwi.mul_bdd (c := |1 - (bet : ℝ) * mean| + bet) fi.aestronglyMeasurable ?_
    apply ae_of_all
    intro ω
    rw [Real.norm_eq_abs]
    refine (abs_add_le (c ω) ((bet : ℝ) * asReal z ω)).trans (add_le_add le_rfl ?_)
    rw [abs_of_nonneg (mul_nonneg bp (score ω).1)]
    exact mul_le_of_le_one_right bp (score ω).2
  have le (ω : Ω) : asReal u ω ≤ (asReal w * f) ω := by
    have hs := (point ω).2.2
    change (↑(betStep G mean bet (w ω) (z ω)) : ℝ) ≤
      (w ω : ℝ) * (1 - (bet : ℝ) * mean + bet * (z ω : ℝ))
    apply le_trans (Rat.cast_le.mpr hs)
    push_cast
    exact le_of_eq (by ring)
  have ui : Integrable (asReal u) μ := by
    refine prod.mono'
      (real_meas (bet_meas (hwm.mono hm le_rfl) hzm G mean bet)).aestronglyMeasurable
      (ae_of_all _ fun ω => ?_)
    rw [Real.norm_eq_abs, abs_of_nonneg (show 0 ≤ asReal u ω by
      unfold asReal u
      exact_mod_cast (point ω).1)]
    exact le ω
  refine ⟨fun ω => ⟨(point ω).1, Nat.le_of_dvd hG (point ω).2.1, (point ω).2.2⟩, ui, ?_⟩
  have pull := condExp_mul_of_stronglyMeasurable_left (real_meas hwm).stronglyMeasurable prod fi
  have add := condExp_add ci (show Integrable ((bet : ℝ) • asReal z) μ from bi) m
  have const : μ[c | m] = c := condExp_const hm _
  rw [const] at add
  refine (condExp_mono ui prod (ae_of_all _ le)).trans (pull.le.trans ?_)
  filter_upwards [add, condExp_smul (μ := μ) (bet : ℝ) (asReal z) m, null] with ω ha hs hn
  change asReal w ω * μ[f | m] ω ≤ asReal w ω
  apply mul_le_of_le_one_right (pos ω)
  unfold f
  rw [ha, Pi.add_apply, hs, Pi.smul_apply, smul_eq_mul]
  dsimp only [c] at *
  linarith only [mul_le_mul_of_nonneg_left hn bp]


structure Betting (K : ℕ) where
  grid : ℕ
  mean : ℚ
  bet : Fin K → ℚ
  weight : Fin K → ℚ

variable {K : ℕ}

structure Betting.Valid (b : Betting K) : Prop where
  gridPos : 0 < b.grid
  meanRange : b.mean ∈ Ioo (0 : ℚ) 1
  betRange : ∀ j, b.bet j ∈ Ico (0 : ℚ) (1 / b.mean)
  weightPos : ∀ j, 0 < b.weight j
  normalized : ∑ j, b.weight j = 1

def Betting.update (b : Betting K) (w : Fin K → ℚ) (z : ℚ) (j : Fin K) : ℚ :=
  betStep b.grid b.mean (b.bet j) (w j) z

def Betting.mix (b : Betting K) (w : Fin K → ℚ) : ℚ := dot b.weight w

/-- The first factor uses the score measurable at time one. -/
def balances (b : Betting K) (z : ℕ → Ω → ℚ) : ℕ → Ω → Fin K → ℚ
  | 0, _, _ => 1
  | i+1, ω, j => b.update (balances b z i ω) (z (i+1) ω) j

def ratBettingWealth (b : Betting K) (z : ℕ → Ω → ℚ) (i : ℕ) (ω : Ω) : ℚ :=
  b.mix (balances b z i ω)

private theorem mix_den {b : Betting K} (hb : b.Valid) {w : Fin K → ℚ}
    (hw : ∀ j, (w j).den ∣ b.grid) :
    (b.mix w).den ≤ (∏ j, (b.weight j).den) * b.grid := by
  let D := (∏ j, (b.weight j).den) * b.grid
  have pos : 0 < D := Nat.mul_pos (Finset.prod_pos fun j _ => (b.weight j).den_pos) hb.gridPos
  suffices h : ∀ s : Finset (Fin K), (∑ j ∈ s, b.weight j * w j).den ∣ D from
    Nat.le_of_dvd pos (h Finset.univ)
  intro s
  induction s using Finset.induction_on with
  | empty => simp
  | @insert j s hj ih =>
    rw [Finset.sum_insert hj]
    exact (Rat.add_den_dvd_lcm _ _).trans (Nat.lcm_dvd
      ((Rat.mul_den_dvd _ _).trans (Nat.mul_dvd_mul
        (Finset.dvd_prod_of_mem (fun i => (b.weight i).den) (Finset.mem_univ j)) (hw j))) ih)

omit [IsProbabilityMeasure μ] in
private theorem super_sum {X : Fin K → ℕ → Ω → ℝ}
    (h : ∀ j, Supermartingale (X j) F μ) (s : Finset (Fin K)) :
    Supermartingale (∑ j ∈ s, X j) F μ := by
  induction s using Finset.induction_on with
  | empty =>
    rw [Finset.sum_empty]
    exact (martingale_zero ℝ F μ).supermartingale
  | @insert j s hj ih =>
    rw [Finset.sum_insert hj]
    exact (h j).add ih

theorem ratBettingWealth_supermartingale_and_typeI {b : Betting K} (hb : b.Valid)
    {z : ℕ → Ω → ℚ} (hz : ∀ k ω, z (k + 1) ω ∈ Icc (0 : ℚ) 1)
    (hm : ∀ k, Measurable[F (k + 1)] (z (k + 1)))
    (null : ∀ k, μ[asReal (z (k + 1)) | F k] ≤ᵐ[μ] fun _ => (b.mean : ℝ)) :
    let W := ratBettingWealth b z
    (∀ ω, W 0 ω = 1) ∧
    (∀ k ω, 0 ≤ W k ω ∧ (W k ω).den ≤ (∏ j, (b.weight j).den) * b.grid ∧
      ∀ j, 0 ≤ balances b z k ω j ∧ (balances b z k ω j).den ≤ b.grid) ∧
    Supermartingale (fun k => asReal (W k)) F μ ∧
    ∀ (n : ℕ) (α : ℝ), α ∈ Ioo (0 : ℝ) 1 →
      μ.real {ω | ∃ k ≤ n, 1 / α ≤ asReal (W k) ω} ≤ α := by
  intro W
  let X (j : Fin K) (k : ℕ) (ω : Ω) := balances b z k ω j
  have det (j : Fin K) (k : ℕ) (ω : Ω) :
      0 ≤ X j k ω ∧ (X j k ω).den ∣ b.grid := by
    induction k with
    | zero => simp [X, balances]
    | succ k ih =>
      have d := bet_bounds hb.gridPos hb.meanRange.1 (hb.betRange j).1 (hb.betRange j).2
        ih.1 (hz k ω).1
      exact ⟨d.1, d.2.1⟩
  have meas (j : Fin K) (k : ℕ) : Measurable[F k] (X j k) := by
    induction k with
    | zero => exact measurable_const
    | succ k ih =>
      exact bet_meas (ih.mono (F.mono (Nat.le_succ k)) le_rfl) (hm k)
        b.grid b.mean (b.bet j)
  have sm (j : Fin K) : Supermartingale (fun k => asReal (X j k)) F μ := by
    have step (k : ℕ) (hi : Integrable (asReal (X j k)) μ) :
        Integrable (asReal (X j (k + 1))) μ ∧
        μ[asReal (X j (k + 1)) | F k] ≤ᵐ[μ] asReal (X j k) :=
      (floored_supermartingale_step (F.le k) hb.gridPos hb.meanRange.1
        (hb.betRange j).1 (hb.betRange j).2 (fun ω => (det j k ω).1) (meas j k) hi
        (hz k) ((hm k).mono (F.le _) le_rfl) (null k)).2
    have hi (k : ℕ) : Integrable (asReal (X j k)) μ := by
      induction k with
      | zero => exact integrable_const (μ := μ) ((1 : ℚ) : ℝ)
      | succ k ih => exact (step k ih).1
    exact supermartingale_nat (fun k => (real_meas (meas j k)).stronglyMeasurable)
      hi (fun k => (step k (hi k)).2)
  have init (ω : Ω) : W 0 ω = 1 := by
    simp [W, ratBettingWealth, Betting.mix, dot, balances, hb.normalized]
  have nn (k : ℕ) (ω : Ω) : 0 ≤ W k ω :=
    Finset.sum_nonneg fun j _ => mul_nonneg (hb.weightPos j).le (det j k ω).1
  have mix : Supermartingale (fun k => asReal (W k)) F μ := by
    let Y (j : Fin K) := (b.weight j : ℝ) • (fun k => asReal (X j k))
    have eq : (fun k => asReal (W k)) = ∑ j, Y j := by
      funext k ω
      simp [asReal, W, ratBettingWealth, Betting.mix, dot, Y, X, Finset.sum_apply]
    rw [eq]
    exact super_sum (X := Y) (fun j => (sm j).smul_nonneg
      (by exact_mod_cast (hb.weightPos j).le)) _
  refine ⟨init, fun k ω => ⟨nn k ω, mix_den hb (fun j => (det j k ω).2), fun j =>
    ⟨(det j k ω).1, Nat.le_of_dvd hb.gridPos (det j k ω).2⟩⟩, mix, fun n α hα => ?_⟩
  have h := ville_maximal_ineq_v436 mix
    (fun k ω => by unfold asReal; exact_mod_cast nn k ω) n (one_div_pos.mpr hα.1)
  have i : (∫ ω, asReal (W 0) ω ∂μ) = 1 := by simp [asReal, init]
  rw [i, one_div, inv_mul_le_iff₀ hα.1, mul_one] at h
  simpa only [one_div] using h

end Probability


/-! ## Exact replay. Record zero follows the first update. -/

variable {K : ℕ}

structure MonitorConfig (K : ℕ) where
  betting : Betting K
  deadband : ℚ
  kappa : ℚ
  alphaWarn : ℚ
  alphaAlarm : ℚ
  cusumWarn : ℚ
  cusumAlarm : ℚ

structure Observation where
  residual : ℚ
  tolerance : ℚ
  deriving DecidableEq, Repr

def score (deadband : ℚ) (o : Observation) : ℚ :=
  min 1 (max 0 (|o.residual| + -deadband) * (o.tolerance + -deadband)⁻¹)

def cusumStep (kappa s e : ℚ) : ℚ := max 0 (s + |e| + -kappa)

/-- Exposed recursion keeps concrete replay reducible across the module boundary.
The initial value is excluded from the indexed output. -/
def scanUpdates {α β : Type} (f : β → α → β) (v : β) : List α → List β
  | [] => []
  | x :: xs => f v x :: scanUpdates f (f v x) xs

private theorem scan_spec {α β : Type} (f : β → α → β) (v : β) (xs : List α) :
    scanUpdates f v xs = (xs.scanl f v).tail := by
  induction xs generalizing v with
  | nil => simp [scanUpdates]
  | cons x xs ih =>
    rw [scanUpdates, ih, List.scanl_cons, List.tail_cons]
    cases xs <;> simp

def replayBetting (b : Betting K) (zs : List ℚ) : List ℚ :=
  (scanUpdates b.update (fun _ => 1) zs).map b.mix

def replayCusum (kappa : ℚ) (errors : List ℚ) : List ℚ :=
  scanUpdates (cusumStep kappa) 0 errors

structure Detection where
  trace : List ℚ
  warning : Option ℕ
  alarm : Option ℕ
  deriving DecidableEq, Repr

def detect (xs : List ℚ) (warn alarm : ℚ) : Detection :=
  ⟨xs, xs.findIdx? (fun x => decide (warn ≤ x)), xs.findIdx? (fun x => decide (alarm ≤ x))⟩

def replayMonitorTrace (c : MonitorConfig K) (xs : List Observation) : Detection × Detection :=
  (detect (replayBetting c.betting (xs.map (score c.deadband))) c.alphaWarn⁻¹ c.alphaAlarm⁻¹,
   detect (replayCusum c.kappa (xs.map Observation.residual)) c.cusumWarn c.cusumAlarm)

def FirstCrossing (xs : List ℚ) (level : ℚ) (idx : Option ℕ) : Prop :=
  (idx = none ↔ ∀ x ∈ xs, x < level) ∧
  ∀ i, idx = some i ↔ ∃ hi : i < xs.length, level ≤ xs[i] ∧ ∀ j, ∀ hj : j < i,
    xs[j]'(hj.trans hi) < level

private theorem crossing (xs : List ℚ) (l : ℚ) :
    FirstCrossing xs l (xs.findIdx? (fun x => decide (l ≤ x))) := by
  constructor
  · simp
  intro i
  rw [List.findIdx?_eq_some_iff_findIdx_eq]
  constructor
  · rintro ⟨hi, he⟩
    exact ⟨hi, by simpa using (List.findIdx_eq hi).mp he⟩
  · rintro ⟨hi, he⟩
    exact ⟨hi, (List.findIdx_eq hi).mpr (by simpa using he)⟩

theorem ratBetting_and_cusum_trace_replay_sound (c : MonitorConfig K) (xs : List Observation) :
    let (w, s) := replayMonitorTrace c xs
    let zs := xs.map (score c.deadband)
    let es := xs.map Observation.residual
    w.trace.length = xs.length ∧ s.trace.length = xs.length ∧
    (∀ i, ∀ h : i < w.trace.length,
      w.trace[i] = c.betting.mix ((zs.take (i+1)).foldl c.betting.update (fun _ => 1))) ∧
    (∀ i, ∀ h : i < s.trace.length,
      s.trace[i] = (es.take (i+1)).foldl (cusumStep c.kappa) 0) ∧
    FirstCrossing w.trace c.alphaWarn⁻¹ w.warning ∧
    FirstCrossing w.trace c.alphaAlarm⁻¹ w.alarm ∧
    FirstCrossing s.trace c.cusumWarn s.warning ∧
    FirstCrossing s.trace c.cusumAlarm s.alarm := by
  dsimp only [replayMonitorTrace, detect]
  refine ⟨by simp [replayBetting, scan_spec], by simp [replayCusum, scan_spec], ?_, ?_,
    crossing _ _, crossing _ _, crossing _ _, crossing _ _⟩
  · intro i hi
    simp only [replayBetting, scan_spec, List.getElem_map, List.getElem_tail, List.getElem_scanl]
  · intro i hi
    simp only [replayCusum, scan_spec, List.getElem_tail, List.getElem_scanl]


/-! ## Runtime assurance -/

inductive Mode where
  | nominal | filtered | degraded | fallback
  deriving DecidableEq, Repr

inductive FallbackAction where
  | emergencyShutdown | emergencyCurrentShutdown | emergencyFeedReductionShutdown
  | emergencyVentAndQuench
  deriving DecidableEq, Repr

inductive Action where
  | applyInput (u : ℚ)
  | shutdown (action : FallbackAction)
  deriving DecidableEq, Repr

inductive Trigger where
  | safetyEnvelopeBreach | domainBoxExit | layer1DiscrepancyBreach | filterBoxInfeasible
  | dropoutOrStalenessExceeded | stuckSensorFault | layer2BettingAlarm
  | layer2CusumAlarm | layer2DriftWarning | cbfFilterIntervention
  deriving DecidableEq, Repr

structure Policy where
  maxDrops : ℕ
  maxAge : ℚ
  wealthWarn : ℚ
  wealthAlarm : ℚ
  cusumWarn : ℚ
  cusumAlarm : ℚ
  hardCusum : Bool
  dwell : ℕ
  hyst : ℚ
  reserve : ℚ
  fallbackAction : FallbackAction
  deriving DecidableEq, Repr

structure State where
  mode : Mode
  count : ℕ
  deriving DecidableEq, Repr

/-- Encoding the latch in the mode rules out contradictory latch bits. -/
def State.latched (s : State) : Bool := decide (s.mode = .fallback)

structure Telemetry where
  envelopeBreach : Bool
  domainExit : Bool
  observation : Observation
  drops : ℕ
  age : ℚ
  stuck : Bool
  wealth : ℚ
  cusum : ℚ
  deriving DecidableEq, Repr

structure RTAInput extends Telemetry where
  infeasible : Bool
  intervention : Bool
  slack : ℚ
  applied : ℚ
  reserveActive : Bool := false
  deriving DecidableEq, Repr

structure Output where
  next : State
  action : Action
  primary : Option Trigger
  deriving DecidableEq, Repr

def Hard (p : Policy) (i : RTAInput) : Prop :=
  i.envelopeBreach = true ∨ i.domainExit = true ∨
  i.observation.tolerance < |i.observation.residual| ∨ i.infeasible = true ∨
  p.maxDrops < i.drops ∨ p.maxAge < i.age ∨ i.stuck = true ∨ p.wealthAlarm ≤ i.wealth ∨
  (p.hardCusum = true ∧ p.cusumAlarm ≤ i.cusum)

instance (p : Policy) (i : RTAInput) : Decidable (Hard p i) := by
  unfold Hard
  infer_instance

def Warning (p : Policy) (i : Telemetry) : Prop :=
  p.cusumAlarm ≤ i.cusum ∨ p.wealthWarn ≤ i.wealth ∨ p.cusumWarn ≤ i.cusum

instance (p : Policy) (i : Telemetry) : Decidable (Warning p i) := by
  unfold Warning
  infer_instance

def primaryTrigger (p : Policy) (i : RTAInput) : Option Trigger :=
  if i.envelopeBreach then some .safetyEnvelopeBreach
  else if i.domainExit then some .domainBoxExit
  else if i.observation.tolerance < |i.observation.residual| then some .layer1DiscrepancyBreach
  else if i.infeasible then some .filterBoxInfeasible
  else if p.maxDrops < i.drops ∨ p.maxAge < i.age then some .dropoutOrStalenessExceeded
  else if i.stuck then some .stuckSensorFault
  else if p.wealthAlarm ≤ i.wealth then some .layer2BettingAlarm
  else if p.cusumAlarm ≤ i.cusum then some .layer2CusumAlarm
  else if p.wealthWarn ≤ i.wealth ∨ p.cusumWarn ≤ i.cusum then some .layer2DriftWarning
  else if i.intervention then some .cbfFilterIntervention
  else none

def Clean (p : Policy) (i : RTAInput) : Prop :=
  ¬ Hard p i ∧ ¬ Warning p i.toTelemetry ∧ i.intervention = false ∧ p.hyst ≤ i.slack

instance (p : Policy) (i : RTAInput) : Decidable (Clean p i) := by
  unfold Clean
  infer_instance

def liveMode (p : Policy) (s : State) (i : RTAInput) : Mode :=
  if Warning p i.toTelemetry ∨ i.reserveActive = true then .degraded
  else if i.intervention then .filtered
  else if Clean p i ∧ p.dwell ≤ s.count + 1 then .nominal
  else s.mode

def stepRTA (p : Policy) (s : State) (i : RTAInput) : Output :=
  if Hard p i ∨ s.mode = .fallback then
    ⟨⟨.fallback, 0⟩, .shutdown p.fallbackAction, primaryTrigger p i⟩
  else
    ⟨⟨liveMode p s i, if Clean p i then s.count + 1 else 0⟩,
      .applyInput i.applied, primaryTrigger p i⟩

abbrev rtaStep := stepRTA

def runRTA (p : Policy) (s : State) (xs : List RTAInput) : State :=
  xs.foldl (fun st i => (stepRTA p st i).next) s

theorem infeasibility_or_breach_implies_fallback {p : Policy} (s : State) {i : RTAInput}
    (h : Hard p i) :
    let out := stepRTA p s i
    out.next.mode = .fallback ∧ out.next.latched = true ∧
    out.action = .shutdown p.fallbackAction ∧ out.primary = primaryTrigger p i ∧
    out.primary ≠ none := by
  have hn : primaryTrigger p i ≠ none := by
    unfold primaryTrigger
    unfold Hard at h
    split_ifs <;> simp only [ne_eq, reduceCtorEq, not_false_eq_true, not_true_eq_false]
    tauto
  simp [stepRTA, State.latched, h, hn]

theorem fallback_is_absorbing_latch (p : Policy) {s : State} (h : s.mode = .fallback)
    (xs : List RTAInput) :
    (runRTA p s xs).mode = .fallback ∧ (runRTA p s xs).latched = true ∧
    ∀ i, (stepRTA p (runRTA p s xs) i).action = .shutdown p.fallbackAction := by
  have latch : (runRTA p s xs).mode = .fallback := by
    induction xs generalizing s with
    | nil => exact h
    | cons x xs ih =>
      exact ih (s := (stepRTA p s x).next) (by simp [stepRTA, h])
  exact ⟨latch, by simp [State.latched, latch], fun i => by simp [stepRTA, latch]⟩

private theorem counted_suffix (p : Policy) (s : State) (hs : s.count = 0)
    (xs : List RTAInput) :
    ∃ before clean, xs = before ++ clean ∧ clean.length = (runRTA p s xs).count ∧
      ∀ i ∈ clean, Clean p i := by
  induction xs using List.reverseRecOn with
  | nil => exact ⟨[], [], rfl, hs.symm, by simp⟩
  | append_singleton xs x ih =>
    obtain ⟨before, clean, he, hc, hall⟩ := ih
    have append : runRTA p s (xs ++ [x]) = (stepRTA p (runRTA p s xs) x).next := by
      simp [runRTA]
    rw [append]
    by_cases reset : Hard p x ∨ (runRTA p s xs).mode = .fallback
    · exact ⟨_, [], (List.append_nil _).symm, by simp [stepRTA, reset], by simp⟩
    by_cases ok : Clean p x
    · refine ⟨before, clean ++ [x], by rw [he, List.append_assoc], ?_, ?_⟩
      · simp [stepRTA, reset, ok, hc]
      · intro j hj
        simp only [List.mem_append, List.mem_singleton] at hj
        exact hj.elim (hall j) (fun eq => eq.symm ▸ ok)
    exact ⟨_, [], (List.append_nil _).symm, by simp [stepRTA, reset, ok], by simp⟩

theorem filtered_to_nominal_respects_hysteresis_and_dwell {p : Policy} {s : State}
    (hs : s.count = 0) (hp : 0 < p.hyst) (xs : List RTAInput) (i : RTAInput)
    (fromMode : (runRTA p s xs).mode = .filtered ∨ (runRTA p s xs).mode = .degraded)
    (toMode : (stepRTA p (runRTA p s xs) i).next.mode = .nominal) :
    ∃ before clean, xs ++ [i] = before ++ clean ∧ p.dwell ≤ clean.length ∧
      ∀ j ∈ clean, Clean p j ∧ primaryTrigger p j = none ∧
        0 < j.slack ∧ j.wealth < p.wealthWarn ∧ j.cusum < p.cusumWarn := by
  have ok : Clean p i ∧ p.dwell ≤ (runRTA p s xs).count + 1 := by
    unfold stepRTA liveMode at toMode
    split_ifs at toMode <;> simp_all only [reduceCtorEq] <;> tauto
  obtain ⟨before, clean, he, hc, hall⟩ := counted_suffix p s hs xs
  refine ⟨before, clean ++ [i], by rw [he, List.append_assoc],
    by simpa [hc] using ok.2, fun j hj => ?_⟩
  have good : Clean p j := by
    simp only [List.mem_append, List.mem_singleton] at hj
    exact hj.elim (hall j) (fun eq => eq.symm ▸ ok.1)
  refine ⟨good, ?_⟩
  obtain ⟨hard, warn, hInt, slack⟩ := good
  simp only [Hard, Warning, not_or, not_le, not_lt, Bool.not_eq_true] at hard warn
  obtain ⟨h1, h2, h3, h4, h5, h6, h7, h8, _⟩ := hard
  obtain ⟨h9, h10, h11⟩ := warn
  exact ⟨by simp [primaryTrigger, h1, h2, h3.not_gt, h4, h5.not_gt, h6.not_gt, h7, h8.not_ge,
      h9.not_ge, h10.not_ge, h11.not_ge, hInt], hp.trans_le slack, h10, h11⟩


structure ScalarRequest where
  a : ℚ
  robust : ℚ
  lo : ℚ
  hi : ℚ
  nom : ℚ
  deriving DecidableEq, Repr

/-- Keep the reserve during recovery until dwell is complete. A persistent
standard-filter intervention after warnings clear instead selects Filtered. -/
def useReserve (p : Policy) (s : State) (t : Telemetry) (q : ScalarRequest) : Bool :=
  decide (Warning p t ∨ (s.mode = .degraded ∧ q.lo ≤ q.nom ∧ q.nom ≤ q.hi ∧
    q.robust ≤ q.a * q.nom ∧ (q.a * q.nom + -q.robust < p.hyst ∨ s.count + 1 < p.dwell)))

def activeBound (p : Policy) (s : State) (t : Telemetry) (q : ScalarRequest) : ℚ :=
  if useReserve p s t q then q.robust + p.reserve else q.robust

def case5AInput (p : Policy) (s : State) (t : Telemetry) (q : ScalarRequest) : RTAInput :=
  let rhs := activeBound p s t q
  let slack := q.a * q.nom + -q.robust
  match satHalfSpace1D q.a rhs q.lo q.hi q.nom with
  | .error _ => ⟨t, true, false, slack, 0, useReserve p s t q⟩
  | .ok u => ⟨t, false, decide (u ≠ q.nom), slack, u, useReserve p s t q⟩

/-- This hold can be inserted at any index in an otherwise certified
sequence. A trace that ends in shutdown needs only the local conclusion. -/
def ThermalHold.composes (H : ThermalHold) : Prop :=
  ∀ (sample : ℕ → ℝ) (miss : ℕ → ℕ) (j : ℕ), sample j = H.s → sample 0 = 0 →
    (∀ k, sample (k + 1) = sample k + (miss k + 1 : ℝ) * H.timing.tau) →
    (∀ k, miss k ≤ H.timing.drops) → 0 ≤ H.h 0 →
    (∀ t ∈ Ioc 0 H.timing.delay, 0 ≤ H.h t) →
    (∀ k, k ≠ j → ∀ t ∈ Icc (sample k + H.timing.delay) (sample k + H.timing.horizon),
      DifferentiableAt ℝ H.h t ∧ 0 ≤ deriv H.h t + H.gamma * H.h t) →
    ∀ t ≥ 0, 0 ≤ H.h t

theorem rta_closed_loop_step_invariant (p : Policy) (s : State) (t : Telemetry)
    (q : ScalarRequest) (H : ThermalHold)
    (domain : t.domainExit = false → InDomain H)
    (plant : ∀ u, satHalfSpace1D q.a (activeBound p s t q) q.lo q.hi q.nom = .ok u →
      ¬ Hard p (case5AInput p s t q) →
      HoldEvidence H q.a (activeBound p s t q) q.lo q.hi u) :
    let out := stepRTA p s (case5AInput p s t q)
    (out.next.mode = .fallback ∧ out.next.latched = true ∧
      out.action = .shutdown p.fallbackAction ∧
      ∀ xs, (runRTA p out.next xs).mode = .fallback) ∨
    (out.next.mode ≠ .fallback ∧ InDomain H ∧ |t.observation.residual| ≤ t.observation.tolerance ∧
      t.drops ≤ p.maxDrops ∧ t.age ≤ p.maxAge ∧
      (∃ u, out.action = .applyInput u ∧ q.lo ≤ u ∧ u ≤ q.hi ∧
        activeBound p s t q ≤ q.a * u) ∧
      (∀ r ∈ H.window, H.dx r ≤ H.budget.dx ∧ 0 ≤ 365 - H.temp r) ∧ H.composes) := by
  let i := case5AInput p s t q
  intro out
  by_cases h : Hard p i
  · obtain ⟨mode, latch, act, _⟩ := infeasibility_or_breach_implies_fallback s h
    exact Or.inl ⟨mode, latch, act, fun xs => (fallback_is_absorbing_latch p mode xs).1⟩
  by_cases hs : s.mode = .fallback
  · have mode : out.next.mode = .fallback := by simp [out, stepRTA, hs]
    exact Or.inl ⟨mode, by simp [State.latched, mode], by simp [out, stepRTA, hs],
      fun xs => (fallback_is_absorbing_latch p mode xs).1⟩
  right
  have good := h
  simp only [Hard, not_or, Bool.not_eq_true, not_lt] at good
  obtain ⟨_, hin, obs, feasible, drop, age, _⟩ := good
  have sat : satHalfSpace1D q.a (activeBound p s t q) q.lo q.hi q.nom = .ok i.applied := by
    cases e : satHalfSpace1D q.a (activeBound p s t q) q.lo q.hi q.nom with
    | error msg => simp [i, case5AInput, e] at feasible
    | ok u => simp [i, case5AInput, e]
  have tele : i.toTelemetry = t := by
    unfold i case5AInput
    dsimp only
    split <;> rfl
  rw [tele] at hin obs drop age
  have dom := domain hin
  obtain ⟨lo, hi, cbf, _⟩ := satHalfSpace1D_sound sat
  have safe := single_step_tube_and_barrier_sound sat dom (plant _ sat h)
  have eq : out = stepRTA p s i := rfl
  rw [eq, stepRTA, ite_eq_right (not_or.mpr ⟨h, hs⟩)]
  refine ⟨?_, dom, obs, drop, age, ⟨i.applied, rfl, lo, hi, cbf⟩,
    fun r hr => ⟨(safe r hr).1, (safe r hr).2.1⟩, ?_⟩
  · dsimp only
    unfold liveMode
    split_ifs <;> simp [hs]
  intro sample miss j hj start next bounded init pre other
  refine zoh_delay_mr_cbf_multi_step_sound (p := H.timing) (g := H.gamma)
    start next bounded init pre (fun k => ?_)
  by_cases hk : k = j
  · rw [hk, hj]
    exact fun r hr => (safe r hr).2.2
  exact other k hk

end

end FormalChemLab.M5
