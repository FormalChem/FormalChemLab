"""Offline Case 4A equipment projection and kernel certificates for the pinned XDL slice."""

import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from formalchemlab.engines.protocols.lean_emitter import lean_env

from formalchemlab.engines.protocols import chemsop_ir as ir, contracts, synthesis_xdl as xdl
from formalchemlab.core.rationals import canonical_rat as rat_to_obj, parse_rat as to_rat
from formalchemlab.engines.protocols.rulebase import load_rulebase

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw/case_4a"
MANIFEST = DATA / "manifest_4a_xdl.json"
CATALOG = RAW / "case_4a_reagent_catalog.json"
RULES = DATA / "raw/case_4b/cleanroom_cameo_rulebase.json"
LEAN = ROOT / "outputs/GeneratedProtoCertA.lean"
OUTPUT = ROOT / "outputs/case_4a"
NAMESPACE = "FormalChemLab.M4.CertA"
INSTRUMENTS = {"FlowCellSampling", "DetermineNMRRatio", "PreparativeChromatography", "ResetHandling"}


def _sources():
    manifest = json.loads(MANIFEST.read_bytes())
    tracked = {row["path"]: row for row in manifest["tracked_files"]}
    if set(tracked) != {str(p.relative_to(DATA)) for p in RAW.iterdir() if p.suffix in (".json", ".xdl")}:
        raise ValueError("Unexpected Case 4A input set")
    for path, row in tracked.items():
        raw = (DATA / path).read_bytes()
        if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(f"Tracked input mismatch: {path}")
    names = set(manifest["procedures"])
    if len(names) != 4 or names != {p.name for p in RAW.glob("*.xdl")}:
        raise ValueError("Incomplete XDL procedure mapping")
    return manifest


def _hardening():
    forbidden = "forbidden XML declaration or encoding"
    cases = {
        "DOCTYPE": (b"<!DOCTYPE XDL><XDL/>", forbidden),
        "ENTITY": (b'<!ENTITY x "y"><XDL/>', forbidden),
        "oversize": (b"<XDL/>".ljust(300001), "input exceeds 300000 bytes"),
    }
    rejected = {}
    for name, (payload, reason) in cases.items():
        try:
            xdl.parse_xml(payload)
        except ValueError as error:
            if str(error) != reason:
                raise
            rejected[name] = dict(bytes=len(payload), pre_parse_rejection=str(error))
        else:
            raise ValueError(f"Accepted forbidden input: {name}")
    return rejected


@dataclass
class Trace:
    name: str
    theorem: str
    env: ir.Environment
    ops: list
    result: ir.TraceResult
    limits: list
    expected_limits: list
    audit: dict


def _audit_source(name, manifest, catalog, rules):
    metadata = manifest["procedures"][name]
    source = (RAW / name).read_bytes()
    graph = (RAW / metadata["graph"]).read_bytes()
    root = xdl.parse_xml(source)
    synthesis = root.find("Synthesis")
    steps = list(xdl._expand(root, synthesis))
    tags = Counter(e.tag for e in root.iter())
    if tags != metadata["xml_tag_census"]:
        raise ValueError(f"Tag census mismatch: {name}")
    ids = {e.attrib["id"] for e in synthesis.findall("Hardware/Component")}
    caps, limits = xdl._hardware(graph, ids, xdl.DEFAULT_LIMITS)
    expected = [r for r in manifest["assumed_hardware_limits"] if r["vessel_id"] in ids]
    if {(r["vessel_id"], r["field"]): r["value"] for r in limits} != {
        (r["vessel_id"], r["field"]): r["value"] for r in expected
    }:
        raise ValueError(f"Graph defaults differ from manifest: {name}")
    declared = sorted(e.attrib["name"] for e in synthesis.findall("Reagents/Reagent"))
    missing = {}
    for key in declared:
        if key not in catalog["reagents"]:
            missing[key] = ["identity"]
        else:
            row = catalog["reagents"][key]
            absent = [field for field in ("density_g_mL", "boiling_point_K") if row[field] is None]
            if absent:
                missing[key] = absent
    audit = dict(source=name, graph=metadata["graph"], source_format="xdl_xml",
                 provenance_tier="real_xdl_protocol", xml_tag_census=tags,
                 synthesis_tags=Counter(e.tag for e in synthesis.find("Procedure")),
                 expanded_tags=Counter(tag for tag, _, _ in steps),
                 excluded_instrument_steps=Counter(tag for tag, _, _ in steps if tag in INSTRUMENTS),
                 missing_properties=missing, assumed_hardware_limits=limits,
                 declared_reagents=declared, vessel_count=len(caps))
    try:
        parsed = xdl.parse_xdl(source, graph, rules=rules, projection=True)
    except ValueError as error:
        # No IR step exists for a molar charge without a volume conversion.
        if str(error) != metadata["projection_detail"] or not str(error).startswith("missing density"):
            raise
        audit.update(projection_status="missing_input", projection_detail=str(error),
                     verdict="not_run", lean_status="not_run", step_count=0)
        return audit, None
    env = ir.Environment(parsed.caps, rules)
    result = ir.check_trace(env, parsed.ops)
    audit.update(projection_status="lowered", projection_notes=Counter(parsed.projection_notes),
                 initial_vented=False, initial_temp_K=rat_to_obj(ir.VesselState().temp_K))
    return audit, Trace(Path(name).stem, "realXdlCompiled", env, parsed.ops, result,
                        parsed.assumed_hardware_limits, expected, audit)


