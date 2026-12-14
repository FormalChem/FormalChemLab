"""Reproduce the three CPU protocol cases and audit their serialized records and proofs."""

import json
import re
import subprocess
import runpy
from collections import Counter
from copy import deepcopy
from pathlib import Path
from time import perf_counter

from formalchemlab.contracts import SchemaRegistry
from formalchemlab.core.rationals import canonical_rat as rat, parse_rat as to_rat
from formalchemlab.engines import _lean
from formalchemlab.engines.protocols import chemsop_ir as ir, contracts, reactor_thermal as ag, synthesis_xdl as xdl
from formalchemlab.engines.protocols.lean_emitter import (
    ALLOWED_AXIOMS, TARGETS, format_axioms_audit_txt, lean_env, run_lake_build,
)
from formalchemlab.engines.protocols.rulebase import Reagent, Rulebase, assert_cleanroom_hygiene

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT.parents[1] / "lean"
FOUNDATION = "FormalChemLab.Protocol.ProtocolFoundations"
OUTPUTS = ROOT / "outputs"
REPORTS = ROOT / "reports"
DRIVERS = {
    key: runpy.run_path(str(ROOT / "src" / (module + ".py")))
    for key, module in (("4A", "case_4a_xdl_compiler"), ("4B", "case_4b_incompatibility"),
                        ("4C", "case_4c_reactor_ag_handoff"))
}
CASES = {key: driver["run_case_" + key.lower()] for key, driver in DRIVERS.items()}
BUNDLE_FIELDS = ("specs", "certs", "ag_contracts", "mechanism_refs")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_report(name, value):
    (REPORTS / name).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def preflight():
    registry = SchemaRegistry()
    schemas = [contracts.SPEC, contracts.CERT, contracts.AG]
    for name in schemas:
        schema = registry.schemas[name]
        if schema["$schema"] != "https://json-schema.org/draft/2020-12/schema" or schema["title"] != name:
            raise ValueError(f"Unexpected schema definition: {name}")

    if xdl.parse_xml(b"<XDL/>").tag != "XDL":
        raise ValueError("Invalid XML control")
    forbidden = "forbidden XML declaration or encoding"
    checks = {
        "doctype": (b"<!DOCTYPE XDL><XDL/>", forbidden),
        "entity": (b'<!ENTITY a "x"><XDL/>', forbidden),
        "external_entity": (b'<!DOCTYPE XDL [<!ENTITY a SYSTEM "urn:example">]><XDL>&a;</XDL>', forbidden),
        "expansion": (b'<!DOCTYPE XDL [<!ENTITY a "x"><!ENTITY b "&a;&a;">]><XDL>&b;</XDL>', forbidden),
        "oversize": (b"<XDL/>".ljust(xdl.MAX_BYTES + 1), f"input exceeds {xdl.MAX_BYTES} bytes"),
    }
    for name, (raw, reason) in checks.items():
        try:
            xdl.parse_xml(raw)
        except ValueError as exc:
            if str(exc) != reason:
                raise
        else:
            raise ValueError(f"Unsafe XML accepted: {name}")
    return {"meta_schemas": schemas, "xml_rejected": list(checks), "xml_max_bytes": xdl.MAX_BYTES}


def upstream_records():
    """Keep the two M1 scopes separate even though they share a mechanism ID."""
    audit = json.loads(DRIVERS["4C"]["reference"]().audit_bytes)
    records = []
    for tag in ("single_hold", "full"):
        source = audit[tag]["contracts"]
        ref, cert = source["mechanism_ref"], source["model_discrepancy_cert"]
        contracts.validate_m0_record("mechanism_ref@1", ref)
        contracts.validate_m0_record("model_discrepancy_cert@1", cert)
        if ref["mechanism_ref_id"] != cert["mechanism_ref_id"] or cert["cert_id"] != "cstr-" + tag:
            raise ValueError(f"Unresolved M1 binding: {tag}")
        records.extend([ref, cert])
    return records


def m3_controls():
    """A schema compatibility pair, independent of ignored M3 run outputs."""
    zero = rat(0)
    spec = dict(schema="guardrail_spec@1", spec_id="stoich", invariant_class="stoichiometry_charge",
                mechanism_ref_id="reaction", graph_sha256=None, molecule_id=None,
                epistemic_mode="exact_integer", repair_policy="filter_only", domain_parameters={},
                tolerances=dict(residual_sq_tolerance=zero, quadrature_tolerance=None, curl_ratio_sq_tolerance=None),
                input_manifest_sha256="0" * 64)
    cert = dict(schema="guardrail_cert@1", cert_id="pass", spec_id=spec["spec_id"],
                invariant_class=spec["invariant_class"], verdict="pass", raw_residual_sq=zero,
                projected_residual_sq=zero, projection_displacement_sq=None, lean_status="not_run",
                lean_theorem_name=None, provenance_tier="synthetic_perturbation_over_real_data",
                witness_payload=dict(witness_kind="pass_zero_residual", summary="Compatibility control",
                                     integer_witnesses={}, rational_witnesses={}))
    contracts.validate_m3_record(spec["schema"], spec)
    contracts.validate_m3_record(cert["schema"], cert, spec)
    return spec, cert


