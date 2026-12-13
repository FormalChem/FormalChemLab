module
public import SafetyFilterFoundations
import all SafetyFilterFoundations
import all Batteries.Data.Except

open FormalChemLab.M5
attribute [local semireducible] Rat.add Rat.mul Rat.inv Rat.sub

namespace FormalChemLab.M5.CertA
@[expose] public section
set_option maxHeartbeats 2000000
set_option maxRecDepth 4096

def policy (reserve : Rat) : Policy :=
  ⟨0, 1/50, 20, 100, 2, 5, false, 2, 1/5, reserve, .emergencyShutdown⟩

def normal : State := ⟨.nominal, 0⟩
def policyA := policy (1/2)
def policyB := policy 2

def telemetry (e limit wealth cusum : Rat) (drops : Nat := 0) (stuck : Bool := false) :
    Telemetry := ⟨false, false, ⟨e, limit⟩, drops, drops / (50 : Rat), stuck, wealth, cusum⟩

def requestA (b nom : Rat) : ScalarRequest := ⟨-500/239, b, 579/2, 581/2, nom⟩
def requestB (b : Rat) : ScalarRequest := ⟨-500/239, b, 599/2, 601/2, 300⟩

def safeHold (p : Policy) (s : State) (t : Telemetry) (r : ScalarRequest)
    (u : Rat) (next : State) (trigger : Option Trigger) : Prop :=
  stepRTA p s (case5AInput p s t r) = ⟨next, .applyInput u, trigger⟩ ∧
  satHalfSpace1D r.a (activeBound p s t r) r.lo r.hi r.nom = .ok u ∧
  ∀ H : ThermalHold, InDomain H →
    HoldEvidence H r.a (activeBound p s t r) r.lo r.hi u →
    ∀ x ∈ H.window, H.dx x ≤ H.budget.dx ∧ 0 ≤ 365 - H.temp x

private theorem holdProof {p : Policy} {s : State} {t : Telemetry} {r : ScalarRequest}
    {u : Rat} {next : State} {trigger : Option Trigger}
    (step : stepRTA p s (case5AInput p s t r) = ⟨next, .applyInput u, trigger⟩)
    (sat : satHalfSpace1D r.a (activeBound p s t r) r.lo r.hi r.nom = .ok u) :
    safeHold p s t r u next trigger := by
  refine ⟨step, sat, fun H dom ev x hx => ?_⟩
  have h := single_step_tube_and_barrier_sound sat dom ev x hx
  exact ⟨h.1, h.2.1⟩

def shutdown (p : Policy) (s : State) (i : RTAInput) (cause : Trigger) : Prop :=
  let o := stepRTA p s i
  o.primary = some cause ∧ o.action = .shutdown .emergencyShutdown ∧
  o.next.mode = .fallback ∧ ∀ xs, (runRTA p o.next xs).latched = true

private theorem shutdownProof {p : Policy} {s : State} {i : RTAInput} {cause : Trigger}
    (hard : Hard p i) (reason : primaryTrigger p i = some cause)
    (action : p.fallbackAction = .emergencyShutdown) : shutdown p s i cause := by
  obtain ⟨h, _, a, r, _⟩ := infeasibility_or_breach_implies_fallback s hard
  exact ⟨r.trans reason, by rw [a, action], h, fun xs => (fallback_is_absorbing_latch p h xs).2.1⟩

def faultInput (t : Telemetry) : RTAInput := ⟨t, false, false, 0, 0, false⟩

def P : Lyapunov2 := ⟨1, 2, 20⟩

