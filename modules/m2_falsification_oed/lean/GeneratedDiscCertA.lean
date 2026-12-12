module
public import CertFoundations
import all CertFoundations
public import DiscriminationFoundations
import all DiscriminationFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M2.ODHE
open FormalChemLab.M1

set_option maxHeartbeats 2000000

-- Exact repeats [87, 96]. The supplied rational log ceiling is from M1.
theorem bernstein :
    Real.sqrt ((2 * ((1087090375501110338123433712489/2000000000000000000000000000000 : ℚ) : ℝ) * ((1864891793360323907818642600710668918594611743739/425577466509194904756887661830283145436544774600 : ℚ) : ℝ)) / (2 : ℝ)) +
      (7 * ((324 : ℚ) : ℝ) * ((1864891793360323907818642600710668918594611743739/425577466509194904756887661830283145436544774600 : ℚ) : ℝ)) /
        (3 * ((2 - 1 : ℕ) : ℝ)) ≤ ((61139066820067468203981/18446744073709551616 : ℚ) : ℝ) := by
  apply empirical_bernstein_upper_sound (n := 2) (vHat := 1087090375501110338123433712489/2000000000000000000000000000000) (R := 324)
    (lnBound := 1864891793360323907818642600710668918594611743739/425577466509194904756887661830283145436544774600) (sqrtUpper := 7117296609386047179/4611686018427387904) (ebUpper := 61139066820067468203981/18446744073709551616) <;> norm_num

#print axioms bernstein

-- Enclose the normalized thermal factor and two branch fluxes separately.
theorem splitInput {a b parent : RatInterval} {x : ℝ}
    (h : parent.mem x) (hl : a.lo ≤ parent.lo) (hm : b.lo ≤ a.hi)
    (hr : parent.hi ≤ b.hi) : a.mem x ∨ b.mem x := by
  rcases le_total x (a.hi : ℝ) with h1 | h1
  · exact Or.inl ⟨le_trans (by exact_mod_cast hl) h.1, h1⟩
  · exact Or.inr ⟨le_trans (by exact_mod_cast hm) h1, le_trans h.2 (by exact_mod_cast hr)⟩

theorem redoxBound {F X Y J : RatInterval} {f x y : ℝ}
    (hf : F.mem f) (hx : X.mem x) (hy : Y.mem y)
    (pf : 0 ≤ (F.lo : ℝ)) (px : 0 < (X.lo : ℝ)) (py : 0 < (Y.lo : ℝ))
    (hl : (J.lo : ℝ) ≤ (F.lo : ℝ) * X.lo * Y.lo / ((X.hi : ℝ) + Y.hi))
    (hh : (F.hi : ℝ) * X.hi * Y.hi / ((X.lo : ℝ) + Y.lo) ≤ (J.hi : ℝ)) :
    J.mem (f * x * y / (x + y)) := by
  have pf' := pf.trans hf.1
  have px' := px.le.trans hx.1
  have py' := py.le.trans hy.1
  have hlo := mul_le_mul (mul_le_mul hf.1 hx.1 px.le pf') hy.1 py.le (mul_nonneg pf' px')
  have hhi := mul_le_mul (mul_le_mul hf.2 hx.2 px' (pf'.trans hf.2)) hy.2 py'
    (mul_nonneg (pf'.trans hf.2) (px'.trans hx.2))
  have h := pos_div_enclosure (mul_nonneg (mul_nonneg pf px.le) py.le) hlo hhi
    (add_pos px py) (add_le_add hx.1 hy.1) (add_le_add hx.2 hy.2)
  exact ⟨hl.trans h.1, h.2.trans hh⟩