def schema_checks(bundle, upstream, audited):
    """Mutate fresh copies of validated controls. Never depend on an earlier run."""
    rejected = []

    def reject(label, validator, *args, **kwargs):
        try:
            validator(*args, **kwargs)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError(f"Invalid input accepted: {label}")

    ref, linked, _, full = upstream
    m3_spec, m3_cert = m3_controls()
    reject("m0.extra", contracts.validate_m0_record, ref["schema"], dict(ref, extra=True))
    reject("m0.rational_object", contracts.validate_m0_record, linked["schema"], dict(linked, delta_bound=rat(1)))
    reject("m3.policy", contracts.validate_m3_record, m3_spec["schema"], dict(m3_spec, repair_policy="certified_projection"))
    reject("m3.foreign_key", contracts.validate_m3_record, m3_cert["schema"], dict(m3_cert, spec_id="missing"), m3_spec)

    # The combined set is validated against kernel output before any negative checks.
    specs = {s["spec_id"]: s for s in bundle["specs"]}
    certs = {c["spec_id"]: c for c in bundle["certs"]}
    a = specs["4A-FI-4A-1"]
    b = next(s for s in specs.values() if s["benchmark_case"] == "4B")
    handoff, = bundle["ag_contracts"]
    c = specs[handoff["spec_id"]]
    phase = specs["4C-spec-LLM-4C-02"]
    safe, failed, scheduled = (certs[s["spec_id"]] for s in (c, a, phase))
    zero, one = rat(0), rat(1)
    bad_numbers = {"unreduced": {"num": 2, "den": 4}, "zero_denominator": {"num": 1, "den": 0}}

    for label, change in [
        ("extra", {"extra": True}), ("domain", {"protocol_domain": c["protocol_domain"]}),
        ("source", {"source_format": "xdl_xml"}), ("graph_without_mechanism", {"graph_sha256": "0" * 64}),
        ("step_count", {"step_count": 0}), ("binary_float", {"step_count": float(b["step_count"])}),
    ]:
        reject("spec." + label, contracts.validate_spec, b | change)
    for label, value in {"missing": None, "zero": zero, **bad_numbers}.items():
        reject("spec.rate." + label, contracts.validate_spec, dict(b, max_quench_rate_mL_per_min=value))
    for spec in (a, b, c):
        case = spec["benchmark_case"]
        for flag in contracts.CASES[case][3]:
            policy = spec["safety_policy"] | {"enforce_" + flag: False}
            reject(f"spec.{case}.{flag}", contracts.validate_spec, dict(spec, safety_policy=policy))
    limits = a["assumed_hardware_limits"]
    reject("spec.limit_duplicate", contracts.validate_spec, dict(a, assumed_hardware_limits=limits * 2))
    reject("spec.limit_missing", contracts.validate_spec, dict(a, assumed_hardware_limits=limits[1:]),
           expected_limits=limits)
    reject("spec.mechanism", contracts.validate_spec, dict(c, mechanism_ref_id="missing"), ref)

    def bad_cert(label, base, **change):
        reject("cert." + label, contracts.validate_cert, base | change, specs[base["spec_id"]],
               audited_theorems=audited)

    bad_cert("extra", safe, extra=True)
    bad_cert("foreign_key", safe, spec_id="missing")
    bad_cert("domain", safe, protocol_domain=b["protocol_domain"])
    bad_cert("step_count", safe, steps_total=safe["steps_total"] + 1)
    bad_cert("verified_without_name", safe, lean_theorem_name=None)
    bad_cert("unaudited", safe, lean_theorem_name="missing")
    bad_cert("unverified_with_name", safe, lean_status="not_run")
    for spec in (a, b, c, phase, next(s for s in specs.values() if s["source_format"] == "xdl_xml")):
        tier = "simulated_benchmark" if spec != c else "real_xdl_protocol"
        bad_cert("provenance." + spec["spec_id"], certs[spec["spec_id"]], provenance_tier=tier)
    witness = failed["counterexample_witness"]
    bad_cert("safe_step", safe, first_failing_step=0)
    bad_cert("safe_codes", safe, violated_invariants=["vessel_overfill"])
    bad_cert("safe_witness", safe, counterexample_witness=witness)
    bad_cert("missing_witness", failed, counterexample_witness=None)
    bad_cert("empty_codes", failed, violated_invariants=[])
    bad_cert("duplicate_codes", failed, violated_invariants=failed["violated_invariants"] * 2)
    bad_cert("out_of_range", failed, first_failing_step=failed["steps_total"],
             counterexample_witness=dict(witness, step_index=failed["steps_total"]))
    for key, value in [("op_kind", "unknown"), ("vessel_id", None), ("phase_id", "phase"),
                       ("step_index", 0), ("invariant_code", failed["violated_invariants"][1])]:
        bad_cert(key, failed, counterexample_witness=witness | {key: value})
    bad_cert("missing_phase", scheduled, counterexample_witness=dict(scheduled["counterexample_witness"], phase_id=None))
    for label, value in bad_numbers.items():
        bad_cert(label, failed, counterexample_witness=dict(witness, rational_witnesses={"volume": value}))

    controls = dict(specs=[c], certs=[safe], ag_contracts=[handoff], mechanism_refs=[ref])
    contracts.validate_run_bundle(**controls, audited_theorems=audited)
    for field, records in controls.items():
        reject("duplicate." + field, contracts.validate_run_bundle, **(controls | {field: records * 2}),
               audited_theorems=audited)
    for field in ("specs", "certs", "mechanism_refs"):
        reject("unresolved." + field, contracts.validate_run_bundle, **(controls | {field: []}),
               audited_theorems=audited)

    def bad_ag(label, record, cert=safe, spec=c, link=linked):
        reject("ag." + label, contracts.validate_ag_contract, record, cert, spec,
               linked_m1_cert=link, audited_theorems=audited)

    bad_ag("rejected", dict(handoff, spec_id=phase["spec_id"], cert_id=scheduled["cert_id"]), scheduled, phase)
    bad_ag("m1_certificate", handoff, link=full)
    for field, value in [("extra", True), ("spec_id", "missing"), ("cert_id", "missing"),
                         ("discrepancy_cert_id", None), ("linked_m1_audit_ref", None),
                         ("min_dwell_min", zero), ("compile_time_guarantees", []),
                         ("runtime_assumptions_for_m5", [])]:
        bad_ag(field, handoff | {field: value})
    for key in handoff["linked_m1_audit_ref"]:
        changed = handoff["linked_m1_audit_ref"] | {key: "0" * 64 if key == "audit_sha256" else "/missing"}
        bad_ag("reference." + key, dict(handoff, linked_m1_audit_ref=changed))

    budget = handoff["cbf_budget"]
    for key in ("delta_bound_K_per_min", "d_x_K", "d0_K", "actuator_bound_K", "lx", "lu",
                "sensor_bound_K", "cbf_residual_ref", "nominal_residual_loss_K_per_min"):
        # Keep both identities and the fallback consistent to isolate the M1 binding.
        changed = budget | {key: rat(to_rat(budget[key]) + to_rat("1/1000"))}
        slack, held = ag.margins(changed)
        changed.update(cbf_margin=rat(slack), held_margin_K_per_min=rat(held))
        ag.check_cbf_and_held_margin(changed)
        fallback = dict(handoff["emergency_fallback_trigger"], threshold_delta_K_per_min=changed["delta_bound_K_per_min"])
        bad_ag("binding." + key, dict(handoff, cbf_budget=changed, emergency_fallback_trigger=fallback))
    for label, value in bad_numbers.items():
        bad_ag(label, dict(handoff, min_dwell_min=value))
    for key, value in [("held_margin_K_per_min", zero), ("cbf_margin", zero), ("max_age_min", one),
                       ("delay_max_min", one), ("certified_u_min_K", rat(289))]:
        bad_ag(key, dict(handoff, cbf_budget=budget | {key: value}))
    global_budget = ag.target_c_budget("full")
    if to_rat(global_budget["cbf_margin"]) != to_rat("-6560747382673914731/74687500000000000"):
        raise ValueError("Unexpected global CBF slack")
    reject("ag.global_budget", ag.check_cbf_and_held_margin, global_budget)
    bad_ag("negative_global_slack", dict(handoff, discrepancy_cert_id=full["cert_id"], cbf_budget=global_budget,
           emergency_fallback_trigger=dict(handoff["emergency_fallback_trigger"],
                                           threshold_delta_K_per_min=global_budget["delta_bound_K_per_min"])), link=full)
    negative = dict(budget, nominal_residual_loss_K_per_min=budget["cbf_margin"])
    negative["held_margin_K_per_min"] = rat(ag.margins(negative)[1])
    reject("ag.negative_held_margin", ag.check_cbf_and_held_margin, negative)
    bad_ag("threshold", dict(handoff, emergency_fallback_trigger=dict(
        handoff["emergency_fallback_trigger"], threshold_delta_K_per_min=zero)))
    for field in ("delta_t_ad_K", "mtsr_K", "mtt_K", "t_d24_K"):
        value = handoff["stoessel"]["mtsr_K"] if field in ("mtt_K", "t_d24_K") else one
        bad_ag(field, dict(handoff, stoessel=handoff["stoessel"] | {field: value}))
    phases = handoff["phases"]
    for label, index, key, value in [
        ("duplicate_phase", 1, "phase_id", phases[0]["phase_id"]),
        ("start", 0, "t_start_min", rat("1/2")), ("gap", 1, "t_start_min", rat("3/2")),
        ("dwell", 1, "t_end_min", phases[1]["t_start_min"]), ("vent", 3, "vented_required", False),
        ("actuator", 1, "jacket_setpoint_K", rat(371)), ("envelope", 2, "jacket_setpoint_K", rat(291)),
        ("missing_box", 1, "entry_box", None),
    ]:
        changed = deepcopy(phases)
        changed[index][key] = value
        bad_ag(label, dict(handoff, phases=changed))
    for label, index, box, bound, value in [
        ("domain", 2, "entry_box", "lo", 352), ("chaining", 2, "entry_box", "lo", 355),
        ("temperature", 3, "exit_box", "hi", 366),
    ]:
        changed = deepcopy(phases)
        changed[index][box]["temp_K"][bound] = rat(value)
        bad_ag(label, dict(handoff, phases=changed))

    positive = Counter(r["schema"] for field in ("specs", "certs", "ag_contracts") for r in bundle[field])
    positive.update(r["schema"] for r in [*upstream, m3_spec, m3_cert])
    return {"positive_records": sum(positive.values()), "positive_by_schema": positive,
            "negative_checks": len(rejected), "rejected": rejected}


