"""Compile the clean-room 4B fixtures and replay their exact traces in Lean."""

import json
import re
import subprocess
import tempfile
from collections import Counter
from dataclasses import fields
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from formalchemlab.engines.protocols.lean_emitter import lean_env

from formalchemlab.engines.protocols import chemsop_ir as ir
from formalchemlab.engines.protocols import contracts
from formalchemlab.engines.protocols import rulebase as clean
from formalchemlab.core.rationals import canonical_rat as rat_to_obj

_ROOT = Path(__file__).resolve().parents[1]
_DATA = _ROOT / "data"
_RULES = "raw/case_4b/cleanroom_cameo_rulebase.json"
_PROTOCOLS = "raw/case_4b/case_4b_protocols.json"
_LEAN = _ROOT / "outputs/GeneratedProtoCertB.lean"
_OUTPUT = _ROOT / "outputs/case_4b"
_NS = "FormalChemLab.M4.CertB"
_TAINT = "acidTaintPersistsWithoutClean"
_THEOREMS = {
    "wash_and_reuse": "safeWashCompiled",
    "controlled_quench": "safeQuenchCompiled",
    "direct_NaCN": "faultDirectPairwiseRejected",
    "direct_NaOCl": "faultDirectHypochloriteRejected",
    "direct_NaN3": "faultDirectAzideRejected",
    "FI-4B-1": "faultTransitiveTaintRejected",
    "moisture_n-BuLi": "faultMoistureContaminationRejected",
    "moisture_LiAlH4": "faultMoistureAluminateRejected",
    "moisture_SOCl2": "faultMoistureThionylChlorideRejected",
    "FI-4B-2": "faultIncompatibleWashRejected",
    "wash_LiAlH4": "faultAluminateWashRejected",
    "sealed_gas": "faultUnventedGasRejected",
    "quench_no_cooling": "faultMissingJacketRejected",
    "quench_rate": "faultExcessRateRejected",
    "quench_order": "faultUnsafeQuenchRejected",
}


def _canonical_digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()