-- Run 4, factors f, x, y from the fitted parameter box.
def fBox : RatInterval := ⟨92811660043/62500000000, 796152938337/500000000000, by norm_num⟩
def fLBox : RatInterval := ⟨92811660043/62500000000, 768855127343/500000000000, by norm_num⟩
def fRBox : RatInterval := ⟨307542050937/200000000000, 796152938337/500000000000, by norm_num⟩
def xBox : RatInterval := ⟨265233641255541669785557/5000000000000000000000, 275647235781883684325607/5000000000000000000000, by norm_num⟩
def xLBox : RatInterval := ⟨265233641255541669785557/5000000000000000000000, 135220219259356338527791/2500000000000000000000, by norm_num⟩
def xRBox : RatInterval := ⟨135220219259356338527791/2500000000000000000000, 275647235781883684325607/5000000000000000000000, by norm_num⟩
def yBox : RatInterval := ⟨11139555612618191003/250000000000000000, 18523066367759663853/400000000000000000, by norm_num⟩
def yLBox : RatInterval := ⟨11139555612618191003/250000000000000000, 9086588836994557189/200000000000000000, by norm_num⟩
def yRBox : RatInterval := ⟨5679118023112211489/125000000000000000, 18523066367759663853/400000000000000000, by norm_num⟩
def rateLLL : RatInterval := ⟨705381571/20000000, 3871463531/100000000, by norm_num⟩
def rateLLR : RatInterval := ⟨1782406133/50000000, 3910951533/100000000, by norm_num⟩
def rateLRL : RatInterval := ⟨711781033/20000000, 195217249/5000000, by norm_num⟩
def rateLRR : RatInterval := ⟨719495607/20000000, 1972269113/50000000, by norm_num⟩
def rateRLL : RatInterval := ⟨114129029/3125000, 4008917879/100000000, by norm_num⟩
def rateRLR : RatInterval := ⟨922844779/25000000, 4049807881/100000000, by norm_num⟩
def rateRRL : RatInterval := ⟨3685262287/100000000, 2021483383/50000000, by norm_num⟩
def rateRRR : RatInterval := ⟨3725204667/100000000, 4084587053/100000000, by norm_num⟩
def rateLL : RatInterval := ⟨705381571/20000000, 3910951533/100000000, by norm_num⟩
def rateLR : RatInterval := ⟨711781033/20000000, 1972269113/50000000, by norm_num⟩
def rateRL : RatInterval := ⟨114129029/3125000, 4049807881/100000000, by norm_num⟩
def rateRR : RatInterval := ⟨3685262287/100000000, 4084587053/100000000, by norm_num⟩
def rateL : RatInterval := ⟨705381571/20000000, 1972269113/50000000, by norm_num⟩
def rateR : RatInterval := ⟨114129029/3125000, 4084587053/100000000, by norm_num⟩
def rate : RatInterval := ⟨705381571/20000000, 4084587053/100000000, by norm_num⟩

theorem redoxCover {f x y : ℝ} (hf : fBox.mem f) (hx : xBox.mem x) (hy : yBox.mem y) :
    rate.mem (f * x * y / (x + y)) := by
  refine interval_hull_pair_mem (a := rateL) (b := rateR) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)
  rcases splitInput (a := fLBox) (b := fRBox) hf (by decide +kernel) (by decide +kernel) (by decide +kernel) with hf' | hf'
  · left
    refine interval_hull_pair_mem (a := rateLL) (b := rateLR) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)
    rcases splitInput (a := xLBox) (b := xRBox) hx (by decide +kernel) (by decide +kernel) (by decide +kernel) with hx' | hx'
    · left
      refine interval_hull_pair_mem (a := rateLLL) (b := rateLLR) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)
      rcases splitInput (a := yLBox) (b := yRBox) hy (by decide +kernel) (by decide +kernel) (by decide +kernel) with hy' | hy'
      · left
        apply redoxBound hf' hx' hy' <;> norm_num [fLBox, xLBox, yLBox, rateLLL]
      · right
        apply redoxBound hf' hx' hy' <;> norm_num [fLBox, xLBox, yRBox, rateLLR]
    · right
      refine interval_hull_pair_mem (a := rateLRL) (b := rateLRR) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)
      rcases splitInput (a := yLBox) (b := yRBox) hy (by decide +kernel) (by decide +kernel) (by decide +kernel) with hy' | hy'
      · left
        apply redoxBound hf' hx' hy' <;> norm_num [fLBox, xRBox, yLBox, rateLRL]
      · right
        apply redoxBound hf' hx' hy' <;> norm_num [fLBox, xRBox, yRBox, rateLRR]
  · right
    refine interval_hull_pair_mem (a := rateRL) (b := rateRR) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)
    rcases splitInput (a := xLBox) (b := xRBox) hx (by decide +kernel) (by decide +kernel) (by decide +kernel) with hx' | hx'
    · left
      refine interval_hull_pair_mem (a := rateRLL) (b := rateRLR) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)
      rcases splitInput (a := yLBox) (b := yRBox) hy (by decide +kernel) (by decide +kernel) (by decide +kernel) with hy' | hy'
      · left
        apply redoxBound hf' hx' hy' <;> norm_num [fRBox, xLBox, yLBox, rateRLL]
      · right
        apply redoxBound hf' hx' hy' <;> norm_num [fRBox, xLBox, yRBox, rateRLR]
    · right
      refine interval_hull_pair_mem (a := rateRRL) (b := rateRRR) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)
      rcases splitInput (a := yLBox) (b := yRBox) hy (by decide +kernel) (by decide +kernel) (by decide +kernel) with hy' | hy'
      · left
        apply redoxBound hf' hx' hy' <;> norm_num [fRBox, xRBox, yLBox, rateRRL]
      · right
        apply redoxBound hf' hx' hy' <;> norm_num [fRBox, xRBox, yRBox, rateRRR]

