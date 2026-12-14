"""Case 4C: exact reactor traces, a single-hold handoff and Lean certificates."""

import json
import re
import subprocess
import tempfile
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from formalchemlab.contracts import SchemaRegistry
from formalchemlab.engines.protocols.lean_emitter import lean_env
from formalchemlab.engines.protocols import chemsop_ir as ir
from formalchemlab.engines.protocols import contracts
from formalchemlab.engines.protocols import reactor_thermal as ag
from formalchemlab.core.rationals import canonical_rat as rat, parse_rat as q
from formalchemlab.engines.protocols.rulebase import Reagent, Rulebase

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "outputs" / "GeneratedProtoCertC.lean"
NAMESPACE = "FormalChemLab.M4.CertC"
DUAL = "global-box-local-cert"
PHASE_KINDS = {
    "precheck_inertize": "precheck", "controlled_charge": "controlledCharge",
    "certified_hold": "certifiedHold", "controlled_quench": "controlledQuench",
    "safe_shutdown": "safeShutdown",
}


AUDIT_PATH = "benchmarks/m1_uncertainty/reports/target_c_audit.json"
HENSON = "exothermic_cstr_henson_seborg"
FORMAL = "cstr_example_formalcontrol"


def reference():
    return ag.ReactorReference(
        (ROOT.parents[1] / AUDIT_PATH).read_bytes(), AUDIT_PATH, HENSON, 365, FORMAL,
        ag.RatBox2(("1/10", 1), (300, 360)), (285, 295), 290,
    )


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _load():
    raw = (ROOT / "data/manifest_4c_reactor.json").read_bytes()
    manifest = json.loads(raw)
    source = manifest["slice"]
    ref = manifest["linked_m1_audit_ref"]
    require(Path(ref["audit_path"]).parts[1:] == Path(AUDIT_PATH).parts[1:], "unexpected M1 audit path")
    sop = (ROOT / "data" / source["path"]).read_bytes()
    m1 = (ROOT.parents[1] / AUDIT_PATH).read_bytes()
    require(sha256(sop).hexdigest() == source["sha256"], "reactor SOP digest mismatch")
    require(sha256(m1).hexdigest() == ref["audit_sha256"], "Target C audit digest mismatch")
    data, audit = json.loads(sop), json.loads(m1)
    p, ex = data["primary"], data["structural_cross_check"]
    commits = manifest["formalcontrol_commits"]
    require(p["linked_m1_audit_ref"] == ref and p["target_control_benchmark"] == HENSON
            and ex["target_control_benchmark"] == FORMAL and ex["discrepancy_cert_id"] is None
            and p["revision"] == commits[HENSON] != commits[FORMAL] == ex["revision"]
            and ex["revision"] in manifest["upstream_statement"]["url"], "benchmark binding mismatch")
    for tag in ("single_hold", "full"):
        records = audit[tag]["contracts"]
        mech, cert = records["mechanism_ref"], records["model_discrepancy_cert"]
        contracts.validate_m0_record("mechanism_ref@1", mech)
        contracts.validate_m0_record("model_discrepancy_cert@1", cert)
        require(cert["cert_id"] == "cstr-" + tag and cert["proof_status"] == "verified"
                and cert["mechanism_ref_id"] == mech["mechanism_ref_id"] == p["model"]
                and p["revision"] in mech["sibling_repo_ref"], "M1 certificate mismatch")
    require([s["step_index"] for s in p["steps"]] == list(range(10))
            and p["initial_state"]["phase_id"] == "P0_PreCheck"
            and [x["phase_kind"] for x in p["phases"]] == list(PHASE_KINDS)
            and p["discrepancy_cert_id"] == "cstr-single_hold", "invalid reference SOP")
    require([x["scenario_id"] for x in data["adversarial_scenarios"]]
            == [f"LLM-4C-{i:02}" for i in range(1, 13)], "incomplete fault corpus")
    require(data["source_format"] == "reactor_sop_json" and data["provenance_tier"] == "simulated_benchmark"
            and all(x["provenance_tier"] == "synthetic_fault_over_simulated_benchmark"
                    for x in data["adversarial_scenarios"]), "incorrect source provenance")
    # Preserve the archived source bytes and relocate only the validated runtime link.
    p["linked_m1_audit_ref"] = dict(ref, audit_path=AUDIT_PATH)
    return manifest, sha256(raw).hexdigest(), data, audit