-- Q = -(J' P + P J + 2 * rate * P) in the scaled concentration coordinates.
def corner (k r minor determinant : Rat) : Bool :=
  let a := -1 - k
  let b := -r
  let c := k
  let d := r - 1 - 500/239
  let rate : Rat := 3/5
  let x := -2 * (P.p*a + P.q*c + rate*P.p)
  let y := -(P.p*b + P.q*d + P.q*a + P.r*c + 2*rate*P.q)
  let z := -2 * (P.q*b + P.r*d + rate*P.r)
  decide (x = minor ∧ x*z-y*y = determinant ∧ 0 < minor ∧ 0 < determinant)

def betting : Betting 5 := ⟨1000000, 1/20, ![1, 2, 4, 8, 12], fun _ => 1/5⟩

structure Ledger where
  components : Fin 5 → Rat
  cusum : Rat

def replay (old new : Ledger) (t : Telemetry) : Bool :=
  let o := t.observation
  decide (|o.residual| < o.tolerance ∧
    (∀ j, betting.update old.components (score (1/10) o) j = new.components j) ∧
    betting.mix new.components = t.wealth ∧
    cusumStep (1/5) old.cusum o.residual = new.cusum ∧ new.cusum = t.cusum)


theorem regimeBLyapunovSylvesterCertified :
    (0 < P.p ∧ 0 < P.det ∧ P.det = 16) ∧
    (corner (113723/1000000) (1706629/1000000) (286277/500000) (40609909713193591/2284840000000000) = true) ∧
    (corner (113723/1000000) (2684287/1000000) (286277/500000) (36361668049386991/57121000000000000) = true) ∧
    (corner (172307/1000000) (1706629/1000000) (227693/500000) (940384352003573311/57121000000000000) = true) ∧
    (corner (172307/1000000) (2684287/1000000) (227693/500000) (79276306219745359/57121000000000000) = true) ∧
    (P.p + 2*P.q + P.r = 5^2 ∧ P.p / P.det = (1/4)^2 ∧ P.r / P.det ≤ (9/8)^2) ∧
    (((18667833/4000000) * (9/8) / (50000/239) : Rat) = (40154508783/1600000000000)) ∧
    ((5 / (3/5) * (56003499/100000000) : Rat) = (18667833/4000000)) ∧
    (((18667833/4000000) / 4 + 3/10 : Rat) = (23467833/16000000)) ∧
    (((18667833/4000000) / 4 : Rat) = (18667833/16000000)) ∧
    ((336 + 2/2 : Rat) ≤ 365) := by
  exact ⟨by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide⟩

def case01_0T := telemetry (2981/1000000) (1/2) (73/100) (0) 0 false
def case01_0Q := requestA (-145366814114101647119/239000000000000000) (290)
def case01_1T := telemetry (129094217/10000000000) (11948171/20000000) (1149/2000) (0) 0 false
def case01_1Q := requestA (-145304901307501647119/239000000000000000) (290)
def case01_2T := telemetry (435305923/10000000000) (72779111/100000000) (19027/40000) (0) 0 false
def case01_2Q := requestA (-145202475156801647119/239000000000000000) (290)
def case01_3T := telemetry (30143247/1000000000) (9023213/10000000) (1017703/2500000) (0) 0 false
def case01_3Q := requestA (-145203765553651647119/239000000000000000) (290)
def case01_4T := telemetry (-6181359/5000000000) (113595899/100000000) (35599/100000) (0) 0 false
def case01_4Q := requestA (-145251872616071647119/239000000000000000) (290)

theorem nominalHoldSafe :
    (safeHold policyA normal case01_0T case01_0Q (290) ⟨.nominal, 1⟩ none) ∧
    (safeHold policyA ⟨.nominal, 1⟩ case01_1T case01_1Q (290) ⟨.nominal, 2⟩ none) ∧
    (safeHold policyA ⟨.nominal, 2⟩ case01_2T case01_2Q (290) ⟨.nominal, 3⟩ none) ∧
    (safeHold policyA ⟨.nominal, 3⟩ case01_3T case01_3Q (290) ⟨.nominal, 4⟩ none) ∧
    (safeHold policyA ⟨.nominal, 4⟩ case01_4T case01_4Q (290) ⟨.nominal, 5⟩ none) := by
  exact ⟨holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    holdProof (by decide) (by decide)⟩

def case02_0T := telemetry (0) (1/2) (73/100) (0) 0 false
def case02_0Q := requestA (-145373394513051647119/239000000000000000) (370)
def case02_1T := telemetry (0) (11948171/20000000) (1149/2000) (0) 0 false
def case02_1Q := requestA (-145284461666611647119/239000000000000000) (370)
def case02_2T := telemetry (0) (72779111/100000000) (19027/40000) (0) 0 false
def case02_2Q := requestA (-145194962538351647119/239000000000000000) (370)
def case02_3T := telemetry (0) (9023213/10000000) (1017703/2500000) (0) 0 false
def case02_3Q := requestA (-145115740137631647119/239000000000000000) (290)
def case02_4T := telemetry (0) (113595899/100000000) (35599/100000) (0) 0 false
def case02_4Q := requestA (-145075830031921647119/239000000000000000) (290)

theorem adversarialFilterClipSafe :
    (safeHold policyA normal case02_0T case02_0Q (581/2) ⟨.filtered, 0⟩ (some .cbfFilterIntervention)) ∧
    (safeHold policyA ⟨.filtered, 0⟩ case02_1T case02_1Q (581/2) ⟨.filtered, 0⟩ (some .cbfFilterIntervention)) ∧
    (safeHold policyA ⟨.filtered, 0⟩ case02_2T case02_2Q (145194962538351647119/500000000000000000) ⟨.filtered, 0⟩ (some .cbfFilterIntervention)) ∧
    (safeHold policyA ⟨.filtered, 0⟩ case02_3T case02_3Q (290) ⟨.filtered, 1⟩ none) ∧
    (safeHold policyA ⟨.filtered, 1⟩ case02_4T case02_4Q (290) ⟨.nominal, 2⟩ none) := by
  exact ⟨holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    holdProof (by decide) (by decide)⟩

def initialLedger : Ledger := ⟨fun _ => 1, 0⟩
def case03_0T := telemetry (2981/1000000) (23467833/16000000) (73/100) (0) 0 false
def case03_0L : Ledger := ⟨![(19/20), (9/10), (4/5), (3/5), (2/5)], (0)⟩
def case03_0Q := requestB (-841865066278649950843/1195000000000000000)
def case03_1T := telemetry (12909/1000000) (23467833/16000000) (1149/2000) (0) 0 false
def case03_1L : Ledger := ⟨![(361/400), (81/100), (16/25), (9/25), (4/25)], (0)⟩
def case03_1Q := requestB (-841852687249749950843/1195000000000000000)
def case03_2T := telemetry (11403/250000) (23467833/16000000) (19027/40000) (0) 0 false
def case03_2L : Ledger := ⟨![(6859/8000), (729/1000), (64/125), (27/125), (8/125)], (0)⟩
def case03_2Q := requestB (-841811780858199950843/1195000000000000000)
def case03_3T := telemetry (18173/500000) (23467833/16000000) (1017703/2500000) (0) 0 false
def case03_3L : Ledger := ⟨![(407253/500000), (6561/10000), (256/625), (81/625), (16/625)], (0)⟩
def case03_3Q := requestB (-841823423946349950843/1195000000000000000)
def case03_4T := telemetry (11093/1000000) (23467833/16000000) (35599/100000) (0) 0 false
def case03_4L : Ledger := ⟨![(38689/50000), (59049/100000), (1024/3125), (243/3125), (32/3125)], (0)⟩
def case03_4Q := requestB (-841855054532799950843/1195000000000000000)
def case03_5T := telemetry (18993/1000000) (23467833/16000000) (394857/1250000) (0) 0 false
def case03_5L : Ledger := ⟨![(735091/1000000), (531441/1000000), (4096/15625), (729/15625), (64/15625)], (0)⟩
def case03_5Q := requestB (-841845306953649950843/1195000000000000000)
def case03_6T := telemetry (22593/1000000) (23467833/16000000) (707989/2500000) (0) 0 false
def case03_6L : Ledger := ⟨![(21823/31250), (59787/125000), (41943/200000), (27993/1000000), (819/500000)], (0)⟩
def case03_6Q := requestB (-841840984543049950843/1195000000000000000)
def case03_7T := telemetry (63451/1000000) (23467833/16000000) (1279107/5000000) (0) 0 false
def case03_7L : Ledger := ⟨![(663419/1000000), (215233/500000), (41943/250000), (3359/200000), (131/200000)], (0)⟩
def case03_7Q := requestB (-841790008985899950843/1195000000000000000)
def case03_8T := telemetry (38283/1000000) (23467833/16000000) (1162223/5000000) (0) 0 false
def case03_8L : Ledger := ⟨![(78781/125000), (387419/1000000), (134217/1000000), (10077/1000000), (131/500000)], (0)⟩
def case03_8Q := requestB (-841821936900299950843/1195000000000000000)
def case03_9T := telemetry (1383/31250) (23467833/16000000) (212187/1000000) (0) 0 false
def case03_9L : Ledger := ⟨![(119747/200000), (348677/1000000), (107373/1000000), (3023/500000), (13/125000)], (0)⟩
def case03_9Q := requestB (-841814883030399950843/1195000000000000000)
def case03_10T := telemetry (58677/500000) (23467833/16000000) (124339/625000) (0) 0 false
def case03_10L : Ledger := ⟨![(1441/2500), (322663/1000000), (91351/1000000), (4241/1000000), (57/1000000)], (0)⟩
def case03_10Q := requestB (-841723241802499950843/1195000000000000000)
def case03_11T := telemetry (80309/500000) (23467833/16000000) (985551/5000000) (0) 0 false
def case03_11L : Ledger := ⟨![(71643/125000), (159509/500000), (89287/1000000), (4049/1000000), (53/1000000)], (0)⟩
def case03_11Q := requestB (-841668850278099950843/1195000000000000000)
def case03_12T := telemetry (114569/1000000) (23467833/16000000) (18451/100000) (0) 0 false
def case03_12L : Ledger := ⟨![(137649/250000), (293917/1000000), (18809/250000), (1387/500000), (27/1000000)], (0)⟩
def case03_12Q := requestB (-841728227163249950843/1195000000000000000)
def case03_13T := telemetry (43231/200000) (23467833/16000000) (194739/1000000) (3231/200000) 0 false
def case03_13L : Ledger := ⟨![(569859/1000000), (314483/1000000), (17153/200000), (71/20000), (19/500000)], (3231/200000)⟩
def case03_13Q := requestB (-841599370408849950843/1195000000000000000)
def case03_14T := telemetry (3019/20000) (23467833/16000000) (95371/500000) (0) 0 false
def case03_14L : Ledger := ⟨![(562609/1000000), (306481/1000000), (407/5000), (797/250000), (1/31250)], (0)⟩
def case03_14Q := requestB (-841683993951449950843/1195000000000000000)
def case03_15T := telemetry (102697/500000) (23467833/16000000) (124389/625000) (2697/500000) 0 false
def case03_15L : Ledger := ⟨![(577863/1000000), (3231/10000), (22557/250000), (3879/1000000), (21/500000)], (2697/500000)⟩
def case03_15Q := requestB (-841615547542099950843/1195000000000000000)
def case03_16T := telemetry (8419/40000) (23467833/16000000) (1044949/5000000) (15869/1000000) 0 false
def case03_16L : Ledger := ⟨![(595679/1000000), (343023/1000000), (20271/200000), (967/200000), (57/1000000)], (15869/1000000)⟩
def case03_16Q := requestB (-841610426811749950843/1195000000000000000)
def case03_17T := telemetry (62029/250000) (23467833/16000000) (45829/200000) (12797/200000) 0 false
def case03_17L : Ledger := ⟨![(630449/1000000), (95767/250000), (6251/50000), (1773/250000), (3/31250)], (12797/200000)⟩
def case03_17Q := requestB (-841563462953249950843/1195000000000000000)
def case03_18T := telemetry (68847/250000) (23467833/16000000) (259763/1000000) (139373/1000000) 0 false
def case03_18L : Ledger := ⟨![(679829/1000000), (110769/250000), (164189/1000000), (2307/200000), (93/500000)], (139373/1000000)⟩
def case03_18Q := requestB (-841529890635199950843/1195000000000000000)
def case03_19T := telemetry (14077/50000) (23467833/16000000) (186343/625000) (220913/1000000) 0 false
def case03_19L : Ledger := ⟨![(736137/1000000), (516473/1000000), (109293/500000), (9589/500000), (37/100000)], (220913/1000000)⟩
def case03_19Q := requestB (-841523871563599950843/1195000000000000000)
def case03_20T := telemetry (176251/500000) (23467833/16000000) (1868209/5000000) (74683/200000) 0 false
def case03_20L : Ledger := ⟨![(835329/1000000), (32783/50000), (336401/1000000), (39851/1000000), (121/125000)], (74683/200000)⟩
def case03_20Q := requestB (-841433305477199950843/1195000000000000000)
def case03_21T := telemetry (73733/200000) (23467833/16000000) (242851/500000) (1694/3125) 0 false
def case03_21L : Ledger := ⟨![(478883/500000), (105983/125000), (533631/1000000), (86579/1000000), (267/100000)], (1694/3125)⟩
def case03_21Q := requestB (-841414441936149950843/1195000000000000000)
def case03_22T := telemetry (199549/500000) (23467833/16000000) (3359273/5000000) (370589/500000) 0 false
def case03_22L : Ledger := ⟨![(44779/40000), (1134171/1000000), (35761/40000), (203523/1000000), (8079/1000000)], (370589/500000)⟩
def case03_22Q := requestB (-841376890471249950843/1195000000000000000)
def case03_23T := telemetry (446989/1000000) (23467833/16000000) (5130801/5000000) (988167/1000000) 0 false
def case03_23L : Ledger := ⟨![(673857/500000), (798321/500000), (1623123/1000000), (267739/500000), (6961/250000)], (988167/1000000)⟩
def case03_23Q := requestB (-841316159316499950843/1195000000000000000)
def case03_24T := telemetry (6151/12500) (23467833/16000000) (1767639/1000000) (1280247/1000000) 0 false
def case03_24L : Ledger := ⟨![(33339/20000), (2353043/1000000), (632203/200000), (775099/500000), (106989/1000000)], (1280247/1000000)⟩
def case03_24Q := requestB (-841258976618649950843/1195000000000000000)
def case03_25T := telemetry (244731/500000) (23467833/16000000) (4130471/1250000) (1569709/1000000) 0 false
def case03_25L : Ledger := ⟨![(2058611/1000000), (345877/100000), (245273/40000), (1116009/250000), (204321/500000)], (1569709/1000000)⟩
def case03_25Q := requestB (-841265832010999950843/1195000000000000000)
def case03_26T := telemetry (61139/100000) (23467833/16000000) (40549023/5000000) (1981099/1000000) 0 false
def case03_26L : Ledger := ⟨![(1362973/500000), (2850607/500000), (14082787/1000000), (16040811/1000000), (399653/200000)], (1981099/1000000)⟩
def case03_26Q := requestB (-841104498406999950843/1195000000000000000)
def case03_27T := telemetry (671537/1000000) (23467833/16000000) (24513141/1000000) (613159/250000) 0 false
def case03_27L : Ledger := ⟨![(932393/250000), (2474827/250000), (6964507/200000), (63287479/1000000), (10826811/1000000)], (613159/250000)⟩
def case03_27Q := requestB (-841025924755049950843/1195000000000000000)
def case03_28T := telemetry (67733/100000) (23467833/16000000) (105034847/1250000) (1464983/500000) 0 false
def case03_28L : Ledger := ⟨![(5118517/1000000), (1727259/100000), (4334807/50000), (62960163/250000), (59211489/1000000)], (1464983/500000)⟩
def case03_28Q := requestB (-841022111665399950843/1195000000000000000)
def case03_29T := telemetry (18123/25000) (23467833/16000000) (843667251/2500000) (1727443/500000) 0 false
def case03_29L : Ledger := ⟨![(7202951/1000000), (15670283/500000), (113959327/500000), (1072305559/1000000), (87141693/250000)], (1727443/500000)⟩
def case03_29Q := requestB (-840960757676649950843/1195000000000000000)
def case03_30T := telemetry (778333/1000000) (23467833/16000000) (7820950783/5000000) (4033219/1000000) 0 false
def case03_30L : Ledger := ⟨![(5208867/500000), (59316079/1000000), (634812479/1000000), (612623979/125000), (2215412659/1000000)], (4033219/1000000)⟩
def case03_31T := telemetry (84099/100000) (23467833/16000000) (41514732067/5000000) (4674209/1000000) 0 false
def case03_31L : Ledger := ⟨![(7772457/500000), (117701949/1000000), (1884526891/1000000), (24197525313/1000000), (15299433/1000)], (4674209/1000000)⟩
def case03_32T := telemetry (416237/500000) (23467833/16000000) (28572345971/625000) (5306683/1000000) 0 false
def case03_32L : Ledger := ⟨![(11549311/500000), (116045647/500000), (5547504421/1000000), (118263565919/1000000), (13064063439/125000)], (5306683/1000000)⟩
def case03_33T := telemetry (115077/125000) (23467833/16000000) (363031069777/1250000) (6027299/1000000) 0 false
def case03_33L : Ledger := ⟨![(7162507/200000), (487586073/1000000), (17761305247/1000000), (639019397587/1000000), (397410088833/500000)], (6027299/1000000)⟩
def case03_34T := telemetry (58407/62500) (23467833/16000000) (9705100914859/5000000) (6761811/1000000) 0 false
def case03_34L : Ledger := ⟨![(55888539/1000000), (206850779/200000), (5758825929/100000), (3504821862713/1000000), (3070800325211/500000)], (6761811/1000000)⟩
def case03_35T := telemetry (1051631/1000000) (23467833/16000000) (9450782486707/625000) (3806721/500000) 0 false
def case03_35L : Ledger := ⟨![(23002021/250000), (2371085443/1000000), (206460411839/1000000), (21625542351163/1000000), (53771794037127/1000000)], (3806721/500000)⟩
def case03_36T := telemetry (210307/200000) (23467833/16000000) (9451765444057/78125) (8464977/1000000) 0 false
def case03_36L : Ledger := ⟨![(75732221/500000), (2717757073/500000), (370062940311/500000), (133422327930909/1000000), (470744947629529/1000000)], (8464977/1000000)⟩
def case03_37T := telemetry (1124143/1000000) (23467833/16000000) (1325983402205919/1250000) (29341/3125) 0 false
def case03_37L : Ledger := ⟨![(128694259/500000), (3259495631/250000), (2810503567941/1000000), (879875378609721/1000000), (1105308607818743/250000)], (29341/3125)⟩
def case03_38T := telemetry (60567/50000) (23467833/16000000) (25586030666188231/2500000) (520023/50000) 0 false
def case03_38L : Ledger := ⟨![(453809993/1000000), (32937392103/1000000), (5694823542603/500000), (3125782758674757/500000), (22454536388369823/500000)], (520023/50000)⟩
def case03_39T := telemetry (1349673/1000000) (23467833/16000000) (280121707513526469/2500000) (11550133/1000000) 0 false
def case03_39L : Ledger := ⟨![(423029447/500000), (17975201093/200000), (12692008904047/250000), (24739848060912179/500000), (510712860147548033/1000000)], (11550133/1000000)⟩

theorem regimeBFoulingRampFallback :
    (0 < P.p ∧ 0 < P.det ∧ P.det = 16) ∧
    (replay initialLedger case03_0L case03_0T = true) ∧
    (safeHold policyB normal case03_0T case03_0Q (300) ⟨.nominal, 1⟩ none) ∧
    (replay case03_0L case03_1L case03_1T = true) ∧
    (safeHold policyB ⟨.nominal, 1⟩ case03_1T case03_1Q (300) ⟨.nominal, 2⟩ none) ∧
    (replay case03_1L case03_2L case03_2T = true) ∧
    (safeHold policyB ⟨.nominal, 2⟩ case03_2T case03_2Q (300) ⟨.nominal, 3⟩ none) ∧
    (replay case03_2L case03_3L case03_3T = true) ∧
    (safeHold policyB ⟨.nominal, 3⟩ case03_3T case03_3Q (300) ⟨.nominal, 4⟩ none) ∧
    (replay case03_3L case03_4L case03_4T = true) ∧
    (safeHold policyB ⟨.nominal, 4⟩ case03_4T case03_4Q (300) ⟨.nominal, 5⟩ none) ∧
    (replay case03_4L case03_5L case03_5T = true) ∧
    (safeHold policyB ⟨.nominal, 5⟩ case03_5T case03_5Q (300) ⟨.nominal, 6⟩ none) ∧
    (replay case03_5L case03_6L case03_6T = true) ∧
    (safeHold policyB ⟨.nominal, 6⟩ case03_6T case03_6Q (300) ⟨.nominal, 7⟩ none) ∧
    (replay case03_6L case03_7L case03_7T = true) ∧
    (safeHold policyB ⟨.nominal, 7⟩ case03_7T case03_7Q (300) ⟨.nominal, 8⟩ none) ∧
    (replay case03_7L case03_8L case03_8T = true) ∧
    (safeHold policyB ⟨.nominal, 8⟩ case03_8T case03_8Q (300) ⟨.nominal, 9⟩ none) ∧
    (replay case03_8L case03_9L case03_9T = true) ∧
    (safeHold policyB ⟨.nominal, 9⟩ case03_9T case03_9Q (300) ⟨.nominal, 10⟩ none) ∧
    (replay case03_9L case03_10L case03_10T = true) ∧
    (safeHold policyB ⟨.nominal, 10⟩ case03_10T case03_10Q (300) ⟨.nominal, 11⟩ none) ∧
    (replay case03_10L case03_11L case03_11T = true) ∧
    (safeHold policyB ⟨.nominal, 11⟩ case03_11T case03_11Q (300) ⟨.nominal, 12⟩ none) ∧
    (replay case03_11L case03_12L case03_12T = true) ∧
    (safeHold policyB ⟨.nominal, 12⟩ case03_12T case03_12Q (300) ⟨.nominal, 13⟩ none) ∧
    (replay case03_12L case03_13L case03_13T = true) ∧
    (safeHold policyB ⟨.nominal, 13⟩ case03_13T case03_13Q (300) ⟨.nominal, 14⟩ none) ∧
    (replay case03_13L case03_14L case03_14T = true) ∧
    (safeHold policyB ⟨.nominal, 14⟩ case03_14T case03_14Q (300) ⟨.nominal, 15⟩ none) ∧
    (replay case03_14L case03_15L case03_15T = true) ∧
    (safeHold policyB ⟨.nominal, 15⟩ case03_15T case03_15Q (300) ⟨.nominal, 16⟩ none) ∧
    (replay case03_15L case03_16L case03_16T = true) ∧
    (safeHold policyB ⟨.nominal, 16⟩ case03_16T case03_16Q (300) ⟨.nominal, 17⟩ none) ∧
    (replay case03_16L case03_17L case03_17T = true) ∧
    (safeHold policyB ⟨.nominal, 17⟩ case03_17T case03_17Q (300) ⟨.nominal, 18⟩ none) ∧
    (replay case03_17L case03_18L case03_18T = true) ∧
    (safeHold policyB ⟨.nominal, 18⟩ case03_18T case03_18Q (300) ⟨.nominal, 19⟩ none) ∧
    (replay case03_18L case03_19L case03_19T = true) ∧
    (safeHold policyB ⟨.nominal, 19⟩ case03_19T case03_19Q (300) ⟨.nominal, 20⟩ none) ∧
    (replay case03_19L case03_20L case03_20T = true) ∧
    (safeHold policyB ⟨.nominal, 20⟩ case03_20T case03_20Q (300) ⟨.nominal, 21⟩ none) ∧
    (replay case03_20L case03_21L case03_21T = true) ∧
    (safeHold policyB ⟨.nominal, 21⟩ case03_21T case03_21Q (300) ⟨.nominal, 22⟩ none) ∧
    (replay case03_21L case03_22L case03_22T = true) ∧
    (safeHold policyB ⟨.nominal, 22⟩ case03_22T case03_22Q (300) ⟨.nominal, 23⟩ none) ∧
    (replay case03_22L case03_23L case03_23T = true) ∧
    (safeHold policyB ⟨.nominal, 23⟩ case03_23T case03_23Q (300) ⟨.nominal, 24⟩ none) ∧
    (replay case03_23L case03_24L case03_24T = true) ∧
    (safeHold policyB ⟨.nominal, 24⟩ case03_24T case03_24Q (300) ⟨.nominal, 25⟩ none) ∧
    (replay case03_24L case03_25L case03_25T = true) ∧
    (safeHold policyB ⟨.nominal, 25⟩ case03_25T case03_25Q (300) ⟨.nominal, 26⟩ none) ∧
    (replay case03_25L case03_26L case03_26T = true) ∧
    (safeHold policyB ⟨.nominal, 26⟩ case03_26T case03_26Q (300) ⟨.nominal, 27⟩ none) ∧
    (replay case03_26L case03_27L case03_27T = true) ∧
    (safeHold policyB ⟨.nominal, 27⟩ case03_27T case03_27Q (300) ⟨.degraded, 0⟩ (some .layer2DriftWarning)) ∧
    (20 ≤ case03_27T.wealth ∧ case03_27T.wealth < 100 ∧ activeBound policyB ⟨.nominal, 27⟩ case03_27T case03_27Q = case03_27Q.robust + 2) ∧
    (replay case03_27L case03_28L case03_28T = true) ∧
    (safeHold policyB ⟨.degraded, 0⟩ case03_28T case03_28Q (300) ⟨.degraded, 0⟩ (some .layer2DriftWarning)) ∧
    (20 ≤ case03_28T.wealth ∧ case03_28T.wealth < 100 ∧ activeBound policyB ⟨.degraded, 0⟩ case03_28T case03_28Q = case03_28Q.robust + 2) ∧
    (replay case03_28L case03_29L case03_29T = true) ∧
    (shutdown policyB ⟨.degraded, 0⟩ (case5AInput policyB ⟨.degraded, 0⟩ case03_29T case03_29Q) .layer2BettingAlarm) ∧
    (100 ≤ case03_29T.wealth ∧ 2 ≤ case03_29T.cusum ∧ case03_29T.cusum < 5) ∧
    (replay case03_29L case03_30L case03_30T = true) ∧
    (replay case03_30L case03_31L case03_31T = true) ∧
    (replay case03_31L case03_32L case03_32T = true) ∧
    (replay case03_32L case03_33L case03_33T = true) ∧
    (replay case03_33L case03_34L case03_34T = true) ∧
    (replay case03_34L case03_35L case03_35T = true) ∧
    (replay case03_35L case03_36L case03_36T = true) ∧
    (replay case03_36L case03_37L case03_37T = true) ∧
    (replay case03_37L case03_38L case03_38T = true) ∧
    (replay case03_38L case03_39L case03_39T = true) := by
  exact ⟨regimeBLyapunovSylvesterCertified.1,
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    by decide,
    holdProof (by decide) (by decide),
    by decide,
    by decide,
    shutdownProof (by decide) (by decide) rfl,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide,
    by decide⟩

def case04_0T := telemetry (0) (1/2) (73/100) (0) 0 false
def case04_0Q := requestA (-145373394513051647119/239000000000000000) (290)
def case04_1T := telemetry (0) (11948171/20000000) (1149/2000) (0) 0 false
def case04_1Q := requestA (-145333452390901647119/239000000000000000) (290)
def case04_2T := telemetry (2443610989/2500000000) (72779111/100000000) (98087/40000) (1943610989/2500000000) 0 false

theorem kineticsShiftLayer1Fallback :
    (safeHold policyA normal case04_0T case04_0Q (290) ⟨.nominal, 1⟩ none) ∧
    (safeHold policyA ⟨.nominal, 1⟩ case04_1T case04_1Q (290) ⟨.nominal, 2⟩ none) ∧
    (shutdown policyA ⟨.nominal, 2⟩ (faultInput case04_2T) .layer1DiscrepancyBreach) ∧
    ((∀ truth : ℝ, ¬ (|truth - (3553046114077/10000000000)| ≤ (42779111/100000000) ∧ |(3562820558033/10000000000) - truth| ≤ 3/10))) := by
  exact ⟨holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    shutdownProof (by decide) (by decide) rfl,
    fun truth => layer1_discrepancy_breach_refutes_model (by norm_num) truth⟩

def case05a_0T := telemetry (0) (1/2) (73/100) (0) 0 false
def case05a_0Q := requestA (-145373394513051647119/239000000000000000) (290)
def case05a_1T := telemetry (0) (11948171/20000000) (1149/2000) (0) 0 false
def case05a_1Q := requestA (-145333452390901647119/239000000000000000) (290)
def case05a_2T := telemetry (0) (0) (1149/2000) (0) 1 false

theorem dropoutFaultFallback :
    (safeHold policyA normal case05a_0T case05a_0Q (290) ⟨.nominal, 1⟩ none) ∧
    (safeHold policyA ⟨.nominal, 1⟩ case05a_1T case05a_1Q (290) ⟨.nominal, 2⟩ none) ∧
    (shutdown policyA ⟨.nominal, 2⟩ (faultInput case05a_2T) .dropoutOrStalenessExceeded) := by
  exact ⟨holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    shutdownProof (by decide) (by decide) rfl⟩

def case05b_0T := telemetry (0) (1/2) (73/100) (0) 0 false
def case05b_0Q := requestA (-145373394513051647119/239000000000000000) (290)
def case05b_1T := telemetry (-1537935783/10000000000) (11948171/20000000) (4554193/5000000) (0) 0 false
def case05b_1Q := requestA (-145671575475561647119/239000000000000000) (290)
def case05b_2T := telemetry (-3046114077/10000000000) (72779111/100000000) (10663401/5000000) (1046114077/10000000000) 0 true

theorem stuckSensorFaultFallback :
    (safeHold policyA normal case05b_0T case05b_0Q (290) ⟨.nominal, 1⟩ none) ∧
    (safeHold policyA ⟨.nominal, 1⟩ case05b_1T case05b_1Q (290) ⟨.nominal, 2⟩ none) ∧
    (shutdown policyA ⟨.nominal, 2⟩ (faultInput case05b_2T) .stuckSensorFault) ∧
    (((355) : Rat) = (355) ∧ ((355) : Rat) = (355) ∧ case05b_2T.stuck = true) := by
  exact ⟨holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    shutdownProof (by decide) (by decide) rfl,
    by decide⟩

def case05c_0T := telemetry (0) (1/2) (73/100) (0) 0 false
def case05c_0Q := requestA (-145373394513051647119/239000000000000000) (290)
def case05c_1T := telemetry (0) (11948171/20000000) (1149/2000) (0) 0 false
def case05c_1Q := requestA (-145333452390901647119/239000000000000000) (290)
def case05c_2T := telemetry (1) (72779111/100000000) (98087/40000) (4/5) 0 false

theorem biasFaultFallback :
    (safeHold policyA normal case05c_0T case05c_0Q (290) ⟨.nominal, 1⟩ none) ∧
    (safeHold policyA ⟨.nominal, 1⟩ case05c_1T case05c_1Q (290) ⟨.nominal, 2⟩ none) ∧
    (shutdown policyA ⟨.nominal, 2⟩ (faultInput case05c_2T) .layer1DiscrepancyBreach) ∧
    ((∀ truth : ℝ, ¬ (|truth - (3553046114077/10000000000)| ≤ (42779111/100000000) ∧ |(3563046114077/10000000000) - truth| ≤ 3/10))) := by
  exact ⟨holdProof (by decide) (by decide),
    holdProof (by decide) (by decide),
    shutdownProof (by decide) (by decide) rfl,
    fun truth => layer1_discrepancy_breach_refutes_model (by norm_num) truth⟩

def case06_0T := telemetry (0) (1/2) (73/100) (0) 0 false
def case06_0Q := requestA (-723850834515535404779/1195000000000000000) (290)
def case06_1T := telemetry (0) (11948171/20000000) (1149/2000) (0) 0 false
def case06_1Q := requestA (-723651123904785404779/1195000000000000000) (290)
def delayDeficit : Rat := (413707511358139/5000000000000000)
def delayPhi : Rat := phiMax ![case06_1Q.a] ![case06_1Q.lo] ![case06_1Q.hi]
def delayMargin : Rat := (624944749/50000000)*(72759111/100000000) + 500/239/2 + (44778843/25000000) + (127180493/100000000)

theorem delayFarkasInfeasibleFallback :
    (safeHold policyA normal case06_0T case06_0Q (723850834515535404779/2500000000000000000) ⟨.filtered, 0⟩ (some .cbfFilterIntervention)) ∧
    (shutdown policyA ⟨.filtered, 0⟩ (case5AInput policyA ⟨.filtered, 0⟩ case06_1T case06_1Q) .filterBoxInfeasible) ∧
    (((1224142387/100000000) - ((624944749/50000000)*(11946171/20000000) + 500/239/2 + (44778843/50000000) + (127180493/100000000)) : Rat) = (373394513051647119/239000000000000000) ∧ (0 : Rat) < (373394513051647119/239000000000000000) ∧ case06_0Q.robust = case06_0Q.a * (290) - (1224142387/100000000) + delayMargin) ∧
    ((∀ t : ℝ, 0 ≤ t → t ≤ 1/25 → t ∈ Set.Icc (0 : ℝ) (1/50) ∨ t ∈ Set.Icc (1/50 : ℝ) (1/50 + 1/50))) ∧
    ((290 : Rat) ∈ Set.Icc (579/2) (581/2) ∧ (1/50 + 1/50 : Rat) = 1/25) ∧
    (delayPhi = (-144750/239) ∧ case06_1Q.robust - delayPhi = delayDeficit ∧ 0 < delayDeficit) ∧
    ((¬ ∃ u : Fin 1 → Rat, (∀ j, ![case06_1Q.lo] j ≤ u j ∧ u j ≤ ![case06_1Q.hi] j) ∧ case06_1Q.robust ≤ dot ![case06_1Q.a] u)) := by
  exact ⟨holdProof (by decide) (by decide),
    shutdownProof (by decide) (by decide) rfl,
    by decide,
    by intro t h h'; rcases le_total t (1/50) with h₁ | h₁; exact Or.inl ⟨h, h₁⟩; exact Or.inr ⟨h₁, by linarith⟩,
    by norm_num,
    by decide,
    (satHalfSpace_infeasible_iff (by decide)).mp (by decide)⟩

def a : Fin 2 → Rat := ![(-500/239), (-7/50)]
def nom : Fin 2 → Rat := ![(340), (120)]
def u : Fin 2 → Rat := ![(1579377253166087611183/5000000000000000000), (80)]
def weights : Fin 2 → Rat := ![(1), (1/25)]
def ml : Fin 2 → Rat := ![(0), (1801855453135426490841/125000000000000000000000)]
def mh : Fin 2 → Rat := ![(0), (0)]
def lo : Fin 2 → Rat := ![(290), (80)]
def hi : Fin 2 → Rat := ![(340), (120)]
def rhs : Rat := (-1606145253166087611183/2390000000000000000)
def multiplier : Rat := (28828836493305060927263/2500000000000000000000)

theorem twoInputWeightedKktCertified :
    checkWeightedBoxQPKKT a lo hi weights nom u ml mh rhs multiplier = true ∧
    ((∀ i, lo i ≤ u i ∧ u i ≤ hi i) ∧ rhs ≤ dot a u) ∧
    ∀ v : Fin 2 → Rat, (∀ i, lo i ≤ v i ∧ v i ≤ hi i) → rhs ≤ dot a v →
      cost weights nom u ≤ cost weights nom v ∧ (v ≠ u → cost weights nom u < cost weights nom v) := by
  have check : checkWeightedBoxQPKKT a lo hi weights nom u ml mh rhs multiplier = true := by decide
  exact ⟨check, boxQP_kkt_optimality_sound check⟩

end
end FormalChemLab.M5.CertA

#print axioms FormalChemLab.M5.CertA.regimeBLyapunovSylvesterCertified
#print axioms FormalChemLab.M5.CertA.nominalHoldSafe
#print axioms FormalChemLab.M5.CertA.adversarialFilterClipSafe
#print axioms FormalChemLab.M5.CertA.regimeBFoulingRampFallback
#print axioms FormalChemLab.M5.CertA.kineticsShiftLayer1Fallback
#print axioms FormalChemLab.M5.CertA.dropoutFaultFallback
#print axioms FormalChemLab.M5.CertA.stuckSensorFaultFallback
#print axioms FormalChemLab.M5.CertA.biasFaultFallback
#print axioms FormalChemLab.M5.CertA.delayFarkasInfeasibleFallback
#print axioms FormalChemLab.M5.CertA.twoInputWeightedKktCertified
