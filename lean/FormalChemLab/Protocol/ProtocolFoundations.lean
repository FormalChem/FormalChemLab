/-
Copyright (c) 2026 FormalChemLab contributors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: FormalChemLab contributors
-/
module

import Mathlib.Tactic.Linarith
public import FormalChemLab.Uncertainty.CertFoundations
public import FormalChemLab.Guardrails.GuardrailFoundations

/-! Protocol validation and execution invariants. -/

namespace FormalChemLab.M4

@[expose] public section

/-! ## Projected certificate domains -/

abbrev RatInterval2 := M1.RatInterval

scoped instance : DecidableEq M1.RatInterval := fun ⟨l, h, _⟩ ⟨l', h', _⟩ =>
  if e : l = l' ∧ h = h' then isTrue (by rcases e with ⟨rfl, rfl⟩; rfl)
  else isFalse (by intro he; cases he; exact e ⟨rfl, rfl⟩)

scoped instance : Repr M1.RatInterval where
  reprPrec i p := reprPrec (i.lo, i.hi) p

structure RatBox2 where
  cA : RatInterval2
  tempK : RatInterval2
  deriving DecidableEq, Repr

def intervalMem (i : RatInterval2) (x : ℝ) : Prop :=
  (i.lo : ℝ) ≤ x ∧ x ≤ (i.hi : ℝ)

def boxMem (b : RatBox2) (cA T : ℝ) : Prop :=
  intervalMem b.cA cA ∧ intervalMem b.tempK T

def boxContains (outer inner : RatBox2) : Bool :=
  decide (outer.cA.lo ≤ inner.cA.lo ∧ inner.cA.hi ≤ outer.cA.hi ∧
    outer.tempK.lo ≤ inner.tempK.lo ∧ inner.tempK.hi ≤ outer.tempK.hi)

theorem boxContains_sound {outer inner : RatBox2} (h : boxContains outer inner = true) :
    ∀ cA T, boxMem inner cA T → boxMem outer cA T := by
  simp only [boxContains, decide_eq_true_eq] at h
  obtain ⟨a, b, c, d⟩ := h
  rintro x y ⟨⟨xl, xh⟩, yl, yh⟩
  exact ⟨⟨le_trans (by exact_mod_cast a) xl, xh.trans (by exact_mod_cast b)⟩,
    le_trans (by exact_mod_cast c) yl, yh.trans (by exact_mod_cast d)⟩

theorem phase_chain_box_sound {bNext bExit : RatBox2} (h : boxContains bNext bExit = true) :
    ∀ cA T, boxMem bExit cA T → boxMem bNext cA T :=
  boxContains_sound h

def RobustResidual (lx lu dX dU resRef : Rat) : Prop :=
  ∀ res dx du : ℝ, |res - resRef| ≤ lx * dx + lu * du → dx ≤ dX → du ≤ dU → 0 ≤ res

theorem box_residual_domain_sound {certDom2D holdEntry holdExit : RatBox2}
    {certDomTc : RatInterval2} {certUMin certUMax tSafe lx lu dX dU resRef nomLoss delta : Rat}
    (he : boxContains certDom2D holdEntry = true) (hx : boxContains certDom2D holdExit = true)
    (hl : certDomTc.lo ≤ certUMin) (hu : certUMax ≤ certDomTc.hi)
    (ht : holdExit.tempK.hi ≤ tSafe) (hlx : 0 ≤ lx) (hlu : 0 ≤ lu)
    (hm : lx * dX + lu * dU ≤ resRef)
    (hh : 0 ≤ resRef - (lx * dX + lu * dU) - nomLoss - delta) :
    (∀ cA T, boxMem holdEntry cA T → boxMem certDom2D cA T) ∧
    (∀ cA T, boxMem holdExit cA T → boxMem certDom2D cA T ∧ T ≤ (tSafe : ℝ)) ∧
    (∀ tc : ℝ, certUMin ≤ tc → tc ≤ certUMax → intervalMem certDomTc tc) ∧
    RobustResidual lx lu dX dU resRef ∧
    0 ≤ (resRef : ℝ) - (lx * (dX : ℝ) + lu * (dU : ℝ)) - nomLoss - delta := by
  refine ⟨boxContains_sound he, fun x y h => ⟨boxContains_sound hx x y h,
    h.2.2.trans (by exact_mod_cast ht)⟩, fun _ a b =>
    ⟨le_trans (by exact_mod_cast hl) a, b.trans (by exact_mod_cast hu)⟩, ?_, by exact_mod_cast hh⟩
  intro res dx du hr a b
  exact M1.robust_cbf_budget_nonneg (by exact_mod_cast hlx) (by exact_mod_cast hlu)
    hr a b (by exact_mod_cast hm)

/-! ## Thermal and sampled-data budgets -/

def checkStoessel (tProc hCoeff cAMax xAccum deltaTAd mtsr mtt tD24 : Rat) : Bool :=
  decide (deltaTAd = hCoeff * cAMax ∧ mtsr = tProc + deltaTAd * xAccum ∧
    0 ≤ xAccum ∧ xAccum ≤ 1 ∧ mtsr < mtt ∧ mtsr < tD24)

theorem stoessel_criticality_sound {tProc hCoeff cAMax xAccum deltaTAd mtsr mtt tD24 : Rat}
    (h : checkStoessel tProc hCoeff cAMax xAccum deltaTAd mtsr mtt tD24 = true) :
    (tProc : ℝ) + (hCoeff : ℝ) * (cAMax : ℝ) * (xAccum : ℝ) < min (mtt : ℝ) (tD24 : ℝ) := by
  simp only [checkStoessel, decide_eq_true_eq] at h
  obtain ⟨rfl, rfl, _, _, a, b⟩ := h
  exact lt_min (by exact_mod_cast a) (by exact_mod_cast b)

theorem checkStoessel_reject_sound {tProc hCoeff cAMax xAccum deltaTAd mtsr mtt tD24 : Rat}
    (h : mtt ≤ tProc + hCoeff * cAMax * xAccum ∨ tD24 ≤ tProc + hCoeff * cAMax * xAccum) :
    checkStoessel tProc hCoeff cAMax xAccum deltaTAd mtsr mtt tD24 = false := by
  simp only [checkStoessel, decide_eq_false_iff_not]
  rintro ⟨rfl, rfl, _, _, a, b⟩
  exact h.elim a.not_ge b.not_ge