def _box(box):
    return ag.RatBox2.from_obj({
        k: dict(lo=rat(v["lo"]), hi=rat(v["hi"]), unit=v["unit"]) for k, v in box.items()
    })


def _phases(phases):
    result = deepcopy(phases)
    for p in result:
        for key in ("entry_box", "exit_box"):
            if p[key] is not None:
                p[key] = _box(p[key]).to_obj()
        for key in ("t_start_min", "t_end_min", "jacket_setpoint_K"):
            if p[key] is not None:
                p[key] = rat(p[key])
    return result


def _structural(ex):
    """Check the structural projection only. No synthetic residual or sampling budget."""
    domain = _box(ex["cstrExampleBox"])
    lo, hi = map(q, ex["jacketSat"])
    tc, limit = q(ex["Tc"]), q(ex["tSafe"])
    require(domain == ag.RatBox2(("1/10", 1), (300, 360))
            and (lo, tc, hi, limit) == (285, 290, 295, 360), "wrong cstrExample constants")
    schema = SchemaRegistry().validators[contracts.AG]
    phase_schema = schema.evolve(schema=schema.schema["properties"]["phases"])
    # Unit-length intervals are schema fixtures only. The upstream example
    # supplies no schedule, sampled-data bounds or discrepancy certificate.
    rows = [dict(p, phase_kind=kind, t_start_min=i, t_end_min=i+1, jacket_setpoint_K=tc,
                 vented_required=kind == "controlled_quench")
            for i, (p, kind) in enumerate(zip(ex["phase_boxes"], list(PHASE_KINDS)[1:4], strict=True))]
    phases = _phases(rows)
    phase_schema.validate(phases)
    for p in phases:
        require(all(ag.RatBox2.from_obj(p[k]) == domain for k in ("entry_box", "exit_box"))
                and q(p["exit_box"]["temp_K"]["hi"]) <= limit
                and lo <= q(p["jacket_setpoint_K"]) <= hi, "invalid structural phase")
    checks = [ag.box_contains(b["entry_box"], a["exit_box"]) for a, b in zip(phases, phases[1:])]
    require(all(checks), "cstrExample phase chain failed")
    return dict(ex, chaining=checks, phase_schema_validated=True,
                scope="Structural compatibility only. Unit dwell is a schema fixture.")


def _fixture(p):
    f = p["synthetic_fixture"]
    cap = ir.VesselCap(f["max_volume_mL"], f["t_min_K"], f["t_max_K"], f["p_max_kPa"],
                       *p["hardware_jacket_sat_K"], f["has_vent"], f["has_jacket"], f["has_inert_purge"])
    reagents = [Reagent(
        key, f["abstract_mass_g_mol"][key], None, f["phase_tag"], f["boiling_point_K"].get(key),
        f["stock_mol_per_L"].get(key), f["reactive_groups"][key], key in f["air_sensitive"],
        elements=f["element_vectors"].get(key, {}), charge=f["formal_charges"].get(key, 0),
    ) for key in f["abstract_species"]]
    (a,), (b,) = [f["reactive_groups"][k] for k in f["quench_pair"]]
    rules = Rulebase(reagents, f["incompatible_pairs"], f["gas_evolving_pairs"],
                     [(a, b, f["permitted_quench_order"])])
    s = p["initial_state"]
    state = ir.VesselState(vol_mL=s["V_mL"], temp_K=s["T_K"], atm=s["atm"], vented=s["vented"],
                           jacket_on=s["jacketOn"], contents=s["contents_mol"], taint=s["taint"],
                           phase_id=s["phase_id"])
    state.n_gas_mol = ir.P_atm * (cap.max_volume_mL - state.vol_mL) / (ir.R_gas_mL * state.temp_K)
    return cap, rules, {s["vessel_id"]: state}


def _mutate(p, mutation):
    for field, value in mutation.get("set_fields", {}).items():
        parts = field.split(".")
        node = p
        for part in parts[:-1]:
            node = node[int(part)] if isinstance(node, list) else node[part]
        node[parts[-1]] = value
    if "remove_step" in mutation:
        p["steps"].pop(mutation["remove_step"])
    if "replace_step" in mutation:
        p["steps"][mutation["pre_step"]] = mutation["replace_step"]
    if "recompute" in mutation:
        s = p["stoessel"]
        s["mtsr_K"] = str(q(s["t_proc_K"]) + q(s["delta_t_ad_K"]) * q(s["x_accum"]))
        require(s["mtsr_K"] == mutation["expected_mtsr_K"], "fault MTSR mismatch")


