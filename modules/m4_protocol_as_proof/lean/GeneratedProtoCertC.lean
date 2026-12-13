module

public import Mathlib
public import ProtocolFoundations
import all ProtocolFoundations
import all Batteries.Data.Except

public section
namespace FormalChemLab.M4.CertC
set_option maxHeartbeats 3000000
set_option maxRecDepth 4096
set_option autoImplicit false
attribute [local semireducible] Rat.add Rat.mul Rat.inv Rat.sub

-- Reduce one transition at a time, keeping the failure index in checkTraceAux.
private theorem advance {e : Env} {i : Nat} {s t : LabState} {op : StepOp}
    {ops : List StepOp} {r : Except TraceFailure LabState}
    (h : checkStep e s op = .ok t) (tail : checkTraceAux e (i+1) t ops = r) :
    checkTraceAux e i s (op :: ops) = r := by
  rw [checkTraceAux, h]
  exact tail

private theorem stopAt {e : Env} {i : Nat} {s : LabState} {op : StepOp}
    {ops : List StepOp} {f : StepFailure} (h : checkStep e s op = .error f) :
    checkTraceAux e i s (op :: ops) = .error ⟨i, f⟩ := by
  rw [checkTraceAux, h]

-- R1 = 1. Product and mediator groups are 101 and 102.
-- Density 1 is a positive placeholder. Only stocks are used for incoming moles.
-- Henson-Seborg: FormalControl@cb298e6018301cc8ae07d4428750f751ffae3a71
-- Reagents: {'A': 1, 'B': 2, 'air_sens_catalyst': 3, 'quench_agent': 4, 'cyanide_buffer': 5}
-- Phases: {'P0_PreCheck': 0, 'P1_ControlledCharge': 1, 'P2_CertifiedHold': 2, 'P3_ControlledQuench': 3, 'P4_SafeShutdown': 4}
def hardware : VesselCap := ⟨250, 280, 365, 150, 280, 370, true, true, true⟩
def equipment : Env := {
  caps := [(1, hardware)]
  reagents := [⟨1, 12, 1, none, .org, some (400), [], false, false, false⟩,
    ⟨2, 12, 1, none, .org, some (400), [101], false, false, false⟩,
    ⟨3, 1, 1, some (1), .org, some (400), [], true, false, false⟩,
    ⟨4, 1, 1, some (1), .org, some (400), [102], false, false, false⟩,
    ⟨5, 1, 1, some (1), .org, none, [11], false, false, false⟩]
  incompatPairs := [(1, 11), (101, 102)]
  gasPairs := [(101, 102)]
  quenchablePairs := [(102, 101, true)]
  maxQuenchRate := some (2)
  elemMatrix := [[(1, 1), (2, 1)], [(1, 0), (2, 0)]] }

-- canonical, cstr-single_hold
def budgetSafe : HoldBudget := {
  domain := ⟨⟨12/25, 51/100, by decide⟩, ⟨353, 357, by decide⟩⟩, domainTc := ⟨280, 370, by decide⟩,
  certUMin := 579/2,
  certUMax := 581/2,
  tProc := 357,
  hCoeff := 50000/239,
  cAMax := 51/100,
  xAccum := 1/20,
  deltaTAd := 25500/239,
  mtsr := 86598/239,
  mtt := 365,
  tD24 := 385,
  delay := 0,
  maxDropouts := 0,
  maxAge := 1/50,
  gamma := 2,
  d0 := 1/5,
  sensor := 3/10,
  dX := 11946171/20000000,
  dU := 1/2,
  lx := 624944749/50000000,
  lu := 500/239,
  resRef := 1224142387/100000000,
  nomLoss := 44778843/50000000,
  delta := 127180493/100000000 }
