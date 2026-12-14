module
public import FormalChemLab.Uncertainty.CertFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith
import all FormalChemLab.Uncertainty.CertFoundations

public section
namespace FormalChemLab.M1.TargetB
open FormalChemLab.M1

set_option autoImplicit false
set_option maxHeartbeats 2000000

private theorem reduced {r lo hi : ℚ} (hr : |r| ≤ 1 / 2)
    (hl : lo ≤ expPartialSum r 10 - 2 * |r| ^ 10 / 3628800)
    (hh : expPartialSum r 10 + 2 * |r| ^ 10 / 3628800 ≤ hi) :
    (lo : ℝ) ≤ Real.exp (r : ℝ) ∧ Real.exp (r : ℝ) ≤ (hi : ℝ) := by
  have h := exp_bound_small (n := 10) (by decide) hr
  rw [abs_le] at h
  norm_num [Nat.factorial] at h
  constructor
  · have h' : (lo : ℝ) ≤ (expPartialSum r 10 : ℝ) - 2 * |(r : ℝ)| ^ 10 / 3628800 := by
      exact_mod_cast hl
    linarith
  · have h' : (expPartialSum r 10 : ℝ) + 2 * |(r : ℝ)| ^ 10 / 3628800 ≤ (hi : ℝ) := by
      exact_mod_cast hh
    linarith