/-- Keep reduction within the addition, multiplication and inverse transparency settings. -/
def ratDiff (x y : Rat) : Rat := x + -y

def checkAGMargin (uMin certUMin tc certUMax uMax tau delay maxDropouts maxAge gamma
    d0 sensor dX dU lx lu resRef nomLoss delta : Rat) (dwellTimes : List Rat) (minDwell : Rat) :
    Bool :=
  decide (uMin ≤ certUMin ∧ certUMin ≤ tc ∧ tc ≤ certUMax ∧ certUMax ≤ uMax ∧
    0 < tau ∧ 0 ≤ delay ∧ delay ≤ tau ∧ 0 ≤ maxDropouts ∧ maxDropouts.den = 1 ∧
    maxAge = (maxDropouts + 1) * tau ∧ 0 < gamma ∧ gamma * tau ≤ 1 ∧
    0 ≤ d0 ∧ 0 ≤ sensor ∧ 0 ≤ dX ∧ 0 ≤ dU ∧ 0 ≤ lx ∧ 0 ≤ lu ∧ 0 ≤ nomLoss ∧ 0 ≤ delta ∧
    lx * dX + lu * dU ≤ resRef ∧
      0 ≤ ratDiff (ratDiff (ratDiff resRef (lx * dX + lu * dU)) nomLoss) delta ∧
    tau ≤ minDwell ∧ dwellTimes ≠ [] ∧ ∀ dt ∈ dwellTimes, minDwell ≤ dt)

theorem ag_handoff_margin_sound {uMin certUMin tc certUMax uMax tau delay maxDropouts maxAge
    gamma d0 sensor dX dU lx lu resRef nomLoss delta : Rat} {dwellTimes : List Rat} {minDwell : Rat}
    (h : checkAGMargin uMin certUMin tc certUMax uMax tau delay maxDropouts maxAge gamma
      d0 sensor dX dU lx lu resRef nomLoss delta dwellTimes minDwell = true) :
    (∀ dt ∈ dwellTimes, (0 : ℝ) < (dt : ℝ)) ∧
    uMin ≤ certUMin ∧ certUMin ≤ tc ∧ tc ≤ certUMax ∧ certUMax ≤ uMax ∧
    0 < tau ∧ 0 ≤ delay ∧ delay ≤ tau ∧ maxAge = (maxDropouts + 1) * tau ∧
    0 < gamma ∧ gamma * tau ≤ 1 ∧ RobustResidual lx lu dX dU resRef ∧
    0 ≤ (resRef : ℝ) - (lx * (dX : ℝ) + lu * (dU : ℝ)) - nomLoss - delta := by
  simp only [checkAGMargin, decide_eq_true_eq] at h
  obtain ⟨a,b,c,d,t,e,f,_,_,age,g,gt,_,_,_,_,hlx,hlu,_,_,hm,hh,hd,_,hs⟩ := h
  simp only [ratDiff, ← sub_eq_add_neg] at hh
  refine ⟨?_, a,b,c,d,t,e,f,age,g,gt,?_, by exact_mod_cast hh⟩
  · intro dt hdt
    exact_mod_cast t.trans_le (hd.trans (hs dt hdt))
  · intro res dx du hr x y
    exact M1.robust_cbf_budget_nonneg (by exact_mod_cast hlx) (by exact_mod_cast hlu)
      hr x y (by exact_mod_cast hm)

/-! ## Protocol data and exact inventory arithmetic -/

inductive Atmosphere where
  | air | inert
  deriving DecidableEq, Repr

inductive PhaseTag where
  | org | aq | solid | volatile
  deriving DecidableEq, Repr

inductive InvariantCode where
  | vessel_overfill | negative_inventory
  | stoichiometry_imbalance | mass_transfer_mismatch
  | temperature_out_of_bounds | pressure_limit_violation | sealed_boiling_violation
  | unvented_gas_evolution
  | atmosphere_not_inert | moisture_contamination
  | pairwise_incompatibility | transitive_taint_incompatibility
  | incompatible_wash_solvent | unsafe_quench_guard
  | actuator_saturation_violation | certified_input_envelope_violation
  | phase_box_chaining_violation | certified_domain_inclusion_violation
  | non_zeno_dwell_violation | stoessel_criticality_violation | cbf_ag_margin_violation
  deriving DecidableEq, Repr

structure VesselCap where
  maxVolume : Rat
  minTemp : Rat
  maxTemp : Rat
  maxPressure : Rat
  uMin : Rat
  uMax : Rat
  hasVent : Bool
  hasJacket : Bool
  hasInertPurge : Bool
  deriving DecidableEq, Repr

def pAtm : Rat := 4053 / 40
def rGasMl : Rat := 415723 / 50

abbrev Inventory := List (Nat × Rat)
abbrev Stoich := List (Nat × Int)

structure VesselState where
  vol : Rat
  temp : Rat
  pressure : Rat
  nGas : Rat
  atm : Atmosphere
  vented : Bool
  jacketOn : Bool
  jacketTc : Rat
  contents : Inventory
  taint : List Nat
  phase : Option Nat
  deriving DecidableEq, Repr

structure ReagentInfo where
  reagentId : Nat
  molarMass : Rat
  density : Rat
  cStock : Option Rat
  phaseTag : PhaseTag
  bpK : Option Rat
  reactiveGroups : List Nat
  airSens : Bool
  waterSens : Bool
  protic : Bool
  deriving DecidableEq, Repr

structure HoldBudget where
  domain : RatBox2
  domainTc : RatInterval2
  certUMin : Rat
  certUMax : Rat
  tProc : Rat
  hCoeff : Rat
  cAMax : Rat
  xAccum : Rat
  deltaTAd : Rat
  mtsr : Rat
  mtt : Rat
  tD24 : Rat
  delay : Rat
  maxDropouts : Nat
  maxAge : Rat
  gamma : Rat
  d0 : Rat
  sensor : Rat
  dX : Rat
  dU : Rat
  lx : Rat
  lu : Rat
  resRef : Rat
  nomLoss : Rat
  delta : Rat
  deriving DecidableEq, Repr

