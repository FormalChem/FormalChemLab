module
public import CertFoundations
import all CertFoundations
public import DiscriminationFoundations
import all DiscriminationFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M2.BFF83
open FormalChemLab.M1

-- Simulated benchmark, symmetric noise, seed 0, max_interval_separation.
-- Keq is fixed at 17 / 1000000 in every specialized rate law.
def eps : ℚ := 1/1000

-- Round 1 at (25, 250, 5).
def obs1 : RatInterval := ⟨226174341029/7651317942000, 241476976913/7651317942000, by norm_num⟩
def round1M5Raw : RatInterval := ⟨115000000000000/3833314114600971, 115000000000000/3818011478716971, by norm_num⟩
def round1M5Env : RatInterval := ⟨115000000000000/3833314114600971, 115000000000000/3818011478716971, by norm_num⟩
def round1M5Left : RatInterval := ⟨115000000000000/3830693481380259, 115000000000000/3818011478716971, by norm_num⟩
def round1M5Right : RatInterval := ⟨115000000000000/3833314114600971, 115000000000000/3820627771112259, by norm_num⟩

noncomputable def round1M5Rate (K1 K2 K3 K4 : ℝ) : ℝ := (25 * 250 ^ 2 - 5 / (17 / 1000000)) / (1 * ((1) * K1 + (250) * K2 + (6250) * K3 + (5) * K4) ^ 2)

theorem round1M5Enclosure (K1 K2 K3 K4 : ℝ)
    (hK1 : (212787/125 : ℝ) ≤ K1 ∧ K1 ≤ 213213/125)
    (hK2 : (16983/4000 : ℝ) ≤ K2 ∧ K2 ≤ 17017/4000)
    (hK3 : (240759/1000000 : ℝ) ≤ K3 ∧ K3 ≤ 241241/1000000)
    (hK4 : (2220777/5000 : ℝ) ≤ K4 ∧ K4 ≤ 2225223/5000) :
    round1M5Raw.mem (round1M5Rate K1 K2 K3 K4) := by
  refine interval_hull_pair_mem (a := round1M5Left) (b := round1M5Right) ?_
    (by norm_num [round1M5Raw, round1M5Left]) (by norm_num [round1M5Raw, round1M5Left])
    (by norm_num [round1M5Raw, round1M5Right]) (by norm_num [round1M5Raw, round1M5Right])
  rcases le_total K4 (2223/5 : ℝ) with hs | hs
  · left
    have hlo : (25957017/4000 : ℝ) ≤ (1) * K1 + (250) * K2 + (6250) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (250) * K2 + (6250) * K3 + (5) * K4 ≤ (26000091/4000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 25957017/4000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M5Left, round1M5Rate] at h ⊢
    exact h
  · right
    have hlo : (25965909/4000 : ℝ) ≤ (1) * K1 + (250) * K2 + (6250) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (250) * K2 + (6250) * K3 + (5) * K4 ≤ (26008983/4000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 25965909/4000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M5Right, round1M5Rate] at h ⊢
    exact h

theorem round1M5Truth :
    obs1.mem (round1M5Rate (1704) (17/4) (241/1000) (2223/5)) ∧ round1M5Env.mem (round1M5Rate (1704) (17/4) (241/1000) (2223/5)) := by
  norm_num [RatInterval.mem, round1M5Rate, obs1, round1M5Env]

theorem round1M5Consistent : ¬ obs1.disjoint round1M5Env := by
  exact fun hd => RatInterval.not_mem_of_disjoint hd round1M5Truth.1 round1M5Truth.2

def round1M1Raw : RatInterval := ⟨5390625000000000000000000/158655074215032700782335297, 1796875000000000000000000/52682528545164439439049099, by norm_num⟩
def round1M1Env : RatInterval := ⟨132421813588621321911342560657419/3966376855375817519558382425000000, 45700153994197714263833072339527/1317063213629110985976227475000000, by norm_num⟩
def round1M1Left : RatInterval := ⟨34500000000000000000000/1014265913707133556384473, 1796875000000000000000000/52682528545164439439049099, by norm_num⟩
def round1M1Right : RatInterval := ⟨5390625000000000000000000/158655074215032700782335297, 11500000000000000000000/337543191723522316108851, by norm_num⟩

noncomputable def round1M1Rate (K1 K2 K3 K4 : ℝ) : ℝ := (25 * 250 ^ 2 - 5 / (17 / 1000000)) / (1 * ((1) * K1 + (25) * K2 + (250) * K3 + (5) * K4) ^ 2)