def build(targets):
    result = run_lake_build(LEAN, targets)
    stdout, stderr = result.pop("stdout_tail"), result.pop("stderr_tail")
    if result["exit_code"]:
        raise RuntimeError("\n".join(stdout + stderr))
    print(f"[reproduce] built {', '.join(targets)} in {result.pop('elapsed_sec')}s", flush=True)
    return result


def case_counts(bundle):
    return {**{field: len(bundle.get(field, [])) for field in BUNDLE_FIELDS},
            "verdicts": Counter(c["verdict"] for c in bundle["certs"]),
            "lean_status": Counter(c["lean_status"] for c in bundle["certs"])}


def check_case(key, bundle, audit):
    """Normalize the three report layouts and reconcile each certificate with its row."""
    counts = case_counts(bundle)
    reported = audit["counts"]
    if key == "4A":
        rows = [row for row in audit["procedures"].values() if "cert_id" in row] + audit["fault_mutations"]
    elif key == "4B":
        rows = [dict(row, cert_id=f"4B-{row['protocol_id']}-cert", spec_id=f"4B-{row['protocol_id']}")
                for row in audit["protocols"]]
    else:
        scenarios = audit["adversarial_scenarios"]
        rows = [audit["primary"], *scenarios, audit["global_box_local_certificate"]]
        if (len(scenarios) != 12 or reported["adversarial_rejected"] != 12
                or any(row["verdict"] != "rejected_compile_error" or row["ag_contracts_emitted"] for row in scenarios)
                or counts["ag_contracts"] != reported["ag_contracts_validated"] or counts["ag_contracts"] != 1):
            raise ValueError("Inconsistent reactor rejection or handoff count")
        handoff, = bundle["ag_contracts"]
        if any(handoff[k] != audit["primary"][k] for k in
               ("cert_id", "spec_id", "linked_m1_audit_ref", "discrepancy_cert_id", "target_control_benchmark")):
            raise ValueError("Reactor handoff differs from the primary audit")

    spec_key, cert_key, lean_key, fault_key = (
        ("validated_specs", "validated_certs", "verified_certs", "injections_passed") if key == "4B"
        else ("specs_validated", "certs_validated", "lean_verified", "fault_injections_passed"))
    theorem_key = "lean_theorems" if key == "4C" else "audited_theorems"
    if (audit["benchmark_case"] != key or counts["specs"] != reported[spec_key]
            or counts["certs"] != reported[cert_key] or len(rows) != counts["certs"]
            or counts["lean_status"]["verified"] != reported[lean_key] or reported[lean_key] != len(rows)
            or len(audit["lean_axioms"]) != reported[theorem_key] or reported[fault_key] != 3
            or any(counts["verdicts"][v] != reported.get(v, 0) for v in ("compiled_safe", "rejected_compile_error"))):
        raise ValueError(f"Inconsistent case counts: {key}")

    specs = {s["spec_id"]: s for s in bundle["specs"]}
    by_cert = {r["cert_id"]: r for r in rows}
    if len(by_cert) != len(rows) or {r["spec_id"] for r in rows} != specs.keys():
        raise ValueError(f"Incomplete case bindings: {key}")
    source = audit["rulebase_audit"] if key == "4B" else audit
    rulebase = source["slice"]["sha256"] if key == "4C" else source["rulebase_sha256"]
    for cert in bundle["certs"]:
        spec, row = specs[cert["spec_id"]], by_cert[cert["cert_id"]]
        witness = cert["counterexample_witness"] or {}
        projected = {**spec, **cert, "invariant_code": witness.get("invariant_code"),
                     "phase_id": witness.get("phase_id"), "vessel_id": witness.get("vessel_id")}
        if (spec["benchmark_case"] != key or cert["lean_theorem_name"] not in audit["lean_axioms"]
                or spec["source_manifest_sha256"] != source["source_manifest_sha256"]
                or spec["rulebase_sha256"] != rulebase
                or any(projected[k] != row[k] for k in projected.keys() & row.keys())):
            raise ValueError(f"Certificate differs from its audit: {cert['cert_id']}")
    return {**counts, "audit_counts": reported}


