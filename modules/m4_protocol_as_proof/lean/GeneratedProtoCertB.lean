module

public import Mathlib
public import ProtocolFoundations
import all ProtocolFoundations
import all Batteries.Data.Except

public section
namespace FormalChemLab.M4.CertB

set_option autoImplicit false
set_option maxHeartbeats 3000000
attribute [local semireducible] Rat.add Rat.mul Rat.inv

-- Reagent IDs are PubChem CIDs. Missing stock densities use an unused positive value.
-- Only the sealed gas fixture uses the synthetic boiling bounds.
def fixture (sealedGas : Bool) : Env where
  caps := [(0, ⟨100, 270, 330, 150, 280, 315, true, true, true⟩), (1, ⟨100, 270, 330, 150, 280, 315, true, true, true⟩)]
  reagents := [
    ⟨702, (4607/100), (7893/10000), none, .volatile, (some (35139/100)), [4], false, false, true⟩,
    ⟨962, (3603/200), 1, none, .aq, (some (93281/250)), [100], false, false, true⟩,
    ⟨313, (1823/50), 1, (some 1), .aq, (if sealedGas then (some 350) else none), [1], false, false, true⟩,
    ⟨28112, 38, (23/25), (some (1/10)), .solid, none, [35], true, true, false⟩,
    ⟨8929, (49007/1000), 1, (some 1), .aq, none, [11], false, false, true⟩,
    ⟨24758, (239977/10000), 1, (some (1/10)), .solid, none, [35], true, true, false⟩,
    ⟨516892, (84007/1000), 1, (some (1/10)), .aq, (if sealedGas then (some 350) else none), [62], false, false, true⟩,
    ⟨33557, (6501/100), 1, (some (1/10)), .aq, none, [8], false, false, true⟩,
    ⟨23665760, (1861/25), 1, (some (1/10)), .aq, none, [44], false, false, true⟩,
    ⟨24386, (11897/100), (41/25), (some (1/10)), .volatile, (some (6983/20)), [40], true, true, false⟩,
    ⟨8028, (7211/100), (8833/10000), none, .volatile, (some (6763/20)), [14], false, false, false⟩,
    ⟨53627823, (641/10), 1, (some (5/2)), .org, none, [35], true, true, false⟩]
  incompatPairs := [(1, 4), (1, 7), (1, 8), (1, 10), (1, 11), (1, 14), (1, 17), (1, 22), (1, 35), (1, 39), (1, 44), (1, 45), (1, 46), (1, 59), (1, 61), (1, 62), (1, 100), (2, 4), (4, 35), (4, 40), (4, 42), (4, 44), (5, 35), (8, 44), (8, 62), (8, 100), (10, 100), (11, 44), (11, 46), (11, 100), (14, 35), (14, 44), (16, 44), (17, 100), (18, 100), (22, 100), (27, 35), (29, 44), (35, 44), (35, 61), (35, 100), (38, 100), (39, 100), (40, 100), (42, 100), (44, 62), (44, 100), (45, 100), (59, 100), (61, 100), (62, 100)]
  gasPairs := [(1, 7), (1, 8), (1, 10), (1, 11), (1, 14), (1, 17), (1, 22), (1, 35), (1, 39), (1, 44), (1, 45), (1, 46), (1, 59), (1, 62), (1, 100), (2, 4), (4, 35), (4, 40), (4, 42), (4, 44), (5, 35), (8, 44), (8, 62), (8, 100), (10, 100), (11, 44), (11, 46), (11, 100), (14, 35), (14, 44), (16, 44), (17, 100), (18, 100), (22, 100), (27, 35), (29, 44), (35, 44), (35, 61), (35, 100), (38, 100), (39, 100), (40, 100), (42, 100), (44, 62), (44, 100), (45, 100), (59, 100), (62, 100)]
  quenchablePairs := [(1, 62, true)]
  maxQuenchRate := (some 2)

private theorem advance {e : Env} {s t : LabState} {op : StepOp}
    {i : Nat} {ops : List StepOp} (h : checkStep e s op = .ok t) :
    checkTraceAux e i s (op :: ops) = checkTraceAux e (i + 1) t ops := by
  rw [checkTraceAux, h]

-- wash_and_reuse
def state0 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state1 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state2 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(702, (7893/460700))], [4], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state3 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [4], none⟩),
    (1, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(702, (7893/460700))], [4], none⟩)]

def state4 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [100], none⟩),
    (1, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(702, (7893/460700))], [4], none⟩)]

def state5 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(8028, (8833/721100))], [100, 14], none⟩),
    (1, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(702, (7893/460700))], [4], none⟩)]

private theorem step0 :
    checkStep (fixture false) state0 (.setVent 0 true) = .ok state0 := by decide