inductive PhaseKind where
  | precheck | controlledCharge | certifiedHold | controlledQuench | safeShutdown
  deriving DecidableEq, Repr

structure PhaseSpec where
  phaseId : Nat
  kind : PhaseKind
  startTime : Rat
  endTime : Rat
  entryBox : Option RatBox2
  exitBox : Option RatBox2
  tc : Option Rat
  ventedRequired : Bool
  deriving DecidableEq, Repr

inductive StepOp where
  | purge (v : Nat) (atm : Atmosphere)
  | setVent (v : Nat) (vented : Bool)
  | enableJacket (v : Nat) (tc : Rat)
  | add (v r : Nat) (vol rate : Rat)
  | controlledQuench (v r : Nat) (vol rate ceiling rise : Rat) (gas : Bool) (gasMol : Rat)
  | transfer (src dst : Nat) (vol : Rat)
  | heatChill (v : Nat) (temp duration : Rat)
  | stir (v : Nat) (duration : Rat)
  | evaporate (v : Nat) (vol temp : Rat)
  | separate (src organic aqueous : Nat) (split : Rat)
  | filter (src filtrate cake : Nat) (wash : Rat)
  | cleanVessel (v r : Nat) (vol : Rat)
  | react (v : Nat) (nu : Stoich) (extent heat : Rat) (gas : Bool) (gasMol : Rat)
  | enterControlPhase (v phaseId : Nat)
  deriving DecidableEq, Repr

structure Env where
  caps : List (Nat × VesselCap)
  reagents : List ReagentInfo
  incompatPairs : List (Nat × Nat) := []
  gasPairs : List (Nat × Nat) := []
  /-- (first, second, true) allows first into second; false reverses the direction. -/
  quenchablePairs : List (Nat × Nat × Bool) := []
  maxQuenchRate : Option Rat := none
  /-- Sparse integer rows, including charge. Omitted columns have coefficient zero. -/
  elemMatrix : List Stoich := []
  washReagent : Option Nat := none
  phases : List PhaseSpec := []
  budget : Option HoldBudget := none
  tau : Rat := 0
  minDwell : Rat := 0
  tSafe : Rat := 0
  deriving DecidableEq, Repr

abbrev LabState := List (Nat × VesselState)

structure StepFailure where
  code : InvariantCode
  vesselId : Option Nat
  phaseId : Option Nat
  witnessVal : Rat
  deriving DecidableEq, Repr

structure TraceFailure where
  stepIdx : Nat
  failure : StepFailure
  deriving DecidableEq, Repr

def StepOp.vessel : StepOp → Nat
  | .purge v _ | .setVent v _ | .enableJacket v _ | .add v _ _ _
  | .controlledQuench v _ _ _ _ _ _ _ | .transfer v _ _ | .heatChill v _ _
  | .stir v _ | .evaporate v _ _ | .separate v _ _ _ | .filter v _ _ _
  | .cleanVessel v _ _ | .react v _ _ _ _ _ | .enterControlPhase v _ => v

def StepOp.vessels (op : StepOp) : List Nat :=
  match op with
  | .transfer v d _ => [v, d]
  | .separate v a b _ | .filter v a b _ => [v, a, b]
  | _ => [op.vessel]

def StepOp.cleans (op : StepOp) (v : Nat) : Bool :=
  match op with
  | .cleanVessel w _ _ => w == v
  | _ => false

def getVessel (s : LabState) (v : Nat) : VesselState :=
  (s.lookup v).getD ⟨0, 0, 0, 0, .air, false, false, 0, [], [], none⟩

def getCap (e : Env) (v : Nat) : VesselCap :=
  (e.caps.lookup v).getD ⟨0, 0, 0, 0, 0, 0, false, false, false⟩

def reagent (e : Env) (r : Nat) : ReagentInfo :=
  (e.reagents.find? (fun a => a.reagentId == r)).getD
    ⟨r, 0, 0, none, .org, none, [], false, false, false⟩

def validReagent (e : Env) (r : Nat) : Bool :=
  let a := reagent e r
  decide (0 < a.molarMass ∧ 0 < a.density) && a.cStock.all (fun c => decide (0 < c))

def moles (a : ReagentInfo) (vol : Rat) : Rat :=
  match a.cStock with
  | some c => vol * c / 1000
  | none => vol * a.density / a.molarMass

def speciesVol (e : Env) (x : Nat × Rat) : Rat :=
  x.2 / moles (reagent e x.1) 1

def byTag (e : Env) (xs : Inventory) (t : PhaseTag) (keep : Bool := true) : Inventory :=
  xs.filter fun x => ((reagent e x.1).phaseTag == t) == keep

def volume (e : Env) (xs : Inventory) : Rat := (xs.map (speciesVol e)).sum

def groups (e : Env) (xs : Inventory) : List Nat :=
  xs.flatMap fun x => if 0 < x.2 then (reagent e x.1).reactiveGroups else []

def mix (xs ys : Inventory) : Inventory :=
  ys.foldl (fun acc y =>
    let n := (acc.lookup y.1).getD 0 + y.2
    let rest := acc.filter (fun z => z.1 != y.1)
    if n == 0 then rest else (y.1, n) :: rest) xs

def scaled (xs : Inventory) (k : Rat) : Inventory :=
  if k == 0 then [] else xs.map fun x => (x.1, x.2 * k)

def supplied (e : Env) (r : Nat) (q : Rat) : Inventory := [(r, moles (reagent e r) q)]

def washInput (e : Env) (q : Rat) : Inventory :=
  if q == 0 then [] else (e.washReagent.map fun r => supplied e r q).getD []

def reactionDelta (nu : Stoich) (extent : Rat) : Inventory :=
  nu.map fun x => (x.1, (x.2 : Rat) * extent)

/-! ## Candidate transitions, before validation -/