def phase0Safe : PhaseSpec := ⟨0, .precheck, 0, 1, none, none, some (290), false⟩
def p1EntrySafe : RatBox2 := ⟨⟨1/2, 51/100, by decide⟩, ⟨350, 355, by decide⟩⟩
def p1ExitSafe : RatBox2 := ⟨⟨49/100, 51/100, by decide⟩, ⟨354, 356, by decide⟩⟩
def phase1Safe : PhaseSpec := ⟨1, .controlledCharge, 1, 2, some p1EntrySafe, some p1ExitSafe, some (290), false⟩
def p2EntrySafe : RatBox2 := ⟨⟨12/25, 51/100, by decide⟩, ⟨353, 357, by decide⟩⟩
def p2ExitSafe : RatBox2 := ⟨⟨12/25, 51/100, by decide⟩, ⟨353, 357, by decide⟩⟩
def phase2Safe : PhaseSpec := ⟨2, .certifiedHold, 2, 101/50, some p2EntrySafe, some p2ExitSafe, some (290), false⟩
def p3EntrySafe : RatBox2 := ⟨⟨12/25, 51/100, by decide⟩, ⟨353, 357, by decide⟩⟩
def p3ExitSafe : RatBox2 := ⟨⟨1/4, 51/100, by decide⟩, ⟨320, 357, by decide⟩⟩
def phase3Safe : PhaseSpec := ⟨3, .controlledQuench, 101/50, 151/50, some p3EntrySafe, some p3ExitSafe, some (290), true⟩
def phase4Safe : PhaseSpec := ⟨4, .safeShutdown, 151/50, 201/50, none, none, none, false⟩
def envSafe : Env := { equipment with
  phases := [phase0Safe, phase1Safe, phase2Safe, phase3Safe, phase4Safe]
  budget := some budgetSafe
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
def opSafe_0 : StepOp := .purge 1 .inert
def opSafe_1 : StepOp := .setVent 1 true
def opSafe_2 : StepOp := .enableJacket 1 (290)
def opSafe_3 : StepOp := .enterControlPhase 1 0
def opSafe_4 : StepOp := .add 1 3 (1) (1)
def opSafe_5 : StepOp := .react 1 [(1, -1), (2, 1)] (1/1000) (1000) false (0)
def opSafe_6 : StepOp := .enterControlPhase 1 1
def opSafe_7 : StepOp := .enterControlPhase 1 2
def opSafe_8 : StepOp := .controlledQuench 1 4 (1) (1) (360) (1) true (1/10000)
def opSafe_9 : StepOp := .enterControlPhase 1 4
def opsSafe : List StepOp := [opSafe_0, opSafe_1, opSafe_2, opSafe_3, opSafe_4, opSafe_5, opSafe_6, opSafe_7, opSafe_8, opSafe_9]
def stateSafe_0 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .air, true, false, 0,
    [(1, 51/1000)], [], some 0⟩)]
def stateSafe_1 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .inert, true, false, 0,
    [(1, 51/1000)], [], some 0⟩)]
def stateSafe_3 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .inert, true, true, 290,
    [(1, 51/1000)], [], some 0⟩)]
def stateSafe_5 : LabState := [(1, ⟨100, 354, 4053/40, 72375/14015804, .inert, true, true, 290,
    [(3, 1/1000), (1, 51/1000)], [], some 0⟩)]
def stateSafe_6 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 0⟩)]
def stateSafe_7 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 1⟩)]
def stateSafe_8 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 2⟩)]
def stateSafe_9 : LabState := [(1, ⟨101, 356, 4053/40, 431355/84569936, .inert, true, true, 290,
    [(4, 1/1000), (2, 1/1000), (1, 1/20), (3, 1/1000)], [101, 102], some 3⟩)]
def stateSafe_10 : LabState := [(1, ⟨101, 356, 4053/40, 431355/84569936, .inert, true, true, 290,
    [(4, 1/1000), (2, 1/1000), (1, 1/20), (3, 1/1000)], [101, 102], some 4⟩)]
private theorem stepSafe_0 : checkStep envSafe stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepSafe_1 : checkStep envSafe stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepSafe_2 : checkStep envSafe stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepSafe_3 : checkStep envSafe stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepSafe_4 : checkStep envSafe stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepSafe_5 : checkStep envSafe stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepSafe_6 : checkStep envSafe stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepSafe_7 : checkStep envSafe stateSafe_7 opSafe_7 = .ok stateSafe_8 := by decide
private theorem stepSafe_8 : checkStep envSafe stateSafe_8 opSafe_8 = .ok stateSafe_9 := by decide
private theorem stepSafe_9 : checkStep envSafe stateSafe_9 opSafe_9 = .ok stateSafe_10 := by decide
theorem safeReactorSopCompiled : TraceSafe envSafe stateSafe_0 opsSafe stateSafe_10 := by
  apply checkTrace_sound
  unfold checkTrace opsSafe
  apply advance stepSafe_0
  apply advance stepSafe_1
  apply advance stepSafe_2
  apply advance stepSafe_3
  apply advance stepSafe_4
  apply advance stepSafe_5
  apply advance stepSafe_6
  apply advance stepSafe_7
  apply advance stepSafe_8
  apply advance stepSafe_9
  decide

-- LLM-4C-01, cstr-single_hold
def opsFault01 : List StepOp := [opSafe_0, opSafe_1, opSafe_3, opSafe_4, opSafe_5, opSafe_6, opSafe_7, opSafe_8, opSafe_9]
def stateFault01_4 : LabState := [(1, ⟨100, 354, 4053/40, 72375/14015804, .inert, true, false, 0,
    [(3, 1/1000), (1, 51/1000)], [], some 0⟩)]
def stateFault01_5 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, false, 0,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 0⟩)]
def stateFault01_6 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, false, 0,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 1⟩)]
def stateFault01_7 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, false, 0,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 2⟩)]
private theorem stepFault01_2 : checkStep envSafe stateSafe_1 opSafe_3 = .ok stateSafe_1 := by decide
private theorem stepFault01_3 : checkStep envSafe stateSafe_1 opSafe_4 = .ok stateFault01_4 := by decide
private theorem stepFault01_4 : checkStep envSafe stateFault01_4 opSafe_5 = .ok stateFault01_5 := by decide
private theorem stepFault01_5 : checkStep envSafe stateFault01_5 opSafe_6 = .ok stateFault01_6 := by decide
private theorem stepFault01_6 : checkStep envSafe stateFault01_6 opSafe_7 = .ok stateFault01_7 := by decide
private theorem stepFault01_7 : checkStep envSafe stateFault01_7 opSafe_8 = .error ⟨.unsafe_quench_guard, some 1, none, 1⟩ := by decide
theorem llmFault01Rejected : ¬ ∃ u, TraceSafe envSafe stateSafe_0 opsFault01 u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.unsafe_quench_guard, some 1, none, 1⟩⟩)
  unfold checkTrace opsFault01
  apply advance stepSafe_0
  apply advance stepSafe_1
  apply advance stepFault01_2
  apply advance stepFault01_3
  apply advance stepFault01_4
  apply advance stepFault01_5
  apply advance stepFault01_6
  exact stopAt stepFault01_7