def _mutations(manifest, rules):
    plan = manifest["candidate_mutations"]
    name, graph = plan["source"], plan["graph"]
    if graph != manifest["procedures"][name]["graph"]:
        raise ValueError("Mutation graph differs from source")
    synthesis = xdl.parse_xml(RAW / name).find("Synthesis")
    procedure = synthesis.find("Procedure")
    first, second = procedure[:2]
    v = first.attrib["vessel"]
    if (first.tag, second.tag, v) != ("Add", "Add", plan["vessel_id"]):
        raise ValueError("Missing source Add slots")
    # Lower actual fragments through the same parser. Never skip a blocked
    # instruction when reporting the unmodified procedure's verdict.

    def fragment(*nodes):
        doc = ET.Element("Synthesis")
        doc.extend([synthesis.find("Hardware"), synthesis.find("Reagents")])
        ET.SubElement(doc, "Procedure").extend(nodes)
        return xdl.parse_xdl(ET.tostring(doc), RAW / graph, rules=rules, projection=True)

    zinc = procedure.find("Add[@reagent='Zinc']")
    transfer = procedure.find("Transfer")
    solvent = procedure.find("Dissolve[@solvent='dcm']")
    base = fragment(solvent, transfer)
    if "water" not in base.reagents:
        raise ValueError("Missing source water declaration")
    env = ir.Environment(base.caps, rules)
    expected = [r for r in manifest["assumed_hardware_limits"] if r["vessel_id"] in env.caps]
    charge, empty = base.ops[:2]
    sensitive, = fragment(zinc).ops
    for key, theorem, code, lock in [
        ("FI-4A-1", "faultOverfillRejected", "vessel_overfill", "k_overfill"),
        ("FI-4A-2", "faultOverpressureRejected", "pressure_limit_violation", "k_overpressure"),
    ]:
        row = plan[key]
        # Replace both source Add slots before lowering: the first unmodified
        # charge cannot be assigned a volume from the available measurements.
        slots = []
        for slot, step in zip((first, second), row["steps"], strict=True):
            if step["op"] == "SetVent":
                slots.append(ET.Element("SetVent", vessel=v, open=str(step["open"])))
            else:
                slots.append(ET.Element(slot.tag, vessel=v, reagent=step["reagent_id"],
                                        volume=step["vol_mL"], rate=step["rate_mL_per_min"]))
        ops = fragment(*slots).ops
        if row["first_failing_step"] != plan[lock] or row["invariant_code"] != code:
            raise ValueError(f"Inconsistent lock: {key}")
        yield _fault(key, theorem, code, plan[lock], ops, row["initial_vented"], base, env,
                     expected, plan, row)

    yield _fault("sealed-boiling", "faultSealedBoilingRejected", "sealed_boiling_violation", 2,
                 [charge, ir.SetVent(charge.v, False), ir.HeatChill(charge.v, 320, 1)],
                 True, base, env, expected, plan)
    yield _fault("empty-transfer", "faultEmptyTransferRejected", "negative_inventory", 0,
                 [empty], True, base, env, expected, plan)
    if not rules.reagent(sensitive.r).air_sens:
        raise ValueError("Expected air-sensitive source charge")
    # No purge hardware is specified in the graph. Give only the synthetic
    # control and its omission twin a purge-capable vessel.
    vessel = sensitive.v
    caps = {**base.caps, vessel: replace(base.caps[vessel], has_inert_purge=True)}
    purge_env = ir.Environment(caps, rules)
    control = [ir.Purge(vessel, "Inert"), sensitive]
    initial = ir.initial_state(purge_env, 298, vented=True)
    if ir.check_trace(purge_env, control, initial).verdict != "compiled_safe":
        raise ValueError("Inert control failed")

    def purge_limits(rows):
        return [dict(r, value=True, basis="Synthetic purge-capable control and omission twin")
                if (r["vessel_id"], r["field"]) == (vessel, "has_inert_purge") else r for r in rows]

    twin = replace(base, caps=caps, assumed_hardware_limits=purge_limits(base.assumed_hardware_limits))
    omitted = _fault("omitted-purge", "faultOmittedPurgeRejected", "atmosphere_not_inert", 0,
                     control[1:], True, twin, purge_env, purge_limits(expected), plan)
    omitted.audit.update(control_prefix=dict(op="Purge", v=vessel, atm="Inert"),
                         control_verdict="compiled_safe", synthetic_inert_purge_vessel=vessel)
    yield omitted