/-- Inventory crossing into a vessel, including the transient wash and reaction products. -/
def incoming (e : Env) (s : LabState) (op : StepOp) (v : Nat) : Inventory :=
  let src := getVessel s op.vessel
  match op with
  | .add w r q _ | .controlledQuench w r q _ _ _ _ _ | .cleanVessel w r q =>
    if v == w then supplied e r q else []
  | .transfer _ d q => if v == d then scaled src.contents (q / src.vol) else []
  | .separate _ a b _ =>
    if v == a then byTag e src.contents .aq false
    else if v == b then byTag e src.contents .aq else []
  | .filter _ a b wash =>
    if v == op.vessel then washInput e wash
    else if v == a then mix (byTag e src.contents .solid false) (washInput e wash)
    else if v == b then byTag e src.contents .solid else []
  | .react w nu extent _ _ _ =>
    if v == w then (reactionDelta nu extent).filter (fun x => decide (0 < x.2)) else []
  | _ => []

def escaped (e : Env) (x : VesselState) (q : Rat) : Inventory :=
  let xs := byTag e x.contents .volatile
  scaled xs (q / volume e xs)

def change (e : Env) (s : LabState) (op : StepOp) (v : Nat) (x : VesselState) : VesselState :=
  let src := getVessel s op.vessel
  let receive (q : Rat) :=
    { x with vol := x.vol + q, contents := mix x.contents (incoming e s op v) }
  match op with
  | .purge _ atm => { x with atm }
  | .setVent _ vented => { x with vented }
  | .enableJacket _ tc => { x with jacketOn := true, jacketTc := tc }
  | .add _ _ q _ => receive q
  | .controlledQuench _ _ q _ _ rise _ _ => { receive q with temp := x.temp + rise }
  | .transfer w _ q =>
    if v == w then
      { x with vol := ratDiff x.vol q, contents := scaled x.contents ((ratDiff x.vol q) / x.vol) }
    else receive q
  | .heatChill _ temp _ => { x with temp }
  | .stir .. => x
  | .evaporate _ q temp =>
    { x with
      temp, vol := ratDiff x.vol q,
      contents := mix x.contents (scaled (escaped e x q) (-1)) }
  | .separate w a _ q =>
    if v == w then { x with vol := 0, contents := [] }
    else receive (if v == a then ratDiff src.vol q else q)
  | .filter w a _ wash =>
    let cake := volume e (byTag e src.contents .solid)
    if v == w then { x with vol := 0, contents := [] }
    else receive (if v == a then ratDiff src.vol cake + wash else cake)
  | .cleanVessel .. => x
  | .react _ nu extent heat _ _ =>
    { x with temp := x.temp + extent * heat, contents := mix x.contents (reactionDelta nu extent) }
  | .enterControlPhase _ pid => { x with phase := some pid }

def ambientGas (c : VesselCap) (x : VesselState) : Rat :=
  pAtm * (ratDiff c.maxVolume x.vol) / (rGasMl * x.temp)

def equilibrate (c : VesselCap) (old x : VesselState) : VesselState :=
  if x.vented then { x with pressure := pAtm, nGas := ambientGas c x }
  else if old.vented then { x with pressure := pAtm, nGas := ambientGas c x }
  else { x with pressure := old.nGas * rGasMl * x.temp / (ratDiff c.maxVolume x.vol) }

/-- A quench can also be the incoming transition to a declared control phase. -/
def entering (e : Env) (s : LabState) (op : StepOp) : Option Nat :=
  match op with
  | .enterControlPhase _ pid => some pid
  | .controlledQuench v .. => do
    let current ← (getVessel s v).phase
    let next ← ((e.phases.dropWhile fun p => p.phaseId != current).drop 1).head?
    if next.kind == .controlledQuench then some next.phaseId else none
  | _ => none

def updateVessel (e : Env) (s : LabState) (op : StepOp) (v : Nat) (x : VesselState) : VesselState :=
  if op.vessels.contains v then
    let y := equilibrate (getCap e v) x (change e s op v x)
    let y := match entering e s op with
      | none => y
      | some pid =>
        let tc := (e.phases.find? (fun (a : PhaseSpec) => a.phaseId == pid)).bind (fun a => a.tc)
        { y with
          phase := some pid,
          jacketTc := if y.jacketOn then tc.getD y.jacketTc else y.jacketTc }
    let added := match op with
      | .react .. => groups e y.contents
      | _ => groups e (incoming e s op v)
    { y with taint := if op.cleans v then added else x.taint ++ added }
  else x

def nextState (e : Env) (s : LabState) (op : StepOp) : LabState :=
  s.map fun x => (x.1, updateVessel e s op x.1 x.2)

/-! ## Global state bounds and ordered transition guards -/

abbrev Violation := Option StepFailure

def fault (v : Nat) (code : InvariantCode) (val : Rat := 0) : Violation :=
  some ⟨code, some v, none, val⟩

def inventoryCheck (e : Env) (s : LabState) (v : Nat) : Violation :=
  let x := getVessel s v
  if (getCap e v).maxVolume < x.vol then fault v .vessel_overfill x.vol
  else if x.vol < 0 then fault v .negative_inventory x.vol
  else if !(s.lookup v).isSome || !(e.caps.lookup v).isSome then fault v .negative_inventory v
  else if let some y := x.contents.find? (fun y => decide (y.2 < 0) || !validReagent e y.1)
    then fault v .negative_inventory y.2
  else none

def thermalCheck (e : Env) (s : LabState) (v : Nat) : Violation :=
  let x := getVessel s v
  let c := getCap e v
  if ¬ (c.minTemp ≤ x.temp ∧ x.temp ≤ c.maxTemp ∧ 0 < x.temp) then
    fault v .temperature_out_of_bounds x.temp
  else if ¬ (x.pressure ≤ c.maxPressure ∧ (x.vented = false → x.vol < c.maxVolume) ∧
      0 < x.pressure ∧ 0 ≤ x.nGas) then fault v .pressure_limit_violation x.pressure
  else if (x.vented && (!c.hasVent || x.pressure != pAtm)) ||
      x.nGas * rGasMl * x.temp != x.pressure * (ratDiff c.maxVolume x.vol) then
        fault v .pressure_limit_violation x.pressure
  else if !x.vented && x.contents.any (fun y =>
    decide (0 < y.2) && !(reagent e y.1).bpK.any (fun bp => decide (x.temp < bp))) then
    fault v .sealed_boiling_violation x.temp
  else none