def run_cases():
    cases, audits = {}, {}
    combined = {field: [] for field in BUNDLE_FIELDS}
    for key, run in CASES.items():
        print(f"[reproduce] running {key}", flush=True)
        start = perf_counter()
        result = run(run_lean=True, run_fault_injections=True)
        label = key.lower()
        bundle = read_json(ROOT / f"outputs/case_{label}/contracts_{label}.json")
        audit = read_json(REPORTS / f"m4_case{label}_audit.json")
        if json.loads(json.dumps(result)) != audit or bundle.keys() - combined.keys():
            raise ValueError(f"Unexpected serialized case output: {key}")
        cases[key] = check_case(key, bundle, audit)
        for field, records in bundle.items():
            combined[field].extend(records)
        audits[key] = audit
        print(f"[reproduce] completed {key} in {perf_counter() - start:.3f}s", flush=True)
    return cases, combined, audits


def audit_lean(bundle, audits):
    foundation = _lean.public_theorems(LEAN, [FOUNDATION])
    generated = _lean.public_theorems(OUTPUTS, TARGETS[1:])
    forbidden = _lean.scan_forbidden_lean_tokens(LEAN, [FOUNDATION])
    extra = _lean.scan_forbidden_lean_tokens(OUTPUTS, TARGETS[1:])
    forbidden = {key: value + extra[key] for key, value in forbidden.items()}
    counts = [len(foundation[FOUNDATION]), *(len(generated[k]) for k in TARGETS[1:])]
    if counts != [16, 6, 16, 21]:
        raise ValueError(f"Unexpected public theorem counts: {counts}")
    audit = _lean.collect_module_axioms(LEAN, foundation, [FOUNDATION])
    deps = audit.pop("axioms")
    for key, target in zip(CASES, TARGETS[1:], strict=True):
        group = audits[key]["lean_axioms"]
        if set(group) != set(generated[target]) or deps.keys() & group.keys():
            raise ValueError(f"Inconsistent kernel dependency audit: {key}")
        deps.update(group)
        audit["stdout"] += (OUTPUTS / f"{target}.stdout").read_text()
    if len(deps) != sum(counts) or any(set(group) != ALLOWED_AXIOMS for group in deps.values()):
        raise ValueError("Unexpected theorem inventory or axiom dependencies")
    audit["theorem_counts"] = dict(zip(TARGETS, counts, strict=True))
    audit["total_theorems"] = len(deps)
    verified = {c["lean_theorem_name"] for c in bundle["certs"] if c["lean_status"] == "verified"}
    if missing := verified - deps.keys():
        raise ValueError(f"Unaudited verified certificates: {missing}")
    (REPORTS / "m4_lean_axioms_audit.txt").write_text(format_axioms_audit_txt(audit), encoding="utf-8")
    audit.pop("stdout")
    print(f"[reproduce] audited Lean dependencies in {audit.pop('elapsed_sec')}s", flush=True)
    audit.update(axiom_counts=Counter(dep for group in deps.values() for dep in group),
                 axiom_free=sum(not group for group in deps.values()), forbidden_tokens=forbidden,
                 lean_version="4.36.0", distinct_certificate_theorems=len(verified))
    return audit, deps