theorem round1M1Enclosure (K1 K2 K3 K4 : ℝ)
    (hK1 : (3386954771883/1000000000 : ℝ) ≤ K1 ∧ K1 ≤ 3393735462117/1000000000)
    (hK2 : (999/100 : ℝ) ≤ K2 ∧ K2 ≤ 10)
    (hK3 : (999/1000 : ℝ) ≤ K3 ∧ K3 ≤ 1)
    (hK4 : (88468575867/200000000 : ℝ) ≤ K4 ∧ K4 ≤ 88645690133/200000000) :
    round1M1Raw.mem (round1M1Rate K1 K2 K3 K4) := by
  refine interval_hull_pair_mem (a := round1M1Left) (b := round1M1Right) ?_
    (by norm_num [round1M1Raw, round1M1Left]) (by norm_num [round1M1Raw, round1M1Left])
    (by norm_num [round1M1Raw, round1M1Right]) (by norm_num [round1M1Raw, round1M1Right])
  rcases le_total K1 (3390345117/1000000 : ℝ) with hs | hs
  · left
    have hlo : (3049084584279/500000000 : ℝ) ≤ (1) * K1 + (25) * K2 + (250) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (25) * K2 + (250) * K3 + (5) * K4 ≤ (244259494813/40000000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 3049084584279/500000000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M1Left, round1M1Rate] at h ⊢
    exact h
  · right
    have hlo : (244062380547/40000000 : ℝ) ≤ (1) * K1 + (25) * K2 + (250) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (25) * K2 + (250) * K3 + (5) * K4 ≤ (3054938857721/500000000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 244062380547/40000000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M1Right, round1M1Rate] at h ⊢
    exact h

theorem round1M1Gap : 2 * eps < intervalGap round1M1Env round1M5Env := by
  norm_num [intervalGap, round1M1Env, round1M5Env, eps, max_def]

theorem round1M1Separation :
    ∀ y : ℝ, (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round1M1Env.mem z) ∨
      (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round1M5Env.mem z) :=
  guaranteed_single_experiment_falsification (by norm_num [eps]) round1M1Gap

theorem round1M1Disjoint : obs1.disjoint round1M1Env :=
  (guaranteed_bracket_falsification (Y_obs := obs1) (by norm_num [obs1, eps])
    round1M1Gap).resolve_right round1M5Consistent

theorem round1M1FalsifiedHardBound (K1 K2 K3 K4 z : ℝ)
    (hK1 : (3386954771883/1000000000 : ℝ) ≤ K1 ∧ K1 ≤ 3393735462117/1000000000)
    (hK2 : (999/100 : ℝ) ≤ K2 ∧ K2 ≤ 10)
    (hK3 : (999/1000 : ℝ) ≤ K3 ∧ K3 ≤ 1)
    (hK4 : (88468575867/200000000 : ℝ) ≤ K4 ∧ K4 ≤ 88645690133/200000000)
    (hz : obs1.mem z) : ¬ |z - round1M1Rate K1 K2 K3 K4| ≤ (14773/25000000 : ℝ) := by
  have h := round1M1Enclosure K1 K2 K3 K4 hK1 hK2 hK3 hK4
  intro hd
  exact linear_discrepancy_falsification (y_m := round1M1Rate K1 K2 K3 K4)
    (L_m := (round1M1Raw.lo : ℝ)) (H_m := (round1M1Raw.hi : ℝ)) (δ := 14773/25000000)
    hz round1M1Disjoint (by norm_num [round1M1Env, round1M1Raw])
    (by norm_num [round1M1Env, round1M1Raw]) ⟨h.1, h.2, hd⟩
def round1M2Raw : RatInterval := ⟨43125/212857, 14375000/70881381, by norm_num⟩
def round1M2Env : RatInterval := ⟨1333681866351/21285700000000, 2429446438505117/7088138100000000, by norm_num⟩
def round1M2Left : RatInterval := ⟨172500/851003, 14375000/70881381, by norm_num⟩
def round1M2Right : RatInterval := ⟨43125/212857, 43125000/212750393, by norm_num⟩

noncomputable def round1M2Rate (K1 K2 K3 K4 : ℝ) : ℝ := (25 * 250 ^ 2 - 5 / (17 / 1000000)) / (1 * ((1) * K1 + (25) * K2 + (250) * K3 + (6250) * K4) ^ 1)