def ids (s : LabState) := s.map Prod.fst

def layoutCheck (e : Env) (s : LabState) : Violation :=
  if s ≠ [] ∧ (ids s).length = e.caps.length ∧ (ids s).Nodup ∧
      (e.caps.map Prod.fst).Nodup ∧ (e.reagents.map (·.reagentId)).Nodup ∧
      ∀ x ∈ s, (x.2.contents.map Prod.fst).Nodup ∧
        ∀ g ∈ groups e x.2.contents, g ∈ x.2.taint then none
  else fault (ids s |>.headD 0) .mass_transfer_mismatch

def inputCheck (e : Env) (s : LabState) (op : StepOp) : Violation :=
  let v := op.vessel
  let x := getVessel s v
  let bad (q : Rat) := fault v .negative_inventory q
  match op with
  | .add _ r q rate | .controlledQuench _ r q rate _ _ _ _ =>
    if !validReagent e r || decide (q ≤ 0) then bad q
    else if rate ≤ 0 then bad rate else none
  | .transfer _ _ q => if 0 < q ∧ q ≤ x.vol then none else bad (ratDiff x.vol q)
  | .cleanVessel _ r q =>
    if (getCap e v).maxVolume < q then fault v .vessel_overfill q
    else if !validReagent e r || decide (q ≤ 0) then bad q else none
  | .react _ nu extent _ _ _ =>
    if extent ≤ 0 then bad extent
    else if nu.any (fun z => !validReagent e z.1) then bad 0 else none
  | .filter _ _ _ wash => if wash < 0 then bad wash else none
  | _ => none

def amount (xs : Inventory) (r : Nat) : Rat := (xs.lookup r).getD 0

def conserved (s t : LabState) (vs : List Nat) (feed out : Inventory) (extra : Rat) : Bool :=
  let sumVol (u : LabState) := (vs.map fun v => (getVessel u v).vol).sum
  let total (u : LabState) (r : Nat) := (vs.map fun v => amount (getVessel u v).contents r).sum
  let items := vs.flatMap fun v => (getVessel s v).contents ++ (getVessel t v).contents
  sumVol s + extra == sumVol t && (items ++ feed ++ out).all fun x =>
    total s x.1 + amount feed x.1 == total t x.1 + amount out x.1

def rowBalance (nu row : Stoich) : Int :=
  (nu.map fun z => z.2 * (row.lookup z.1).getD 0).sum

def gasProduced : StepOp → Rat
  | .react _ _ _ _ _ n | .controlledQuench _ _ _ _ _ _ _ n => n
  | _ => 0

def ventExchange (x y : VesselState) (op : StepOp) : Rat :=
  ratDiff (x.nGas + gasProduced op) y.nGas

def balanceCheck (e : Env) (s t : LabState) (op : StepOp) : Violation :=
  let v := op.vessel
  let x := getVessel s v
  let y := getVessel t v
  let bad (q : Rat) := fault v .mass_transfer_mismatch q
  let closed := conserved s t op.vessels [] [] 0
  let declared := match op with
    | .react _ _ _ _ flag _ | .controlledQuench _ _ _ _ _ _ flag _ => flag
    | _ => false
  let gasOK := (declared || gasProduced op == 0) && decide (0 ≤ gasProduced op) &&
    (!y.vented || x.nGas + gasProduced op == y.nGas + ventExchange x y op)
  if ¬ op.vessels.Nodup then bad v else
  match op with
  | .transfer .. => if closed then none else bad x.vol
  | .separate _ _ _ q =>
    if decide (0 < q ∧ q < x.vol) && q == volume e (byTag e x.contents .aq) &&
        (byTag e x.contents .solid).all (fun z => z.2 == 0) && closed then none else bad q
  | .filter _ _ _ q =>
    let wash := washInput e q
    if decide (volume e (byTag e x.contents .solid) ≤ x.vol) &&
        (q == 0 || e.washReagent.any (fun r => validReagent e r &&
          (reagent e r).phaseTag != .solid)) && conserved s t op.vessels wash [] q then none
    else bad q
  | .evaporate _ q _ =>
    if decide (0 < q ∧ q ≤ volume e (byTag e x.contents .volatile)) &&
        conserved s t [v] [] (escaped e x q) (-q) then none else bad q
  | .cleanVessel .. => if x.vol == 0 && x.contents.isEmpty then none else bad x.vol
  | .react _ nu _ heat _ _ =>
    if e.elemMatrix.isEmpty || !nu.any (fun z => z.2 != 0) ||
        nu.any (fun z => !e.elemMatrix.any (fun row => (row.lookup z.1).getD 0 != 0)) ||
          !(decide (nu.map Prod.fst).Nodup) ||
        e.elemMatrix.any (fun row => !(decide (row.map Prod.fst).Nodup)) then
      fault v .stoichiometry_imbalance
    else if let some row := e.elemMatrix.find? (fun row => rowBalance nu row != 0) then
      fault v .stoichiometry_imbalance (rowBalance nu row)
    else if gasOK && decide (0 ≤ heat) then none else bad (gasProduced op)
  | .controlledQuench _ _ _ _ _ rise _ _ => if gasOK && decide (0 ≤ rise) then none else bad rise
  | _ => none

def crosses (xs ys : List Nat) (p : Nat → Nat → Bool) : Bool :=
  xs.any fun a => ys.any (p a)

def related (pairs : List (Nat × Nat)) (a b : Nat) : Bool :=
  pairs.contains (a,b) || pairs.contains (b,a)

def quenchPair (e : Env) (a b : Nat) : Bool :=
  e.quenchablePairs.any fun (i,j,_) => (a == i && b == j) || (a == j && b == i)

def quenchDirection (e : Env) (a b : Nat) : Bool :=
  e.quenchablePairs.contains (a,b,true) || e.quenchablePairs.contains (b,a,false)