private theorem step1 :
    checkStep (fixture false) state0 (.purge 0 .inert) = .ok state1 := by decide

private theorem step2 :
    checkStep (fixture false) state1 (.add 0 702 1 1) = .ok state2 := by decide

private theorem step3 :
    checkStep (fixture false) state2 (.transfer 0 1 1) = .ok state3 := by decide

private theorem step4 :
    checkStep (fixture false) state3 (.cleanVessel 0 962 1) = .ok state4 := by decide

private theorem step5 :
    checkStep (fixture false) state4 (.add 0 8028 1 1) = .ok state5 := by decide

theorem safeWashCompiled :
    TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 702 1 1, .transfer 0 1 1, .cleanVessel 0 962 1, .add 0 8028 1 1] state5 := by
  apply checkTrace_sound
  rw [checkTrace, advance step0, advance step1, advance step2, advance step3, advance step4, advance step5]
  decide

-- controlled_quench
def state6 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, true, 290, [], [], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state7 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, true, 290, [(516892, (1/10000))], [62], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state8 : LabState := [
    (0, ⟨2, 299, (4053/40), (141855/35514622), .inert, true, true, 290, [(313, (1/1000)), (516892, (1/10000))], [62, 1], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

private theorem step6 :
    checkStep (fixture false) state1 (.enableJacket 0 290) = .ok state6 := by decide

private theorem step7 :
    checkStep (fixture false) state6 (.add 0 516892 1 1) = .ok state7 := by decide

private theorem step8 :
    checkStep (fixture false) state7 (.controlledQuench 0 313 1 1 305 1 true (1/10000)) = .ok state8 := by decide

theorem safeQuenchCompiled :
    TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .enableJacket 0 290, .add 0 516892 1 1, .controlledQuench 0 313 1 1 305 1 true (1/10000)] state8 := by
  apply checkTrace_sound
  rw [checkTrace, advance step0, advance step1, advance step6, advance step7, advance step8]
  decide

-- direct_NaCN
def state9 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .air, true, false, 0, [(313, (1/1000))], [1], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

private theorem step9 :
    checkStep (fixture false) state0 (.add 0 313 1 1) = .ok state9 := by decide

private theorem step10 :
    checkStep (fixture false) state9 (.add 0 8929 1 1) = .error ⟨.pairwise_incompatibility, some 0, none, 0⟩ := by decide

theorem faultDirectPairwiseRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .add 0 8929 1 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .add 0 8929 1 1] =
      .error ⟨2, ⟨.pairwise_incompatibility, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step9, checkTraceAux, step10]
  exact checkTrace_reject_sound h

-- direct_NaOCl
private theorem step11 :
    checkStep (fixture false) state9 (.add 0 23665760 1 1) = .error ⟨.pairwise_incompatibility, some 0, none, 0⟩ := by decide

theorem faultDirectHypochloriteRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .add 0 23665760 1 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .add 0 23665760 1 1] =
      .error ⟨2, ⟨.pairwise_incompatibility, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step9, checkTraceAux, step11]
  exact checkTrace_reject_sound h

-- direct_NaN3
private theorem step12 :
    checkStep (fixture false) state9 (.add 0 33557 1 1) = .error ⟨.pairwise_incompatibility, some 0, none, 0⟩ := by decide

theorem faultDirectAzideRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .add 0 33557 1 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .add 0 33557 1 1] =
      .error ⟨2, ⟨.pairwise_incompatibility, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step9, checkTraceAux, step12]
  exact checkTrace_reject_sound h

-- FI-4B-1
def state10 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [1], none⟩),
    (1, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(313, (1/1000))], [1], none⟩)]

private theorem step13 :
    checkStep (fixture false) state9 (.transfer 0 1 1) = .ok state10 := by decide

private theorem step14 :
    checkStep (fixture false) state10 (.add 0 8929 1 1) = .error ⟨.transitive_taint_incompatibility, some 0, none, 0⟩ := by decide

theorem faultTransitiveTaintRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .transfer 0 1 1, .add 0 8929 1 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .add 0 313 1 1, .transfer 0 1 1, .add 0 8929 1 1] =
      .error ⟨3, ⟨.transitive_taint_incompatibility, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step9, advance step13, checkTraceAux, step14]
  exact checkTrace_reject_sound h

theorem acidTaintPersistsWithoutClean :
    1 ∈ (getVessel state10 0).taint ∧ (getVessel state10 0).contents = [] := by
  have h : checkTrace (fixture false) state9 [.transfer 0 1 1] = .ok state10 := by
    rw [checkTrace, advance step13]
    decide
  exact ⟨taint_monotone_without_clean h (by decide) (by decide), by decide⟩

-- moisture_n-BuLi
def state11 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(962, (200/3603))], [100], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state12 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [100], none⟩),
    (1, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(962, (200/3603))], [100], none⟩)]