def validate_records(bundle, audits, audited):
    upstream = upstream_records()
    if bundle["mechanism_refs"] != [upstream[0]]:
        raise ValueError("Expected the single-hold mechanism reference")
    sources = audits["4A"]["procedures"]
    limits = {}
    for row in [*sources.values(), *audits["4A"]["fault_mutations"]]:
        if "spec_id" not in row:
            continue
        assumed = sources[row["source"]]["assumed_hardware_limits"]
        # The omission twin alone uses the explicitly disclosed purge-capable vessel.
        if vessel := row.get("synthetic_inert_purge_vessel"):
            assumed = [dict(r, value=True) if (r["vessel_id"], r["field"]) == (vessel, "has_inert_purge")
                       else r for r in assumed]
        limits[row["spec_id"]] = assumed
    contracts.validate_run_bundle(**bundle, audited_theorems=audited, expected_limits=limits)
    counts = case_counts(bundle)
    counts["total"] = sum(counts[k] for k in BUNDLE_FIELDS)
    counts["m4_sidecars"] = counts["total"] - counts["mechanism_refs"]
    counts["reused_m0"] = Counter(r["schema"] for r in upstream)
    counts["reused_m3"] = {}  # The cases call the M3 checker without emitting M3 records.
    # The serialized mechanism is already one of the four M0 records.
    counts["validated_including_reused"] = counts["m4_sidecars"] + len(upstream)
    return counts, schema_checks(bundle, upstream, audited)