private theorem expLo1 : Real.exp ((4791753/500000 : ℚ) : ℝ) ≤ ((200000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 4791753/16000000) (lo := 1349163219/1000000000) (hi := 67458160951/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 4791753/500000) (r := 4791753/16000000) (k := 5)
    (lo := 0) (hi := 200000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 1349163219/1000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (1349163219/1000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (67458160951/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (200000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi1 : ((20000000/1377 : ℚ) : ℝ) ≤ Real.exp ((4791791/500000 : ℚ) : ℝ) := by
  have h := reduced (r := 4791791/16000000) (lo := 134916642327/100000000000) (hi := 16864580291/12500000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 4791791/500000) (r := 4791791/16000000) (k := 5)
    (lo := 20000000/1377) (hi := 14525) (by norm_num) (by norm_num : (0 : ℚ) ≤ 134916642327/100000000000)
    h.1 h.2 (by change (20000000/1377 : ℚ) ≤ (134916642327/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (16864580291/12500000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (14525 : ℚ); norm_num)
  exact hp.1

theorem model1 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (716551987663/500000000000 : ℝ) ≤ E_rev + b * Real.log ((1/50 : ℝ) / j0) + (1/50 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((1/50 : ℝ) / j0) + (1/50 : ℝ) * R_ohm ≤ (90196588669/62500000000 : ℝ) := by
  have order : ((200000000/13771 : ℚ) : ℝ) ≤ ((20000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo1
    (order.trans expHi1)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo1.trans order) expHi1).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 1/50) (j_lo := 1/50) (j_hi := 1/50)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L1 : ℚ := 7012236216511293/5000000000000000
def envelope_H1 : ℚ := 7369010753638707/5000000000000000

theorem envelope1 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((1/50 : ℝ) / j0) + (1/50 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L1 : ℝ) ≤ y ∧ y ≤ (envelope_H1 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model1 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L1]) (by norm_num [envelope_H1])

#print axioms envelope1

private theorem expLo2 : Real.exp ((10276653/1000000 : ℚ) : ℝ) ≤ ((400000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 10276653/32000000) (lo := 68935301939/50000000000) (hi := 3446765097/2500000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 10276653/1000000) (r := 10276653/32000000) (k := 5)
    (lo := 0) (hi := 400000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 68935301939/50000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (68935301939/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (3446765097/2500000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (400000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi2 : ((40000000/1377 : ℚ) : ℝ) ≤ Real.exp ((10276729/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 10276729/32000000) (lo := 137870931321/100000000000) (hi := 137870931323/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 10276729/1000000) (r := 10276729/32000000) (k := 5)
    (lo := 40000000/1377) (hi := 29049) (by norm_num) (by norm_num : (0 : ℚ) ≤ 137870931321/100000000000)
    h.1 h.2 (by change (40000000/1377 : ℚ) ≤ (137870931321/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (137870931323/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (29049 : ℚ); norm_num)
  exact hp.1

theorem model2 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (1453651975563/1000000000000 : ℝ) ≤ E_rev + b * Real.log ((1/25 : ℝ) / j0) + (1/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((1/25 : ℝ) / j0) + (1/25 : ℝ) * R_ohm ≤ (182965514011/125000000000 : ℝ) := by
  have order : ((400000000/13771 : ℚ) : ℝ) ≤ ((40000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo2
    (order.trans expHi2)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo2.trans order) expHi2).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 1/25) (j_lo := 1/25) (j_hi := 1/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L2 : ℚ := 7114976217696293/5000000000000000
def envelope_H2 : ℚ := 7471904220558707/5000000000000000

theorem envelope2 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((1/25 : ℝ) / j0) + (1/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L2 : ℝ) ≤ y ∧ y ≤ (envelope_H2 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model2 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L2]) (by norm_num [envelope_H2])

#print axioms envelope2

private theorem expLo3 : Real.exp ((10969801/1000000 : ℚ) : ℝ) ≤ ((800000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 10969801/32000000) (lo := 140889580593/100000000000) (hi := 140889580597/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 10969801/1000000) (r := 10969801/32000000) (k := 5)
    (lo := 0) (hi := 800000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 140889580593/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (140889580593/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (140889580597/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (800000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi3 : ((80000000/1377 : ℚ) : ℝ) ≤ Real.exp ((2742469/250000 : ℚ) : ℝ) := by
  have h := reduced (r := 2742469/8000000) (lo := 140889910803/100000000000) (hi := 140889910807/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 2742469/250000) (r := 2742469/8000000) (k := 5)
    (lo := 80000000/1377) (hi := 58098) (by norm_num) (by norm_num : (0 : ℚ) ≤ 140889910803/100000000000)
    h.1 h.2 (by change (80000000/1377 : ℚ) ≤ (140889910803/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (140889910807/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (58098 : ℚ); norm_num)
  exact hp.1

theorem model3 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (1477786000271/1000000000000 : ℝ) ≤ E_rev + b * Real.log ((2/25 : ℝ) / j0) + (2/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((2/25 : ℝ) / j0) + (2/25 : ℝ) * R_ohm ≤ (46497462671/31250000000 : ℝ) := by
  have order : ((800000000/13771 : ℚ) : ℝ) ≤ ((80000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo3
    (order.trans expHi3)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo3.trans order) expHi3).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 2/25) (j_lo := 2/25) (j_hi := 2/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L3 : ℚ := 7235646341236293/5000000000000000
def envelope_H3 : ℚ := 7592877687478707/5000000000000000

theorem envelope3 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((2/25 : ℝ) / j0) + (2/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L3 : ℝ) ≤ y ∧ y ≤ (envelope_H3 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model3 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L3]) (by norm_num [envelope_H3])

#print axioms envelope3

private theorem expLo4 : Real.exp ((5687633/500000 : ℚ) : ℝ) ≤ ((1200000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 5687633/16000000) (lo := 142686119387/100000000000) (hi := 4458941231/3125000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 5687633/500000) (r := 5687633/16000000) (k := 5)
    (lo := 0) (hi := 1200000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 142686119387/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (142686119387/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (4458941231/3125000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (1200000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi4 : ((40000000/459 : ℚ) : ℝ) ≤ Real.exp ((11375341/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 11375341/32000000) (lo := 8917903363/6250000000) (hi := 142686453813/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 11375341/1000000) (r := 11375341/32000000) (k := 5)
    (lo := 40000000/459) (hi := 87147) (by norm_num) (by norm_num : (0 : ℚ) ≤ 8917903363/6250000000)
    h.1 h.2 (by change (40000000/459 : ℚ) ≤ (8917903363/6250000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (142686453813/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (87147 : ℚ); norm_num)
  exact hp.1

theorem model4 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (747440067143/500000000000 : ℝ) ≤ E_rev + b * Real.log ((3/25 : ℝ) / j0) + (3/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((3/25 : ℝ) / j0) + (3/25 : ℝ) * R_ohm ≤ (188134168119/125000000000 : ℝ) := by
  have order : ((1200000000/13771 : ℚ) : ℝ) ≤ ((40000000/459 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo4
    (order.trans expHi4)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo4.trans order) expHi4).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 3/25) (j_lo := 3/25) (j_hi := 3/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L4 : ℚ := 7321117011311293/5000000000000000
def envelope_H4 : ℚ := 7678650384878707/5000000000000000

theorem envelope4 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((3/25 : ℝ) / j0) + (3/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L4 : ℝ) ≤ y ∧ y ≤ (envelope_H4 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model4 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L4]) (by norm_num [envelope_H4])

#print axioms envelope4

private theorem expLo5 : Real.exp ((2915737/250000 : ℚ) : ℝ) ≤ ((1600000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 2915737/8000000) (lo := 143974659869/100000000000) (hi := 1151797279/800000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 2915737/250000) (r := 2915737/8000000) (k := 5)
    (lo := 0) (hi := 1600000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 143974659869/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (143974659869/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (1151797279/800000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (1600000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi5 : ((160000000/1377 : ℚ) : ℝ) ≤ Real.exp ((11663023/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 11663023/32000000) (lo := 14397499731/10000000000) (hi := 35993749329/25000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 11663023/1000000) (r := 11663023/32000000) (k := 5)
    (lo := 160000000/1377) (hi := 116195) (by norm_num) (by norm_num : (0 : ℚ) ≤ 14397499731/10000000000)
    h.1 h.2 (by change (160000000/1377 : ℚ) ≤ (14397499731/10000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (35993749329/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (116195 : ℚ); norm_num)
  exact hp.1

theorem model5 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (377273000127/250000000000 : ℝ) ≤ E_rev + b * Real.log ((4/25 : ℝ) / j0) + (4/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((4/25 : ℝ) / j0) + (4/25 : ℝ) * R_ohm ≤ (189918187357/125000000000 : ℝ) := by
  have order : ((1600000000/13771 : ℚ) : ℝ) ≤ ((160000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo5
    (order.trans expHi5)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo5.trans order) expHi5).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 4/25) (j_lo := 4/25) (j_hi := 4/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L5 : ℚ := 7392176342421293/5000000000000000
def envelope_H5 : ℚ := 7750011154398707/5000000000000000

theorem envelope5 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((4/25 : ℝ) / j0) + (4/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L5 : ℝ) ≤ y ∧ y ≤ (envelope_H5 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model5 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L5]) (by norm_num [envelope_H5])

#print axioms envelope5

private theorem expLo6 : Real.exp ((11886091/1000000 : ℚ) : ℝ) ≤ ((2000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 11886091/32000000) (lo := 144982135257/100000000000) (hi := 144982135263/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 11886091/1000000) (r := 11886091/32000000) (k := 5)
    (lo := 0) (hi := 2000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 144982135257/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (144982135257/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (144982135263/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (2000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi6 : ((200000000/1377 : ℚ) : ℝ) ≤ Real.exp ((11886167/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 11886167/32000000) (lo := 14498247959/10000000000) (hi := 36245619899/25000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 11886167/1000000) (r := 11886167/32000000) (k := 5)
    (lo := 200000000/1377) (hi := 145244) (by norm_num) (by norm_num : (0 : ℚ) ≤ 14498247959/10000000000)
    h.1 h.2 (by change (200000000/1377 : ℚ) ≤ (14498247959/10000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (36245619899/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (145244 : ℚ); norm_num)
  exact hp.1

theorem model6 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (1521724532861/1000000000000 : ℝ) ≤ E_rev + b * Real.log ((1/5 : ℝ) / j0) + (1/5 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((1/5 : ℝ) / j0) + (1/5 : ℝ) * R_ohm ≤ (191504784853/125000000000 : ℝ) := by
  have order : ((2000000000/13771 : ℚ) : ℝ) ≤ ((200000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo6
    (order.trans expHi6)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo6.trans order) expHi6).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 1/5) (j_lo := 1/5) (j_hi := 1/5)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L6 : ℚ := 7455339004186293/5000000000000000
def envelope_H6 : ℚ := 7813475054238707/5000000000000000

theorem envelope6 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((1/5 : ℝ) / j0) + (1/5 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L6 : ℝ) ≤ y ∧ y ≤ (envelope_H6 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model6 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L6]) (by norm_num [envelope_H6])

#print axioms envelope6

private theorem expLo7 : Real.exp ((12068413/1000000 : ℚ) : ℝ) ≤ ((2400000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 12068413/32000000) (lo := 14581053773/10000000000) (hi := 145810537737/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 12068413/1000000) (r := 12068413/32000000) (k := 5)
    (lo := 0) (hi := 2400000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 14581053773/10000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (14581053773/10000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (145810537737/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (2400000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi7 : ((80000000/459 : ℚ) : ℝ) ≤ Real.exp ((1508561/125000 : ℚ) : ℝ) := by
  have h := reduced (r := 1508561/4000000) (lo := 72905439737/50000000000) (hi := 145810879481/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 1508561/125000) (r := 1508561/4000000) (k := 5)
    (lo := 80000000/459) (hi := 174293) (by norm_num) (by norm_num : (0 : ℚ) ≤ 72905439737/50000000000)
    h.1 h.2 (by change (80000000/459 : ℚ) ≤ (72905439737/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (145810879481/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (174293 : ℚ); norm_num)
  exact hp.1

theorem model7 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (1533358134523/1000000000000 : ℝ) ≤ E_rev + b * Real.log ((6/25 : ℝ) / j0) + (6/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((6/25 : ℝ) / j0) + (6/25 : ℝ) * R_ohm ≤ (24120813099/15625000000 : ℝ) := by
  have order : ((2400000000/13771 : ℚ) : ℝ) ≤ ((80000000/459 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo7
    (order.trans expHi7)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo7.trans order) expHi7).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 6/25) (j_lo := 6/25) (j_hi := 6/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L7 : ℚ := 7513507012496293/5000000000000000
def envelope_H7 : ℚ := 7871943851798707/5000000000000000

theorem envelope7 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((6/25 : ℝ) / j0) + (6/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L7 : ℝ) ≤ y ∧ y ≤ (envelope_H7 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model7 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L7]) (by norm_num [envelope_H7])

#print axioms envelope7

private theorem expLo8 : Real.exp ((3055641/250000 : ℚ) : ℝ) ≤ ((2800000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 3055641/8000000) (lo := 36628658379/25000000000) (hi := 36628658381/25000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 3055641/250000) (r := 3055641/8000000) (k := 5)
    (lo := 0) (hi := 2800000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 36628658379/25000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (36628658379/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (36628658381/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (2800000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi8 : ((280000000/1377 : ℚ) : ℝ) ≤ Real.exp ((12222639/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 12222639/32000000) (lo := 14651497691/10000000000) (hi := 73257488459/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 12222639/1000000) (r := 12222639/32000000) (k := 5)
    (lo := 280000000/1377) (hi := 203341) (by norm_num) (by norm_num : (0 : ℚ) ≤ 14651497691/10000000000)
    h.1 h.2 (by change (280000000/1377 : ℚ) ≤ (14651497691/10000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (73257488459/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (203341 : ℚ); norm_num)
  exact hp.1

theorem model8 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (386075590911/250000000000 : ℝ) ≤ E_rev + b * Real.log ((7/25 : ℝ) / j0) + (7/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((7/25 : ℝ) / j0) + (7/25 : ℝ) * R_ohm ≤ (194342052701/125000000000 : ℝ) := by
  have order : ((2800000000/13771 : ℚ) : ℝ) ≤ ((280000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo8
    (order.trans expHi8)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo8.trans order) expHi8).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 7/25) (j_lo := 7/25) (j_hi := 7/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L8 : ℚ := 7568228158101293/5000000000000000
def envelope_H8 : ℚ := 7926965768158707/5000000000000000

theorem envelope8 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((7/25 : ℝ) / j0) + (7/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L8 : ℝ) ≤ y ∧ y ≤ (envelope_H8 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model8 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L8]) (by norm_num [envelope_H8])

#print axioms envelope8

private theorem expLo9 : Real.exp ((6289619/500000 : ℚ) : ℝ) ≤ ((4000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 6289619/16000000) (lo := 74078414893/50000000000) (hi := 148156829797/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 6289619/500000) (r := 6289619/16000000) (k := 5)
    (lo := 0) (hi := 4000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 74078414893/50000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (74078414893/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (148156829797/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (4000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi9 : ((400000000/1377 : ℚ) : ℝ) ≤ Real.exp ((6289657/500000 : ℚ) : ℝ) := by
  have h := reduced (r := 6289657/16000000) (lo := 148157181659/100000000000) (hi := 148157181669/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 6289657/500000) (r := 6289657/16000000) (k := 5)
    (lo := 400000000/1377) (hi := 290487) (by norm_num) (by norm_num : (0 : ℚ) ≤ 148157181659/100000000000)
    h.1 h.2 (by change (400000000/1377 : ℚ) ≤ (148157181659/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (148157181669/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (290487 : ℚ); norm_num)
  exact hp.1

theorem model9 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (787273266549/500000000000 : ℝ) ≤ E_rev + b * Real.log ((2/5 : ℝ) / j0) + (2/5 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((2/5 : ℝ) / j0) + (2/5 : ℝ) * R_ohm ≤ (99072560763/62500000000 : ℝ) := by
  have order : ((4000000000/13771 : ℚ) : ℝ) ≤ ((400000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo9
    (order.trans expHi9)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo9.trans order) expHi9).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 2/5) (j_lo := 2/5) (j_hi := 2/5)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L9 : ℚ := 7719449005371293/5000000000000000
def envelope_H9 : ℚ := 8079088521158707/5000000000000000

theorem envelope9 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((2/5 : ℝ) / j0) + (2/5 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L9 : ℝ) ≤ y ∧ y ≤ (envelope_H9 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model9 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L9]) (by norm_num [envelope_H9])

#print axioms envelope9

private theorem expLo10 : Real.exp ((319039/25000 : ℚ) : ℝ) ≤ ((4800000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 319039/800000) (lo := 29800674381/20000000000) (hi := 74501685959/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 319039/25000) (r := 319039/800000) (k := 5)
    (lo := 0) (hi := 4800000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 29800674381/20000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (29800674381/20000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (74501685959/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (4800000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi10 : ((160000000/459 : ℚ) : ℝ) ≤ Real.exp ((3190409/250000 : ℚ) : ℝ) := by
  have h := reduced (r := 3190409/8000000) (lo := 149003725789/100000000000) (hi := 149003725801/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 3190409/250000) (r := 3190409/8000000) (k := 5)
    (lo := 160000000/459) (hi := 348585) (by norm_num) (by norm_num : (0 : ℚ) ≤ 149003725789/100000000000)
    h.1 h.2 (by change (160000000/459 : ℚ) ≤ (149003725789/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (149003725801/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (348585 : ℚ); norm_num)
  exact hp.1

theorem model10 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (39833803369/25000000000 : ℝ) ≤ E_rev + b * Real.log ((12/25 : ℝ) / j0) + (12/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((12/25 : ℝ) / j0) + (12/25 : ℝ) * R_ohm ≤ (50127711131/31250000000 : ℝ) := by
  have order : ((4800000000/13771 : ℚ) : ℝ) ≤ ((160000000/459 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo10
    (order.trans expHi10)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo10.trans order) expHi10).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 12/25) (j_lo := 12/25) (j_hi := 12/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L10 : ℚ := 7813477013681293/5000000000000000
def envelope_H10 : ℚ := 8173717441078707/5000000000000000

theorem envelope10 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((12/25 : ℝ) / j0) + (12/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L10 : ℝ) ≤ y ∧ y ≤ (envelope_H10 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model10 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L10]) (by norm_num [envelope_H10])

#print axioms envelope10

private theorem expLo11 : Real.exp ((202886/15625 : ℚ) : ℝ) ≤ ((6000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 101443/250000) (lo := 75023020419/50000000000) (hi := 37511510213/25000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 202886/15625) (r := 101443/250000) (k := 5)
    (lo := 0) (hi := 6000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 75023020419/50000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (75023020419/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (37511510213/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (6000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi11 : ((200000000/459 : ℚ) : ℝ) ≤ Real.exp ((12984779/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 12984779/32000000) (lo := 37511598127/25000000000) (hi := 150046392523/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 12984779/1000000) (r := 12984779/32000000) (k := 5)
    (lo := 200000000/459) (hi := 435731) (by norm_num) (by norm_num : (0 : ℚ) ≤ 37511598127/25000000000)
    h.1 h.2 (by change (200000000/459 : ℚ) ≤ (37511598127/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (150046392523/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (435731 : ℚ); norm_num)
  exact hp.1

theorem model11 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (12658817903/7812500000 : ℝ) ≤ E_rev + b * Real.log ((3/5 : ℝ) / j0) + (3/5 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((3/5 : ℝ) / j0) + (3/5 : ℝ) * R_ohm ≤ (203905438961/125000000000 : ℝ) := by
  have order : ((6000000000/13771 : ℚ) : ℝ) ≤ ((200000000/459 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo11
    (order.trans expHi11)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo11.trans order) expHi11).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 3/5) (j_lo := 3/5) (j_hi := 3/5)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L11 : ℚ := 7948359797801293/5000000000000000
def envelope_H11 : ℚ := 8309501218558707/5000000000000000

theorem envelope11 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((3/5 : ℝ) / j0) + (3/5 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L11 : ℝ) ≤ y ∧ y ≤ (envelope_H11 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model11 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L11]) (by norm_num [envelope_H11])

#print axioms envelope11

private theorem expLo12 : Real.exp ((526681/40000 : ℚ) : ℝ) ≤ ((7200000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 526681/1280000) (lo := 75451686431/50000000000) (hi := 75451686439/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 526681/40000) (r := 526681/1280000) (k := 5)
    (lo := 0) (hi := 7200000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 75451686431/50000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (75451686431/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (75451686439/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (7200000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi12 : ((80000000/153 : ℚ) : ℝ) ≤ Real.exp ((13167101/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 13167101/32000000) (lo := 150903731257/100000000000) (hi := 75451865637/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 13167101/1000000) (r := 13167101/32000000) (k := 5)
    (lo := 80000000/153) (hi := 522877) (by norm_num) (by norm_num : (0 : ℚ) ≤ 150903731257/100000000000)
    h.1 h.2 (by change (80000000/153 : ℚ) ≤ (150903731257/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (75451865637/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (522877 : ℚ); norm_num)
  exact hp.1

theorem model12 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (65852250751/40000000000 : ℝ) ≤ E_rev + b * Real.log ((18/25 : ℝ) / j0) + (18/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((18/25 : ℝ) / j0) + (18/25 : ℝ) * R_ohm ≤ (207175161959/125000000000 : ℝ) := by
  have order : ((7200000000/13771 : ℚ) : ℝ) ≤ ((80000000/153 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo12
    (order.trans expHi12)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo12.trans order) expHi12).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 18/25) (j_lo := 18/25) (j_hi := 18/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L12 : ℚ := 8078247683756293/5000000000000000
def envelope_H12 : ℚ := 8440290138478707/5000000000000000

theorem envelope12 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((18/25 : ℝ) / j0) + (18/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L12 : ℝ) ≤ y ∧ y ≤ (envelope_H12 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model12 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L12]) (by norm_num [envelope_H12])

#print axioms envelope12

private theorem expLo13 : Real.exp ((835481/62500 : ℚ) : ℝ) ≤ ((8800000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 835481/2000000) (lo := 37963164137/25000000000) (hi := 151852656567/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 835481/62500) (r := 835481/2000000) (k := 5)
    (lo := 0) (hi := 8800000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 37963164137/25000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (37963164137/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (151852656567/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (8800000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi13 : ((880000000/1377 : ℚ) : ℝ) ≤ Real.exp ((13367771/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 13367771/32000000) (lo := 75926506227/50000000000) (hi := 18981626559/12500000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 13367771/1000000) (r := 13367771/32000000) (k := 5)
    (lo := 880000000/1377) (hi := 639072) (by norm_num) (by norm_num : (0 : ℚ) ≤ 75926506227/50000000000)
    h.1 h.2 (by change (880000000/1377 : ℚ) ≤ (75926506227/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (18981626559/12500000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (639072 : ℚ); norm_num)
  exact hp.1

theorem model13 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (104994055551/62500000000 : ℝ) ≤ E_rev + b * Real.log ((22/25 : ℝ) / j0) + (22/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((22/25 : ℝ) / j0) + (22/25 : ℝ) * R_ohm ≤ (211405011489/125000000000 : ℝ) := by
  have order : ((8800000000/13771 : ℚ) : ℝ) ≤ ((880000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo13
    (order.trans expHi13)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo13.trans order) expHi13).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 22/25) (j_lo := 22/25) (j_hi := 22/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L13 : ℚ := 8246240783961293/5000000000000000
def envelope_H13 : ℚ := 8609484119678707/5000000000000000

theorem envelope13 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((22/25 : ℝ) / j0) + (22/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L13 : ℝ) ≤ y ∧ y ≤ (envelope_H13 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model13 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L13]) (by norm_num [envelope_H13])

#print axioms envelope13

private theorem expLo14 : Real.exp ((54139/4000 : ℚ) : ℝ) ≤ ((10400000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 54139/128000) (lo := 152647466673/100000000000) (hi := 76323733347/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 54139/4000) (r := 54139/128000) (k := 5)
    (lo := 0) (hi := 10400000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 152647466673/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (152647466673/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (76323733347/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (10400000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi14 : ((1040000000/1377 : ℚ) : ℝ) ≤ Real.exp ((6767413/500000 : ℚ) : ℝ) := by
  have h := reduced (r := 6767413/16000000) (lo := 152647829211/100000000000) (hi := 9540489327/6250000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 6767413/500000) (r := 6767413/16000000) (k := 5)
    (lo := 1040000000/1377) (hi := 755267) (by norm_num) (by norm_num : (0 : ℚ) ≤ 152647829211/100000000000)
    h.1 h.2 (by change (1040000000/1377 : ℚ) ≤ (152647829211/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (9540489327/6250000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (755267 : ℚ); norm_num)
  exact hp.1

theorem model14 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (6850723469/4000000000 : ℝ) ≤ E_rev + b * Real.log ((26/25 : ℝ) / j0) + (26/25 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((26/25 : ℝ) / j0) + (26/25 : ℝ) * R_ohm ≤ (107766016367/62500000000 : ℝ) := by
  have order : ((10400000000/13771 : ℚ) : ℝ) ≤ ((1040000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo14
    (order.trans expHi14)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo14.trans order) expHi14).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 26/25) (j_lo := 26/25) (j_hi := 26/25)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L14 : ℚ := 8410120676131293/5000000000000000
def envelope_H14 : ℚ := 8774564969478707/5000000000000000

theorem envelope14 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((26/25 : ℝ) / j0) + (26/25 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L14 : ℝ) ≤ y ∧ y ≤ (envelope_H14 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model14 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L14]) (by norm_num [envelope_H14])

#print axioms envelope14

private theorem expLo15 : Real.exp ((13677851/1000000 : ℚ) : ℝ) ≤ ((12000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 13677851/32000000) (lo := 153331620427/100000000000) (hi := 3066632409/2000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 13677851/1000000) (r := 13677851/32000000) (k := 5)
    (lo := 0) (hi := 12000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 153331620427/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (153331620427/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (3066632409/2000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (12000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi15 : ((400000000/459 : ℚ) : ℝ) ≤ Real.exp ((6838963/500000 : ℚ) : ℝ) := by
  have h := reduced (r := 6838963/16000000) (lo := 76665989899/50000000000) (hi := 76665989911/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 6838963/500000) (r := 6838963/16000000) (k := 5)
    (lo := 400000000/459) (hi := 871461) (by norm_num) (by norm_num : (0 : ℚ) ≤ 76665989899/50000000000)
    h.1 h.2 (by change (400000000/459 : ℚ) ≤ (76665989899/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (76665989911/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (871461 : ℚ); norm_num)
  exact hp.1

theorem model15 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (1744870691821/1000000000000 : ℝ) ≤ E_rev + b * Real.log ((6/5 : ℝ) / j0) + (6/5 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((6/5 : ℝ) / j0) + (6/5 : ℝ) * R_ohm ≤ (109792887817/62500000000 : ℝ) := by
  have order : ((12000000000/13771 : ℚ) : ℝ) ≤ ((400000000/459 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo15
    (order.trans expHi15)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo15.trans order) expHi15).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 6/5) (j_lo := 6/5) (j_hi := 6/5)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L15 : ℚ := 8571069798986293/5000000000000000
def envelope_H15 : ℚ := 8936714685478707/5000000000000000

theorem envelope15 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((6/5 : ℝ) / j0) + (6/5 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L15 : ℝ) ≤ y ∧ y ≤ (envelope_H15 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model15 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L15]) (by norm_num [envelope_H15])

#print axioms envelope15

private theorem expLo16 : Real.exp ((13832001/1000000 : ℚ) : ℝ) ≤ ((14000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 13832001/32000000) (lo := 154072029503/100000000000) (hi := 154072029529/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 13832001/1000000) (r := 13832001/32000000) (k := 5)
    (lo := 0) (hi := 14000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 154072029503/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (154072029503/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (154072029529/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (14000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi16 : ((1400000000/1377 : ℚ) : ℝ) ≤ Real.exp ((13832077/1000000 : ℚ) : ℝ) := by
  have h := reduced (r := 13832077/32000000) (lo := 6162895817/4000000000) (hi := 154072395451/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 13832077/1000000) (r := 13832077/32000000) (k := 5)
    (lo := 1400000000/1377) (hi := 1016705) (by norm_num) (by norm_num : (0 : ℚ) ≤ 6162895817/4000000000)
    h.1 h.2 (by change (1400000000/1377 : ℚ) ≤ (6162895817/4000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (154072395451/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (1016705 : ℚ); norm_num)
  exact hp.1

theorem model16 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (1784502896471/1000000000000 : ℝ) ≤ E_rev + b * Real.log ((7/5 : ℝ) / j0) + (7/5 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((7/5 : ℝ) / j0) + (7/5 : ℝ) * R_ohm ≤ (224577323543/125000000000 : ℝ) := by
  have order : ((14000000000/13771 : ℚ) : ℝ) ≤ ((1400000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo16
    (order.trans expHi16)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo16.trans order) expHi16).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 7/5) (j_lo := 7/5) (j_hi := 7/5)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L16 : ℚ := 8769230822236293/5000000000000000
def envelope_H16 : ℚ := 9136376601838707/5000000000000000

theorem envelope16 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((7/5 : ℝ) / j0) + (7/5 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L16 : ℝ) ≤ y ∧ y ≤ (envelope_H16 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model16 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L16]) (by norm_num [envelope_H16])

#print axioms envelope16

private theorem expLo17 : Real.exp ((13965533/1000000 : ℚ) : ℝ) ≤ ((16000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 13965533/32000000) (lo := 154716296109/100000000000) (hi := 154716296137/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 13965533/1000000) (r := 13965533/32000000) (k := 5)
    (lo := 0) (hi := 16000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 154716296109/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (154716296109/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (154716296137/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (16000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi17 : ((1600000000/1377 : ℚ) : ℝ) ≤ Real.exp ((1745701/125000 : ℚ) : ℝ) := by
  have h := reduced (r := 1745701/4000000) (lo := 6188666349/4000000000) (hi := 77358329377/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 1745701/125000) (r := 1745701/4000000) (k := 5)
    (lo := 1600000000/1377) (hi := 1161948) (by norm_num) (by norm_num : (0 : ℚ) ≤ 6188666349/4000000000)
    h.1 h.2 (by change (1600000000/1377 : ℚ) ≤ (6188666349/4000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (77358329377/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (1161948 : ℚ); norm_num)
  exact hp.1

theorem model17 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (1823630558043/1000000000000 : ℝ) ≤ E_rev + b * Real.log ((8/5 : ℝ) / j0) + (8/5 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((8/5 : ℝ) / j0) + (8/5 : ℝ) * R_ohm ≤ (28688224359/15625000000 : ℝ) := by
  have order : ((16000000000/13771 : ℚ) : ℝ) ≤ ((1600000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo17
    (order.trans expHi17)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo17.trans order) expHi17).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 8/5) (j_lo := 8/5) (j_hi := 8/5)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L17 : ℚ := 8964869130096293/5000000000000000
def envelope_H17 : ℚ := 9333515454998707/5000000000000000

theorem envelope17 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((8/5 : ℝ) / j0) + (8/5 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L17 : ℝ) ≤ y ∧ y ≤ (envelope_H17 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model17 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L17]) (by norm_num [envelope_H17])

#print axioms envelope17

private theorem expLo18 : Real.exp ((3520829/250000 : ℚ) : ℝ) ≤ ((18000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 3520829/8000000) (lo := 15528681259/10000000000) (hi := 155286812621/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 3520829/250000) (r := 3520829/8000000) (k := 5)
    (lo := 0) (hi := 18000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 15528681259/10000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (15528681259/10000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (155286812621/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (18000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi18 : ((200000000/153 : ℚ) : ℝ) ≤ Real.exp ((220053/15625 : ℚ) : ℝ) := by
  have h := reduced (r := 220053/500000) (lo := 155287181397/100000000000) (hi := 38821795357/25000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 220053/15625) (r := 220053/500000) (k := 5)
    (lo := 200000000/153) (hi := 1307193) (by norm_num) (by norm_num : (0 : ℚ) ≤ 155287181397/100000000000)
    h.1 h.2 (by change (200000000/153 : ℚ) ≤ (155287181397/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (38821795357/25000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (1307193 : ℚ); norm_num)
  exact hp.1

theorem model18 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (465593206459/250000000000 : ℝ) ≤ E_rev + b * Real.log ((9/5 : ℝ) / j0) + (9/5 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((9/5 : ℝ) / j0) + (9/5 : ℝ) * R_ohm ≤ (457785344/244140625 : ℝ) := by
  have order : ((18000000000/13771 : ℚ) : ℝ) ≤ ((200000000/153 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo18
    (order.trans expHi18)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo18.trans order) expHi18).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 9/5) (j_lo := 9/5) (j_hi := 9/5)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L18 : ℚ := 9158580469061293/5000000000000000
def envelope_H18 : ℚ := 9528727505238707/5000000000000000

theorem envelope18 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((9/5 : ℝ) / j0) + (9/5 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L18 : ℝ) ≤ y ∧ y ≤ (envelope_H18 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model18 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L18]) (by norm_num [envelope_H18])

#print axioms envelope18

private theorem expLo19 : Real.exp ((3547169/250000 : ℚ) : ℝ) ≤ ((20000000000/13771 : ℚ) : ℝ) := by
  have h := reduced (r := 3547169/8000000) (lo := 155798937041/100000000000) (hi := 77899468537/50000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 3547169/250000) (r := 3547169/8000000) (k := 5)
    (lo := 0) (hi := 20000000000/13771) (by norm_num) (by norm_num : (0 : ℚ) ≤ 155798937041/100000000000)
    h.1 h.2 (by change (0 : ℚ) ≤ (155798937041/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (77899468537/50000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (20000000000/13771 : ℚ); norm_num)
  exact hp.2

private theorem expHi19 : ((2000000000/1377 : ℚ) : ℝ) ≤ Real.exp ((886797/62500 : ℚ) : ℝ) := by
  have h := reduced (r := 886797/2000000) (lo := 19474913383/12500000000) (hi := 155799307097/100000000000)
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := 886797/62500) (r := 886797/2000000) (k := 5)
    (lo := 2000000000/1377) (hi := 1452435) (by norm_num) (by norm_num : (0 : ℚ) ≤ 19474913383/12500000000)
    h.1 h.2 (by change (2000000000/1377 : ℚ) ≤ (19474913383/12500000000 : ℚ) ^ ((2 : ℕ) ^ 5); norm_num)
    (by change (155799307097/100000000000 : ℚ) ^ ((2 : ℕ) ^ 5) ≤ (1452435 : ℚ); norm_num)
  exact hp.1

theorem model19 (E_rev b j0 R_ohm : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ)) :
    (475202772599/250000000000 : ℝ) ≤ E_rev + b * Real.log ((2 : ℝ) / j0) + (2 : ℝ) * R_ohm ∧
    E_rev + b * Real.log ((2 : ℝ) / j0) + (2 : ℝ) * R_ohm ≤ (14951774523/7812500000 : ℝ) := by
  have order : ((20000000000/13771 : ℚ) : ℝ) ≤ ((2000000000/1377 : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo19
    (order.trans expHi19)).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo19.trans order) expHi19).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := 2) (j_lo := 2) (j_hi := 2)
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

def envelope_L19 : ℚ := 9350771791861293/5000000000000000
def envelope_H19 : ℚ := 9722419354838707/5000000000000000

theorem envelope19 (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (239/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (241/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hd : |y - (E_rev + b * Real.log ((2 : ℝ) / j0) + (2 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ)) :
    (envelope_L19 : ℝ) ≤ y ∧ y ≤ (envelope_H19 : ℝ) := by
  exact linear_discrepancy_enclosure
    (model19 E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L19]) (by norm_num [envelope_H19])

#print axioms envelope19

def measured : RatInterval :=
  ⟨9722419354838707/5000000000000000, 9732419354838707/5000000000000000, by norm_num⟩
def shifted : RatInterval := ⟨10350771791861293/5000000000000000, 10722419354838707/5000000000000000, by norm_num⟩

theorem refuteTranslation (E_rev b j0 R_ohm y : ℝ)
    (hE_rev : (279/200 : ℝ) ≤ E_rev ∧ E_rev ≤ (281/200 : ℝ))
    (hb : (24471/1000000 : ℝ) ≤ b ∧ b ≤ (3059/125000 : ℝ))
    (hj0 : (1377/1000000000 : ℝ) ≤ j0 ∧ j0 ≤ (13771/10000000000 : ℝ))
    (hR_ohm : (1793/10000 : ℝ) ≤ R_ohm ∧ R_ohm ≤ (113/625 : ℝ))
    (hy : measured.mem y) : ¬ |y - (E_rev + b * Real.log ((2 : ℝ) / j0) + (2 : ℝ) * R_ohm)| ≤ (153283660118707/5000000000000000 : ℝ) := by
  have original := model19 (E_rev - (1/5 : ℝ)) b j0 R_ohm
    (by constructor <;> linarith only [hE_rev]) hb hj0 hR_ohm
  have disjoint : measured.disjoint shifted := by
    left
    norm_num [measured, shifted]
  have h := linear_discrepancy_falsification (y_m := E_rev + b * Real.log ((2 : ℝ) / j0) + (2 : ℝ) * R_ohm) (δ := 153283660118707/5000000000000000)
    (L_m := 525202772599/250000000000) (H_m := 16514274523/7812500000) hy disjoint
    (by norm_num [shifted]) (by norm_num [shifted])
  intro hd
  exact h ⟨by linarith only [original.1], by linarith only [original.2], hd⟩

#print axioms refuteTranslation
end FormalChemLab.M1.TargetB