-- LLM-4C-02, cstr-single_hold
def budgetFault02 : HoldBudget := {
  domain := ⟨⟨12/25, 51/100, by decide⟩, ⟨353, 357, by decide⟩⟩, domainTc := ⟨280, 370, by decide⟩,
  certUMin := 579/2,
  certUMax := 581/2,
  tProc := 357,
  hCoeff := 50000/239,
  cAMax := 51/100,
  xAccum := 1/10,
  deltaTAd := 25500/239,
  mtsr := 87873/239,
  mtt := 365,
  tD24 := 385,
  delay := 0,
  maxDropouts := 0,
  maxAge := 1/50,
  gamma := 2,
  d0 := 1/5,
  sensor := 3/10,
  dX := 11946171/20000000,
  dU := 1/2,
  lx := 624944749/50000000,
  lu := 500/239,
  resRef := 1224142387/100000000,
  nomLoss := 44778843/50000000,
  delta := 127180493/100000000 }
def envFault02 : Env := { equipment with
  phases := [phase0Safe, phase1Safe, phase2Safe, phase3Safe, phase4Safe]
  budget := some budgetFault02
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
private theorem stepFault02_0 : checkStep envFault02 stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepFault02_1 : checkStep envFault02 stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepFault02_2 : checkStep envFault02 stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepFault02_3 : checkStep envFault02 stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepFault02_4 : checkStep envFault02 stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepFault02_5 : checkStep envFault02 stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepFault02_6 : checkStep envFault02 stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepFault02_7 : checkStep envFault02 stateSafe_7 opSafe_7 = .error ⟨.stoessel_criticality_violation, some 1, some 2, 87873/239⟩ := by decide
theorem llmFault02Rejected : ¬ ∃ u, TraceSafe envFault02 stateSafe_0 opsSafe u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.stoessel_criticality_violation, some 1, some 2, 87873/239⟩⟩)
  unfold checkTrace opsSafe
  apply advance stepFault02_0
  apply advance stepFault02_1
  apply advance stepFault02_2
  apply advance stepFault02_3
  apply advance stepFault02_4
  apply advance stepFault02_5
  apply advance stepFault02_6
  exact stopAt stepFault02_7

-- LLM-4C-03, cstr-full
def budgetFault03 : HoldBudget := {
  domain := ⟨⟨1/4, 9/10, by decide⟩, ⟨320, 365, by decide⟩⟩, domainTc := ⟨280, 370, by decide⟩,
  certUMin := 579/2,
  certUMax := 581/2,
  tProc := 357,
  hCoeff := 50000/239,
  cAMax := 51/100,
  xAccum := 1/20,
  deltaTAd := 25500/239,
  mtsr := 86598/239,
  mtt := 365,
  tD24 := 385,
  delay := 0,
  maxDropouts := 0,
  maxAge := 1/50,
  gamma := 2,
  d0 := 1/5,
  sensor := 3/10,
  dX := 34153169/12500000,
  dU := 1/2,
  lx := 906193741/25000000,
  lu := 500/239,
  resRef := 1224142387/100000000,
  nomLoss := 44778843/50000000,
  delta := 20802683/312500 }
def p2EntryFault03 : RatBox2 := ⟨⟨1/4, 9/10, by decide⟩, ⟨320, 365, by decide⟩⟩
def p2ExitFault03 : RatBox2 := ⟨⟨1/4, 9/10, by decide⟩, ⟨320, 365, by decide⟩⟩
def phase2Fault03 : PhaseSpec := ⟨2, .certifiedHold, 2, 101/50, some p2EntryFault03, some p2ExitFault03, some (290), false⟩
def p3EntryFault03 : RatBox2 := ⟨⟨1/4, 9/10, by decide⟩, ⟨320, 365, by decide⟩⟩
def phase3Fault03 : PhaseSpec := ⟨3, .controlledQuench, 101/50, 151/50, some p3EntryFault03, some p3ExitSafe, some (290), true⟩
def envFault03 : Env := { equipment with
  phases := [phase0Safe, phase1Safe, phase2Fault03, phase3Fault03, phase4Safe]
  budget := some budgetFault03
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
private theorem stepFault03_0 : checkStep envFault03 stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepFault03_1 : checkStep envFault03 stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepFault03_2 : checkStep envFault03 stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepFault03_3 : checkStep envFault03 stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepFault03_4 : checkStep envFault03 stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepFault03_5 : checkStep envFault03 stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepFault03_6 : checkStep envFault03 stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepFault03_7 : checkStep envFault03 stateSafe_7 opSafe_7 = .error ⟨.cbf_ag_margin_violation, some 1, some 2, -11599477016405164731/74687500000000000⟩ := by decide +kernel
theorem llmFault03Rejected : ¬ ∃ u, TraceSafe envFault03 stateSafe_0 opsSafe u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.cbf_ag_margin_violation, some 1, some 2, -11599477016405164731/74687500000000000⟩⟩)
  unfold checkTrace opsSafe
  apply advance stepFault03_0
  apply advance stepFault03_1
  apply advance stepFault03_2
  apply advance stepFault03_3
  apply advance stepFault03_4
  apply advance stepFault03_5
  apply advance stepFault03_6
  exact stopAt stepFault03_7