def _fault(key, theorem, code, index, ops, vented, base, env, expected, plan, lock=None):
    initial = ir.initial_state(env, 298, vented=vented)
    result = ir.check_trace(env, ops, initial)
    w = result.counterexample_witness
    if (result.verdict != "rejected_compile_error" or result.first_failing_step != index
            or result.violated_invariants[0] != code or w["invariant_code"] != code
            or w["op_kind"] != type(ops[index]).__name__ or w["step_index"] != index):
        raise ValueError(f"Unexpected mutation result: {key} {w}")
    if lock and w != lock["observed_prefix_witness"]:
        raise ValueError(f"Locked witness changed: {key}")
    audit = dict(source=plan["source"], graph=plan["graph"], mutation_id=key,
                 initial_vented=vented, initial_temp_K=rat_to_obj(298),
                 operations=[dict(op=type(op).__name__, **{
                     k: rat_to_obj(x) if isinstance(x, Fraction) else x for k, x in asdict(op).items()
                 }) for op in ops])
    if key == "FI-4A-2":
        op = ops[index]
        state = result.final_state[op.v]
        cap, bp = env.caps[op.v], env.rules.reagent(op.r).bp_K
        head = cap.max_volume_mL - state.vol_mL - op.vol_mL
        pressure = state.n_gas_mol * ir.R_gas_mL * state.temp_K / head
        if (state.vented or head <= 0 or not state.temp_K < bp or pressure <= cap.p_max_kPa
                or rat_to_obj(pressure) != w["rational_witnesses"]["pressure"]):
            raise ValueError("Expected isolated sub-boiling compression")
        audit.update(headspace_mL=rat_to_obj(head), trapped_gas_mol=rat_to_obj(state.n_gas_mol),
                     boiling_point_K=rat_to_obj(bp), pressure_kPa=rat_to_obj(pressure))
    return Trace(key, theorem, env, ops, result, base.assumed_hardware_limits, expected, audit)


def _q(x):
    x = to_rat(x)
    return str(x) if x.denominator == 1 and x >= 0 else f"({x})"


def _op(op, vessels, reagents):
    if isinstance(op, ir.Transfer):
        return f".transfer {vessels[op.src]} {vessels[op.dst]} {_q(op.vol_mL)}"
    v = vessels[op.v]
    if isinstance(op, ir.Add):
        return f".add {v} {reagents[op.r]} {_q(op.vol_mL)} {_q(op.rate)}"
    if isinstance(op, ir.HeatChill):
        return f".heatChill {v} {_q(op.target_T_K)} {_q(op.dur_min)}"
    if isinstance(op, ir.Stir):
        return f".stir {v} {_q(op.dur_min)}"
    if isinstance(op, ir.SetVent):
        return f".setVent {v} {str(op.open).lower()}"
    if isinstance(op, ir.Evaporate):
        return f".evaporate {v} {_q(op.removed_vol_mL)} {_q(op.target_T_K)}"
    raise ValueError(f"Unsupported certificate operation: {op}")