def phaseAt (e : Env) (pid : Nat) : Option PhaseSpec :=
  e.phases.find? fun p => p.phaseId == pid

def gasCheck (e : Env) (s t : LabState) (op : StepOp) (v : Nat) : Violation :=
  let x := getVessel s v
  let y := getVessel t v
  let requiresVent := match op with
    | .evaporate .. => true
    | .react _ _ _ _ flag n | .controlledQuench _ _ _ _ _ _ flag n => flag || decide (0 < n)
    | .enterControlPhase _ pid => (phaseAt e pid).any (·.ventedRequired)
    | _ => false
  let danger := crosses (groups e (incoming e s op v)) (groups e x.contents ++ x.taint)
    (related e.gasPairs)
  if !y.vented && (requiresVent || danger) then fault v .unvented_gas_evolution (gasProduced op)
  else none

def durationCheck (op : StepOp) : Violation :=
  match op with
  | .stir v q | .heatChill v _ q =>
    if q ≤ 0 then fault v .mass_transfer_mismatch q else none
  | _ => none

def wet (a : ReagentInfo) : Bool := a.protic || a.phaseTag == .aq

def airCheck (e : Env) (s t : LabState) (op : StepOp) (v : Nat) : Violation :=
  let y := getVessel t v
  let exposed := (incoming e s op v ++ y.contents).any fun z =>
    decide (0 < z.2) && (reagent e z.1).airSens
  if (y.atm == .inert && !(getCap e v).hasInertPurge) || (exposed && y.atm != .inert)
    then fault v .atmosphere_not_inert else none

def moistureCheck (e : Env) (s : LabState) (op : StepOp) (v : Nat) : Violation :=
  let x := getVessel s v
  let feed := incoming e s op v
  let anyR (xs : Inventory) (p : ReagentInfo → Bool) :=
    xs.any fun z => decide (0 < z.2) && p (reagent e z.1)
  let residue (p : ReagentInfo → Bool) := e.reagents.any fun a =>
    p a && a.reactiveGroups.any (fun g => x.taint.contains g)
  let washing := op.cleans v || match op with | .filter src .. => src == v | _ => false
  if (anyR feed (·.waterSens) && (anyR x.contents wet || residue wet)) ||
     (!washing && anyR feed wet && anyR x.contents (·.waterSens))
    then fault v .moisture_contamination else none

def compatCheck (e : Env) (s : LabState) (op : StepOp) (v : Nat) : Violation :=
  let x := getVessel s v
  let feed := groups e (incoming e s op v)
  let resident := groups e x.contents
  let quench := match op with | .controlledQuench .. => true | _ => false
  let forbidden := fun a b =>
    (related e.incompatPairs a b || quenchPair e a b) && !(quench && quenchPair e a b)
  let washing := op.cleans v || match op with | .filter src .. => src == v | _ => false
  if quench then
    if crosses feed (resident ++ x.taint) forbidden then fault v .unsafe_quench_guard else none
  else if washing then
    if crosses feed (resident ++ x.taint) forbidden
      then fault v .incompatible_wash_solvent else none
  else if crosses feed resident forbidden then fault v .pairwise_incompatibility
  else if crosses feed x.taint forbidden then fault v .transitive_taint_incompatibility
  else none

def quenchCheck (e : Env) (s t : LabState) (op : StepOp) : Violation :=
  match op with
  | .controlledQuench v r _ rate ceiling rise _ _ =>
    let x := getVessel s v
    let feed := (reagent e r).reactiveGroups
    let resident := groups e x.contents ++ x.taint
    if x.vented && x.jacketOn && decide (0 ≤ rise ∧ (getVessel t v).temp ≤ ceiling) &&
        e.maxQuenchRate.any (fun m => decide (rate ≤ m)) &&
        crosses feed resident (quenchDirection e) &&
        !crosses feed resident (fun a b => quenchPair e a b && !quenchDirection e a b)
      then none else fault v .unsafe_quench_guard rate
  | .enterControlPhase v pid =>
    if (phaseAt e pid).any (fun p => p.kind == .controlledQuench && !p.ventedRequired)
      then fault v .unsafe_quench_guard else none
  | _ => none

def saturationCheck (e : Env) (s : LabState) (v : Nat) : Violation :=
  let x := getVessel s v
  let c := getCap e v
  if x.jacketOn && (!c.hasJacket || !decide (c.uMin ≤ x.jacketTc ∧ x.jacketTc ≤ c.uMax))
    then some ⟨.actuator_saturation_violation, some v, x.phase, x.jacketTc⟩ else none

def active (p : PhaseSpec) : Bool :=
  p.kind != .precheck && p.kind != .safeShutdown

def previousPhase (e : Env) (pid : Nat) : Option PhaseSpec :=
  (e.phases.takeWhile fun p => p.phaseId != pid).getLast?

def chainOK (e : Env) (prev : Option PhaseSpec) (p : PhaseSpec) : Bool :=
  if !active p then true else
  match p.entryBox, p.exitBox with
  | some entry, some out =>
    decide (out.tempK.hi ≤ e.tSafe) && prev.all (fun a =>
      !active a || a.exitBox.any (boxContains entry))
  | _, _ => false