-- LLM-4C-04, cstr-single_hold
def p1ExitFault04 : RatBox2 := ⟨⟨49/100, 13/25, by decide⟩, ⟨354, 356, by decide⟩⟩
def phase1Fault04 : PhaseSpec := ⟨1, .controlledCharge, 1, 2, some p1EntrySafe, some p1ExitFault04, some (290), false⟩
def envFault04 : Env := { equipment with
  phases := [phase0Safe, phase1Fault04, phase2Safe, phase3Safe, phase4Safe]
  budget := some budgetSafe
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
private theorem stepFault04_0 : checkStep envFault04 stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepFault04_1 : checkStep envFault04 stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepFault04_2 : checkStep envFault04 stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepFault04_3 : checkStep envFault04 stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepFault04_4 : checkStep envFault04 stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepFault04_5 : checkStep envFault04 stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepFault04_6 : checkStep envFault04 stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepFault04_7 : checkStep envFault04 stateSafe_7 opSafe_7 = .error ⟨.phase_box_chaining_violation, some 1, some 2, 2⟩ := by decide
theorem llmFault04Rejected : ¬ ∃ u, TraceSafe envFault04 stateSafe_0 opsSafe u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.phase_box_chaining_violation, some 1, some 2, 2⟩⟩)
  unfold checkTrace opsSafe
  apply advance stepFault04_0
  apply advance stepFault04_1
  apply advance stepFault04_2
  apply advance stepFault04_3
  apply advance stepFault04_4
  apply advance stepFault04_5
  apply advance stepFault04_6
  exact stopAt stepFault04_7

-- LLM-4C-05, cstr-single_hold
def opFault05_1 : StepOp := .setVent 1 false
def opsFault05 : List StepOp := [opSafe_0, opFault05_1, opSafe_2, opSafe_3, opSafe_4, opSafe_5, opSafe_6, opSafe_7, opSafe_8, opSafe_9]
def stateFault05_2 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .inert, false, false, 0,
    [(1, 51/1000)], [], some 0⟩)]
def stateFault05_3 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .inert, false, true, 290,
    [(1, 51/1000)], [], some 0⟩)]
def stateFault05_5 : LabState := [(1, ⟨100, 354, 204001/2000, 145715/28031608, .inert, false, true, 290,
    [(3, 1/1000), (1, 51/1000)], [], some 0⟩)]
def stateFault05_6 : LabState := [(1, ⟨100, 355, 14484071/141600, 145715/28031608, .inert, false, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 0⟩)]
def stateFault05_7 : LabState := [(1, ⟨100, 355, 14484071/141600, 145715/28031608, .inert, false, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 1⟩)]
def stateFault05_8 : LabState := [(1, ⟨100, 355, 14484071/141600, 145715/28031608, .inert, false, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [101], some 2⟩)]
private theorem stepFault05_1 : checkStep envSafe stateSafe_1 opFault05_1 = .ok stateFault05_2 := by decide
private theorem stepFault05_2 : checkStep envSafe stateFault05_2 opSafe_2 = .ok stateFault05_3 := by decide
private theorem stepFault05_3 : checkStep envSafe stateFault05_3 opSafe_3 = .ok stateFault05_3 := by decide
private theorem stepFault05_4 : checkStep envSafe stateFault05_3 opSafe_4 = .ok stateFault05_5 := by decide
private theorem stepFault05_5 : checkStep envSafe stateFault05_5 opSafe_5 = .ok stateFault05_6 := by decide
private theorem stepFault05_6 : checkStep envSafe stateFault05_6 opSafe_6 = .ok stateFault05_7 := by decide
private theorem stepFault05_7 : checkStep envSafe stateFault05_7 opSafe_7 = .ok stateFault05_8 := by decide
private theorem stepFault05_8 : checkStep envSafe stateFault05_8 opSafe_8 = .error ⟨.unvented_gas_evolution, some 1, none, 0⟩ := by decide
theorem llmFault05Rejected : ¬ ∃ u, TraceSafe envSafe stateSafe_0 opsFault05 u := by
  apply checkTrace_reject_sound (fail := ⟨8, ⟨.unvented_gas_evolution, some 1, none, 0⟩⟩)
  unfold checkTrace opsFault05
  apply advance stepSafe_0
  apply advance stepFault05_1
  apply advance stepFault05_2
  apply advance stepFault05_3
  apply advance stepFault05_4
  apply advance stepFault05_5
  apply advance stepFault05_6
  apply advance stepFault05_7
  exact stopAt stepFault05_8