#print axioms redoxCover

def eps : ℚ := 46216237302516601781/9223372036854775808

def run4Obs : RatInterval := ⟨2227018395592859123623757765443/56294995342131200000000000000, 2791181448602094985208230421693/56294995342131200000000000000, by norm_num⟩
def run4M1 : RatInterval := ⟨884027503/25000000, 6247523689/100000000, by norm_num⟩
def run4M2 : RatInterval := ⟨541557649/25000000, 1273206897/20000000, by norm_num⟩
def run4M3 : RatInterval := ⟨580098451/20000000, 4711002653/100000000, by norm_num⟩

theorem run4M3Refutation {Y : RatInterval} {z r : ℝ} (hz : Y.mem z) (hd : Y.disjoint run4M3) :
    ¬ ((705381571/20000000 : ℝ) ≤ r ∧ r ≤ (4084587053/100000000 : ℝ) ∧ |z - r| ≤ (1566039/250000 : ℝ)) := by
  exact linear_discrepancy_falsification (env := run4M3) hz hd
    (by norm_num [run4M3]) (by norm_num [run4M3])

#print axioms run4M3Refutation


-- Disjointness is a premise for a future observation, not a finding for this run.
theorem redoxContrapositive {Y : RatInterval} {z f x y : ℝ}
    (hz : Y.mem z) (hd : Y.disjoint run4M3)
    (hf : fBox.mem f) (hx : xBox.mem x) (hy : yBox.mem y) :
    ¬ |z - f * x * y / (x + y)| ≤ (1566039/250000 : ℝ) := by
  intro herr
  have hr := redoxCover hf hx hy
  apply run4M3Refutation hz hd (r := f * x * y / (x + y))
  norm_num [RatInterval.mem, rate] at hr
  exact ⟨hr.1, hr.2, herr⟩

#print axioms redoxContrapositive

theorem run4Audit :
    run4Obs.hi - run4Obs.lo = 2 * eps ∧
    ¬ run4Obs.disjoint run4M1 ∧
    ¬ run4Obs.disjoint run4M2 ∧
    ¬ run4Obs.disjoint run4M3 ∧
    intervalGap run4M1 run4M2 = (0 : ℚ) ∧
    intervalGap run4M1 run4M2 ≤ 2 * eps ∧
    intervalGap run4M1 run4M3 = (0 : ℚ) ∧
    intervalGap run4M1 run4M3 ≤ 2 * eps ∧
    intervalGap run4M2 run4M3 = (0 : ℚ) ∧
    intervalGap run4M2 run4M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run4Audit