def rollup_faults(audits):
    locked = read_json(ROOT / "data/manifest_4a_xdl.json")["candidate_mutations"]
    expected = {
        "FI-4A-1": ("vessel_overfill", locked["k_overfill"]),
        "FI-4A-2": ("pressure_limit_violation", locked["k_overpressure"]),
        "FI-4B-1": ("transitive_taint_incompatibility", 3),
        "FI-4B-2": ("incompatible_wash_solvent", 4),
        "FI-4C-1": ("cbf_ag_margin_violation", 7),
        "FI-4C-2": ("stoessel_criticality_violation", 7),
    }
    records, exits = {}, {}
    for key, audit in audits.items():
        group = audit["fault_injections"]
        if len(group) != 3 or {r["id"] for r in group} != {f"FI-{key}-{i}" for i in range(1, 4)}:
            raise ValueError(f"Incomplete fault injections: {key}")
        for record in group:
            name = record["id"]
            verdict = record.get("verdict", record.get("outcome"))
            observed = record["invariant_code"], record["first_failing_step"]
            if name.endswith("-3"):
                code = record["exit_code"]
                if (verdict != "lean_kernel_rejection" or type(code) is not int or code <= 0
                        or observed != (None, None)):
                    raise ValueError(f"Missing Lean kernel rejection: {name}")
                exits[name] = code
            elif verdict != "rejected_compile_error" or observed != expected[name]:
                raise ValueError(f"Unexpected rejection: {name}")
            records[name] = record
    counts = {"total": len(records), "passed": sum(r["passed"] is True for r in records.values()),
              "tamper_exit_codes": exits}
    if counts["total"] != 9 or counts["passed"] != 9 or len(exits) != 3:
        raise ValueError(f"Incomplete fault evidence: {counts}")
    write_report("m4_fault_injection.json", {**counts, "records": records})
    return counts


def citations():
    bib = read_json(ROOT / "data/bib_resolution.json")
    groups = {"crossref": "doi", "arxiv": "arxiv_id"}
    sizes = {k: len(bib[k]) for k in groups}
    resolved = sum(row["status"] == "resolved" for k in groups for row in bib[k])
    if (resolved != 17 or sum(sizes.values()) != 17 or bib["unresolved_arxiv_ids"]
            or any(len({r[field] for r in bib[k]}) != sizes[k] for k, field in groups.items())):
        raise ValueError("Incomplete or unresolved citation records")
    return {"source": "data/bib_resolution.json", "total": sum(sizes.values()), "resolved": resolved, **sizes}