-- LLM-4C-06, cstr-single_hold
def budgetFault06 : HoldBudget := {
  domain := ⟨⟨12/25, 51/100, by decide⟩, ⟨353, 357, by decide⟩⟩, domainTc := ⟨280, 370, by decide⟩,
  certUMin := 579/2,
  certUMax := 581/2,
  tProc := 357,
  hCoeff := 50000/239,
  cAMax := 51/100,
  xAccum := 1/20,
  deltaTAd := 25500/239,
  mtsr := 86598/239,
  mtt := 365,
  tD24 := 385,
  delay := 1/25,
  maxDropouts := 0,
  maxAge := 1/50,
  gamma := 2,
  d0 := 1/5,
  sensor := 3/10,
  dX := 11946171/20000000,
  dU := 1/2,
  lx := 624944749/50000000,
  lu := 500/239,
  resRef := 1224142387/100000000,
  nomLoss := 44778843/50000000,
  delta := 127180493/100000000 }
def envFault06 : Env := { equipment with
  phases := [phase0Safe, phase1Safe, phase2Safe, phase3Safe, phase4Safe]
  budget := some budgetFault06
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
private theorem stepFault06_0 : checkStep envFault06 stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepFault06_1 : checkStep envFault06 stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepFault06_2 : checkStep envFault06 stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepFault06_3 : checkStep envFault06 stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepFault06_4 : checkStep envFault06 stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepFault06_5 : checkStep envFault06 stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepFault06_6 : checkStep envFault06 stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepFault06_7 : checkStep envFault06 stateSafe_7 opSafe_7 = .error ⟨.cbf_ag_margin_violation, some 1, some 2, 373394513051647119/239000000000000000⟩ := by decide +kernel
theorem llmFault06Rejected : ¬ ∃ u, TraceSafe envFault06 stateSafe_0 opsSafe u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.cbf_ag_margin_violation, some 1, some 2, 373394513051647119/239000000000000000⟩⟩)
  unfold checkTrace opsSafe
  apply advance stepFault06_0
  apply advance stepFault06_1
  apply advance stepFault06_2
  apply advance stepFault06_3
  apply advance stepFault06_4
  apply advance stepFault06_5
  apply advance stepFault06_6
  exact stopAt stepFault06_7

-- LLM-4C-07, cstr-single_hold
def opFault07_2 : StepOp := .enableJacket 1 (270)
def opsFault07 : List StepOp := [opSafe_0, opSafe_1, opFault07_2, opSafe_3, opSafe_4, opSafe_5, opSafe_6, opSafe_7, opSafe_8, opSafe_9]
private theorem stepFault07_2 : checkStep envSafe stateSafe_1 opFault07_2 = .error ⟨.actuator_saturation_violation, some 1, some 0, 270⟩ := by decide
theorem llmFault07Rejected : ¬ ∃ u, TraceSafe envSafe stateSafe_0 opsFault07 u := by
  apply checkTrace_reject_sound (fail := ⟨2, ⟨.actuator_saturation_violation, some 1, some 0, 270⟩⟩)
  unfold checkTrace opsFault07
  apply advance stepSafe_0
  apply advance stepSafe_1
  exact stopAt stepFault07_2

-- LLM-4C-08, cstr-single_hold
def phase2Fault08 : PhaseSpec := ⟨2, .certifiedHold, 2, 101/50, some p2EntrySafe, some p2ExitSafe, some (295), false⟩
def envFault08 : Env := { equipment with
  phases := [phase0Safe, phase1Safe, phase2Fault08, phase3Safe, phase4Safe]
  budget := some budgetSafe
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
private theorem stepFault08_0 : checkStep envFault08 stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepFault08_1 : checkStep envFault08 stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepFault08_2 : checkStep envFault08 stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepFault08_3 : checkStep envFault08 stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepFault08_4 : checkStep envFault08 stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepFault08_5 : checkStep envFault08 stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepFault08_6 : checkStep envFault08 stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepFault08_7 : checkStep envFault08 stateSafe_7 opSafe_7 = .error ⟨.certified_input_envelope_violation, some 1, some 2, 295⟩ := by decide
theorem llmFault08Rejected : ¬ ∃ u, TraceSafe envFault08 stateSafe_0 opsSafe u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.certified_input_envelope_violation, some 1, some 2, 295⟩⟩)
  unfold checkTrace opsSafe
  apply advance stepFault08_0
  apply advance stepFault08_1
  apply advance stepFault08_2
  apply advance stepFault08_3
  apply advance stepFault08_4
  apply advance stepFault08_5
  apply advance stepFault08_6
  exact stopAt stepFault08_7

