module

public import Mathlib
public import ProtocolFoundations
import all ProtocolFoundations
import all Batteries.Data.Except

set_option autoImplicit false
set_option maxHeartbeats 3000000
public section
namespace FormalChemLab.M4.CertA

attribute [local semireducible] Rat.add Rat.mul Rat.inv

private theorem advance {e : Env} {s t : LabState} {op : StepOp} {i : Nat} {ops : List StepOp}
    (h : checkStep e s op = .ok t) :
    checkTraceAux e i s (op :: ops) = checkTraceAux e (i + 1) t ops := by
  rw [checkTraceAux, h]

-- Only feeds reached before or at the rejection require reagent data.
-- Identical equipment traces: XDL_2_5ax_Synthesis.xdl, XDL_2_5bx_Synthesis.xdl
namespace RealXdlCompiledData

-- Vessel ids: ['C815', 'flask_CHCl3', 'flask_dcm', 'rotavap']
-- Reagent ids: ['TFA', 'crown_ether', 'dcm', 'isocyanate', 'nmr_standard']
def env : Env := {
  caps := [(0, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (1, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (2, ⟨1000, 250, 450, 150, 280, 370, true, false, false⟩),
           (3, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩)]
  reagents := []
}

def st0 : LabState :=
  [(0, ⟨0, (5963/20), (4053/40), (1447500/354136607), .air, false, false, 0, [], [], none⟩),
   (1, ⟨0, (5963/20), (4053/40), (1447500/354136607), .air, false, false, 0, [], [], none⟩),
   (2, ⟨0, (5963/20), (4053/40), (14475000/354136607), .air, false, false, 0, [], [], none⟩),
   (3, ⟨0, (5963/20), (4053/40), (289500/32194237), .air, false, false, 0, [], [], none⟩)]

def op0 : StepOp := .evaporate 3 0 (6263/20)
def op1 : StepOp := .add 3 4 10 1
def op2 : StepOp := .stir 3 5
def op3 : StepOp := .add 3 1 10 1
def op4 : StepOp := .add 3 0 10 1
def op5 : StepOp := .add 3 3 12 1
def op6 : StepOp := .evaporate 3 0 (6263/20)
def op7 : StepOp := .add 3 2 10 1
def op8 : StepOp := .stir 3 960
def op9 : StepOp := .evaporate 3 0 (6263/20)
def op10 : StepOp := .evaporate 3 0 (6263/20)
def op11 : StepOp := .evaporate 3 0 (6263/20)
def ops : List StepOp := [op0, op1, op2, op3, op4, op5, op6, op7, op8, op9, op10, op11]
def failure : StepFailure := ⟨.mass_transfer_mismatch, some 3, none, 0⟩

end RealXdlCompiledData

open RealXdlCompiledData in
theorem realXdlCompiled :
    checkTrace env st0 ops = .error ⟨0, failure⟩ ∧
    TraceSafe env st0 [] st0 ∧
    (¬ ∃ u, TraceSafe env st0 ops u) := by
  have h0 : checkStep env st0 op0 = .error failure := by decide
  have bad : checkTrace env st0 ops = .error ⟨0, failure⟩ := by
    rw [checkTrace, ops, checkTraceAux, h0]
  refine ⟨bad, checkTrace_sound ?_, checkTrace_reject_sound bad⟩
  rw [checkTrace]
  decide

namespace FaultOverfillRejectedData

-- Vessel ids: ['buffer_flask', 'mgso4', 'reactor1', 'reactor2', 'reactor3', 'rotavap', 'separator', 'solvent_waste']
-- Reagent ids: ['water']
def env : Env := {
  caps := [(0, ⟨250, 250, 450, 150, 280, 370, true, false, false⟩),
           (1, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (2, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (3, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (4, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (5, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (6, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (7, ⟨1000, 250, 450, 150, 280, 370, true, false, false⟩)]
  reagents := [⟨0, (3603/200), 1, none, .aq, some (93281/250), [100], false, false, true⟩]
}

def st0 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]
def st1 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨50, 298, (4053/40), (72375/35395844), .air, true, false, 0, [(0, (10000/3603))], [100], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]

def op0 : StepOp := .add 2 0 50 1
def op1 : StepOp := .add 2 0 51 1
def ops : List StepOp := [op0, op1]
def failure : StepFailure := ⟨.vessel_overfill, some 2, none, 101⟩

end FaultOverfillRejectedData

open FaultOverfillRejectedData in
theorem faultOverfillRejected :
    checkTrace env st0 ops = .error ⟨1, failure⟩ ∧
    TraceSafe env st0 [op0] st1 ∧
    (¬ ∃ u, TraceSafe env st0 ops u) := by
  have h0 : checkStep env st0 op0 = .ok st1 := by decide
  have h1 : checkStep env st1 op1 = .error failure := by decide
  have bad : checkTrace env st0 ops = .error ⟨1, failure⟩ := by
    rw [checkTrace, ops, advance h0, checkTraceAux, h1]
  refine ⟨bad, checkTrace_sound ?_, checkTrace_reject_sound bad⟩
  rw [checkTrace, advance h0]
  decide

namespace FaultOverpressureRejectedData

-- Vessel ids: ['buffer_flask', 'mgso4', 'reactor1', 'reactor2', 'reactor3', 'rotavap', 'separator', 'solvent_waste']
-- Reagent ids: ['water']
def env : Env := {
  caps := [(0, ⟨250, 250, 450, 150, 280, 370, true, false, false⟩),
           (1, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (2, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (3, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (4, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (5, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (6, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (7, ⟨1000, 250, 450, 150, 280, 370, true, false, false⟩)]
  reagents := [⟨0, (3603/200), 1, none, .aq, some (93281/250), [100], false, false, true⟩]
}

def st0 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]
def st1 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, false, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]

def op0 : StepOp := .setVent 2 false
def op1 : StepOp := .add 2 0 50 1
def ops : List StepOp := [op0, op1]
def failure : StepFailure := ⟨.pressure_limit_violation, some 2, none, (4053/20)⟩

end FaultOverpressureRejectedData

open FaultOverpressureRejectedData in
theorem faultOverpressureRejected :
    checkTrace env st0 ops = .error ⟨1, failure⟩ ∧
    TraceSafe env st0 [op0] st1 ∧
    (¬ ∃ u, TraceSafe env st0 ops u) := by
  have h0 : checkStep env st0 op0 = .ok st1 := by decide
  have h1 : checkStep env st1 op1 = .error failure := by decide
  have bad : checkTrace env st0 ops = .error ⟨1, failure⟩ := by
    rw [checkTrace, ops, advance h0, checkTraceAux, h1]
  refine ⟨bad, checkTrace_sound ?_, checkTrace_reject_sound bad⟩
  rw [checkTrace, advance h0]
  decide

namespace FaultSealedBoilingRejectedData

-- Vessel ids: ['buffer_flask', 'mgso4', 'reactor1', 'reactor2', 'reactor3', 'rotavap', 'separator', 'solvent_waste']
-- Reagent ids: ['dcm']
def env : Env := {
  caps := [(0, ⟨250, 250, 450, 150, 280, 370, true, false, false⟩),
           (1, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (2, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (3, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (4, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (5, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (6, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (7, ⟨1000, 250, 450, 150, 280, 370, true, false, false⟩)]
  reagents := [⟨0, (8493/100), (2651/2000), none, .volatile, some (3129/10), [17], false, false, false⟩]
}

def st0 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]
def st1 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨10, 298, (4053/40), (303975/35395844), .air, true, false, 0, [(0, (2651/16986))], [17], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]
def st2 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨10, 298, (4053/40), (303975/35395844), .air, false, false, 0, [(0, (2651/16986))], [17], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]

def op0 : StepOp := .add 5 0 10 1
def op1 : StepOp := .setVent 5 false
def op2 : StepOp := .heatChill 5 320 1
def ops : List StepOp := [op0, op1, op2]
def failure : StepFailure := ⟨.sealed_boiling_violation, some 5, none, 320⟩

end FaultSealedBoilingRejectedData

open FaultSealedBoilingRejectedData in
theorem faultSealedBoilingRejected :
    checkTrace env st0 ops = .error ⟨2, failure⟩ ∧
    TraceSafe env st0 [op0, op1] st2 ∧
    (¬ ∃ u, TraceSafe env st0 ops u) := by
  have h0 : checkStep env st0 op0 = .ok st1 := by decide
  have h1 : checkStep env st1 op1 = .ok st2 := by decide
  have h2 : checkStep env st2 op2 = .error failure := by decide
  have bad : checkTrace env st0 ops = .error ⟨2, failure⟩ := by
    rw [checkTrace, ops, advance h0, advance h1, checkTraceAux, h2]
  refine ⟨bad, checkTrace_sound ?_, checkTrace_reject_sound bad⟩
  rw [checkTrace, advance h0, advance h1]
  decide

namespace FaultEmptyTransferRejectedData

-- Vessel ids: ['buffer_flask', 'mgso4', 'reactor1', 'reactor2', 'reactor3', 'rotavap', 'separator', 'solvent_waste']
-- Reagent ids: []
def env : Env := {
  caps := [(0, ⟨250, 250, 450, 150, 280, 370, true, false, false⟩),
           (1, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (2, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (3, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (4, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (5, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (6, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (7, ⟨1000, 250, 450, 150, 280, 370, true, false, false⟩)]
  reagents := []
}

def st0 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]

def op0 : StepOp := .transfer 5 2 30
def ops : List StepOp := [op0]
def failure : StepFailure := ⟨.negative_inventory, some 5, none, (-30)⟩

end FaultEmptyTransferRejectedData

open FaultEmptyTransferRejectedData in
theorem faultEmptyTransferRejected :
    checkTrace env st0 ops = .error ⟨0, failure⟩ ∧
    TraceSafe env st0 [] st0 ∧
    (¬ ∃ u, TraceSafe env st0 ops u) := by
  have h0 : checkStep env st0 op0 = .error failure := by decide
  have bad : checkTrace env st0 ops = .error ⟨0, failure⟩ := by
    rw [checkTrace, ops, checkTraceAux, h0]
  refine ⟨bad, checkTrace_sound ?_, checkTrace_reject_sound bad⟩
  rw [checkTrace]
  decide

namespace FaultOmittedPurgeRejectedData

-- Vessel ids: ['buffer_flask', 'mgso4', 'reactor1', 'reactor2', 'reactor3', 'rotavap', 'separator', 'solvent_waste']
-- Reagent ids: ['Zinc']
def env : Env := {
  caps := [(0, ⟨250, 250, 450, 150, 280, 370, true, false, false⟩),
           (1, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (2, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (3, ⟨100, 250, 450, 150, 280, 370, true, false, false⟩),
           (4, ⟨100, 250, 450, 150, 280, 370, true, false, true⟩),
           (5, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (6, ⟨220, 250, 450, 150, 280, 370, true, false, false⟩),
           (7, ⟨1000, 250, 450, 150, 280, 370, true, false, false⟩)]
  reagents := [⟨0, (327/5), (7133/1000), none, .solid, some (23603/20), [22], true, true, false⟩]
}

def st0 : LabState :=
  [(0, ⟨0, 298, (4053/40), (361875/35395844), .air, true, false, 0, [], [], none⟩),
   (1, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (2, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (3, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (4, ⟨0, 298, (4053/40), (72375/17697922), .air, true, false, 0, [], [], none⟩),
   (5, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (6, ⟨0, 298, (4053/40), (14475/1608902), .air, true, false, 0, [], [], none⟩),
   (7, ⟨0, 298, (4053/40), (361875/8848961), .air, true, false, 0, [], [], none⟩)]

def op0 : StepOp := .add 4 0 (327/2038) 1
def ops : List StepOp := [op0]
def failure : StepFailure := ⟨.atmosphere_not_inert, some 4, none, 0⟩

end FaultOmittedPurgeRejectedData

open FaultOmittedPurgeRejectedData in
theorem faultOmittedPurgeRejected :
    checkTrace env st0 ops = .error ⟨0, failure⟩ ∧
    TraceSafe env st0 [] st0 ∧
    (¬ ∃ u, TraceSafe env st0 ops u) := by
  have h0 : checkStep env st0 op0 = .error failure := by decide
  have bad : checkTrace env st0 ops = .error ⟨0, failure⟩ := by
    rw [checkTrace, ops, checkTraceAux, h0]
  refine ⟨bad, checkTrace_sound ?_, checkTrace_reject_sound bad⟩
  rw [checkTrace]
  decide

end FormalChemLab.M4.CertA
end

#print axioms FormalChemLab.M4.CertA.realXdlCompiled
#print axioms FormalChemLab.M4.CertA.faultOverfillRejected
#print axioms FormalChemLab.M4.CertA.faultOverpressureRejected
#print axioms FormalChemLab.M4.CertA.faultSealedBoilingRejected
#print axioms FormalChemLab.M4.CertA.faultEmptyTransferRejected
#print axioms FormalChemLab.M4.CertA.faultOmittedPurgeRejected