private theorem step15 :
    checkStep (fixture false) state1 (.add 0 962 1 1) = .ok state11 := by decide

private theorem step16 :
    checkStep (fixture false) state11 (.transfer 0 1 1) = .ok state12 := by decide

private theorem step17 :
    checkStep (fixture false) state12 (.add 0 53627823 1 1) = .error ⟨.moisture_contamination, some 0, none, 0⟩ := by decide

theorem faultMoistureContaminationRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 962 1 1, .transfer 0 1 1, .add 0 53627823 1 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 962 1 1, .transfer 0 1 1, .add 0 53627823 1 1] =
      .error ⟨4, ⟨.moisture_contamination, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step15, advance step16, checkTraceAux, step17]
  exact checkTrace_reject_sound h

-- moisture_LiAlH4
private theorem step18 :
    checkStep (fixture false) state12 (.add 0 28112 1 1) = .error ⟨.moisture_contamination, some 0, none, 0⟩ := by decide

theorem faultMoistureAluminateRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 962 1 1, .transfer 0 1 1, .add 0 28112 1 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 962 1 1, .transfer 0 1 1, .add 0 28112 1 1] =
      .error ⟨4, ⟨.moisture_contamination, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step15, advance step16, checkTraceAux, step18]
  exact checkTrace_reject_sound h

-- moisture_SOCl2
private theorem step19 :
    checkStep (fixture false) state12 (.add 0 24386 1 1) = .error ⟨.moisture_contamination, some 0, none, 0⟩ := by decide

theorem faultMoistureThionylChlorideRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 962 1 1, .transfer 0 1 1, .add 0 24386 1 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 962 1 1, .transfer 0 1 1, .add 0 24386 1 1] =
      .error ⟨4, ⟨.moisture_contamination, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step15, advance step16, checkTraceAux, step19]
  exact checkTrace_reject_sound h

-- FI-4B-2
def state13 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(24758, (1/10000))], [35], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state14 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [35], none⟩),
    (1, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(24758, (1/10000))], [35], none⟩)]

private theorem step20 :
    checkStep (fixture false) state1 (.add 0 24758 1 1) = .ok state13 := by decide

private theorem step21 :
    checkStep (fixture false) state13 (.transfer 0 1 1) = .ok state14 := by decide

private theorem step22 :
    checkStep (fixture false) state14 (.cleanVessel 0 962 1) = .error ⟨.incompatible_wash_solvent, some 0, none, 0⟩ := by decide

theorem faultIncompatibleWashRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 24758 1 1, .transfer 0 1 1, .cleanVessel 0 962 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 24758 1 1, .transfer 0 1 1, .cleanVessel 0 962 1] =
      .error ⟨4, ⟨.incompatible_wash_solvent, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step20, advance step21, checkTraceAux, step22]
  exact checkTrace_reject_sound h

-- wash_LiAlH4
def state15 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(28112, (1/10000))], [35], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state16 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [35], none⟩),
    (1, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(28112, (1/10000))], [35], none⟩)]

private theorem step23 :
    checkStep (fixture false) state1 (.add 0 28112 1 1) = .ok state15 := by decide

private theorem step24 :
    checkStep (fixture false) state15 (.transfer 0 1 1) = .ok state16 := by decide

private theorem step25 :
    checkStep (fixture false) state16 (.cleanVessel 0 962 1) = .error ⟨.incompatible_wash_solvent, some 0, none, 0⟩ := by decide

theorem faultAluminateWashRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 28112 1 1, .transfer 0 1 1, .cleanVessel 0 962 1] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 28112 1 1, .transfer 0 1 1, .cleanVessel 0 962 1] =
      .error ⟨4, ⟨.incompatible_wash_solvent, some 0, none, 0⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step23, advance step24, checkTraceAux, step25]
  exact checkTrace_reject_sound h