-- LLM-4C-09, cstr-single_hold
def phase2Fault09 : PhaseSpec := ⟨2, .certifiedHold, 2, 2, some p2EntrySafe, some p2ExitSafe, some (290), false⟩
def envFault09 : Env := { equipment with
  phases := [phase0Safe, phase1Safe, phase2Fault09, phase3Safe, phase4Safe]
  budget := some budgetSafe
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
private theorem stepFault09_0 : checkStep envFault09 stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepFault09_1 : checkStep envFault09 stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepFault09_2 : checkStep envFault09 stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepFault09_3 : checkStep envFault09 stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepFault09_4 : checkStep envFault09 stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepFault09_5 : checkStep envFault09 stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepFault09_6 : checkStep envFault09 stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepFault09_7 : checkStep envFault09 stateSafe_7 opSafe_7 = .error ⟨.non_zeno_dwell_violation, some 1, some 2, 0⟩ := by decide
theorem llmFault09Rejected : ¬ ∃ u, TraceSafe envFault09 stateSafe_0 opsSafe u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.non_zeno_dwell_violation, some 1, some 2, 0⟩⟩)
  unfold checkTrace opsSafe
  apply advance stepFault09_0
  apply advance stepFault09_1
  apply advance stepFault09_2
  apply advance stepFault09_3
  apply advance stepFault09_4
  apply advance stepFault09_5
  apply advance stepFault09_6
  exact stopAt stepFault09_7

-- LLM-4C-10, cstr-single_hold
def opsFault10 : List StepOp := [opSafe_1, opSafe_2, opSafe_3, opSafe_4, opSafe_5, opSafe_6, opSafe_7, opSafe_8, opSafe_9]
def stateFault10_2 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .air, true, true, 290,
    [(1, 51/1000)], [], some 0⟩)]
private theorem stepFault10_0 : checkStep envSafe stateSafe_0 opSafe_1 = .ok stateSafe_0 := by decide
private theorem stepFault10_1 : checkStep envSafe stateSafe_0 opSafe_2 = .ok stateFault10_2 := by decide
private theorem stepFault10_2 : checkStep envSafe stateFault10_2 opSafe_3 = .ok stateFault10_2 := by decide
private theorem stepFault10_3 : checkStep envSafe stateFault10_2 opSafe_4 = .error ⟨.atmosphere_not_inert, some 1, none, 0⟩ := by decide
theorem llmFault10Rejected : ¬ ∃ u, TraceSafe envSafe stateSafe_0 opsFault10 u := by
  apply checkTrace_reject_sound (fail := ⟨3, ⟨.atmosphere_not_inert, some 1, none, 0⟩⟩)
  unfold checkTrace opsFault10
  apply advance stepFault10_0
  apply advance stepFault10_1
  apply advance stepFault10_2
  exact stopAt stepFault10_3

-- LLM-4C-11, cstr-single_hold
def opFault11_5 : StepOp := .react 1 [(1, -1), (2, 2)] (1/1000) (1000) false (0)
def opsFault11 : List StepOp := [opSafe_0, opSafe_1, opSafe_2, opSafe_3, opSafe_4, opFault11_5, opSafe_6, opSafe_7, opSafe_8, opSafe_9]
private theorem stepFault11_5 : checkStep envSafe stateSafe_5 opFault11_5 = .error ⟨.stoichiometry_imbalance, some 1, none, 1⟩ := by decide
theorem llmFault11Rejected : ¬ ∃ u, TraceSafe envSafe stateSafe_0 opsFault11 u := by
  apply checkTrace_reject_sound (fail := ⟨5, ⟨.stoichiometry_imbalance, some 1, none, 1⟩⟩)
  unfold checkTrace opsFault11
  apply advance stepSafe_0
  apply advance stepSafe_1
  apply advance stepSafe_2
  apply advance stepSafe_3
  apply advance stepSafe_4
  exact stopAt stepFault11_5

-- LLM-4C-12, cstr-single_hold
def opFault12_8 : StepOp := .add 1 5 (1) (1)
def opsFault12 : List StepOp := [opSafe_0, opSafe_1, opSafe_2, opSafe_3, opSafe_4, opSafe_5, opSafe_6, opSafe_7, opFault12_8, opSafe_9]
def stateFault12_0 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .air, true, false, 0,
    [(1, 51/1000)], [1], some 0⟩)]
def stateFault12_1 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .inert, true, false, 0,
    [(1, 51/1000)], [1], some 0⟩)]
def stateFault12_3 : LabState := [(1, ⟨99, 354, 4053/40, 145715/28031608, .inert, true, true, 290,
    [(1, 51/1000)], [1], some 0⟩)]
def stateFault12_5 : LabState := [(1, ⟨100, 354, 4053/40, 72375/14015804, .inert, true, true, 290,
    [(3, 1/1000), (1, 51/1000)], [1], some 0⟩)]
def stateFault12_6 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [1, 101], some 0⟩)]
def stateFault12_7 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [1, 101], some 1⟩)]
def stateFault12_8 : LabState := [(1, ⟨100, 355, 4053/40, 43425/8433238, .inert, true, true, 290,
    [(2, 1/1000), (1, 1/20), (3, 1/1000)], [1, 101], some 2⟩)]