def run5Obs : RatInterval := ⟨1511396438172176443431297112899/56294995342131200000000000000, 2075559491181412305015769769149/56294995342131200000000000000, by norm_num⟩
def run5M1 : RatInterval := ⟨83556871/5000000, 3840397501/100000000, by norm_num⟩
def run5M2 : RatInterval := ⟨453632667/50000000, 201747553/5000000, by norm_num⟩
def run5M3 : RatInterval := ⟨378628883/20000000, 22152323/625000, by norm_num⟩
theorem run5Audit :
    run5Obs.hi - run5Obs.lo = 2 * eps ∧
    ¬ run5Obs.disjoint run5M1 ∧
    ¬ run5Obs.disjoint run5M2 ∧
    ¬ run5Obs.disjoint run5M3 ∧
    intervalGap run5M1 run5M2 = (0 : ℚ) ∧
    intervalGap run5M1 run5M2 ≤ 2 * eps ∧
    intervalGap run5M1 run5M3 = (0 : ℚ) ∧
    intervalGap run5M1 run5M3 ≤ 2 * eps ∧
    intervalGap run5M2 run5M3 = (0 : ℚ) ∧
    intervalGap run5M2 run5M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run5Audit

def run33Obs : RatInterval := ⟨4485410494185625404572717795407/281474976710656000000000000000, 7306225759231804712495081076657/281474976710656000000000000000, by norm_num⟩
def run33M1 : RatInterval := ⟨260496909/100000000, 2026615213/100000000, by norm_num⟩
def run33M2 : RatInterval := ⟨95657003/25000000, 1440943003/50000000, by norm_num⟩
def run33M3 : RatInterval := ⟨107257091/10000000, 324824193/12500000, by norm_num⟩
theorem run33Audit :
    run33Obs.hi - run33Obs.lo = 2 * eps ∧
    ¬ run33Obs.disjoint run33M1 ∧
    ¬ run33Obs.disjoint run33M2 ∧
    ¬ run33Obs.disjoint run33M3 ∧
    intervalGap run33M1 run33M2 = (0 : ℚ) ∧
    intervalGap run33M1 run33M2 ≤ 2 * eps ∧
    intervalGap run33M1 run33M3 = (0 : ℚ) ∧
    intervalGap run33M1 run33M3 ≤ 2 * eps ∧
    intervalGap run33M2 run33M3 = (0 : ℚ) ∧
    intervalGap run33M2 run33M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run33Audit

def run34Obs : RatInterval := ⟨586442364055736091195706334019/56294995342131200000000000000, 1150605417064971952780178990269/56294995342131200000000000000, by norm_num⟩
def run34M1 : RatInterval := ⟨-87148381/50000000, 730795291/50000000, by norm_num⟩
def run34M2 : RatInterval := ⟨-136299281/100000000, 2006261803/100000000, by norm_num⟩
def run34M3 : RatInterval := ⟨131579509/20000000, 2116534517/100000000, by norm_num⟩
theorem run34Audit :
    run34Obs.hi - run34Obs.lo = 2 * eps ∧
    ¬ run34Obs.disjoint run34M1 ∧
    ¬ run34Obs.disjoint run34M2 ∧
    ¬ run34Obs.disjoint run34M3 ∧
    intervalGap run34M1 run34M2 = (0 : ℚ) ∧
    intervalGap run34M1 run34M2 ≤ 2 * eps ∧
    intervalGap run34M1 run34M3 = (0 : ℚ) ∧
    intervalGap run34M1 run34M3 ≤ 2 * eps ∧
    intervalGap run34M2 run34M3 = (0 : ℚ) ∧
    intervalGap run34M2 run34M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run34Audit

def run64Obs : RatInterval := ⟨7416238345693006456485058955343/281474976710656000000000000000, 10237053610739185764407422236593/281474976710656000000000000000, by norm_num⟩
def run64M1 : RatInterval := ⟨832822273/50000000, 479163479/12500000, by norm_num⟩
def run64M2 : RatInterval := ⟨875870379/100000000, 996088271/25000000, by norm_num⟩
def run64M3 : RatInterval := ⟨1869987433/100000000, 1758776543/50000000, by norm_num⟩
theorem run64Audit :
    run64Obs.hi - run64Obs.lo = 2 * eps ∧
    ¬ run64Obs.disjoint run64M1 ∧
    ¬ run64Obs.disjoint run64M2 ∧
    ¬ run64Obs.disjoint run64M3 ∧
    intervalGap run64M1 run64M2 = (0 : ℚ) ∧
    intervalGap run64M1 run64M2 ≤ 2 * eps ∧
    intervalGap run64M1 run64M3 = (0 : ℚ) ∧
    intervalGap run64M1 run64M3 ≤ 2 * eps ∧
    intervalGap run64M2 run64M3 = (0 : ℚ) ∧
    intervalGap run64M2 run64M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run64Audit