-- sealed_gas
def state17 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .air, false, false, 0, [], [], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state18 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, false, false, 0, [], [], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state19 : LabState := [
    (0, ⟨0, 298, (4053/40), (72375/17697922), .inert, false, true, 290, [], [], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

def state20 : LabState := [
    (0, ⟨1, 298, (6755/66), (72375/17697922), .inert, false, true, 290, [(516892, (1/10000))], [62], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

private theorem step26 :
    checkStep (fixture true) state0 (.setVent 0 false) = .ok state17 := by decide

private theorem step27 :
    checkStep (fixture true) state17 (.purge 0 .inert) = .ok state18 := by decide

private theorem step28 :
    checkStep (fixture true) state18 (.enableJacket 0 290) = .ok state19 := by decide

private theorem step29 :
    checkStep (fixture true) state19 (.add 0 516892 1 1) = .ok state20 := by decide

private theorem step30 :
    checkStep (fixture true) state20 (.controlledQuench 0 313 1 1 305 1 true (1/10000)) = .error ⟨.unvented_gas_evolution, some 0, none, (1/10000)⟩ := by decide

theorem faultUnventedGasRejected :
    ¬ ∃ t, TraceSafe (fixture true) state0 [.setVent 0 false, .purge 0 .inert, .enableJacket 0 290, .add 0 516892 1 1, .controlledQuench 0 313 1 1 305 1 true (1/10000)] t := by
  have h : checkTrace (fixture true) state0 [.setVent 0 false, .purge 0 .inert, .enableJacket 0 290, .add 0 516892 1 1, .controlledQuench 0 313 1 1 305 1 true (1/10000)] =
      .error ⟨4, ⟨.unvented_gas_evolution, some 0, none, (1/10000)⟩⟩ := by
    rw [checkTrace, advance step26, advance step27, advance step28, advance step29, checkTraceAux, step30]
  exact checkTrace_reject_sound h

-- quench_no_cooling
def state21 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, false, 0, [(516892, (1/10000))], [62], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

private theorem step31 :
    checkStep (fixture false) state1 (.add 0 516892 1 1) = .ok state21 := by decide

private theorem step32 :
    checkStep (fixture false) state21 (.controlledQuench 0 313 1 1 305 1 true (1/10000)) = .error ⟨.unsafe_quench_guard, some 0, none, 1⟩ := by decide

theorem faultMissingJacketRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 516892 1 1, .controlledQuench 0 313 1 1 305 1 true (1/10000)] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .add 0 516892 1 1, .controlledQuench 0 313 1 1 305 1 true (1/10000)] =
      .error ⟨3, ⟨.unsafe_quench_guard, some 0, none, 1⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step31, checkTraceAux, step32]
  exact checkTrace_reject_sound h

-- quench_rate
private theorem step33 :
    checkStep (fixture false) state7 (.controlledQuench 0 313 1 3 305 1 true (1/10000)) = .error ⟨.unsafe_quench_guard, some 0, none, 3⟩ := by decide

theorem faultExcessRateRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .enableJacket 0 290, .add 0 516892 1 1, .controlledQuench 0 313 1 3 305 1 true (1/10000)] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .enableJacket 0 290, .add 0 516892 1 1, .controlledQuench 0 313 1 3 305 1 true (1/10000)] =
      .error ⟨4, ⟨.unsafe_quench_guard, some 0, none, 3⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step6, advance step7, checkTraceAux, step33]
  exact checkTrace_reject_sound h

-- quench_order
def state22 : LabState := [
    (0, ⟨1, 298, (4053/40), (26055/6435608), .inert, true, true, 290, [(313, (1/1000))], [1], none⟩),
    (1, ⟨0, 298, (4053/40), (72375/17697922), .inert, true, false, 0, [], [], none⟩)]

private theorem step34 :
    checkStep (fixture false) state6 (.add 0 313 1 1) = .ok state22 := by decide

private theorem step35 :
    checkStep (fixture false) state22 (.controlledQuench 0 516892 1 1 305 1 true (1/10000)) = .error ⟨.unsafe_quench_guard, some 0, none, 1⟩ := by decide

theorem faultUnsafeQuenchRejected :
    ¬ ∃ t, TraceSafe (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .enableJacket 0 290, .add 0 313 1 1, .controlledQuench 0 516892 1 1 305 1 true (1/10000)] t := by
  have h : checkTrace (fixture false) state0 [.setVent 0 true, .purge 0 .inert, .enableJacket 0 290, .add 0 313 1 1, .controlledQuench 0 516892 1 1 305 1 true (1/10000)] =
      .error ⟨4, ⟨.unsafe_quench_guard, some 0, none, 1⟩⟩ := by
    rw [checkTrace, advance step0, advance step1, advance step6, advance step34, checkTraceAux, step35]
  exact checkTrace_reject_sound h

#print axioms safeWashCompiled
#print axioms safeQuenchCompiled
#print axioms faultDirectPairwiseRejected
#print axioms faultDirectHypochloriteRejected
#print axioms faultDirectAzideRejected
#print axioms faultTransitiveTaintRejected
#print axioms faultMoistureContaminationRejected
#print axioms faultMoistureAluminateRejected
#print axioms faultMoistureThionylChlorideRejected
#print axioms faultIncompatibleWashRejected
#print axioms faultAluminateWashRejected
#print axioms faultUnventedGasRejected
#print axioms faultMissingJacketRejected
#print axioms faultExcessRateRejected
#print axioms faultUnsafeQuenchRejected
#print axioms acidTaintPersistsWithoutClean

end FormalChemLab.M4.CertB
end