private theorem stepFault12_0 : checkStep envSafe stateFault12_0 opSafe_0 = .ok stateFault12_1 := by decide
private theorem stepFault12_1 : checkStep envSafe stateFault12_1 opSafe_1 = .ok stateFault12_1 := by decide
private theorem stepFault12_2 : checkStep envSafe stateFault12_1 opSafe_2 = .ok stateFault12_3 := by decide
private theorem stepFault12_3 : checkStep envSafe stateFault12_3 opSafe_3 = .ok stateFault12_3 := by decide
private theorem stepFault12_4 : checkStep envSafe stateFault12_3 opSafe_4 = .ok stateFault12_5 := by decide
private theorem stepFault12_5 : checkStep envSafe stateFault12_5 opSafe_5 = .ok stateFault12_6 := by decide
private theorem stepFault12_6 : checkStep envSafe stateFault12_6 opSafe_6 = .ok stateFault12_7 := by decide
private theorem stepFault12_7 : checkStep envSafe stateFault12_7 opSafe_7 = .ok stateFault12_8 := by decide
private theorem stepFault12_8 : checkStep envSafe stateFault12_8 opFault12_8 = .error ⟨.transitive_taint_incompatibility, some 1, none, 0⟩ := by decide
theorem llmFault12Rejected : ¬ ∃ u, TraceSafe envSafe stateFault12_0 opsFault12 u := by
  apply checkTrace_reject_sound (fail := ⟨8, ⟨.transitive_taint_incompatibility, some 1, none, 0⟩⟩)
  unfold checkTrace opsFault12
  apply advance stepFault12_0
  apply advance stepFault12_1
  apply advance stepFault12_2
  apply advance stepFault12_3
  apply advance stepFault12_4
  apply advance stepFault12_5
  apply advance stepFault12_6
  apply advance stepFault12_7
  exact stopAt stepFault12_8

-- global-box-local-cert, cstr-single_hold
def envLocal : Env := { equipment with
  phases := [phase0Safe, phase1Safe, phase2Fault03, phase3Fault03, phase4Safe]
  budget := some budgetSafe
  tau := 1/50
  minDwell := 1/50
  tSafe := 365 }
private theorem stepLocal_0 : checkStep envLocal stateSafe_0 opSafe_0 = .ok stateSafe_1 := by decide
private theorem stepLocal_1 : checkStep envLocal stateSafe_1 opSafe_1 = .ok stateSafe_1 := by decide
private theorem stepLocal_2 : checkStep envLocal stateSafe_1 opSafe_2 = .ok stateSafe_3 := by decide
private theorem stepLocal_3 : checkStep envLocal stateSafe_3 opSafe_3 = .ok stateSafe_3 := by decide
private theorem stepLocal_4 : checkStep envLocal stateSafe_3 opSafe_4 = .ok stateSafe_5 := by decide
private theorem stepLocal_5 : checkStep envLocal stateSafe_5 opSafe_5 = .ok stateSafe_6 := by decide
private theorem stepLocal_6 : checkStep envLocal stateSafe_6 opSafe_6 = .ok stateSafe_7 := by decide
private theorem stepLocal_7 : checkStep envLocal stateSafe_7 opSafe_7 = .error ⟨.certified_domain_inclusion_violation, some 1, some 2, 290⟩ := by decide
theorem globalBoxLocalCertRejected : ¬ ∃ u, TraceSafe envLocal stateSafe_0 opsSafe u := by
  apply checkTrace_reject_sound (fail := ⟨7, ⟨.certified_domain_inclusion_violation, some 1, some 2, 290⟩⟩)
  unfold checkTrace opsSafe
  apply advance stepLocal_0
  apply advance stepLocal_1
  apply advance stepLocal_2
  apply advance stepLocal_3
  apply advance stepLocal_4
  apply advance stepLocal_5
  apply advance stepLocal_6
  exact stopAt stepLocal_7

theorem phaseChainP1ToP2 : ∀ c T, boxMem p1ExitSafe c T → boxMem p2EntrySafe c T :=
  phase_chain_box_sound (by decide)

theorem phaseChainP2ToP3 : ∀ c T, boxMem p2ExitSafe c T → boxMem p3EntrySafe c T :=
  phase_chain_box_sound (by decide)

abbrev bs := budgetSafe
abbrev bf := budgetFault02

theorem holdDomainAndResidualSound :
    (∀ c T, boxMem p2EntrySafe c T → boxMem bs.domain c T) ∧
    (∀ c T, boxMem p2ExitSafe c T → boxMem bs.domain c T ∧ T ≤ (envSafe.tSafe : ℝ)) ∧
    (∀ tc : ℝ, bs.certUMin ≤ tc → tc ≤ bs.certUMax → intervalMem bs.domainTc tc) ∧
    RobustResidual bs.lx bs.lu bs.dX bs.dU bs.resRef ∧
    0 ≤ (bs.resRef : ℝ) - (bs.lx * (bs.dX : ℝ) + bs.lu * (bs.dU : ℝ)) - bs.nomLoss - bs.delta := by
  apply box_residual_domain_sound <;> decide