def phaseCheck (e : Env) (s : LabState) (op : StepOp) : Violation := do
  let some pid := entering e s op | none
  let v := op.vessel
  let bad := fun code val => some (StepFailure.mk code (some v) (some pid) val)
  let some p := phaseAt e pid | bad .phase_box_chaining_violation pid
  let prev := previousPhase e pid
  let old := (getVessel s v).phase
  let c := getCap e v
  let dt := ratDiff p.endTime p.startTime
  let tc := p.tc.getD 0
  let hold := p.kind == .certifiedHold
  if p.ventedRequired && !(getVessel s v).vented then fault v .unvented_gas_evolution
  else if p.kind == .controlledQuench && !p.ventedRequired then fault v .unsafe_quench_guard
  else if p.tc.isSome && (!c.hasJacket || !decide (c.uMin ≤ tc ∧ tc ≤ c.uMax)) then
    bad .actuator_saturation_violation tc
  else if hold && (p.tc.isNone || e.budget.any (fun b =>
      !decide (b.certUMin ≤ tc ∧ tc ≤ b.certUMax))) then
    bad .certified_input_envelope_violation tc
  else if !chainOK e prev p ||
      (if prev.isSome then old != prev.map (·.phaseId) else old.isSome && old != some pid) then
    bad .phase_box_chaining_violation pid
  else if hold && !e.budget.any (fun b =>
      p.entryBox.any (boxContains b.domain) && p.exitBox.any (boxContains b.domain) &&
      decide (b.domainTc.lo ≤ b.certUMin ∧ b.certUMax ≤ b.domainTc.hi)) then
    bad .certified_domain_inclusion_violation tc
  else if !decide (0 < e.tau ∧ e.tau ≤ e.minDwell ∧ e.minDwell ≤ dt) ||
      p.startTime != (prev.map (·.endTime)).getD 0 ||
      (e.phases.filter (fun a => a.phaseId == pid)).length != 1 then
    bad .non_zeno_dwell_violation dt
  else if hold then
    let some b := e.budget | bad .cbf_ag_margin_violation 0
    if !checkStoessel b.tProc b.hCoeff b.cAMax b.xAccum b.deltaTAd b.mtsr b.mtt b.tD24 then
      bad .stoessel_criticality_violation b.mtsr
    else if !checkAGMargin c.uMin b.certUMin tc b.certUMax c.uMax e.tau b.delay
        b.maxDropouts b.maxAge b.gamma b.d0 b.sensor b.dX b.dU b.lx b.lu b.resRef b.nomLoss
        b.delta [dt] e.minDwell then
      bad .cbf_ag_margin_violation
        (ratDiff (ratDiff (ratDiff b.resRef (b.lx * b.dX + b.lu * b.dU)) b.nomLoss) b.delta)
    else none
  else none

/-- Constructor order is the schema's total order, with stable ties across vessels. -/
def earlier (a b : Violation) : Violation :=
  match a, b with
  | none, x | x, none => x
  | some x, some y => if x.code.ctorIdx ≤ y.code.ctorIdx then some x else some y

def firstViolation (xs : List Violation) : Violation := xs.foldr earlier none

def Satisfied (xs : List Violation) : Prop := ∀ x ∈ xs, x = none

private theorem first_none {xs : List Violation} :
    firstViolation xs = none ↔ Satisfied xs := by
  unfold firstViolation Satisfied
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have ha (a b : Violation) : earlier a b = none ↔ a = none ∧ b = none := by
      cases a <;> cases b <;> simp [earlier]
      split <;> simp
    simp only [List.foldr_cons, ha, ih, List.forall_mem_cons]

def stateGuards (e : Env) (s : LabState) : List Violation :=
  [layoutCheck e s] ++ (ids s).flatMap fun v =>
    [inventoryCheck e s v, thermalCheck e s v, saturationCheck e s v]

def stepGuards (e : Env) (s : LabState) (op : StepOp) (t : LabState) : List Violation :=
  [inputCheck e s op, balanceCheck e s t op, durationCheck op,
   quenchCheck e s t op, phaseCheck e s op] ++ op.vessels.flatMap fun v =>
    [if (ids t).contains v then none else fault v .negative_inventory v,
     gasCheck e s t op v, airCheck e s t op v, moistureCheck e s op v, compatCheck e s op v]

def StateSafe (e : Env) (s : LabState) : Prop := Satisfied (stateGuards e s)

def StepSafe (e : Env) (s : LabState) (op : StepOp) (t : LabState) : Prop :=
  t = nextState e s op ∧ StateSafe e s ∧ StateSafe e t ∧ Satisfied (stepGuards e s op t)

inductive TraceSafe (e : Env) : LabState → List StepOp → LabState → Prop where
  | nil {s} : StateSafe e s → TraceSafe e s [] s
  | cons {s t u op ops} : StepSafe e s op t → TraceSafe e t ops u → TraceSafe e s (op :: ops) u

def checkStep (e : Env) (s : LabState) (op : StepOp) : Except StepFailure LabState :=
  let t := nextState e s op
  match firstViolation ((stateGuards e s ++ stateGuards e t) ++ stepGuards e s op t) with
  | some f => .error f
  | none => .ok t

def checkTraceAux (e : Env) (i : Nat) (s : LabState) : List StepOp → Except TraceFailure LabState
  | [] => match firstViolation (stateGuards e s) with
    | none => .ok s
    | some f => .error ⟨i,f⟩
  | op :: ops => match checkStep e s op with
    | .error f => .error ⟨i,f⟩
    | .ok t => checkTraceAux e (i + 1) t ops

def checkTrace (e : Env) (s : LabState) (ops : List StepOp) : Except TraceFailure LabState :=
  checkTraceAux e 0 s ops

/-! ## Reflection of the small-step semantics -/

variable {e : Env} {s t u : LabState} {op : StepOp} {ops : List StepOp}

private theorem satisfied_append {xs ys : List Violation} :
    Satisfied (xs ++ ys) ↔ Satisfied xs ∧ Satisfied ys := by
  simp only [Satisfied, List.forall_mem_append]

private theorem step_iff : checkStep e s op = .ok t ↔ StepSafe e s op t := by
  unfold checkStep
  dsimp only
  split
  · rename_i h
    constructor
    · intro h'; contradiction
    · rintro ⟨rfl, a, b, c⟩
      have hn := first_none.mpr (satisfied_append.mpr ⟨satisfied_append.mpr ⟨a, b⟩, c⟩)
      rw [h] at hn
      contradiction
  · rename_i h
    obtain ⟨ab, c⟩ := satisfied_append.mp (first_none.mp h)
    obtain ⟨a,b⟩ := satisfied_append.mp ab
    constructor
    · intro he
      cases he
      exact ⟨rfl, a, b, c⟩
    · rintro ⟨rfl, _⟩
      rfl

theorem checkStep_sound (h : checkStep e s op = .ok t) : StepSafe e s op t :=
  step_iff.mp h

