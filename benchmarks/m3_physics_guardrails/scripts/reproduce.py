"""Reproduce the three CPU guardrail cases and audit the emitted records and proofs."""

import json
import re
import runpy
import subprocess
from collections import Counter
from pathlib import Path
from time import perf_counter

from formalchemlab.core import canonical_rat as rat_to_obj
from formalchemlab.engines import _lean
from formalchemlab.engines.guardrails import (
    ALLOWED_AXIOMS, TARGETS, format_axioms_audit_txt, run_lake_build,
    validate_cert, validate_m0_record, validate_run_bundle, validate_spec,
)

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
LEAN = REPO_ROOT / "lean"
FOUNDATION = "FormalChemLab.Guardrails.GuardrailFoundations"
OUTPUTS = ROOT / "outputs"
REPORTS = ROOT / "reports"
CASES = {
    "3A": "case_3a_barrier_stoich",
    "3B": "case_3b_cycle_closure",
    "3C": "case_3c_mlip_forces",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_report(name, value):
    (REPORTS / name).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def schema_checks():
    """Validate controls before changing fields to exercise independent rejection paths."""
    rejected = []

    def reject(label, validator, *args):
        try:
            validator(*args)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError(f"Invalid input accepted: {label}")

    zero, one = rat_to_obj(0), rat_to_obj(1)
    tol = {"residual_sq_tolerance": zero, "quadrature_tolerance": None, "curl_ratio_sq_tolerance": None}
    stoich = {
        "schema": "guardrail_spec@1", "spec_id": "stoich", "invariant_class": "stoichiometry_charge",
        "mechanism_ref_id": "reaction", "graph_sha256": None, "molecule_id": None,
        "epistemic_mode": "exact_integer", "repair_policy": "filter_only", "domain_parameters": {},
        "tolerances": tol, "input_manifest_sha256": "0" * 64,
    }
    barrier = dict(stoich, spec_id="barrier", invariant_class="barrier_enthalpy_cone",
                   epistemic_mode="nonnegative_cone", repair_policy="certified_projection")
    cycle = dict(barrier, spec_id="cycle", invariant_class="wegscheider_hess_cycle",
                 epistemic_mode="unweighted_l2")
    rigid = dict(barrier, spec_id="rigid", invariant_class="mlip_rigid_body_momentum",
                 epistemic_mode="rigid_body_l2", mechanism_ref_id=None, molecule_id="molecule")
    path = dict(rigid, spec_id="path", invariant_class="mlip_path_work_conservatism",
                epistemic_mode="calibrated_quadrature_bound", repair_policy="filter_only",
                tolerances=dict(tol, quadrature_tolerance=zero, curl_ratio_sq_tolerance=zero))
    specs = [stoich, barrier, cycle, rigid, path]
    for spec in specs:
        validate_spec(spec)
        policy = "filter_only" if spec["repair_policy"] == "certified_projection" else "certified_projection"
        reject(spec["spec_id"] + ".policy", validate_spec, dict(spec, repair_policy=policy))

    reject("spec.extra", validate_spec, dict(stoich, extra=1))
    reject("spec.mode", validate_spec, dict(stoich, epistemic_mode="affine_only"))
    reject("spec.anchor", validate_spec, dict(rigid, molecule_id=None))
    reject("spec.duplicate", validate_run_bundle, [stoich, stoich], [])
    reject("spec.unresolved", validate_run_bundle, [stoich], [], [])
    for label, base, change in [
        ("null_quadrature", path, {"quadrature_tolerance": None}),
        ("null_curl", path, {"curl_ratio_sq_tolerance": None}),
        ("curl_above_one", path, {"curl_ratio_sq_tolerance": rat_to_obj(2)}),
        ("quadrature_square", path, {"quadrature_tolerance": one}),
        ("unexpected_curl", rigid, {"curl_ratio_sq_tolerance": zero}),
        ("negative", barrier, {"residual_sq_tolerance": rat_to_obj(-1)}),
        ("unreduced", cycle, {"residual_sq_tolerance": {"num": 2, "den": 4}}),
        ("zero_denominator", stoich, {"residual_sq_tolerance": {"num": 1, "den": 0}}),
    ]:
        reject(label, validate_spec, dict(base, tolerances=base["tolerances"] | change))

    def certificate(spec, verdict, kind, raw, projected, displacement, ints=None, **witnesses):
        return {
            "schema": "guardrail_cert@1", "cert_id": verdict, "spec_id": spec["spec_id"],
            "invariant_class": spec["invariant_class"], "verdict": verdict,
            "raw_residual_sq": raw, "projected_residual_sq": projected,
            "projection_displacement_sq": displacement, "lean_status": "not_run",
            "lean_theorem_name": None, "provenance_tier": "synthetic_perturbation_over_real_data",
            "witness_payload": {"witness_kind": kind, "summary": verdict, "integer_witnesses": dict(ints or {}),
                                "rational_witnesses": witnesses},
        }

    passed = certificate(stoich, "pass", "pass_zero_residual", zero, zero, None)
    repaired = certificate(barrier, "repaired_certified", "kkt_projection", one, zero, one)
    hard = certificate(rigid, "rejected_hard_invariant", "violation_witness", one, None, None)
    curl = certificate(path, "rejected_non_conservative", "violation_witness", zero, None, None,
                       ints={"jacobian_measured": 1, "synthetic_closing_leg": 0},
                       jacobian_anti_norm_sq=one, jacobian_norm_sq=one)
    path_unmeasured = dict(certificate(path, "pass", "pass_zero_residual", zero, zero, None,
                                       ints={"jacobian_measured": 0, "synthetic_closing_leg": 0}),
                           cert_id="pass_unmeasured")
    certs = [passed, repaired, hard, curl, path_unmeasured]
    validate_run_bundle(specs, certs)
    for cert, spec in [(passed, stoich), (repaired, barrier), (hard, rigid), (curl, path)]:
        wrong = "violation_witness" if cert in (passed, repaired) else "pass_zero_residual"
        reject(cert["verdict"] + ".witness", validate_cert,
               dict(cert, witness_payload=dict(cert["witness_payload"], witness_kind=wrong)), spec)
        if cert in (hard, curl):
            for field in ("projected_residual_sq", "projection_displacement_sq"):
                reject(cert["verdict"] + "." + field, validate_cert, cert | {field: zero}, spec)
    for label, change in [
        ("extra", {"extra": 1}), ("verified_without_name", {"lean_status": "verified"}),
        ("foreign_key", {"spec_id": "missing"}), ("class", {"invariant_class": "barrier_enthalpy_cone"}),
        ("displacement", {"projection_displacement_sq": zero}), ("projected", {"projected_residual_sq": one}),
        ("above_bound", {"raw_residual_sq": one, "projected_residual_sq": one}),
        ("unreduced", {"raw_residual_sq": {"num": 0, "den": 2}}),
        ("zero_denominator", {"raw_residual_sq": {"num": 1, "den": 0}}),
    ]:
        reject("pass." + label, validate_cert, passed | change, stoich)
    reject("repair.residual", validate_cert, dict(repaired, projected_residual_sq=one), barrier)
    reject("repair.displacement", validate_cert, dict(repaired, projection_displacement_sq=None), barrier)
    reject("filter.repair", validate_cert,
           dict(repaired, spec_id=stoich["spec_id"], invariant_class=stoich["invariant_class"]), stoich)
    reject("curl.false_rejection", validate_cert, curl,
           dict(path, tolerances=dict(path["tolerances"], curl_ratio_sq_tolerance=one)))
    reject("path.missing_jacobian_flag", validate_cert,
           certificate(path, "pass", "pass_zero_residual", zero, zero, None), path)
    reject("path.unmeasured_with_curl", validate_cert,
           certificate(path, "pass", "pass_zero_residual", zero, zero, None,
                       ints={"jacobian_measured": 0}, lambda_sq=zero), path)
    reject("path.measured_zero_total", validate_cert,
           certificate(path, "pass", "pass_zero_residual", zero, zero, None,
                       ints={"jacobian_measured": 1}, jacobian_anti_norm_sq=zero, jacobian_norm_sq=zero), path)
    reject("path.synthetic_closing_leg_as_real", validate_cert,
           dict(certificate(path, "pass", "pass_zero_residual", zero, zero, None,
                            ints={"jacobian_measured": 0, "synthetic_closing_leg": 1}),
                provenance_tier="real_ab_initio_md"), path)

    _, interval = read_json(ROOT / "data/reused_m0.json")
    validate_m0_record("parameter_interval@1", interval)
    reject("m0.object", validate_m0_record, "parameter_interval@1", dict(interval, lower=one))
    reject("m0.denominator", validate_m0_record, "parameter_interval@1", dict(interval, upper="1/0"))
    return {"positive_records": len(specs) + len(certs) + 1,
            "negative_checks": len(rejected), "rejected": rejected}


def build(targets):
    result = run_lake_build(LEAN, targets)
    stdout, stderr = result.pop("stdout_tail"), result.pop("stderr_tail")
    if result["exit_code"] != 0:
        raise RuntimeError("\n".join(stdout + stderr))
    result.pop("elapsed_sec")
    return result


def run_cases():
    cases, faults, verified = {}, {}, set()
    checks = {}
    combined = {"specs": [], "certs": [], "mechanism_refs": []}
    for key, module in CASES.items():
        print(f"[reproduce] running {key}", flush=True)
        driver = runpy.run_path(str(ROOT / "src" / f"{module}.py"))
        run = driver[f"run_case_{key.lower()}"]
        audit = run(run_lean=True, run_fault_injections=True)
        label = key.lower()
        bundle = read_json(ROOT / f"outputs/case_{label}/contracts_{label}.json")
        for field, records in combined.items():
            records.extend(bundle[field])
        counts = {field: len(bundle[field]) for field in combined}
        for field, name in [("lean_status", "lean_status"), ("verdicts", "verdict")]:
            counts[field] = Counter(c[name] for c in bundle["certs"])
        if (audit["case"] != key or not audit["contracts"]["validated"]
                or any(audit["contracts"][k] != v for k, v in counts.items())
                or audit["lean"]["status"] != "verified"):
            raise ValueError(f"Inconsistent case audit: {key}")
        checks[driver["LEAN"].stem] = audit["lean"]["exit_code"]
        verified.update(c["lean_theorem_name"] for c in bundle["certs"] if c["lean_status"] == "verified")
        cases[key] = counts
        faults[key] = audit["fault_injections"]

    # Recheck serialized records across case boundaries, including spec_id uniqueness.
    validate_run_bundle(**combined)
    reused = read_json(ROOT / "outputs/case_3a/reused_m0.json")
    for item in reused:
        validate_m0_record(item["schema"], item)
    totals = {field: len(records) for field, records in combined.items()}
    totals["total"] = sum(totals.values())
    totals["reused_m0"] = Counter(item["schema"] for item in reused)
    totals["validated_including_reused"] = totals["total"] + len(reused)
    for field in ("verdicts", "lean_status"):
        totals[field] = sum((c[field] for c in cases.values()), Counter())
    return cases, totals, faults, verified, checks


def audit_lean(verified):
    # Only the foundation is a Lake target. Generated files were checked directly.
    foundation = _lean.public_theorems(LEAN, [FOUNDATION])
    generated = _lean.public_theorems(OUTPUTS, TARGETS[1:])
    forbidden = _lean.scan_forbidden_lean_tokens(LEAN, [FOUNDATION])
    extra = _lean.scan_forbidden_lean_tokens(OUTPUTS, TARGETS[1:])
    forbidden = {key: value + extra[key] for key, value in forbidden.items()}
    counts = [len(foundation[FOUNDATION]), *(len(generated[k]) for k in TARGETS[1:])]
    if counts != [29, 11, 12, 12]:
        raise ValueError(f"Unexpected public theorem counts: {counts}")
    audit = _lean.collect_module_axioms(LEAN, foundation, [FOUNDATION])
    audit.pop("elapsed_sec")
    for key, target in zip(CASES, TARGETS[1:], strict=True):
        case = read_json(REPORTS / f"m3_case{key.lower()}_audit.json")
        deps = case["lean"]["axioms"]
        if set(deps) != set(generated[target]) or deps.keys() & audit["axioms"].keys():
            raise ValueError(f"Inconsistent theorem inventory for {target}")
        audit["axioms"].update(deps)
        audit["stdout"] += (OUTPUTS / f"{target}.stdout").read_text()
    audit["theorem_counts"] = dict(zip(TARGETS, counts, strict=True))
    audit["total_theorems"] = len(audit["axioms"])
    if any(set(group) != ALLOWED_AXIOMS for group in audit["axioms"].values()):
        raise ValueError("Unexpected axiom dependencies")
    missing = verified - audit["axioms"].keys()
    if missing:
        raise ValueError(f"Unaudited verified certificates: {missing}")
    (REPORTS / "m3_lean_axioms_audit.txt").write_text(format_axioms_audit_txt(audit), encoding="utf-8")
    audit.pop("stdout")
    deps = audit.pop("axioms")
    audit["axiom_counts"] = Counter(dep for group in deps.values() for dep in group)
    audit["axiom_free"] = sum(not group for group in deps.values())
    audit["forbidden_tokens"] = forbidden
    audit["lean_version"] = "4.36.0"
    return audit


def rollup_faults(faults):
    records = {}
    for key, group in faults.items():
        expected = {f"{key}-{i}" for i in ("i", "ii", "iii")}
        if group.keys() != expected or group[f"{key}-iii"]["exit_code"] != 1:
            raise ValueError(f"Missing or invalid fault evidence: {key}")
        for name, record in group.items():
            if record["status"] != "rejected" or record.get("rejected", True) is not True:
                raise ValueError(f"Fault not rejected: {name}")
            records[name] = record
    counts = {"total": len(records), "rejected": sum(r["status"] == "rejected" for r in records.values())}
    if counts["rejected"] != 9:
        raise ValueError(f"Expected nine fault rejections: {counts}")
    write_report("m3_fault_injection.json", {**counts, "records": records})
    return counts


def citations():
    bib = read_json(ROOT / "data/bib_resolution.json")
    counts = Counter(record["status"] for record in bib["records"].values())
    if not counts or counts != Counter(bib["counts"]) or counts["resolved"] != len(bib["records"]):
        raise ValueError(f"Inconsistent or unresolved citation records: {counts}")
    return {"source": "data/bib_resolution.json", "total": len(bib["records"]), **bib["counts"]}


def hygiene():
    # Include pending additions before the module is staged, excluding ignored caches.
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."], cwd=ROOT,
    ).decode().split("\0")
    cjk = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\U00020000-\U000323af]")
    local = re.compile(r"""(?:^|[\s"'(=`])(?:/[\w.-]+/|[A-Za-z]:[\\/]|file:/)""", re.M)
    slices = {}
    for name in filter(None, paths):
        path = ROOT / name
        if name.startswith(("outputs/", "tests/")) or path.suffix == ".log":
            raise ValueError(f"Unexpected repository artifact: {name}")
        if name.startswith("data/raw/"):
            slices[name] = path.stat().st_size
            if slices[name] > 300_000:
                raise ValueError(f"Raw slice exceeds 300 KB: {name}")
        text = name + "\n" + path.read_text(encoding="utf-8")
        if cjk.search(text) or local.search(text):
            raise ValueError(f"CJK or local absolute path: {name}")
    packages = read_json(LEAN / "lake-manifest.json")["packages"]
    for package in packages:
        if package["type"] != "git" or not package["url"].startswith("https://"):
            raise ValueError(f"Unexpected Lake dependency: {package['name']}")
    return {"slice_bytes": slices, "slice_cap_bytes": 300_000, "cjk": 0, "local_paths": 0}


def main():
    start = perf_counter()
    summary = {"schema_checks": schema_checks()}
    # Case drivers call lake env lean directly, which requires the imported olean.
    summary["foundations_build"] = build([FOUNDATION])
    cases, totals, faults, verified, checks = run_cases()
    summary.update(cases=cases, contracts=totals)
    if list(checks) != list(TARGETS[1:]) or any(checks.values()):
        raise ValueError(f"Invalid Lean checks: {checks}")
    summary["lean_build"] = {
        "targets": [FOUNDATION, *checks],
        "exit_code": max(summary["foundations_build"]["exit_code"], *checks.values()),
    }
    print("[reproduce] auditing public theorems", flush=True)
    summary["lean_audit"] = audit_lean(verified)
    summary["fault_injections"] = rollup_faults(faults)
    summary["citations"] = citations()
    summary["hygiene"] = hygiene()
    write_report("m3_summary.json", summary)
    print(f"[reproduce] validated {totals['validated_including_reused']} records, "
          f"audited {summary['lean_audit']['total_theorems']} theorems, "
          f"rejected {summary['fault_injections']['rejected']}/9 faults in {perf_counter() - start:.3f}s")


if __name__ == "__main__":
    main()