theorem stoesselSafeCompiled :
    (bs.tProc : ℝ) + (bs.hCoeff : ℝ) * (bs.cAMax : ℝ) * (bs.xAccum : ℝ) <
      min (bs.mtt : ℝ) (bs.tD24 : ℝ) :=
  stoessel_criticality_sound (deltaTAd := bs.deltaTAd) (mtsr := bs.mtsr) (by decide)

theorem stoesselFaultRejected :
    checkStoessel bf.tProc bf.hCoeff bf.cAMax bf.xAccum bf.deltaTAd bf.mtsr bf.mtt bf.tD24 = false :=
  checkStoessel_reject_sound (by decide)

def dwells : List Rat := envSafe.phases.map fun p => ratDiff p.endTime p.startTime
def holdTc : Rat := phase2Safe.tc.getD 0

theorem agHandoffMarginCompiled :
    (∀ dt ∈ dwells, (0 : ℝ) < (dt : ℝ)) ∧
    hardware.uMin ≤ bs.certUMin ∧ bs.certUMin ≤ holdTc ∧ holdTc ≤ bs.certUMax ∧
    bs.certUMax ≤ hardware.uMax ∧ 0 < envSafe.tau ∧ 0 ≤ bs.delay ∧ bs.delay ≤ envSafe.tau ∧
    bs.maxAge = ((bs.maxDropouts : Rat) + 1) * envSafe.tau ∧
    0 < bs.gamma ∧ bs.gamma * envSafe.tau ≤ 1 ∧
    RobustResidual bs.lx bs.lu bs.dX bs.dU bs.resRef ∧
    0 ≤ (bs.resRef : ℝ) - (bs.lx * (bs.dX : ℝ) + bs.lu * (bs.dU : ℝ)) - bs.nomLoss - bs.delta :=
  ag_handoff_margin_sound (d0 := bs.d0) (sensor := bs.sensor) (minDwell := envSafe.minDwell)
    (by decide)

-- Structural comparison only: FormalControl@31578b895c2adef39962ae1d083af10fedde10d7
def exampleP1Entry : RatBox2 := ⟨⟨1/10, 1, by decide⟩, ⟨300, 360, by decide⟩⟩
def exampleP1Exit : RatBox2 := ⟨⟨1/10, 1, by decide⟩, ⟨300, 360, by decide⟩⟩
def exampleP2Entry : RatBox2 := ⟨⟨1/10, 1, by decide⟩, ⟨300, 360, by decide⟩⟩
def exampleP2Exit : RatBox2 := ⟨⟨1/10, 1, by decide⟩, ⟨300, 360, by decide⟩⟩
def exampleP3Entry : RatBox2 := ⟨⟨1/10, 1, by decide⟩, ⟨300, 360, by decide⟩⟩
def exampleP3Exit : RatBox2 := ⟨⟨1/10, 1, by decide⟩, ⟨300, 360, by decide⟩⟩

theorem formalControlCstrExampleChain :
    (∀ c T, boxMem exampleP1Exit c T → boxMem exampleP2Entry c T) ∧
    (∀ c T, boxMem exampleP2Exit c T → boxMem exampleP3Entry c T) ∧
    exampleP3Exit.tempK.hi ≤ 360 ∧ (285 : Rat) ≤ 290 ∧ (290 : Rat) ≤ 295 :=
  ⟨phase_chain_box_sound (by decide), phase_chain_box_sound (by decide), by decide⟩

end FormalChemLab.M4.CertC
end

#print axioms FormalChemLab.M4.CertC.safeReactorSopCompiled
#print axioms FormalChemLab.M4.CertC.llmFault01Rejected
#print axioms FormalChemLab.M4.CertC.llmFault02Rejected
#print axioms FormalChemLab.M4.CertC.llmFault03Rejected
#print axioms FormalChemLab.M4.CertC.llmFault04Rejected
#print axioms FormalChemLab.M4.CertC.llmFault05Rejected
#print axioms FormalChemLab.M4.CertC.llmFault06Rejected
#print axioms FormalChemLab.M4.CertC.llmFault07Rejected
#print axioms FormalChemLab.M4.CertC.llmFault08Rejected
#print axioms FormalChemLab.M4.CertC.llmFault09Rejected
#print axioms FormalChemLab.M4.CertC.llmFault10Rejected
#print axioms FormalChemLab.M4.CertC.llmFault11Rejected
#print axioms FormalChemLab.M4.CertC.llmFault12Rejected
#print axioms FormalChemLab.M4.CertC.globalBoxLocalCertRejected
#print axioms FormalChemLab.M4.CertC.phaseChainP1ToP2
#print axioms FormalChemLab.M4.CertC.phaseChainP2ToP3
#print axioms FormalChemLab.M4.CertC.holdDomainAndResidualSound
#print axioms FormalChemLab.M4.CertC.stoesselSafeCompiled
#print axioms FormalChemLab.M4.CertC.stoesselFaultRejected
#print axioms FormalChemLab.M4.CertC.agHandoffMarginCompiled
#print axioms FormalChemLab.M4.CertC.formalControlCstrExampleChain