@dataclass
class Trial:
    name: str
    theorem: str
    env: ir.Environment
    ops: list
    trace: ir.TraceResult
    linked: dict


def _compile(primary, audit, fault=None, *, local=False):
    p = deepcopy(primary)
    mutation = fault["mutation"] if fault else {}
    _mutate(p, mutation)
    if local:
        p["discrepancy_cert_id"] = primary["discrepancy_cert_id"]
    tag = p["discrepancy_cert_id"].removeprefix("cstr-")
    linked = audit[tag]["contracts"]["model_discrepancy_cert"]
    budget = ag.target_c_budget(tag, delay=p["cbf_budget"]["delay_max_min"],
                                dropouts=p["cbf_budget"]["max_consecutive_dropouts"])
    if tag == "full":
        require(mutation["budget"] == audit[tag]["budget"] and
                ag.margins(budget) == (q("-6560747382673914731/74687500000000000"),
                                       q(mutation["held_margin"])), "global budget mismatch")
    else:
        require(all(q(budget[k]) == q(v) for k, v in p["cbf_budget"].items()), "local budget mismatch")
    stoessel = {k: v if k == "assumed_parameters" else rat(v) for k, v in p["stoessel"].items()}
    plan = ag.reactor_plan(_phases(p["phases"]), stoessel, tag=tag, cbf_budget=budget,
                           min_dwell_min=p["min_dwell_min"])
    require(plan["linked_m1_audit_ref"] == p["linked_m1_audit_ref"], "audit pointer mismatch")
    plan["runtime_assumptions_for_m5"].append(
        "Monitor phase membership, temperature, data age and residual. Shut down on breach or infeasibility.")
    cap, rules, initial = _fixture(p)
    env = ir.Environment({"R1": cap}, rules, p["max_quench_rate_mL_per_min"], plan)
    ops = [ir.operation_from_obj(row) for row in p["steps"]]
    if "inject_taint" in mutation:
        # No cleaning in the prefix. Check that persistent residue gives exactly
        # the same boundary state as injection immediately before the faulty Add.
        i = mutation["pre_step"]
        boundary = ir.check_trace(env, ops[:i], initial).final_state
        boundary["R1"].taint.update(mutation["inject_taint"])
        initial["R1"].taint.update(mutation["inject_taint"])
    result = ir.check_trace(env, ops, initial)
    if not fault:
        require(result.verdict == "compiled_safe" and len(result.trace) == 11
                and result.final_state["R1"].phase_index == 4, "reference SOP failed")
        ag.check_ag_payload(plan, linked)
        return Trial("canonical", "safeReactorSopCompiled", env, ops, result, linked)
    name = DUAL if local else fault["scenario_id"]
    code = "certified_domain_inclusion_violation" if local else fault["invariant_code"]
    step = 7 if local else fault["first_failing_step"]
    witness = result.counterexample_witness
    require(result.verdict == "rejected_compile_error" and result.first_failing_step == step
            and result.violated_invariants[0] == witness["invariant_code"] == code
            and witness["vessel_id"] == "R1"
            and ("phase_id" not in mutation or witness["phase_id"] == mutation["phase_id"]),
            f"unexpected outcome for {name}: {witness}")
    if "inject_taint" in mutation:
        require(boundary == result.trace[i] and ir.check_step(env, boundary, ops[i], i).counterexample_witness
                == witness, "residue injection diverged from persistent trace")
    theorem = "globalBoxLocalCertRejected" if local else f"llmFault{name[-2:]}Rejected"
    return Trial(name, theorem, env, ops, result, linked)


def _num(value):
    return f"({q(value)})"


def _interval(lo, hi):
    return f"⟨{q(lo)}, {q(hi)}, by decide⟩"


def _lean_box(box):
    return f"⟨{_interval(*box.c_a)}, {_interval(*box.temp_K)}⟩"


def _opt(value):
    return "none" if value is None else f"some {_num(value)}"


def _bool(b):
    return "true" if b else "false"


def _group(g):
    return {"product": 101, "mediator": 102}.get(g, g)


def _groups(values):
    return sorted(map(_group, values))


def _list(values):
    return "[" + ", ".join(values) + "]"