def _failure(w):
    values = {k: to_rat(v) for k, v in w["rational_witnesses"].items()}
    match w["invariant_code"]:
        case "mass_transfer_mismatch":
            return values["requested"]
        case "vessel_overfill":
            return values["volume"]
        case "pressure_limit_violation":
            return values["pressure"]
        case "sealed_boiling_violation":
            return values["temp"]
        case "negative_inventory":
            return values["available"] - values["requested"]
        case "atmosphere_not_inert":
            return 0
        case _:
            raise ValueError("Unsupported failure witness")


def _lean_trace(t):
    """Emit every op, including the unreachable suffix. Only reachable feeds need physics."""
    ns = t.theorem[0].upper() + t.theorem[1:] + "Data"
    vessels = {v: i for i, v in enumerate(sorted(t.env.caps))}
    reagents = {r: i for i, r in enumerate(sorted({op.r for op in t.ops if isinstance(op, ir.Add)}))}
    k = t.result.first_failing_step
    w = t.result.counterexample_witness
    if k is None:
        raise ValueError("Expected a rejecting projection for the pinned data")
    used = sorted({op.r for op in t.ops[:k+1] if isinstance(op, ir.Add)})
    lines = [f"namespace {ns}", "", f"-- Vessel ids: {list(vessels)}", f"-- Reagent ids: {list(reagents)}"]
    caps = []
    for v, i in vessels.items():
        c = t.env.caps[v]
        params = ", ".join(_q(q) for q in (c.max_volume_mL, c.t_min_K, c.t_max_K, c.p_max_kPa,
                                           c.u_min_K, c.u_max_K))
        flags = ", ".join(str(b).lower() for b in (c.has_vent, c.has_jacket, c.has_inert_purge))
        caps.append(f"({i}, ⟨{params}, {flags}⟩)")
    feeds = []
    for name in used:
        r = t.env.rules.reagent(name)
        if r.c_stock_mol_per_L is not None or r.density_g_mL is None or r.bp_K is None:
            raise ValueError(f"Expected known neat feed: {name}")
        flags = ", ".join(str(b).lower() for b in (r.air_sens, r.water_sens, r.protic))
        feeds.append(f"⟨{reagents[name]}, {_q(r.molar_mass_g_mol)}, {_q(r.density_g_mL)}, none, "
                     f".{r.phase_tag}, some {_q(r.bp_K)}, {sorted(r.rg)}, {flags}⟩")
    lines.extend(["def env : Env := {", "  caps := [" + ",\n           ".join(caps) + "]",
                  "  reagents := [" + ", ".join(feeds) + "]", "}", ""])
    for j, states in enumerate(t.result.trace):
        rows = []
        for v, i in vessels.items():
            s = states[v]
            contents = ", ".join(f"({reagents[n]}, {_q(q)})" for n, q in s.contents.items())
            rows.append(f"({i}, ⟨{_q(s.vol_mL)}, {_q(s.temp_K)}, {_q(s.pressure_kPa)}, "
                        f"{_q(s.n_gas_mol)}, .{s.atm.lower()}, {str(s.vented).lower()}, false, 0, "
                        f"[{contents}], {sorted(s.taint)}, none⟩)")
        lines.append(f"def st{j} : LabState :=\n  [" + ",\n   ".join(rows) + "]")
    lines.append("")
    for i, op in enumerate(t.ops):
        lines.append(f"def op{i} : StepOp := {_op(op, vessels, reagents)}")
    ops = [f"op{i}" for i in range(len(t.ops))]
    lines += ["def ops : List StepOp := [" + ", ".join(ops) + "]",
              f"def failure : StepFailure := ⟨.{w['invariant_code']}, some {vessels[w['vessel_id']]}, "
              f"none, {_q(_failure(w))}⟩", "", f"end {ns}", "", f"open {ns} in",
              f"theorem {t.theorem} :",
              f"    checkTrace env st0 ops = .error ⟨{k}, failure⟩ ∧",
              f"    TraceSafe env st0 [{', '.join(ops[:k])}] st{k} ∧",
              "    (¬ ∃ u, TraceSafe env st0 ops u) := by"]
    for i in range(k + 1):
        expected = f".ok st{i+1}" if i < k else ".error failure"
        lines.append(f"  have h{i} : checkStep env st{i} op{i} = {expected} := by decide")
    rewrites = "".join(f", advance h{i}" for i in range(k))
    lines += [f"  have bad : checkTrace env st0 ops = .error ⟨{k}, failure⟩ := by",
              f"    rw [checkTrace, ops{rewrites}, checkTraceAux, h{k}]",
              "  refine ⟨bad, checkTrace_sound ?_, checkTrace_reject_sound bad⟩",
              f"  rw [checkTrace{rewrites}]", "  decide", ""]
    return "\n".join(lines)