theorem round1M2Enclosure (K1 K2 K3 K4 : ℝ)
    (hK1 : (9990 : ℝ) ≤ K1 ∧ K1 ≤ 10000)
    (hK2 : (999/100 : ℝ) ≤ K2 ∧ K2 ≤ 10)
    (hK3 : (999/1000 : ℝ) ≤ K3 ∧ K3 ≤ 1)
    (hK4 : (999 : ℝ) ≤ K4 ∧ K4 ≤ 1000) :
    round1M2Raw.mem (round1M2Rate K1 K2 K3 K4) := by
  refine interval_hull_pair_mem (a := round1M2Left) (b := round1M2Right) ?_
    (by norm_num [round1M2Raw, round1M2Left]) (by norm_num [round1M2Raw, round1M2Left])
    (by norm_num [round1M2Raw, round1M2Right]) (by norm_num [round1M2Raw, round1M2Right])
  rcases le_total K4 (1999/2 : ℝ) with hs | hs
  · left
    have hlo : (12508479/2 : ℝ) ≤ (1) * K1 + (25) * K2 + (250) * K3 + (6250) * K4 := by linarith
    have hhi : (1) * K1 + (25) * K2 + (250) * K3 + (6250) * K4 ≤ (6257375 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 12508479/2 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M2Left, round1M2Rate] at h ⊢
    exact h
  · right
    have hlo : (12514729/2 : ℝ) ≤ (1) * K1 + (25) * K2 + (250) * K3 + (6250) * K4 := by linarith
    have hhi : (1) * K1 + (25) * K2 + (250) * K3 + (6250) * K4 ≤ (6260500 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 12514729/2 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M2Right, round1M2Rate] at h ⊢
    exact h

theorem round1M2Gap : 2 * eps < intervalGap round1M2Env round1M5Env := by
  norm_num [intervalGap, round1M2Env, round1M5Env, eps, max_def]

theorem round1M2Separation :
    ∀ y : ℝ, (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round1M2Env.mem z) ∨
      (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round1M5Env.mem z) :=
  guaranteed_single_experiment_falsification (by norm_num [eps]) round1M2Gap

theorem round1M2Disjoint : obs1.disjoint round1M2Env :=
  (guaranteed_bracket_falsification (Y_obs := obs1) (by norm_num [obs1, eps])
    round1M2Gap).resolve_right round1M5Consistent

theorem round1M2FalsifiedHardBound (K1 K2 K3 K4 z : ℝ)
    (hK1 : (9990 : ℝ) ≤ K1 ∧ K1 ≤ 10000)
    (hK2 : (999/100 : ℝ) ≤ K2 ∧ K2 ≤ 10)
    (hK3 : (999/1000 : ℝ) ≤ K3 ∧ K3 ≤ 1)
    (hK4 : (999 : ℝ) ≤ K4 ∧ K4 ≤ 1000)
    (hz : obs1.mem z) : ¬ |z - round1M2Rate K1 K2 K3 K4| ≤ (13994457/100000000 : ℝ) := by
  have h := round1M2Enclosure K1 K2 K3 K4 hK1 hK2 hK3 hK4
  intro hd
  exact linear_discrepancy_falsification (y_m := round1M2Rate K1 K2 K3 K4)
    (L_m := (round1M2Raw.lo : ℝ)) (H_m := (round1M2Raw.hi : ℝ)) (δ := 13994457/100000000)
    hz round1M2Disjoint (by norm_num [round1M2Env, round1M2Raw])
    (by norm_num [round1M2Env, round1M2Raw]) ⟨h.1, h.2, hd⟩
def round1M3Raw : RatInterval := ⟨345000000000/15891730266223, 345000000000/15861166604777, by norm_num⟩
def round1M3Env : RatInterval := ⟨15066746420835485591/794586513311150000000, 19429054651664078591/793058330238850000000, by norm_num⟩
def round1M3Left : RatInterval := ⟨5390625/248078807, 345000000000/15861166604777, by norm_num⟩
def round1M3Right : RatInterval := ⟨345000000000/15891730266223, 345000000/15875853223, by norm_num⟩

noncomputable def round1M3Rate (K1 K2 K3 K4 : ℝ) : ℝ := (25 * 250 ^ 2 - 5 / (17 / 1000000)) / (1 * ((62500) * K1 + (312500) * K2 + (15625000) * K3 + (1250) * K4) ^ 1)