def _budget(trial):
    domain = trial.linked["domain"]
    def bounds(key):
        return domain[key]["lower"], domain[key]["upper"]

    box = ag.RatBox2(bounds("c_A"), bounds("T"))
    b, s = trial.env.plan["cbf_budget"], trial.env.plan["stoessel"]
    fields = dict(certUMin=b["certified_u_min_K"], certUMax=b["certified_u_max_K"],
                  tProc=s["t_proc_K"], hCoeff=s["h_coeff_K_L_mol"], cAMax=s["c_a_max_mol_L"],
                  xAccum=s["x_accum"], deltaTAd=s["delta_t_ad_K"], mtsr=s["mtsr_K"],
                  mtt=s["mtt_K"], tD24=s["t_d24_K"], delay=b["delay_max_min"],
                  maxDropouts=b["max_consecutive_dropouts"], maxAge=b["max_age_min"],
                  gamma=b["gamma_per_min"], d0=b["d0_K"], sensor=b["sensor_bound_K"],
                  dX=b["d_x_K"], dU=b["actuator_bound_K"], lx=b["lx"], lu=b["lu"],
                  resRef=b["cbf_residual_ref"], nomLoss=b["nominal_residual_loss_K_per_min"],
                  delta=b["delta_bound_K_per_min"])
    return ("{\n  domain := " + _lean_box(box) + ", domainTc := " + _interval(*bounds("T_c"))
            + ",\n  " + ",\n  ".join(f"{k} := {q(v)}" for k, v in fields.items()) + " }")


def _failure(trial, phases):
    w = trial.trace.counterexample_witness
    code = w["invariant_code"]
    nums = w["rational_witnesses"]
    pid = phases.get(w["phase_id"])
    phase = "none" if pid is None else f"some {pid}"
    # Match the numeric witness of ProtocolFoundations.phaseCheck / stepGuards.
    if code in ("certified_input_envelope_violation", "certified_domain_inclusion_violation"):
        value = trial.env.plan["phases"][pid]["jacket_setpoint_K"]
    elif code == "phase_box_chaining_violation":
        value = pid
    elif code == "non_zeno_dwell_violation":
        value = q(nums["end"]) - q(nums["start"])
    else:
        key = {"unsafe_quench_guard": "rate", "stoessel_criticality_violation": "mtsr_K",
               "cbf_ag_margin_violation": "held_margin_K_per_min", "actuator_saturation_violation": "tc",
               "stoichiometry_imbalance": "residual"}.get(code)
        value = nums[key] if key else 0
    return f"⟨.{code}, some 1, {phase}, {q(value)}⟩"


_HEADER = """module

public import Mathlib.Tactic.NormNum
public import FormalChemLab.Protocol.ProtocolFoundations
import all FormalChemLab.Protocol.ProtocolFoundations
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
-- Density 1 is a positive placeholder. Only stocks are used for incoming moles."""