def _generate(traces):
    header = """module

public import Mathlib.Tactic.NormNum
public import FormalChemLab.Protocol.ProtocolFoundations
import all FormalChemLab.Protocol.ProtocolFoundations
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

"""
    proofs = {}
    for t in traces:
        proof = _lean_trace(t)
        if proofs.setdefault(t.theorem, proof) != proof:
            raise ValueError("Distinct traces cannot share a theorem")
    names = [f"{NAMESPACE}.{name}" for name in proofs]
    footer = f"end {NAMESPACE}\nend\n\n" + "".join(f"#print axioms {n}\n" for n in names)
    header += "-- Only feeds reached before or at the rejection require reagent data.\n"
    header += "-- Identical equipment traces: " + ", ".join(
        t.audit["source"] for t in traces if t.theorem == "realXdlCompiled") + "\n"
    LEAN.write_text(header + "\n".join(proofs.values()) + "\n" + footer, encoding="utf-8")
    return names


def _lean(path):
    start = perf_counter()
    proc = subprocess.run(["lake", "env", "lean", str(path)], cwd=ROOT.parents[1] / "lean", env=lean_env(),
                          capture_output=True, text=True)
    print(f"lake env lean {path.name}: exit {proc.returncode}, {perf_counter()-start:.3f} s")
    return proc


def _verify(names):
    proc = _lean(LEAN)
    LEAN.with_suffix(".stdout").write_text(proc.stdout, encoding="utf-8")
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr)
    print(proc.stdout, end="")
    matches = re.findall(r"'([^']+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])",
                         proc.stdout)
    if [name for name, _ in matches] != names:
        raise RuntimeError("Incomplete Lean axiom audit")
    deps = {name: [x.strip() for x in row.split(",") if x.strip()] for name, row in matches}
    for name, values in deps.items():
        if set(values) - {"propext", "Classical.choice", "Quot.sound"}:
            raise ValueError(f"Unexpected dependencies: {name} {values}")
    return deps


def _tamper(trace):
    text = LEAN.read_text(encoding="utf-8")
    start = text.index("namespace FaultOverpressureRejectedData")
    v = trace.ops[0].v
    idx = sorted(trace.env.caps).index(v)
    cap = trace.env.caps[v]
    prefix = f"({idx}, ⟨{_q(cap.max_volume_mL)}, {_q(cap.t_min_K)}, {_q(cap.t_max_K)}, "
    old = prefix + _q(cap.p_max_kPa) + ","
    new = prefix + "250,"
    pos = text.index(old, start)
    edited = text[:pos] + new + text[pos+len(old):]
    failure_line = edited.count("\n", 0, edited.index("have h1 : checkStep", start)) + 1
    with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
        copy = Path(tmp) / LEAN.name
        copy.write_text(edited, encoding="utf-8")
        proc = _lean(copy)
    error = proc.stdout + proc.stderr
    if proc.returncode != 1 or not re.search(rf":{failure_line}:\d+: error[^\n]*decide", error):
        raise RuntimeError(f"Expected kernel rejection at overpressure step: {error}")
    return dict(id="FI-4A-3", vessel_id=v, field="p_max_kPa", original=rat_to_obj(cap.p_max_kPa),
                tampered=rat_to_obj(250), first_failing_step=None, exit_code=proc.returncode,
                theorem=f"{NAMESPACE}.{trace.theorem}", invariant_code=None,
                verdict="lean_kernel_rejection", passed=True)