def run71Obs : RatInterval := ⟨3465790481485630324292549068879/281474976710656000000000000000, 6286605746531809632214912350129/281474976710656000000000000000, by norm_num⟩
def run71M1 : RatInterval := ⟨36868813/5000000, 526917319/20000000, by norm_num⟩
def run71M2 : RatInterval := ⟨104487719/10000000, 494145691/12500000, by norm_num⟩
def run71M3 : RatInterval := ⟨1254370209/100000000, 2804297751/100000000, by norm_num⟩
theorem run71Audit :
    run71Obs.hi - run71Obs.lo = 2 * eps ∧
    ¬ run71Obs.disjoint run71M1 ∧
    ¬ run71Obs.disjoint run71M2 ∧
    ¬ run71Obs.disjoint run71M3 ∧
    intervalGap run71M1 run71M2 = (0 : ℚ) ∧
    intervalGap run71M1 run71M2 ≤ 2 * eps ∧
    intervalGap run71M1 run71M3 = (0 : ℚ) ∧
    intervalGap run71M1 run71M3 ≤ 2 * eps ∧
    intervalGap run71M2 run71M3 = (0 : ℚ) ∧
    intervalGap run71M2 run71M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run71Audit

def run72Obs : RatInterval := ⟨1459518491581917993805276666691/56294995342131200000000000000, 2023681544591153855389749322941/56294995342131200000000000000, by norm_num⟩
def run72M1 : RatInterval := ⟨103121283/6250000, 4446922057/100000000, by norm_num⟩
def run72M2 : RatInterval := ⟨2130850359/100000000, 3153503909/50000000, by norm_num⟩
def run72M3 : RatInterval := ⟨2323260807/100000000, 436914299/10000000, by norm_num⟩
theorem run72Audit :
    run72Obs.hi - run72Obs.lo = 2 * eps ∧
    ¬ run72Obs.disjoint run72M1 ∧
    ¬ run72Obs.disjoint run72M2 ∧
    ¬ run72Obs.disjoint run72M3 ∧
    intervalGap run72M1 run72M2 = (0 : ℚ) ∧
    intervalGap run72M1 run72M2 ≤ 2 * eps ∧
    intervalGap run72M1 run72M3 = (0 : ℚ) ∧
    intervalGap run72M1 run72M3 ≤ 2 * eps ∧
    intervalGap run72M2 run72M3 = (0 : ℚ) ∧
    intervalGap run72M2 run72M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run72Audit

def run77Obs : RatInterval := ⟨72719093012194328422718222779/2251799813685248000000000000, 95285615132563762886097129029/2251799813685248000000000000, by norm_num⟩
def run77M1 : RatInterval := ⟨499954547/25000000, 4438547989/100000000, by norm_num⟩
def run77M2 : RatInterval := ⟨1601137033/100000000, 1320721/25000, by norm_num⟩
def run77M3 : RatInterval := ⟨2366453993/100000000, 4164711223/100000000, by norm_num⟩
theorem run77Audit :
    run77Obs.hi - run77Obs.lo = 2 * eps ∧
    ¬ run77Obs.disjoint run77M1 ∧
    ¬ run77Obs.disjoint run77M2 ∧
    ¬ run77Obs.disjoint run77M3 ∧
    intervalGap run77M1 run77M2 = (0 : ℚ) ∧
    intervalGap run77M1 run77M2 ≤ 2 * eps ∧
    intervalGap run77M1 run77M3 = (0 : ℚ) ∧
    intervalGap run77M1 run77M3 ≤ 2 * eps ∧
    intervalGap run77M2 run77M3 = (0 : ℚ) ∧
    intervalGap run77M2 run77M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run77Audit