class LeanEmitter:
    """Share definitions and concrete transition proofs between identical prefixes."""

    def __init__(self, primary):
        self.lines = [_HEADER]
        self.defs = {}
        self.proofs = {}
        self.phases = {p["phase_id"]: i for i, p in enumerate(primary["phases"])}
        self.ids = {r: i for i, r in enumerate(primary["synthetic_fixture"]["abstract_species"], 1)}
        self.lines.append("-- Henson-Seborg: FormalControl@" + primary["revision"])
        self.lines.extend([f"-- Reagents: {self.ids}", f"-- Phases: {self.phases}"])

    def define(self, name, kind, value, *, role=None):
        key = (kind, value, role)
        if key not in self.defs:
            self.defs[key] = name
            self.lines.append(f"def {name} : {kind} := {value}")
        return self.defs[key]

    def hardware(self, env):
        c = env.caps["R1"]
        self.define("hardware", "VesselCap",
                    f"⟨{c.max_volume_mL}, {c.t_min_K}, {c.t_max_K}, {c.p_max_kPa}, {c.u_min_K}, "
                    f"{c.u_max_K}, {_bool(c.has_vent)}, {_bool(c.has_jacket)}, {_bool(c.has_inert_purge)}⟩")
        rules = env.rules
        reagents = rules.reagents
        catalog = [f"⟨{self.ids[k]}, {r.molar_mass_g_mol}, 1, {_opt(r.c_stock_mol_per_L)}, "
                   f".{r.phase_tag}, {_opt(r.bp_K)}, {_groups(r.rg)}, {_bool(r.air_sens)}, "
                   f"{_bool(r.water_sens)}, {_bool(r.protic)}⟩" for k, r in reagents.items()]
        def pairs(rows):
            return sorted(tuple(_groups(row)) for row in rows)

        quench = [f"({_group(a)}, {_group(b)}, true)" for a, b in rules.quenches]
        labels = sorted(set().union(*(r.elements for r in reagents.values())))
        matrix = [[(self.ids[k], r.elements.get(el, 0)) for k, r in reagents.items() if r.elements]
                  for el in labels]
        matrix.append([(self.ids[k], r.charge) for k, r in reagents.items() if r.elements])
        catalog_text = ",\n    ".join(catalog)
        return self.define("equipment", "Env", f"""{{
  caps := [(1, hardware)]
  reagents := [{catalog_text}]
  incompatPairs := {pairs(rules.incompatible)}
  gasPairs := {pairs(rules.gas_evolving)}
  quenchablePairs := {_list(quench)}
  maxQuenchRate := {_opt(env.max_quench_rate_mL_per_min)}
  elemMatrix := {matrix} }}""")

    def environment(self, trial, label):
        plan = trial.env.plan
        b = plan["cbf_budget"]
        budget = self.define("budget" + label, "HoldBudget", _budget(trial))
        schedule = []
        for i, phase in enumerate(plan["phases"]):
            boxes = []
            for key in ("entry_box", "exit_box"):
                if phase[key] is None:
                    boxes.append("none")
                else:
                    name = self.define(f"p{i}{key.split('_')[0].title()}{label}", "RatBox2",
                                       _lean_box(ag.RatBox2.from_obj(phase[key])), role=(i, key))
                    boxes.append("some " + name)
            kind = PHASE_KINDS[phase["phase_kind"]]
            value = (f"⟨{i}, .{kind}, {q(phase['t_start_min'])}, {q(phase['t_end_min'])}, "
                     f"{', '.join(boxes)}, {_opt(phase['jacket_setpoint_K'])}, {_bool(phase['vented_required'])}⟩")
            schedule.append(self.define(f"phase{i}{label}", "PhaseSpec", value))
        env = self.define("env" + label, "Env", f"""{{ equipment with
  phases := {_list(schedule)}
  budget := some {budget}
  tau := {q(b['tau_min'])}
  minDwell := {q(plan['min_dwell_min'])}
  tSafe := {q(b['t_safe_K'])} }}""")
        return env

    def operation(self, op):
        if isinstance(op, ir.Purge):
            return f".purge 1 .{op.atm.lower()}"
        if isinstance(op, ir.SetVent):
            return f".setVent 1 {_bool(op.open)}"
        if isinstance(op, ir.EnableJacket):
            return f".enableJacket 1 {_num(op.Tc_K)}"
        if isinstance(op, ir.EnterControlPhase):
            return f".enterControlPhase 1 {self.phases[op.phase_spec]}"
        if isinstance(op, ir.React):
            nu = [(self.ids[k], v) for k, v in op.stoich_nu.items()]
            return (f".react 1 {nu} {_num(op.extent_mol)} {_num(op.heat_release_K_per_mol)} "
                    f"{_bool(op.evolves_gas)} {_num(op.delta_n_gas_mol)}")
        args = f"1 {self.ids[op.r]} {_num(op.vol_mL)} {_num(op.rate)}"
        if isinstance(op, ir.ControlledQuench):
            return (f".controlledQuench {args} {_num(op.T_ceil_K)} {_num(op.delta_T_rise_K)} "
                    f"{_bool(op.evolves_gas)} {_num(op.delta_n_gas_mol)}")
        return ".add " + args

    def state(self, s, order):
        inventory = _list(f"({self.ids[k]}, {s.contents[k]})" for k in order)
        return (f"[(1, ⟨{s.vol_mL}, {s.temp_K}, {s.pressure_kPa}, {s.n_gas_mol}, .{s.atm.lower()}, "
                f"{_bool(s.vented)}, {_bool(s.jacket_on)}, {s.tc_K or 0},\n"
                f"    {inventory}, {_groups(s.taint)}, some {self.phases[s.phase_id]}⟩)]")

    def trace(self, trial, label):
        self.lines.append(f"\n-- {trial.name}, {trial.linked['cert_id']}")
        env = self.environment(trial, label)
        ops = [self.define(f"op{label}_{i}", "StepOp", self.operation(op))
               for i, op in enumerate(trial.ops)]
        trace = self.define("ops" + label, "List StepOp", _list(ops))
        states = []
        order = list(trial.trace.trace[0]["R1"].contents)
        for i, state in enumerate(trial.trace.trace):
            if i:
                # Lean's mix prepends each changed species, including reactants.
                op = trial.ops[i-1]
                keys = op.stoich_nu if isinstance(op, ir.React) else [op.r] if isinstance(op, ir.Add) else []
                for key in keys:
                    order = [key] + [k for k in order if k != key]
            states.append(self.define(f"state{label}_{i}", "LabState", self.state(state["R1"], order)))
        failed = trial.trace.first_failing_step
        steps = []
        for i, (s, op) in enumerate(zip(states, ops)):
            rhs = ".error " + _failure(trial, self.phases) if i == failed else ".ok " + states[i+1]
            prop = f"checkStep {env} {s} {op} = {rhs}"
            if prop not in self.proofs:
                name = f"step{label}_{i}"
                self.proofs[prop] = name
                # Large exact held-margin witnesses exceed the elaborator's
                # reduction depth. Reduce those equalities in the kernel.
                tactic = "decide +kernel" if ".cbf_ag_margin_violation" in rhs else "decide"
                self.lines.append(f"private theorem {name} : {prop} := by {tactic}")
            steps.append(self.proofs[prop])
        goal = f"TraceSafe {env} {states[0]} {trace}"
        if failed is None:
            self.lines.append(f"theorem {trial.theorem} : {goal} {states[-1]} := by\n  apply checkTrace_sound")
        else:
            self.lines.append(f"theorem {trial.theorem} : ¬ ∃ u, {goal} u := by\n"
                              f"  apply checkTrace_reject_sound (fail := ⟨{failed}, {_failure(trial, self.phases)}⟩)")
        self.lines.append(f"  unfold checkTrace {trace}")
        for i, name in enumerate(steps):
            self.lines.append("  " + ("exact stopAt " if i == failed else "apply advance ") + name)
        if failed is None:
            self.lines.append("  decide")