def _sources():
    manifest_bytes = (_DATA / "manifest_4b_rulebase.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    clean.assert_cleanroom_hygiene(manifest)
    files = {row["path"]: row for row in manifest["files"]}
    if manifest["benchmark_case"] != "4B" or set(files) != {_RULES, _PROTOCOLS}:
        raise ValueError("unexpected 4B manifest")
    for name, row in files.items():
        raw = (_DATA / name).read_bytes()
        if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(f"manifest mismatch for {name}")

    catalog = clean._load(_DATA / _RULES)
    suite = clean._load(_DATA / _PROTOCOLS)
    for row in catalog["pairs"]:
        if manifest["query_log"]["cameo"][row["source"]]["http_status"] != 200:
            raise ValueError(f"missing source for {row['source']}")
    for name, reagent in catalog["reagents"].items():
        cid = str(reagent["pubchem_cid"])
        record = manifest["pubchem_records"][cid]
        if (_canonical_digest(reagent) != manifest["panel_sha256"][cid]
                or _canonical_digest(record["fields"]) != record["fields_sha256"]):
            raise ValueError(f"reagent provenance mismatch for {name}")
    hydride = catalog["reagents"]["NaH"]
    status = manifest["query_log"]["pubchem"]["24758_GHS+Classification"]["http_status"]
    if (hydride["pubchem_cid"] != 24758 or status != 404
            or hydride["pubchem_ghs_status"] != "http_404_missing"
            or manifest["pubchem_records"]["24758"]["fields"]["ghs_codes"] is not None
            or hydride["ghs_source"]["url"] != manifest["attribution"]["na_hydride"]
            or "2018/669" not in hydride["ghs_source"]["entry"] or "H260" not in hydride["ghs_codes"]):
        raise ValueError("missing sodium hydride provenance")
    audit = {
        "source_manifest_sha256": sha256(manifest_bytes).hexdigest(),
        "rulebase_sha256": files[_RULES]["sha256"],
        "protocols_sha256": files[_PROTOCOLS]["sha256"],
        "restricted_token_count": 0,
        "reagents": len(catalog["reagents"]),
        "reactive_groups": len(catalog["reactive_groups"]),
        "reviewed_pairs": len(catalog["pairs"]),
        "incompatible_pairs": sum(r["incompatible"] for r in catalog["pairs"]),
        "gas_pairs": sum(r["evolves_gas"] for r in catalog["pairs"]),
        "quenchable_pairs": sum(r["quenchable"] for r in catalog["pairs"]),
        "NaH": {"pubchem_http_status": status, **{k: hydride[k] for k in
                ("pubchem_cid", "pubchem_ghs_status", "ghs_codes", "ghs_source")}},
        "fixture_assumptions": suite["fixture_assumptions"],
    }
    return suite, audit


def _environment(suite, sealed):
    assumptions = suite["fixture_assumptions"]
    rules = clean.load_rulebase(
        _DATA / _RULES, stock_equivalents=assumptions["stock_mol_per_L_equivalent"],
        boiling_bounds=assumptions["boiling_bounds"] if sealed else None,
    )
    caps, initial = {}, {}
    for v in suite["vessels"]:
        values = suite["initial_vessel_defaults"] | suite["initial_vessel_overrides"].get(v, {})
        cap = caps[v] = ir.VesselCap(**{f.name: values[f.name] for f in fields(ir.VesselCap)})
        state = ir.VesselState(vol_mL=values["V_mL"], temp_K=values["T_K"], atm=values["atm"],
                               vented=values["vented"], jacket_on=values["jacketOn"],
                               contents=values["contents_mol"], taint=values["taint"])
        state.n_gas_mol = ir.P_atm * (cap.max_volume_mL - state.vol_mL) / (ir.R_gas_mL * state.temp_K)
        initial[v] = state
    return ir.Environment(caps, rules, suite["max_quench_rate_mL_per_min"]), initial


def _feed(op):
    if isinstance(op, ir.Add):
        return op.r
    if isinstance(op, ir.CleanVessel):
        return op.wash_r
    return None


def _compile(protocol, env, initial):
    ops = [ir.operation_from_obj(step) for step in protocol["steps"]]
    result = ir.check_trace(env, ops, initial)
    index, witness = result.first_failing_step, result.counterexample_witness
    pair = None
    if witness:
        op = ops[index]
        resident = result.final_state[witness["vessel_id"]].taint
        incoming = env.rules.reagent(_feed(op)).rg
        # The fixture selects a single group per reagent. Derive the pair even
        # for a higher-priority gas or moisture failure, before consulting expected.
        [(a, b)] = [(a, b) for a in incoming for b in resident if env.rules.incompatible_pair(a, b)]
        pair = sorted((a, b))
        witness["symbolic_witnesses"].update(incoming_group=f"RG{a}", resident_group=f"RG{b}")
    observed = dict(verdict=result.verdict, first_failing_step=index, witness_pair=pair,
                    invariant_code=witness["invariant_code"] if witness else None)
    if observed != protocol["expected"]:
        raise ValueError(f"{protocol['protocol_id']}: unexpected result {observed}")
    return ops, result, observed


def _spec(pid, ops, env, suite, audit):
    spec = dict(
        schema=contracts.SPEC, spec_id=f"4B-{pid}", benchmark_case="4B",
        protocol_domain="incompatibility_quench", source_format=suite["source_format"],
        source_manifest_sha256=audit["source_manifest_sha256"], rulebase_sha256=audit["rulebase_sha256"],
        vessel_count=len(env.caps), reagent_count=len({_feed(op) for op in ops if _feed(op)}),
        step_count=len(ops), max_quench_rate_mL_per_min=rat_to_obj(env.max_quench_rate_mL_per_min),
        assumed_hardware_limits=[], mechanism_ref_id=None, graph_sha256=None,
        safety_policy=dict(enforce_capacity=True, enforce_stoichiometry=True, enforce_thermal_boiling=True,
                           enforce_atmosphere_moisture=True, enforce_incompatibility_taint=True,
                           enforce_reactor_ag=False),
    )
    contracts.validate_spec(spec, expected_limits=[])
    if contracts.provenance_for(spec) != suite["provenance_tier"]:
        raise ValueError("inconsistent 4B provenance tier")
    return spec


def _rat(q):
    return str(q) if q.denominator == 1 else f"({q})"


def _option(q):
    return "none" if q is None else f"(some {_rat(q)})"


def _bool(b):
    return "true" if b else "false"


def _lean_op(op, vessels, cids):
    if isinstance(op, ir.Transfer):
        return f".transfer {vessels[op.src]} {vessels[op.dst]} {_rat(op.vol_mL)}"
    v = vessels[op.v]
    if isinstance(op, ir.SetVent):
        return f".setVent {v} {_bool(op.open)}"
    if isinstance(op, ir.Purge):
        return f".purge {v} .{op.atm.lower()}"
    if isinstance(op, ir.EnableJacket):
        return f".enableJacket {v} {_rat(op.Tc_K)}"
    feed = f"{v} {cids[_feed(op)]} {_rat(op.vol_mL)}"
    if isinstance(op, ir.CleanVessel):
        return f".cleanVessel {feed}"
    if isinstance(op, ir.ControlledQuench):
        # Lean derives direction from the incoming and resident groups.
        return (f".controlledQuench {feed} {_rat(op.rate)} {_rat(op.T_ceil_K)} "
                f"{_rat(op.delta_T_rise_K)} {_bool(op.evolves_gas)} {_rat(op.delta_n_gas_mol)}")
    if isinstance(op, ir.Add):
        return f".add {feed} {_rat(op.rate)}"
    raise ValueError("unsupported 4B instruction")


def _lean_state(state, vessels, cids, order):
    rows = []
    for v, x in state.items():
        # Lean prepends new inventory entries and appends new taint entries.
        inventory = ", ".join(f"({cids[r]}, {_rat(n)})" for r, n in reversed(x.contents.items()))
        retained = [g for g in order[v] if g in x.taint]
        groups = order[v] = retained + sorted(x.taint.difference(retained))
        rows.append(f"({vessels[v]}, ⟨{_rat(x.vol_mL)}, {_rat(x.temp_K)}, {_rat(x.pressure_kPa)}, "
                    f"{_rat(x.n_gas_mol)}, .{x.atm.lower()}, {_bool(x.vented)}, "
                    f"{_bool(x.jacket_on)}, {_rat(x.tc_K or 0)}, [{inventory}], {groups}, none⟩)")
    return "[\n    " + ",\n    ".join(rows) + "]"


def _lean_environment(env, sealed, vessels, cids, audit):
    caps = []
    for v, c in env.caps.items():
        caps.append(f"({vessels[v]}, ⟨{c.max_volume_mL}, {c.t_min_K}, {c.t_max_K}, {c.p_max_kPa}, "
                    f"{c.u_min_K}, {c.u_max_K}, {_bool(c.has_vent)}, {_bool(c.has_jacket)}, "
                    f"{_bool(c.has_inert_purge)}⟩)")
    rows, placeholders = [], []
    for name, cid in cids.items():
        r = env.rules.reagent(name)
        bp = _option(r.bp_K)
        gas_bp = sealed.rules.reagent(name).bp_K
        if gas_bp != r.bp_K:
            bp = f"(if sealedGas then {_option(gas_bp)} else {bp})"
        if r.density_g_mL is None:
            if r.c_stock_mol_per_L is None:
                raise ValueError(f"no inventory model for {name}")
            placeholders.append(name)
        rows.append(f"⟨{cid}, {_rat(r.molar_mass_g_mol)}, {_rat(r.density_g_mL or 1)}, "
                    f"{_option(r.c_stock_mol_per_L)}, .{r.phase_tag}, {bp}, {sorted(r.rg)}, "
                    f"{_bool(r.air_sens)}, {_bool(r.water_sens)}, {_bool(r.protic)}⟩")
    audit["lean_stock_density_placeholder"] = {
        "reagents": placeholders, "value": 1,
        "basis": "Positive type guard only. Stock concentration determines moles for all listed reagents.",
    }
    def pairs(items):
        return str(sorted(tuple(sorted(pair)) for pair in items))
    directed = ", ".join(f"({a}, {b}, true)" for a, b in sorted(env.rules.quenches))
    return [
        "module", "", "public import Mathlib.Tactic.NormNum", "public import FormalChemLab.Protocol.ProtocolFoundations",
        "import all FormalChemLab.Protocol.ProtocolFoundations", "import all Batteries.Data.Except", "", "public section", f"namespace {_NS}", "",
        "set_option autoImplicit false", "set_option maxHeartbeats 3000000",
        "attribute [local semireducible] Rat.add Rat.mul Rat.inv", "",
        "-- Reagent IDs are PubChem CIDs. Missing stock densities use an unused positive value.",
        "-- Only the sealed gas fixture uses the synthetic boiling bounds.",
        "def fixture (sealedGas : Bool) : Env where",
        "  caps := [" + ", ".join(caps) + "]",
        "  reagents := [\n    " + ",\n    ".join(rows) + "]",
        "  incompatPairs := " + pairs(env.rules.incompatible),
        "  gasPairs := " + pairs(env.rules.gas_evolving),
        f"  quenchablePairs := [{directed}]",
        f"  maxQuenchRate := {_option(env.max_quench_rate_mL_per_min)}", "",
        "private theorem advance {e : Env} {s t : LabState} {op : StepOp}",
        "    {i : Nat} {ops : List StepOp} (h : checkStep e s op = .ok t) :",
        "    checkTraceAux e i s (op :: ops) = checkTraceAux e (i + 1) t ops := by",
        "  rw [checkTraceAux, h]", "",
    ]


def _generate(cases, env, sealed, audit):
    used = {_feed(op) for ops, _, _ in cases.values() for op in ops if _feed(op)}
    cids = {k: env.rules.reagent(k).pubchem_cid for k in sorted(used)}
    vessels = {k: i for i, k in enumerate(env.caps)}
    lines = _lean_environment(env, sealed, vessels, cids, audit)
    states, proofs = {}, {}
    declarations = []

    def intern(table, prefix, term, declaration):
        if term not in table:
            name = f"{prefix}{len(table)}"
            table[term] = name
            lines.extend([declaration(name, term), ""])
        return table[term]

    for pid, (ops, result, observed) in cases.items():
        e = f"(fixture {_bool(pid == 'sealed_gas')})"
        lines.append(f"-- {pid}")
        order = {v: [] for v in vessels}
        trace = [intern(states, "state", _lean_state(s, vessels, cids, order),
                        lambda name, term: f"def {name} : LabState := {term}") for s in result.trace]
        actions = [_lean_op(op, vessels, cids) for op in ops]
        steps = []
        for i, action in enumerate(actions):
            if i == result.first_failing_step:
                w = result.counterexample_witness
                value = 0
                if observed["invariant_code"] == "unvented_gas_evolution":
                    value = ops[i].delta_n_gas_mol
                elif observed["invariant_code"] == "unsafe_quench_guard":
                    value = ops[i].rate
                fail = f"⟨.{w['invariant_code']}, some {vessels[w['vessel_id']]}, none, {_rat(value)}⟩"
                rhs = f".error {fail}"
            else:
                rhs = f".ok {trace[i + 1]}"
            term = f"checkStep {e} {trace[i]} ({action}) = {rhs}"
            steps.append(intern(proofs, "step", term,
                                lambda name, term: f"private theorem {name} :\n    {term} := by decide"))
        args = f"{e} {trace[0]} [{', '.join(actions)}]"
        name = _THEOREMS[pid]
        declarations.append(name)
        chain = ["checkTrace"] + [f"advance {h}" for h in steps[:len(trace) - 1]]
        if result.first_failing_step is None:
            lines.extend([
                f"theorem {name} :\n    TraceSafe {args} {trace[-1]} := by",
                "  apply checkTrace_sound",
                f"  rw [{', '.join(chain)}]",
                "  decide", "",
            ])
        else:
            chain.extend(["checkTraceAux", steps[-1]])
            lines.extend([
                f"theorem {name} :\n    ¬ ∃ t, TraceSafe {args} t := by",
                f"  have h : checkTrace {args} =",
                f"      .error ⟨{result.first_failing_step}, {fail}⟩ := by",
                f"    rw [{', '.join(chain)}]",
                "  exact checkTrace_reject_sound h", "",
            ])
        if pid == "FI-4B-1":
            declarations.append(_TAINT)
            v = vessels[ops[2].src]
            lines.extend([
                f"theorem {_TAINT} :",
                f"    1 ∈ (getVessel {trace[3]} {v}).taint ∧ (getVessel {trace[3]} {v}).contents = [] := by",
                f"  have h : checkTrace {e} {trace[2]} [{actions[2]}] = .ok {trace[3]} := by",
                f"    rw [checkTrace, advance {steps[2]}]",
                "    decide",
                "  exact ⟨taint_monotone_without_clean h (by decide) (by decide), by decide⟩", "",
            ])

    lines.extend(f"#print axioms {name}" for name in declarations)
    lines.extend(["", f"end {_NS}", "end", ""])
    return "\n".join(lines)


def _lean(path):
    start = perf_counter()
    proc = subprocess.run(["lake", "env", "lean", str(path)], cwd=_ROOT.parents[1] / "lean", env=lean_env(),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if __name__ == "__main__":
        print(f"lake env lean {Path(path).name} exited {proc.returncode} in {perf_counter()-start:.3f} s")
    return proc


def _verify():
    proc = _lean(_LEAN)
    _LEAN.with_suffix(".stdout").write_text(proc.stdout, encoding="utf-8")
    if proc.returncode:
        raise RuntimeError(proc.stdout)
    if __name__ == "__main__":
        print(proc.stdout, end="")
    audited = {}
    for name, deps in re.findall(r"'([^']+)' depends on axioms:\s*\[([^\]]*)\]", proc.stdout):
        axioms = [d.strip() for d in deps.split(",") if d.strip()]
        if set(axioms) - {"propext", "Classical.choice", "Quot.sound"}:
            raise ValueError(f"unexpected dependencies for {name}: {axioms}")
        audited[name] = axioms
    if set(audited) != {f"{_NS}.{name}" for name in [*_THEOREMS.values(), _TAINT]}:
        raise ValueError(f"incomplete theorem audit: {proc.stdout}")
    return audited


def _injections(cases, run_lean):
    checks = []
    for pid, code, index in (("FI-4B-1", "transitive_taint_incompatibility", 3),
                             ("FI-4B-2", "incompatible_wash_solvent", 4)):
        _, result, observed = cases[pid]
        state = result.final_state["V"]
        if ((observed["invariant_code"], observed["first_failing_step"]) != (code, index)
                or state.contents or state.vol_mL or not state.vented
                or (pid == "FI-4B-2" and state.atm != "Inert")):
            raise ValueError(f"invalid fault injection {pid}")
        checks.append(dict(id=pid, **observed, passed=True, counterexample_witness=result.counterexample_witness))
    tamper = dict(id="FI-4B-3", invariant_code=None, first_failing_step=None,
                  mutation="Remove RG1/RG11 from incompatPairs", outcome="not_run",
                  exit_code=None, passed=False)
    if run_lean:
        original = _LEAN.read_text()
        matrix = next(line for line in original.splitlines() if "incompatPairs :=" in line)
        if matrix.count("(1, 11), ") != 1:
            raise ValueError("missing acid compatibility pair")
        changed = original.replace(matrix, matrix.replace("(1, 11), ", ""))
        failure_line = next(i for i, line in enumerate(changed.splitlines(), 1)
                            if "checkStep " in line and ".pairwise_incompatibility" in line)
        with tempfile.TemporaryDirectory(dir=_OUTPUT) as tmp:
            target = Path(tmp) / _LEAN.name
            target.write_text(changed)
            proc = _lean(target)
        # A missing import, process failure or unrelated elaboration error cannot pass.
        if proc.returncode != 1 or not re.search(rf":{failure_line}:\d+: error.*decide", proc.stdout):
            raise RuntimeError(f"unexpected tamper outcome ({proc.returncode}): {proc.stdout}")
        tamper.update(outcome="lean_kernel_rejection", exit_code=proc.returncode, passed=True,
                      theorem=_THEOREMS["direct_NaCN"], failing_line=failure_line)
    return [*checks, tamper]


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def run_case_4b(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    suite, source = _sources()
    base, gas = _environment(suite, False), _environment(suite, True)
    specs, cases = [], {}
    for protocol in suite["protocols"]:
        pid = protocol["protocol_id"]
        env, initial = gas if pid == "sealed_gas" else base
        cases[pid] = _compile(protocol, env, initial)
        specs.append(_spec(pid, cases[pid][0], env, suite, source))
    if cases.keys() != _THEOREMS.keys() or len(specs) != len(cases):
        raise ValueError("missing or duplicate benchmark protocol")
    _OUTPUT.mkdir(parents=True, exist_ok=True)
    _LEAN.write_text(_generate(cases, base[0], gas[0], source))
    audited = _verify() if run_lean else {}

    certs, rows = [], []
    for spec, protocol in zip(specs, suite["protocols"], strict=True):
        pid = protocol["protocol_id"]
        _, result, observed = cases[pid]
        name = f"{_NS}.{_THEOREMS[pid]}"
        lean = dict(lean_status="verified" if name in audited else "not_run",
                    lean_theorem_name=name if name in audited else None)
        certs.append(dict(
            schema=contracts.CERT, cert_id=f"4B-{pid}-cert", spec_id=spec["spec_id"],
            protocol_domain=spec["protocol_domain"], verdict=result.verdict, steps_total=spec["step_count"],
            first_failing_step=result.first_failing_step, violated_invariants=result.violated_invariants,
            counterexample_witness=result.counterexample_witness,
            provenance_tier=contracts.provenance_for(spec), **lean,
        ))
        rows.append(dict(protocol_id=pid, category=protocol["category"], **observed, **lean))
    contracts.validate_run_bundle(specs, certs, audited_theorems=audited, expected_limits={})
    checks = _injections(cases, run_lean) if run_fault_injections else []
    counts = Counter(row["verdict"] for row in rows)
    hazards = Counter(row["category"] for row in rows if row["invariant_code"])
    if counts != {"compiled_safe": 2, "rejected_compile_error": 13} or len(hazards) != 5:
        raise ValueError("incomplete case 4B coverage")
    report = dict(
        benchmark_case="4B", rulebase_audit=source, protocols=rows, fault_injections=checks,
        counts=dict(protocols=len(rows), **counts, validated_specs=len(specs), validated_certs=len(certs),
                    verified_certs=sum(c["lean_status"] == "verified" for c in certs),
                    audited_theorems=len(audited), injections_passed=sum(c["passed"] for c in checks)),
        rejected_by_category=dict(hazards), lean_axioms=audited,
    )
    clean.assert_cleanroom_hygiene(report)
    _write_json(_OUTPUT / "contracts_4b.json", dict(specs=specs, certs=certs))
    _write_json(_ROOT / "reports/m4_case4b_audit.json", report)
    return report


if __name__ == "__main__":
    start = perf_counter()
    result = run_case_4b()
    print(json.dumps(result["counts"], sort_keys=True))
    print(f"Case 4B completed in {perf_counter() - start:.3f} s")