def run78Obs : RatInterval := ⟨5763650120802610267869635921999/281474976710656000000000000000, 8584465385848789575791999203249/281474976710656000000000000000, by norm_num⟩
def run78M1 : RatInterval := ⟨9695757/1250000, 2779714159/100000000, by norm_num⟩
def run78M2 : RatInterval := ⟨133518401/25000000, 3329159343/100000000, by norm_num⟩
def run78M3 : RatInterval := ⟨1525586169/100000000, 634018449/20000000, by norm_num⟩
theorem run78Audit :
    run78Obs.hi - run78Obs.lo = 2 * eps ∧
    ¬ run78Obs.disjoint run78M1 ∧
    ¬ run78Obs.disjoint run78M2 ∧
    ¬ run78Obs.disjoint run78M3 ∧
    intervalGap run78M1 run78M2 = (0 : ℚ) ∧
    intervalGap run78M1 run78M2 ≤ 2 * eps ∧
    intervalGap run78M1 run78M3 = (0 : ℚ) ∧
    intervalGap run78M1 run78M3 ≤ 2 * eps ∧
    intervalGap run78M2 run78M3 = (0 : ℚ) ∧
    intervalGap run78M2 run78M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run78Audit

def run81Obs : RatInterval := ⟨10169195710647170395974299535439/281474976710656000000000000000, 12990010975693349703896662816689/281474976710656000000000000000, by norm_num⟩
def run81M1 : RatInterval := ⟨856925899/50000000, 473480807/10000000, by norm_num⟩
def run81M2 : RatInterval := ⟨1326896113/100000000, 5215573073/100000000, by norm_num⟩
def run81M3 : RatInterval := ⟨1372735393/50000000, 1252228189/25000000, by norm_num⟩
theorem run81Audit :
    run81Obs.hi - run81Obs.lo = 2 * eps ∧
    ¬ run81Obs.disjoint run81M1 ∧
    ¬ run81Obs.disjoint run81M2 ∧
    ¬ run81Obs.disjoint run81M3 ∧
    intervalGap run81M1 run81M2 = (0 : ℚ) ∧
    intervalGap run81M1 run81M2 ≤ 2 * eps ∧
    intervalGap run81M1 run81M3 = (0 : ℚ) ∧
    intervalGap run81M1 run81M3 ≤ 2 * eps ∧
    intervalGap run81M2 run81M3 = (0 : ℚ) ∧
    intervalGap run81M2 run81M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run81Audit

def run90Obs : RatInterval := ⟨293565850056870197576410364071/11258999068426240000000000000, 406398460658717369893304895321/11258999068426240000000000000, by norm_num⟩
def run90M1 : RatInterval := ⟨378229317/20000000, 4289711167/100000000, by norm_num⟩
def run90M2 : RatInterval := ⟨773477931/50000000, 5169708537/100000000, by norm_num⟩
def run90M3 : RatInterval := ⟨2304357369/100000000, 4090603623/100000000, by norm_num⟩
theorem run90Audit :
    run90Obs.hi - run90Obs.lo = 2 * eps ∧
    ¬ run90Obs.disjoint run90M1 ∧
    ¬ run90Obs.disjoint run90M2 ∧
    ¬ run90Obs.disjoint run90M3 ∧
    intervalGap run90M1 run90M2 = (0 : ℚ) ∧
    intervalGap run90M1 run90M2 ≤ 2 * eps ∧
    intervalGap run90M1 run90M3 = (0 : ℚ) ∧
    intervalGap run90M1 run90M3 ≤ 2 * eps ∧
    intervalGap run90M2 run90M3 = (0 : ℚ) ∧
    intervalGap run90M2 run90M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run90Audit

def run91Obs : RatInterval := ⟨4781798922005048399481540954191/281474976710656000000000000000, 7602614187051227707403904235441/281474976710656000000000000000, by norm_num⟩
def run91M1 : RatInterval := ⟨711536003/100000000, 1345997617/50000000, by norm_num⟩
def run91M2 : RatInterval := ⟨19944951/4000000, 3256965181/100000000, by norm_num⟩
def run91M3 : RatInterval := ⟨296508481/20000000, 1559357329/50000000, by norm_num⟩
theorem run91Audit :
    run91Obs.hi - run91Obs.lo = 2 * eps ∧
    ¬ run91Obs.disjoint run91M1 ∧
    ¬ run91Obs.disjoint run91M2 ∧
    ¬ run91Obs.disjoint run91M3 ∧
    intervalGap run91M1 run91M2 = (0 : ℚ) ∧
    intervalGap run91M1 run91M2 ≤ 2 * eps ∧
    intervalGap run91M1 run91M3 = (0 : ℚ) ∧
    intervalGap run91M1 run91M3 ≤ 2 * eps ∧
    intervalGap run91M2 run91M3 = (0 : ℚ) ∧
    intervalGap run91M2 run91M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run91Audit