_OBLIGATIONS = """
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
"""


def _generate(trials, data):
    e = LeanEmitter(data["primary"])
    e.hardware(trials[0].env)
    for t in trials:
        label = "Safe" if t.name == "canonical" else "Local" if t.name == DUAL else "Fault" + t.name[-2:]
        e.trace(t, label)
    e.lines.append(_OBLIGATIONS)
    ex = data["structural_cross_check"]
    e.lines.append("-- Structural comparison only: FormalControl@" + ex["revision"])
    for i, p in enumerate(ex["phase_boxes"], 1):
        for edge in ("entry", "exit"):
            box = _lean_box(_box(p[edge + "_box"]))
            e.lines.append(f"def exampleP{i}{edge.title()} : RatBox2 := {box}")
    low, high = ex["jacketSat"]
    e.lines.append(f"""
theorem formalControlCstrExampleChain :
    (∀ c T, boxMem exampleP1Exit c T → boxMem exampleP2Entry c T) ∧
    (∀ c T, boxMem exampleP2Exit c T → boxMem exampleP3Entry c T) ∧
    exampleP3Exit.tempK.hi ≤ {ex['tSafe']} ∧ ({low} : Rat) ≤ {ex['Tc']} ∧ ({ex['Tc']} : Rat) ≤ {high} :=
  ⟨phase_chain_box_sound (by decide), phase_chain_box_sound (by decide), by decide⟩

end {NAMESPACE}
end
""")
    names = [t.theorem for t in trials] + [
        "phaseChainP1ToP2", "phaseChainP2ToP3", "holdDomainAndResidualSound",
        "stoesselSafeCompiled", "stoesselFaultRejected", "agHandoffMarginCompiled",
        "formalControlCstrExampleChain",
    ]
    qualified = [NAMESPACE + "." + name for name in names]
    e.lines.extend("#print axioms " + name for name in qualified)
    LEAN.write_text("\n".join(e.lines) + "\n", encoding="utf-8")
    return qualified


