module
public import Mathlib
public import GuardrailFoundations
import all GuardrailFoundations

public section
namespace FormalChemLab.M3.CertB

set_option autoImplicit false
set_option maxHeartbeats 3000000

def SInt : Fin 8 → Fin 18 → ℤ :=
  ![![-1, 1, 1, 0, 1, -1, -1, 0, 0, 0, -1, -1, 0, 0, -1, 0, 0, 0],
   ![0, -1, -1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0],
   ![1, -1, 0, 1, 0, 0, 0, -1, 0, 0, 0, 0, -1, 0, 1, 0, -1, -1],
   ![1, 1, -1, -2, 1, 0, 2, 1, -1, 0, 1, 0, 1, -1, 0, -2, 0, 0],
   ![0, 0, 1, 1, -1, 0, 0, 0, 1, 0, 1, 0, 0, 1, 1, 0, -1, 1],
   ![-1, 0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 0, 0, 1, 1, 1],
   ![0, 0, 0, 0, 0, -1, -1, -1, -1, -2, 0, 1, 1, 1, -1, 0, 0, 0],
   ![0, 0, 0, 0, 0, 0, 0, 0, 0, 1, -1, -1, -1, -1, 0, 0, 0, -1]]

def CInt : Fin 18 → Fin 12 → ℤ :=
  ![![0, -1, 0, 0, -1, 0, 0, 0, -1, 1, 1, 0],
   ![1, -1, -1, 0, -1, 0, -1, 0, 0, 1, 0, -1],
   ![-1, 0, 0, -1, -1, 0, 0, -1, -1, 0, 1, -1],
   ![1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
   ![0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
   ![0, -1, -1, -1, -2, -1, -1, -1, -1, 0, 0, -2],
   ![0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
   ![0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
   ![0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0],
   ![0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 1],
   ![0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
   ![0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
   ![0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0],
   ![0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0],
   ![0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
   ![0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0],
   ![0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0],
   ![0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]]

theorem integer_kernel : ∀ s c, ∑ r, SInt s r * CInt r c = 0 := by
  decide +kernel

def S (s : Fin 8) (r : Fin 18) : ℚ := SInt s r
def C (r : Fin 18) (c : Fin 12) : ℚ := CInt r c

noncomputable section

def cycles (r : Fin 18) (c : Fin 12) : ℝ := C r c
def liftQ {n : ℕ} (x : Fin n → ℚ) (i : Fin n) : ℝ := x i

theorem stoich_orthogonality (g : Fin 8 → ℝ) :
    ∀ c, ∑ r, cycles r c * (∑ s, (S s r : ℝ) * g s) = 0 := by
  apply stoich_cycle_orthogonality_of_ker (S := fun s r => (S s r : ℝ)) (C := cycles) _ g
  intro s c
  unfold S cycles C
  exact_mod_cast integer_kernel s c

def Closed (x : Fin 18 → ℝ) : Prop := ∀ c, ∑ r, cycles r c * x r = 0

def cost (w : Fin 18 → ℚ) (y x : Fin 18 → ℝ) : ℝ :=
  ∑ r, liftQ w r * (y r - x r)^2

def Optimal (w raw star : Fin 18 → ℚ) : Prop :=
  Closed (liftQ star) ∧ ∀ y, Closed y →
    let best := cost w (liftQ star) (liftQ raw)
    let value := cost w y (liftQ raw)
    value = best + cost w y (liftQ star) ∧ best ≤ value ∧
    (value = best ↔ ∀ r, y r = liftQ star r)

private theorem optimal_of_potential (w raw star : Fin 18 → ℚ) (lam : Fin 12 → ℚ)
    (mu : Fin 8 → ℚ) (hw : ∀ r, 0 < w r)
    (hmu : ∀ r, ∑ s, S s r * mu s = star r)
    (hk : ∀ r, w r * (raw r - star r) = ∑ c, C r c * lam c) :
    Optimal w raw star := by
  have hfeas : Closed (liftQ star) := by
    have h := stoich_orthogonality (liftQ mu)
    have heq (r : Fin 18) : ∑ s, (S s r : ℝ) * liftQ mu s = liftQ star r := by
      unfold liftQ
      exact_mod_cast hmu r
    simp_rw [heq] at h
    exact h
  refine ⟨hfeas, fun y hy => cycle_proj_pythagorean_optimal (w := liftQ w)
    (C := cycles) (lam := liftQ lam) (x_hat := liftQ raw) ?_ hfeas ?_ y hy⟩
  · intro r
    unfold liftQ
    exact_mod_cast hw r
  · intro r
    unfold liftQ cycles
    exact_mod_cast hk r

private theorem reject (x : Fin 18 → ℚ) (c : Fin 12)
    (h : (∑ r, C r c * x r) ≠ 0) : ¬ Closed (liftQ x) := by
  apply cycle_violation_witness (C := cycles) (x_hat := liftQ x)
  refine ⟨c, ?_⟩
  unfold cycles liftQ
  exact_mod_cast h

def hessRaw : Fin 18 → ℚ := ![10893/250, 1907/2000, -470687/10000, -118261/2500, 474217/1250, -450901/2000, -365639/2000, -2246361/10000, -2739703/10000, -14279/100, -302249/1000, -790281/10000, -790433/10000, -1293971/10000, -2206741/10000, -90183/2000, 40589/10000, -432121/1250]
def hessSigma : Fin 18 → ℚ := ![1, 1, 1, 1, 1, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 1, 1, 4]

theorem hess_rejected : ¬ Closed (liftQ hessRaw) :=
  reject hessRaw 0 (by decide +kernel)

def hessL2Weight (_ : Fin 18) : ℚ := 1
def hessL2Star : Fin 18 → ℚ := ![112587537/2530000, 3966471/8855000, -412628389/8855000, -82331/1750, 474217/1250, -70681551/316250, -632424231/3542000, -179556087/805000, -217428347/805000, -182543457/1265000, -769990913/2530000, -100182747/1265000, -15158973/192500, -24215383/192500, -31962487/141680, -72367791/1610000, 3376729/1610000, -17651569/50600]
def hessL2Lambda : Fin 12 → ℚ := ![-4517/17500, -7561219/1771000, -2551947/1610000, -6235489/1610000, 5300943/2530000, 424401/2530000, -227449/770000, -554847/154000, 21793141/4427500, -57381/402500, 31581/16100, 3982773/1265000]
def hessL2Mu : Fin 8 → ℚ := ![9762807/38500, 1544166381/8855000, 4118021097/35420000, 37964859/1012000, -284260037/3220000, -182543457/1265000, 0, 0]

theorem hessL2_potential : ∀ r : Fin 18, ∑ s : Fin 8, S s r * hessL2Mu s = hessL2Star r := by
  decide +kernel

theorem hessL2_optimal : Optimal hessL2Weight hessRaw hessL2Star :=
  optimal_of_potential _ _ _ hessL2Lambda hessL2Mu (by decide +kernel)
    hessL2_potential (by decide +kernel)

def hessWeightedWeight (r : Fin 18) : ℚ := 1 / hessSigma r ^ 2
def hessWeightedStar : Fin 18 → ℚ := ![11394186957/260905000, 7455787251/8740317500, -821561596223/17480635000, -641209/13400, 474217/1250, -116468674641/521810000, -1249351399941/6992254000, -7773578051943/34961270000, -9446524393393/34961270000, -9398549541/65226250, -79519842083/260905000, -41280278313/521810000, -2735955497967/34961270000, -4408901839417/34961270000, -1583940668231/6992254000, -778322100621/17480635000, 7268883763/2185079375, -2272850726/6522625]
def hessWeightedLambda : Fin 12 → ℚ := ![183251/335000, -7242245053/27969016000, -624885093/4370158750, -16478154611/69922540000, 330783369/2087240000, 10656363/2087240000, -1718665939/34961270000, -1149851109/5593803200, 25582068631/69922540000, -19811904963/34961270000, 5120431719/6992254000, 180001359/1043620000]
def hessWeightedMu : Fin 8 → ℚ := ![1770896204211/6992254000, 1522175593521/8740317500, 2019908754321/17480635000, 778425081/20872400, -1552519914371/17480635000, -9398549541/65226250, 0, 0]

theorem hessWeighted_potential : ∀ r : Fin 18, ∑ s : Fin 8, S s r * hessWeightedMu s = hessWeightedStar r := by
  decide +kernel

theorem hessWeighted_optimal : Optimal hessWeightedWeight hessRaw hessWeightedStar :=
  optimal_of_potential _ _ _ hessWeightedLambda hessWeightedMu (by decide +kernel)
    hessWeighted_potential (by decide +kernel)

def wegscheiderRaw : Fin 18 → ℚ := ![-53127/10000, 148/625, 3017/500, 11879/2000, -455807/10000, 68683/2500, 211/10, 267749/10000, 332151/10000, 163683/10000, 184327/5000, 9849/1000, 26937/2500, 31819/2000, 33219/1250, 25067/5000, -699/1000, 26028/625]
def wegscheiderSigma : Fin 18 → ℚ := ![1/8, 1/8, 1/8, 1/8, 1/8, 1/2, 1/2, 1/2, 1/2, 1/2, 1/2, 1/2, 1/2, 1/2, 1/2, 1/8, 1/8, 1/2]

theorem wegscheider_rejected : ¬ Closed (liftQ wegscheiderRaw) :=
  reject wegscheiderRaw 0 (by decide +kernel)

def wegscheiderL2Weight (_ : Fin 18) : ℚ := 1
def wegscheiderL2Star : Fin 18 → ℚ := ![-1252691/230000, 45499/402500, 9482897/1610000, 404387/70000, -455807/10000, 3053501/115000, 34162173/1610000, 4293101/161000, 52231911/1610000, 1911927/115000, 4259079/115000, 570787/57500, 43924/4375, 1107171/70000, 21731537/805000, 8586841/1610000, -35703/80500, 9770849/230000]
def wegscheiderL2Lambda : Fin 12 → ℚ := ![5689/35000, -191173/1610000, 176579/1610000, 3111/4025, -9779/57500, -8939/115000, 12863/17500, 3247/35000, -338501/805000, -515267/1610000, -41133/161000, -38509/46000]
def wegscheiderL2Mu : Fin 8 → ℚ := ![-1041739/35000, -15968979/805000, -9217177/644000, -1965403/460000, 7434409/644000, 1911927/115000, 0, 0]

theorem wegscheiderL2_potential : ∀ r : Fin 18, ∑ s : Fin 8, S s r * wegscheiderL2Mu s = wegscheiderL2Star r := by
  decide +kernel

theorem wegscheiderL2_optimal : Optimal wegscheiderL2Weight wegscheiderRaw wegscheiderL2Star :=
  optimal_of_potential _ _ _ wegscheiderL2Lambda wegscheiderL2Mu (by decide +kernel)
    wegscheiderL2_potential (by decide +kernel)

def wegscheiderWeightedWeight (r : Fin 18) : ℚ := 1 / wegscheiderSigma r ^ 2
def wegscheiderWeightedStar : Fin 18 → ℚ := ![-173385062/32613125, 3667089191/17480635000, 211501576919/34961270000, 3912677/670000, -455807/10000, 13770881509/521810000, 744114453021/34961270000, 185996647897/6992254000, 567075319011/17480635000, 2163788307/130452500, 19378654101/521810000, 5115728281/521810000, 350087973209/34961270000, 277127685873/17480635000, 474140925779/17480635000, 89267304041/17480635000, -5126558091/6992254000, 22152815093/521810000]
def wegscheiderWeightedLambda : Fin 12 → ℚ := ![267152/41875, -6431656021/8740317500, 3050634319/4370158750, 5418288231/1748063500, -141919727/130452500, 23578409/130452500, 26612718787/8740317500, 1960953319/8740317500, -9589554527/4370158750, -13039108256/2185079375, 191178036/87403175, -84428401/26090500]
def wegscheiderWeightedMu : Fin 8 → ℚ := ![-1039303787743/34961270000, -174137498229/8740317500, -49768264057/3496127000, -2202905483/521810000, 81332140877/6992254000, 2163788307/130452500, 0, 0]

theorem wegscheiderWeighted_potential : ∀ r : Fin 18, ∑ s : Fin 8, S s r * wegscheiderWeightedMu s = wegscheiderWeightedStar r := by
  decide +kernel

theorem wegscheiderWeighted_optimal : Optimal wegscheiderWeightedWeight wegscheiderRaw wegscheiderWeightedStar :=
  optimal_of_potential _ _ _ wegscheiderWeightedLambda wegscheiderWeightedMu (by decide +kernel)
    wegscheiderWeighted_potential (by decide +kernel)

#print axioms integer_kernel
#print axioms stoich_orthogonality
#print axioms hess_rejected
#print axioms hessL2_potential
#print axioms hessL2_optimal
#print axioms hessWeighted_potential
#print axioms hessWeighted_optimal
#print axioms wegscheider_rejected
#print axioms wegscheiderL2_potential
#print axioms wegscheiderL2_optimal
#print axioms wegscheiderWeighted_potential
#print axioms wegscheiderWeighted_optimal

end
end FormalChemLab.M3.CertB