def run98Obs : RatInterval := ⟨4071031809265810293703395493967/281474976710656000000000000000, 6891847074311989601625758775217/281474976710656000000000000000, by norm_num⟩
def run98M1 : RatInterval := ⟨327902853/100000000, 540212909/25000000, by norm_num⟩
def run98M2 : RatInterval := ⟨235665893/50000000, 613637879/20000000, by norm_num⟩
def run98M3 : RatInterval := ⟨74632691/6250000, 2770108953/100000000, by norm_num⟩
theorem run98Audit :
    run98Obs.hi - run98Obs.lo = 2 * eps ∧
    ¬ run98Obs.disjoint run98M1 ∧
    ¬ run98Obs.disjoint run98M2 ∧
    ¬ run98Obs.disjoint run98M3 ∧
    intervalGap run98M1 run98M2 = (0 : ℚ) ∧
    intervalGap run98M1 run98M2 ≤ 2 * eps ∧
    intervalGap run98M1 run98M3 = (0 : ℚ) ∧
    intervalGap run98M1 run98M3 ≤ 2 * eps ∧
    intervalGap run98M2 run98M3 = (0 : ℚ) ∧
    intervalGap run98M2 run98M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run98Audit

def run99Obs : RatInterval := ⟨2624102267327430209878857336911/281474976710656000000000000000, 5444917532373609517801220618161/281474976710656000000000000000, by norm_num⟩
def run99M1 : RatInterval := ⟨-149273039/100000000, 76019591/5000000, by norm_num⟩
def run99M2 : RatInterval := ⟨-106871441/100000000, 2078703709/100000000, by norm_num⟩
def run99M3 : RatInterval := ⟨368180877/50000000, 2230877643/100000000, by norm_num⟩
theorem run99Audit :
    run99Obs.hi - run99Obs.lo = 2 * eps ∧
    ¬ run99Obs.disjoint run99M1 ∧
    ¬ run99Obs.disjoint run99M2 ∧
    ¬ run99Obs.disjoint run99M3 ∧
    intervalGap run99M1 run99M2 = (0 : ℚ) ∧
    intervalGap run99M1 run99M2 ≤ 2 * eps ∧
    intervalGap run99M1 run99M3 = (0 : ℚ) ∧
    intervalGap run99M1 run99M3 ≤ 2 * eps ∧
    intervalGap run99M2 run99M3 = (0 : ℚ) ∧
    intervalGap run99M2 run99M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run99Audit

def run100Obs : RatInterval := ⟨1519927491843877981425286498383/281474976710656000000000000000, 4340742756890057289347649779633/281474976710656000000000000000, by norm_num⟩
def run100M1 : RatInterval := ⟨-1494301/400000, 1219242547/100000000, by norm_num⟩
def run100M2 : RatInterval := ⟨-8365531/4000000, 1819408273/100000000, by norm_num⟩
def run100M3 : RatInterval := ⟨228988727/100000000, 1633253439/100000000, by norm_num⟩
theorem run100Audit :
    run100Obs.hi - run100Obs.lo = 2 * eps ∧
    ¬ run100Obs.disjoint run100M1 ∧
    ¬ run100Obs.disjoint run100M2 ∧
    ¬ run100Obs.disjoint run100M3 ∧
    intervalGap run100M1 run100M2 = (0 : ℚ) ∧
    intervalGap run100M1 run100M2 ≤ 2 * eps ∧
    intervalGap run100M1 run100M3 = (0 : ℚ) ∧
    intervalGap run100M1 run100M3 ≤ 2 * eps ∧
    intervalGap run100M2 run100M3 = (0 : ℚ) ∧
    intervalGap run100M2 run100M3 ≤ 2 * eps := by
  unfold RatInterval.disjoint intervalGap
  decide +kernel
#print axioms run100Audit

end FormalChemLab.M2.ODHE