def _lean(path):
    start = perf_counter()
    proc = subprocess.run(["lake", "env", "lean", str(path)], cwd=ROOT.parents[1] / "lean", env=lean_env(),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if __name__ == "__main__":
        print(f"{Path(path).name} exit {proc.returncode} in {perf_counter()-start:.3f} s", flush=True)
    return proc


def _verify(names):
    proc = _lean(LEAN)
    LEAN.with_suffix(".stdout").write_text(proc.stdout, encoding="utf-8")
    if proc.returncode:
        raise RuntimeError(proc.stdout)
    audit = {}
    for name, deps in re.findall(r"'([^']+)' depends on axioms:\s*\[([^\]]*)\]", proc.stdout):
        values = [x.strip() for x in deps.split(",") if x.strip()]
        require(set(values) <= {"propext", "Classical.choice", "Quot.sound"}, f"unexpected axioms for {name}")
        audit[name] = values
    for name in re.findall(r"'([^']+)' does not depend on any axioms", proc.stdout):
        audit[name] = []
    require(set(names) == set(audit), f"incomplete theorem audit: {proc.stdout}")
    return audit


def _tamper(run_lean):
    row = dict(id="FI-4C-3", invariant_code=None, first_failing_step=None, exit_code=None,
               mutation="Set the single-hold CBF reference residual to zero.",
               verdict="not_run", passed=False)
    if run_lean:
        original = LEAN.read_text(encoding="utf-8")
        changed = original.replace("resRef := 1224142387/100000000,", "resRef := 0,", 1)
        require(changed != original, "CBF reference not found")
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs/case_4c") as tmp:
            path = Path(tmp) / LEAN.name
            path.write_text(changed, encoding="utf-8")
            proc = _lean(path)
        line = next(i for i, s in enumerate(original.splitlines(), 1) if "theorem stepSafe_7 " in s)
        require(proc.returncode == 1 and re.search(
            rf"GeneratedProtoCertC\.lean:{line}:\d+: error:.*decide", proc.stdout
        ), f"unexpected tamper outcome: {proc.stdout}")
        row.update(verdict="lean_kernel_rejection", exit_code=proc.returncode, passed=True)
    return row


def _bundle(trials, audited, manifest_digest, manifest, mechanism):
    specs, certs, handoffs, rows = [], [], [], []
    for t in trials:
        result = t.trace
        safe = result.verdict == "compiled_safe"
        name = NAMESPACE + "." + t.theorem
        spec = dict(
            schema=contracts.SPEC, spec_id="4C-spec-" + t.name, benchmark_case="4C",
            protocol_domain="reactor_ag_handoff",
            source_format="reactor_sop_json" if t.name == "canonical" else "synthetic_fault_mutation",
            source_manifest_sha256=manifest_digest, rulebase_sha256=manifest["slice"]["sha256"],
            vessel_count=len(t.env.caps), reagent_count=len(t.env.rules.reagents), step_count=len(t.ops),
            max_quench_rate_mL_per_min=rat(t.env.max_quench_rate_mL_per_min),
            assumed_hardware_limits=[],  # All limits are explicit in the synthetic fixture.
            safety_policy={f"enforce_{k}": True for k in (
                "capacity", "stoichiometry", "thermal_boiling", "atmosphere_moisture",
                "incompatibility_taint", "reactor_ag")},
            mechanism_ref_id=mechanism["mechanism_ref_id"], graph_sha256=mechanism["graph_sha256"])
        witness = result.counterexample_witness
        cert = dict(
            schema=contracts.CERT, cert_id="4C-cert-" + t.name, spec_id=spec["spec_id"],
            protocol_domain=spec["protocol_domain"], verdict=result.verdict, steps_total=len(t.ops),
            first_failing_step=result.first_failing_step, violated_invariants=result.violated_invariants,
            counterexample_witness=witness, provenance_tier=contracts.provenance_for(spec),
            lean_status="verified" if name in audited else "not_run",
            lean_theorem_name=name if name in audited else None)
        specs.append(spec)
        certs.append(cert)
        if safe:
            handoff = ag.build_protocol_ag_contract(spec, cert, t.env.plan, audited_theorems=audited)
            contracts.validate_ag_contract(handoff, cert, spec, linked_m1_cert=t.linked, audited_theorems=audited)
            handoffs.append(handoff)
        slack, held = ag.margins(t.env.plan["cbf_budget"])
        rows.append(dict(scenario_id=t.name, source_format=spec["source_format"],
                         discrepancy_cert_id=t.linked["cert_id"], slack=str(slack), held_margin=str(held),
                         mtsr_K=str(q(t.env.plan["stoessel"]["mtsr_K"])),
                         invariant_code=witness["invariant_code"] if witness else None,
                         phase_id=witness["phase_id"] if witness else None,
                         vessel_id=witness["vessel_id"] if witness else None,
                         **{k: cert[k] for k in ("cert_id", "spec_id", "verdict", "first_failing_step",
                                                "steps_total", "lean_status", "lean_theorem_name", "provenance_tier")}))
    bundle = dict(specs=specs, certs=certs, ag_contracts=handoffs, mechanism_refs=[mechanism])
    contracts.validate_run_bundle(**bundle, audited_theorems=audited, expected_limits={})
    for row in rows:
        row["ag_contracts_emitted"] = sum(a["cert_id"] == row["cert_id"] for a in handoffs)
    require([r["ag_contracts_emitted"] for r in rows] == [1] + [0] * (len(rows)-1),
            "unexpected handoff count")
    return bundle, rows


def _write(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_case_4c(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    with ag.use_reference(reference()):
        return _run(run_lean, run_fault_injections)


def _run(run_lean, run_fault_injections):
    manifest, digest, data, audit = _load()
    p, faults = data["primary"], data["adversarial_scenarios"]
    structural = _structural(data["structural_cross_check"])
    safe = _compile(p, audit)
    plan = safe.env.plan
    slack, held = ag.check_cbf_and_held_margin(plan["cbf_budget"])
    mtsr = ag.check_stoessel(plan["stoessel"])
    require((str(slack), str(held)) == (manifest["checks"]["slack"], manifest["checks"]["held_margin"])
            and mtsr == q("86598/239") < q(plan["stoessel"]["mtt_K"]) == 365
            and p["certified_jacket_K"] == ["579/2", "581/2"]
            and p["hardware_jacket_sat_K"] == ["280", "370"], "reference arithmetic mismatch")
    trials = [safe] + [_compile(p, audit, fault) for fault in faults]
    trials.append(_compile(p, audit, faults[2], local=True))
    output = ROOT / "outputs/case_4c"
    output.mkdir(parents=True, exist_ok=True)
    names = _generate(trials, data)
    audited = _verify(names) if run_lean else {}
    bundle, rows = _bundle(trials, audited, digest, manifest, audit["single_hold"]["contracts"]["mechanism_ref"])
    canonical, scenarios, dual = rows[0], rows[1:-1], rows[-1]
    injections = []
    if run_fault_injections:
        indexed = {r["scenario_id"]: r for r in scenarios}
        for fid, scenario in data["ac4"].items():
            row = indexed[scenario]
            require(row["verdict"] == "rejected_compile_error" and not row["ag_contracts_emitted"]
                    and row["first_failing_step"] == 7, f"unexpected AC4 result for {fid}")
            injections.append(dict(id=fid, passed=True, **row))
        injections.append(_tamper(run_lean))
    counts = dict(protocols=len(rows), compiled_safe=sum(r["verdict"] == "compiled_safe" for r in rows),
                  rejected_compile_error=sum(r["verdict"] == "rejected_compile_error" for r in rows),
                  adversarial_rejected=sum(r["verdict"] == "rejected_compile_error" for r in scenarios),
                  specs_validated=len(bundle["specs"]), certs_validated=len(bundle["certs"]),
                  ag_contracts_validated=len(bundle["ag_contracts"]),
                  lean_verified=sum(c["lean_status"] == "verified" for c in bundle["certs"]),
                  lean_theorems=len(audited), fault_injections_passed=sum(x["passed"] for x in injections))
    report = dict(
        benchmark_case="4C", counts=counts, source_manifest_sha256=digest, slice=manifest["slice"],
        primary=dict(canonical, target_control_benchmark=HENSON, revision=p["revision"],
                     linked_m1_audit_ref=plan["linked_m1_audit_ref"], stoessel=p["stoessel"],
                     hardware_jacket_sat_K=p["hardware_jacket_sat_K"], certified_jacket_K=p["certified_jacket_K"],
                     nominal_jacket_K=p["nominal_jacket_K"], reference_jacket_K=p["reference"][2],
                     phases=[x["phase_id"] for x in plan["phases"]], scope=audit["scope"]["hold"]),
        structural_cross_check=structural, adversarial_scenarios=scenarios,
        global_box_local_certificate=dual, fault_injections=injections, lean_axioms=audited,
        simulation_assumptions=manifest["simulation_assumptions"],
        residue_injection="Step 8 injection matched replay with persistent residue from the initial state.")
    _write(output / "contracts_4c.json", bundle)
    _write(ROOT / "reports/m4_case4c_audit.json", report)
    return report


if __name__ == "__main__":
    started = perf_counter()
    result = run_case_4c()
    print(json.dumps(result["counts"], sort_keys=True))
    print(f"Case 4C completed in {perf_counter()-started:.3f} s")