def _contracts(traces, audited, digests):
    specs, certs, expected = [], [], {}
    for t in traces:
        source = "synthetic_fault_mutation" if "mutation_id" in t.audit else "xdl_xml"
        spec = dict(schema=contracts.SPEC, spec_id=f"4A-{t.name}", benchmark_case="4A",
                    protocol_domain="xdl_synthesis", source_format=source, **digests,
                    vessel_count=len(t.env.caps), reagent_count=len(t.audit["declared_reagents"]),
                    step_count=len(t.ops), assumed_hardware_limits=t.limits,
                    max_quench_rate_mL_per_min=None, mechanism_ref_id=None, graph_sha256=None,
                    safety_policy=dict(enforce_capacity=True, enforce_stoichiometry=False,
                                       enforce_thermal_boiling=True, enforce_atmosphere_moisture=True,
                                       enforce_incompatibility_taint=True, enforce_reactor_ag=False))
        theorem = f"{NAMESPACE}.{t.theorem}"
        cert = dict(schema=contracts.CERT, cert_id=f"4A-{t.name}-cert", spec_id=spec["spec_id"],
                    protocol_domain=spec["protocol_domain"], provenance_tier=contracts.provenance_for(spec),
                    verdict=t.result.verdict, steps_total=len(t.ops),
                    first_failing_step=t.result.first_failing_step,
                    violated_invariants=t.result.violated_invariants,
                    counterexample_witness=t.result.counterexample_witness,
                    lean_theorem_name=theorem if theorem in audited else None,
                    lean_status="verified" if theorem in audited else "not_run")
        specs.append(spec)
        certs.append(cert)
        expected[spec["spec_id"]] = t.expected_limits
        t.audit.update(source_format=source, step_count=len(t.ops),
                       **{k: v for k, v in cert.items() if k not in ("schema", "protocol_domain", "steps_total")})
    contracts.validate_run_bundle(specs, certs, audited_theorems=audited, expected_limits=expected)
    return dict(specs=specs, certs=certs)


def _write(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="ascii")


def run_case_4a(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    manifest = _sources()
    digests = dict(source_manifest_sha256=sha256(MANIFEST.read_bytes()).hexdigest(),
                   rulebase_sha256=sha256(RULES.read_bytes()).hexdigest())
    hardening = _hardening()
    rules = load_rulebase(RULES, CATALOG)
    catalog = json.loads(CATALOG.read_bytes())
    procedures, traces, census = {}, [], Counter()
    for name in manifest["procedures"]:
        audit, trace = _audit_source(name, manifest, catalog, rules)
        procedures[name] = audit
        census.update(audit["xml_tag_census"])
        if trace is not None:
            traces.append(trace)
    if census != manifest["xml_tag_census"] or len(traces) != 2:
        raise ValueError("Unexpected procedure coverage")
    faults = list(_mutations(manifest, rules))
    for trace in faults:
        trace.audit["declared_reagents"] = procedures[trace.audit["source"]]["declared_reagents"]
    all_traces = traces + faults
    OUTPUT.mkdir(exist_ok=True, parents=True)
    names = _generate(all_traces)
    audited = _verify(names) if run_lean else {}
    bundle = _contracts(all_traces, audited, digests)
    injections = []
    if run_fault_injections:
        for t in faults[:2]:
            w = t.result.counterexample_witness
            injections.append(dict(id=t.name, verdict=t.result.verdict, invariant_code=w["invariant_code"],
                                   first_failing_step=w["step_index"], passed=True,
                                   counterexample_witness=w))
        injections.append(_tamper(faults[1]) if run_lean else dict(
            id="FI-4A-3", invariant_code=None, first_failing_step=None,
            exit_code=None, verdict="not_run", passed=False))
    report = dict(benchmark_case="4A", license=manifest["license"], doi=manifest["deposits"][0]["doi"],
                  **digests, verified_files=manifest["tracked_files"], xml_hardening=hardening,
                  xml_tag_census=census, procedures=procedures,
                  locked_prefix_basis=manifest["candidate_mutations"]["basis"],
                  k_overfill=manifest["candidate_mutations"]["k_overfill"],
                  k_overpressure=manifest["candidate_mutations"]["k_overpressure"],
                  fault_mutations=[t.audit for t in faults], fault_injections=injections,
                  lean_axioms=audited,
                  counts=dict(procedures=len(procedures), lowered=len(traces),
                              missing_input=len(procedures) - len(traces), mutations_rejected=len(faults),
                              **Counter(t.result.verdict for t in all_traces),
                              specs_validated=len(bundle["specs"]), certs_validated=len(bundle["certs"]),
                              lean_verified=sum(c["lean_status"] == "verified" for c in bundle["certs"]),
                              audited_theorems=len(audited),
                              fault_injections_passed=sum(i.get("passed", False) for i in injections)))
    _write(OUTPUT / "contracts_4a.json", bundle)
    _write(ROOT / "reports/m4_case4a_audit.json", report)
    return report


if __name__ == "__main__":
    start = perf_counter()
    report = run_case_4a()
    print(json.dumps(report["counts"], sort_keys=True))
    print(f"Case 4A: {perf_counter()-start:.3f} s")