def differential_edge_checks():
    """Cross-check Python and Lean checkStep on edge cases and Separate/Filter."""
    cap = ir.VesselCap(100, 250, 400, 200, 260, 380, True, True, True)
    reagents = [
        Reagent("ORG", 100, 1, "org", 350, rg=frozenset([1]), elements={"C": 1}),
        Reagent("AQ", 100, 1, "aq", 373, rg=frozenset([100]), protic=True, elements={"H": 2, "O": 1}),
        Reagent("SOL", 100, 1, "solid", None, rg=frozenset([2]), elements={"C": 1}),
        Reagent("WS", 100, 1, "org", 400, rg=frozenset([35]), water_sens=True, elements={"C": 1}),
        Reagent("PROD", 100, 1, "org", 400, rg=frozenset([3]), elements={"C": 1}),
    ]
    rules = Rulebase(reagents, incompatible=[(35, 100)], quenches=[(100, 35, "quench_into_reagent")])
    env = ir.Environment({"V0": cap, "V1": cap, "V2": cap}, rules, max_quench_rate_mL_per_min=10, wash_reagent="ORG")

    def state(vol, contents, taint, *, vented=True, jacket=True):
        s = ir.initial_state(env)
        v = s["V0"]
        v.vol_mL = to_rat(vol)
        v.temp_K = to_rat(300)
        v.vented = vented
        v.jacket_on = jacket
        v.tc_K = to_rat(300) if jacket else None
        v.pressure_kPa = ir.P_atm
        v.n_gas_mol = ir.P_atm * (cap.max_volume_mL - v.vol_mL) / (ir.R_gas_mL * v.temp_K)
        v.contents = {k: to_rat(val) for k, val in contents.items()}
        v.taint = set(taint)
        for name in ("V1", "V2"):
            s[name].temp_K = to_rat(300)
            s[name].vented = True
            s[name].pressure_kPa = ir.P_atm
            s[name].n_gas_mol = ir.P_atm * cap.max_volume_mL / (ir.R_gas_mL * to_rat(300))
        return s

    s_empty = state(0, {}, [])
    s_ws = state(10, {"WS": "1/10"}, [35])
    s_rxn = state(10, {"ORG": "1/10"}, [1])
    s_sep = state(20, {"ORG": "1/10", "AQ": "1/10"}, [1, 100])
    s_flt = state(20, {"ORG": "1/10", "SOL": "1/10"}, [1, 2])

    cases = [
        ("stir_nonpositive_dwell", s_empty, ir.Stir("V0", 0), "error:mass_transfer_mismatch",
         "sEmpty", ".stir 0 0"),
        ("heatchill_nonpositive_dwell", s_empty, ir.HeatChill("V0", 300, 0), "error:mass_transfer_mismatch",
         "sEmpty", ".heatChill 0 300 0"),
        ("moisture_protic_into_watersens", s_ws, ir.Add("V0", "AQ", 5, 1), "error:moisture_contamination",
         "sWs", ".add 0 1 5 1"),
        ("react_negative_heat", s_rxn, ir.React("V0", {"ORG": -1, "PROD": 1}, "1/10", -1, False, 0),
         "error:mass_transfer_mismatch", "sRxn", ".react 0 [(0, -1), (4, 1)] (1/10) (-1) false 0"),
        ("quench_negative_rise", s_ws, ir.ControlledQuench("V0", "AQ", 5, 1, 350, -1, False, 0),
         "error:mass_transfer_mismatch", "sWs", ".controlledQuench 0 1 5 1 350 (-1) false 0"),
        ("react_post_taint", s_rxn, ir.React("V0", {"ORG": -1, "PROD": 1}, "1/20", 1, False, 0), "ok",
         "sRxn", ".react 0 [(0, -1), (4, 1)] (1/20) 1 false 0"),
        ("separate_valid", s_sep, ir.Separate("V0", "V1", "V2", 10), "ok",
         "sSep", ".separate 0 1 2 10"),
        ("separate_bad_split", s_sep, ir.Separate("V0", "V1", "V2", 5), "error:mass_transfer_mismatch",
         "sSep", ".separate 0 1 2 5"),
        ("filter_valid_with_wash", s_flt, ir.Filter("V0", "V1", "V2", 5), "ok",
         "sFlt", ".filter 0 1 2 5"),
        ("filter_negative_wash", s_flt, ir.Filter("V0", "V1", "V2", -1), "error:negative_inventory",
         "sFlt", ".filter 0 1 2 (-1)"),
    ]

    py_results = {}
    for label, st, op, expected, _, _ in cases:
        res = ir.check_step(env, deepcopy(st), op, 0)
        got = f"error:{res.counterexample_witness['invariant_code']}" if isinstance(res, ir.StepFailure) else "ok"
        if got != expected:
            raise ValueError(f"Python differential mismatch on {label}: {got} != {expected}")
        if label == "react_post_taint" and not ({1, 3} <= res["V0"].taint):
            raise ValueError(f"Missing post-reaction taint in Python: {res['V0'].taint}")
        py_results[label] = got

    def q_lit(val):
        q = to_rat(val)
        return f"({q.numerator}/{q.denominator})" if q.denominator != 1 or q.numerator < 0 else str(q.numerator)

    ng0 = q_lit(ir.P_atm * to_rat(100) / (ir.R_gas_mL * to_rat(300)))
    ng10 = q_lit(ir.P_atm * to_rat(90) / (ir.R_gas_mL * to_rat(300)))
    ng20 = q_lit(ir.P_atm * to_rat(80) / (ir.R_gas_mL * to_rat(300)))
    lean_checks = "\n".join(
        f'theorem diff_{i} : (match checkStep env {st_name} ({op_src}) with '
        + ('| .ok t => (getVessel t 0).taint.contains 1 && (getVessel t 0).taint.contains 3 | .error _ => false'
           if label == "react_post_taint"
           else ('| .ok _ => true | .error _ => false' if expected == "ok"
                 else f'| .error f => f.code == .{expected.split(":", 1)[1]} | .ok _ => false'))
        + ") = true := by decide"
        for i, (label, _, _, expected, st_name, op_src) in enumerate(cases)
    )
    script = f"""module
public import FormalChemLab.Protocol.ProtocolFoundations
import all FormalChemLab.Protocol.ProtocolFoundations
import all Batteries.Data.Except
public section
open FormalChemLab.M4
set_option maxHeartbeats 3000000
attribute [local semireducible] Rat.add Rat.mul Rat.inv
def cap : VesselCap := ⟨100, 250, 400, 200, 260, 380, true, true, true⟩
def regs : List ReagentInfo := [
  ⟨0, 100, 1, none, .org, some 350, [1], false, false, false⟩,
  ⟨1, 100, 1, none, .aq, some 373, [100], false, false, true⟩,
  ⟨2, 100, 1, none, .solid, none, [2], false, false, false⟩,
  ⟨3, 100, 1, none, .org, some 400, [35], false, true, false⟩,
  ⟨4, 100, 1, none, .org, some 400, [3], false, false, false⟩
]
def env : Env := {{
  caps := [(0, cap), (1, cap), (2, cap)],
  reagents := regs,
  incompatPairs := [(35, 100)],
  quenchablePairs := [(35, 100, false)],
  maxQuenchRate := some 10,
  elemMatrix := [[(0, 1), (2, 1), (3, 1), (4, 1)], [(0, 0), (2, 0), (3, 0), (4, 0)]],
  washReagent := some 0
}}
def vBlank : VesselState := ⟨0, 300, (4053/40), {ng0}, .air, true, true, 300, [], [], none⟩
def sEmpty : LabState := [(0, vBlank), (1, vBlank), (2, vBlank)]
def sWs : LabState := [(0, ⟨10, 300, (4053/40), {ng10}, .air, true, true, 300, [(3, (1/10))], [35], none⟩), (1, vBlank), (2, vBlank)]
def sRxn : LabState := [(0, ⟨10, 300, (4053/40), {ng10}, .air, true, true, 300, [(0, (1/10))], [1], none⟩), (1, vBlank), (2, vBlank)]
def sSep : LabState := [(0, ⟨20, 300, (4053/40), {ng20}, .air, true, true, 300, [(0, (1/10)), (1, (1/10))], [1, 100], none⟩), (1, vBlank), (2, vBlank)]
def sFlt : LabState := [(0, ⟨20, 300, (4053/40), {ng20}, .air, true, true, 300, [(0, (1/10)), (2, (1/10))], [1, 2], none⟩), (1, vBlank), (2, vBlank)]
{lean_checks}
"""
    proc = subprocess.run(
        ["lake", "env", "lean", "--stdin"], cwd=LEAN, env=lean_env(),
        text=True, capture_output=True, input=script,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Lean differential check failed:\n{proc.stdout}\n{proc.stderr}")
    return {"total": len(cases), "matched": len(cases), "cases": py_results}


def hygiene():
    if (ROOT / "tests").exists():
        raise ValueError("Forbidden tests/ directory present on disk")
    disk_logs = [
        p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.log")
        if not set(p.relative_to(ROOT).parts) & {".venv", ".lake", "outputs"}
    ]
    if disk_logs:
        raise ValueError(f"Forbidden log files on disk: {disk_logs}")
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."], cwd=ROOT,
    ).decode().split("\0")
    cjk = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\U00020000-\U000323af]")
    local = re.compile(r"(?<![\w./-])(?:/(?:Users|home|var|tmp|opt|private)/|[A-Z]:[\\/]|file:[/])", re.I)
    slices = {}
    for name in filter(None, paths):
        path = ROOT / name
        if name.startswith(("outputs/", "tests/")) or name.endswith(".log"):
            raise ValueError(f"Unexpected repository artifact: {name}")
        if name.startswith("data/raw/"):
            slices[name] = path.stat().st_size
            if slices[name] > 300_000:
                raise ValueError(f"Raw slice exceeds 300 KB: {name}")
        text = name + "\n" + path.read_text(encoding="utf-8")
        if cjk.search(text) or local.search(text):
            raise ValueError(f"CJK or local absolute path: {name}")
        if name.startswith("data/raw/case_4b/"):
            assert_cleanroom_hygiene(text)
    packages = read_json(LEAN / "lake-manifest.json")["packages"]
    for package in packages:
        if package["type"] != "git" or not package["url"].startswith("https://"):
            raise ValueError(f"Unexpected Lake dependency: {package['name']}")
    return {"slice_bytes": slices, "slice_cap_bytes": 300_000, "cjk": 0, "local_paths": 0,
            "restricted_identifiers_4b": 0, "outputs": 0, "tests": 0, "logs": 0,
            "lake_packages": Counter(p["type"] for p in packages)}