theorem round1M3Enclosure (K1 K2 K3 K4 : ℝ)
    (hK1 : (863054800281/1000000000 : ℝ) ≤ K1 ∧ K1 ≤ 864782637719/1000000000)
    (hK2 : (999/100 : ℝ) ≤ K2 ∧ K2 ≤ 10)
    (hK3 : (1/10000 : ℝ) ≤ K3 ∧ K3 ≤ 1001/10000000)
    (hK4 : (999 : ℝ) ≤ K4 ∧ K4 ≤ 1000) :
    round1M3Raw.mem (round1M3Rate K1 K2 K3 K4) := by
  refine interval_hull_pair_mem (a := round1M3Left) (b := round1M3Right) ?_
    (by norm_num [round1M3Raw, round1M3Left]) (by norm_num [round1M3Raw, round1M3Left])
    (by norm_num [round1M3Raw, round1M3Right]) (by norm_num [round1M3Raw, round1M3Right])
  rcases le_total K1 (863918719/1000000 : ℝ) with hs | hs
  · left
    have hlo : (933009800281/16000 : ℝ) ≤ (62500) * K1 + (312500) * K2 + (15625000) * K3 + (1250) * K4 := by linarith
    have hhi : (62500) * K1 + (312500) * K2 + (15625000) * K3 + (1250) * K4 ≤ (58371484 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 933009800281/16000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M3Left, round1M3Rate] at h ⊢
    exact h
  · right
    have hlo : (933873719/16 : ℝ) ≤ (62500) * K1 + (312500) * K2 + (15625000) * K3 + (1250) * K4 := by linarith
    have hhi : (62500) * K1 + (312500) * K2 + (15625000) * K3 + (1250) * K4 ≤ (934807662719/16000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 933873719/16 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 1)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((25 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (25 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (25 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round1M3Right, round1M3Rate] at h ⊢
    exact h

theorem round1M3Gap : 2 * eps < intervalGap round1M3Env round1M5Env := by
  norm_num [intervalGap, round1M3Env, round1M5Env, eps, max_def]

theorem round1M3Separation :
    ∀ y : ℝ, (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round1M3Env.mem z) ∨
      (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round1M5Env.mem z) :=
  guaranteed_single_experiment_falsification (by norm_num [eps]) round1M3Gap

theorem round1M3Disjoint : obs1.disjoint round1M3Env :=
  (guaranteed_bracket_falsification (Y_obs := obs1) (by norm_num [obs1, eps])
    round1M3Gap).resolve_right round1M5Consistent

theorem round1M3FalsifiedHardBound (K1 K2 K3 K4 z : ℝ)
    (hK1 : (863054800281/1000000000 : ℝ) ≤ K1 ∧ K1 ≤ 864782637719/1000000000)
    (hK2 : (999/100 : ℝ) ≤ K2 ∧ K2 ≤ 10)
    (hK3 : (1/10000 : ℝ) ≤ K3 ∧ K3 ≤ 1001/10000000)
    (hK4 : (999 : ℝ) ≤ K4 ∧ K4 ≤ 1000)
    (hz : obs1.mem z) : ¬ |z - round1M3Rate K1 K2 K3 K4| ≤ (137383/50000000 : ℝ) := by
  have h := round1M3Enclosure K1 K2 K3 K4 hK1 hK2 hK3 hK4
  intro hd
  exact linear_discrepancy_falsification (y_m := round1M3Rate K1 K2 K3 K4)
    (L_m := (round1M3Raw.lo : ℝ)) (H_m := (round1M3Raw.hi : ℝ)) (δ := 137383/50000000)
    hz round1M3Disjoint (by norm_num [round1M3Env, round1M3Raw])
    (by norm_num [round1M3Env, round1M3Raw]) ⟨h.1, h.2, hd⟩

-- Round 2 at (15, 250, 5).
def obs2 : RatInterval := ⟨340553332407/18893335186000, 378340002779/18893335186000, by norm_num⟩
def round2M5Raw : RatInterval := ⟨25000000000000/1352224339264799, 175000000000000/9427783704481593, by norm_num⟩
def round2M5Env : RatInterval := ⟨25000000000000/1352224339264799, 175000000000000/9427783704481593, by norm_num⟩
def round2M5Left : RatInterval := ⟨175000000000000/9458437814281937, 175000000000000/9427783704481593, by norm_num⟩
def round2M5Right : RatInterval := ⟨25000000000000/1352224339264799, 175000000000000/9434904699797937, by norm_num⟩

noncomputable def round2M5Rate (K1 K2 K3 K4 : ℝ) : ℝ := (15 * 250 ^ 2 - 5 / (17 / 1000000)) / (1 * ((1) * K1 + (250) * K2 + (3750) * K3 + (5) * K4) ^ 2)

theorem round2M5Enclosure (K1 K2 K3 K4 : ℝ)
    (hK1 : (212787/125 : ℝ) ≤ K1 ∧ K1 ≤ 213213/125)
    (hK2 : (16983/4000 : ℝ) ≤ K2 ∧ K2 ≤ 17017/4000)
    (hK3 : (240759/1000000 : ℝ) ≤ K3 ∧ K3 ≤ 241241/1000000)
    (hK4 : (2220777/5000 : ℝ) ≤ K4 ∧ K4 ≤ 2225223/5000) :
    round2M5Raw.mem (round2M5Rate K1 K2 K3 K4) := by
  refine interval_hull_pair_mem (a := round2M5Left) (b := round2M5Right) ?_
    (by norm_num [round2M5Raw, round2M5Left]) (by norm_num [round2M5Raw, round2M5Left])
    (by norm_num [round2M5Raw, round2M5Right]) (by norm_num [round2M5Raw, round2M5Right])
  rcases le_total K4 (2223/5 : ℝ) with hs | hs
  · left
    have hlo : (23549427/4000 : ℝ) ≤ (1) * K1 + (250) * K2 + (3750) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (250) * K2 + (3750) * K3 + (5) * K4 ≤ (23587681/4000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 23549427/4000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((15 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (15 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (15 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round2M5Left, round2M5Rate] at h ⊢
    exact h
  · right
    have hlo : (23558319/4000 : ℝ) ≤ (1) * K1 + (250) * K2 + (3750) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (250) * K2 + (3750) * K3 + (5) * K4 ≤ (23596573/4000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 23558319/4000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 1 by norm_num)
    have h := pos_div_enclosure (num := ((15 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (15 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (15 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round2M5Right, round2M5Rate] at h ⊢
    exact h

theorem round2M5Truth :
    obs2.mem (round2M5Rate (1704) (17/4) (241/1000) (2223/5)) ∧ round2M5Env.mem (round2M5Rate (1704) (17/4) (241/1000) (2223/5)) := by
  norm_num [RatInterval.mem, round2M5Rate, obs2, round2M5Env]

theorem round2M5Consistent : ¬ obs2.disjoint round2M5Env := by
  exact fun hd => RatInterval.not_mem_of_disjoint hd round2M5Truth.1 round2M5Truth.2

def round2M4Raw : RatInterval := ⟨43750000000000000000000/2760768038936593931925473, 6250000000000000000000/392821041825278973027639, by norm_num⟩
def round2M4Env : RatInterval := ⟨4306817311742382939663236593319/276076803893659393192547300000000, 634701501269958914796863600383/39282104182527897302763900000000, by norm_num⟩
def round2M4Left : RatInterval := ⟨109375000000000000000/6893543335834306084457, 6250000000000000000000/392821041825278973027639, by norm_num⟩
def round2M4Right : RatInterval := ⟨43750000000000000000000/2760768038936593931925473, 109375000000000000000/6882733338461826714657, by norm_num⟩

noncomputable def round2M4Rate (K1 K2 K3 K4 : ℝ) : ℝ := (15 * 250 ^ 2 - 5 / (17 / 1000000)) / (250 * ((1) * K1 + (15) * K2 + (1/50) * K3 + (5) * K4) ^ 2)

theorem round2M4Enclosure (K1 K2 K3 K4 : ℝ)
    (hK1 : (244379093283/1000000000 : ℝ) ≤ K1 ∧ K1 ≤ 244868340717/1000000000)
    (hK2 : (587179233/500000000 : ℝ) ≤ K2 ∧ K2 ≤ 588354767/500000000)
    (hK3 : (999/1000 : ℝ) ≤ K3 ∧ K3 ≤ 1)
    (hK4 : (14016690279/500000000 : ℝ) ≤ K4 ∧ K4 ≤ 14044751721/500000000) :
    round2M4Raw.mem (round2M4Rate K1 K2 K3 K4) := by
  refine interval_hull_pair_mem (a := round2M4Left) (b := round2M4Right) ?_
    (by norm_num [round2M4Raw, round2M4Left]) (by norm_num [round2M4Raw, round2M4Left])
    (by norm_num [round2M4Raw, round2M4Right]) (by norm_num [round2M4Raw, round2M4Right])
  rcases le_total K1 (244623717/1000000 : ℝ) with hs | hs
  · left
    have hlo : (402181353063/1000000000 : ℝ) ≤ (1) * K1 + (15) * K2 + (1/50) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (15) * K2 + (1/50) * K3 + (5) * K4 ≤ (20137093861/50000000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 402181353063/1000000000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 250 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 250 by norm_num)
    have h := pos_div_enclosure (num := ((15 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (15 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (15 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round2M4Left, round2M4Rate] at h ⊢
    exact h
  · right
    have hlo : (20121298839/50000000 : ℝ) ≤ (1) * K1 + (15) * K2 + (1/50) * K3 + (5) * K4 := by linarith
    have hhi : (1) * K1 + (15) * K2 + (1/50) * K3 + (5) * K4 ≤ (402986500937/1000000000 : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ 20121298839/50000000 := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo 2)
      (show (0 : ℝ) ≤ 250 by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi 2)
      (show (0 : ℝ) ≤ 250 by norm_num)
    have h := pos_div_enclosure (num := ((15 * 250 ^ 2 - 5 / (17 / 1000000)) : ℝ)) (num_lo := (15 * 250 ^ 2 - 5 / (17 / 1000000))) (num_hi := (15 * 250 ^ 2 - 5 / (17 / 1000000)))
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, round2M4Right, round2M4Rate] at h ⊢
    exact h

theorem round2M4Gap : 2 * eps < intervalGap round2M4Env round2M5Env := by
  norm_num [intervalGap, round2M4Env, round2M5Env, eps, max_def]

theorem round2M4Separation :
    ∀ y : ℝ, (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round2M4Env.mem z) ∨
      (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ round2M5Env.mem z) :=
  guaranteed_single_experiment_falsification (by norm_num [eps]) round2M4Gap

theorem round2M4Disjoint : obs2.disjoint round2M4Env :=
  (guaranteed_bracket_falsification (Y_obs := obs2) (by norm_num [obs2, eps])
    round2M4Gap).resolve_right round2M5Consistent

theorem round2M4FalsifiedHardBound (K1 K2 K3 K4 z : ℝ)
    (hK1 : (244379093283/1000000000 : ℝ) ≤ K1 ∧ K1 ≤ 244868340717/1000000000)
    (hK2 : (587179233/500000000 : ℝ) ≤ K2 ∧ K2 ≤ 588354767/500000000)
    (hK3 : (999/1000 : ℝ) ≤ K3 ∧ K3 ≤ 1)
    (hK4 : (14016690279/500000000 : ℝ) ≤ K4 ∧ K4 ≤ 14044751721/500000000)
    (hz : obs2.mem z) : ¬ |z - round2M4Rate K1 K2 K3 K4| ≤ (24697/100000000 : ℝ) := by
  have h := round2M4Enclosure K1 K2 K3 K4 hK1 hK2 hK3 hK4
  intro hd
  exact linear_discrepancy_falsification (y_m := round2M4Rate K1 K2 K3 K4)
    (L_m := (round2M4Raw.lo : ℝ)) (H_m := (round2M4Raw.hi : ℝ)) (δ := 24697/100000000)
    hz round2M4Disjoint (by norm_num [round2M4Env, round2M4Raw])
    (by norm_num [round2M4Env, round2M4Raw]) ⟨h.1, h.2, hd⟩
def overlapA : RatInterval := ⟨-11788098404605545069257998079749/28410103575112612653587622825000000, 21722511741055813216518571083749/28299112808934903568196322825000000, by norm_num⟩
def overlapB : RatInterval := ⟨200000000000/1015989327746393, 200000000000/1011933486174393, by norm_num⟩

theorem rejectOverlap : ¬ 2 * eps < intervalGap overlapA overlapB := by
  norm_num [intervalGap, overlapA, overlapB, eps, max_def]

#print axioms round1M5Enclosure
#print axioms round1M5Consistent
#print axioms round1M1Separation
#print axioms round1M1FalsifiedHardBound
#print axioms round1M2Separation
#print axioms round1M2FalsifiedHardBound
#print axioms round1M3Separation
#print axioms round1M3FalsifiedHardBound
#print axioms round2M5Enclosure
#print axioms round2M5Consistent
#print axioms round2M4Separation
#print axioms round2M4FalsifiedHardBound
#print axioms rejectOverlap

end FormalChemLab.M2.BFF83