theorem checkStep_complete (h : StepSafe e s op t) : ∃ t', checkStep e s op = .ok t' :=
  ⟨t, step_iff.mpr h⟩

theorem checkStep_error_witness {fail : StepFailure} (h : checkStep e s op = .error fail) :
    ¬ ∃ t, StepSafe e s op t := by
  rintro ⟨t, ht⟩
  obtain ⟨_, he⟩ := checkStep_complete ht
  rw [h] at he
  contradiction

private theorem trace_aux_sound {i : Nat} (h : checkTraceAux e i s ops = .ok u) :
    TraceSafe e s ops u := by
  induction ops generalizing i s with
  | nil =>
    rw [checkTraceAux] at h
    split at h
    · rename_i hg
      cases h
      exact .nil (first_none.mp hg)
    · contradiction
  | cons a as ih =>
    rw [checkTraceAux] at h
    split at h
    · contradiction
    · rename_i hg
      exact .cons (checkStep_sound hg) (ih h)

private theorem trace_aux_complete (h : TraceSafe e s ops u) (i : Nat) :
    checkTraceAux e i s ops = .ok u := by
  induction h generalizing i with
  | nil hs => rw [checkTraceAux, first_none.mpr hs]
  | cons hs _ ih =>
    rw [checkTraceAux, step_iff.mpr hs]
    exact ih (i + 1)

theorem checkTrace_sound (h : checkTrace e s ops = .ok u) : TraceSafe e s ops u :=
  trace_aux_sound h

theorem checkTrace_complete (h : TraceSafe e s ops u) : ∃ u', checkTrace e s ops = .ok u' :=
  ⟨u, trace_aux_complete h 0⟩

theorem checkTrace_reject_sound {fail : TraceFailure} (h : checkTrace e s ops = .error fail) :
    ¬ ∃ u, TraceSafe e s ops u := by
  rintro ⟨u, hu⟩
  obtain ⟨_, he⟩ := checkTrace_complete hu
  rw [h] at he
  contradiction

/-! ## Structural consequences for every participant, including transfer destinations -/

variable {v g : Nat}

private theorem participant_bounds (h : checkStep e s op = .ok t) (hv : v ∈ op.vessels) :
    inventoryCheck e t v = none ∧ thermalCheck e t v = none := by
  obtain ⟨_, _, hs, hg⟩ := checkStep_sound h
  have existsV : (if (ids t).contains v then none else fault v .negative_inventory v) = none :=
    hg _ (List.mem_append_right _ (List.mem_flatMap.mpr ⟨v, hv, List.mem_cons_self⟩))
  have hm : v ∈ ids t := by
    by_contra hnot
    simp [hnot, fault] at existsV
  exact ⟨hs _ (List.mem_append_right _ (List.mem_flatMap.mpr ⟨v, hm, List.mem_cons_self⟩)),
    hs _ (List.mem_append_right _ (List.mem_flatMap.mpr ⟨v, hm, by simp⟩))⟩

theorem step_preserves_capacity (h : checkStep e s op = .ok t) (hv : v ∈ op.vessels) :
    0 ≤ (getVessel t v).vol ∧ (getVessel t v).vol ≤ (getCap e v).maxVolume := by
  have hi := (participant_bounds h hv).1
  unfold inventoryCheck at hi
  dsimp only at hi
  split at hi
  · simp [fault] at hi
  · rename_i hmax
    split at hi
    · simp [fault] at hi
    · rename_i hmin
      exact ⟨le_of_not_gt hmin, le_of_not_gt hmax⟩

theorem step_preserves_pressure_and_temp (h : checkStep e s op = .ok t) (hv : v ∈ op.vessels) :
    (getCap e v).minTemp ≤ (getVessel t v).temp ∧ (getVessel t v).temp ≤ (getCap e v).maxTemp ∧
    (getVessel t v).pressure ≤ (getCap e v).maxPressure ∧
    ((getVessel t v).vented = false → (getVessel t v).vol < (getCap e v).maxVolume) := by
  have ht := (participant_bounds h hv).2
  unfold thermalCheck at ht
  dsimp only at ht
  split at ht
  · simp [fault] at ht
  · rename_i htemp
    split at ht
    · simp [fault] at ht
    · rename_i hp
      have a := not_not.mp htemp
      have b := not_not.mp hp
      exact ⟨a.1, a.2.1, b.1, b.2.1⟩

private theorem taint_map (e : Env) (s : LabState) (op : StepOp) (v : Nat)
    (hn : op.cleans v = false) (xs : LabState) :
    g ∈ (getVessel xs v).taint →
    g ∈ (getVessel (xs.map (fun x => (x.1, updateVessel e s op x.1 x.2))) v).taint := by
  induction xs with
  | nil => exact id
  | cons pair xs ih =>
    obtain ⟨w,x⟩ := pair
    by_cases he : v = w
    · subst w
      simp only [getVessel, List.map_cons, List.lookup_cons_self, Option.getD_some]
      unfold updateVessel
      split
      · simp only [hn, Bool.false_eq_true, ite_false, List.mem_append]
        exact Or.inl
      · exact id
    · have hne : (v == w) = false := by simp [he]
      simpa only [getVessel, List.map_cons, List.lookup_cons, hne] using ih

theorem taint_monotone_step (h : checkStep e s op = .ok t) (hn : op.cleans v = false)
    (hg : g ∈ (getVessel s v).taint) : g ∈ (getVessel t v).taint := by
  rw [(checkStep_sound h).1]
  exact taint_map e s op v hn s hg

theorem taint_monotone_without_clean (h : checkTrace e s ops = .ok u)
    (hn : ∀ a ∈ ops, a.cleans v = false) (hg : g ∈ (getVessel s v).taint) :
    g ∈ (getVessel u v).taint := by
  have ht := checkTrace_sound h
  clear h
  induction ht with
  | nil => exact hg
  | cons hs _ ih =>
    exact ih (fun a ha => hn a (List.mem_cons_of_mem _ ha))
      (taint_monotone_step (step_iff.mpr hs) (hn _ List.mem_cons_self) hg)

end

end FormalChemLab.M4