def main():
    start = perf_counter()
    REPORTS.mkdir(exist_ok=True)
    checks = preflight()
    summary = {"foundations_build": build([FOUNDATION])}
    summary["cases"], bundle, audits = run_cases()
    # The generated targets have each passed lake env lean inside their driver.
    summary["lean_build"] = {"targets": [FOUNDATION, *TARGETS[1:]], "exit_code": 0}
    summary["lean_audit"], audited = audit_lean(bundle, audits)
    print("[reproduce] running Python-vs-Lean differential edge checks", flush=True)
    summary["differential_checks"] = differential_edge_checks()
    summary["contracts"], controls = validate_records(bundle, audits, audited)
    summary["schema_checks"] = checks | controls
    summary["fault_injections"] = rollup_faults(audits)
    summary["citations"] = citations()
    summary["hygiene"] = hygiene()
    # Timings go to the console so the tracked reports are reproducible byte for byte.
    write_report("m4_summary.json", summary)
    print(f"[reproduce] validated {summary['contracts']['validated_including_reused']} records, "
          f"audited {summary['lean_audit']['total_theorems']} theorems, "
          f"rejected {summary['fault_injections']['passed']}/9 faults in {perf_counter() - start:.3f}s")


if __name__ == "__main__":
    with ag.use_reference(DRIVERS["4C"]["reference"]()):
        main()
