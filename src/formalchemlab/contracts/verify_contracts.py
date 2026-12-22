"""Repository verification entry point. Run from the source checkout."""

import ast
import json
import re
import subprocess
import sys
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from copy import deepcopy
from fractions import Fraction
from graphlib import TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from ..core import RatInterval, canonical_rat, obj_to_rat
from .compatibility import (barrier_gaps, convert_unit, discriminability_check,
                            effective_separation, to_v2_provenance, unresolved_pairs)
from .migrate import migrate_v1_to_v2, recover_v1
from .provenance import sha256_anchor
from .registry import V1_FROZEN_SCHEMAS, lint_registry, registry, validate_contract
from .v3_checks import (REASON_CODES, SELF_FIELDS, canonical_bytes, projection_status,
                        self_digest, strict_loads)

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "src/formalchemlab"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, **kwargs).stdout


def walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v)


def frozen():
    paths = sorted((ROOT / "schemas/v1").glob("*.json"))
    assert len(paths) == len(V1_FROZEN_SCHEMAS) == 14
    assert registry().counts == {"v1": 14, "v2": 11, "v3": len(SELF_FIELDS)}
    for p in paths:
        source, = ROOT.glob("modules/m[2345]*/schemas/" + p.name)
        run("cmp", "-s", source, p)
        assert p.read_bytes() == run("git", "show", "v1.0.0:" + str(source.relative_to(ROOT)), cwd=ROOT).encode()
    print("Frozen schemas: 14 identical to modules and v1.0.0")


def legacy():
    reports = {}
    counts = Counter()
    fixtures = {}
    events = []
    paths = run("git", "ls-files", "modules/*/reports/*audit.json", cwd=ROOT).splitlines()
    for path in paths:
        audit = json.loads((ROOT / path).read_text())
        reports[Path(path).stem] = audit
        assert run("git", "diff", "v1.0.0", "--", path, cwd=ROOT) == ""
        perturbations = {id(r) for r in walk(audit.get("negative_checks", {}))}
        for record in walk(audit):
            if "schema" not in record:
                continue
            case = audit.get("benchmark_case", Path(path).stem)
            tier = "simulated_benchmark" if case == "target_c_audit" else "wet_lab"
            if id(record) in perturbations:
                tier = "synthetic_perturbation_over_real_data"
            if record.get("observation_id", "").startswith("aem-"):
                tier = "real_experimental_time_series"
            if case == "5B" and record["schema"] == "fallback_event@1":
                events.append(record)
            if case == "5A" and record["schema"] == "runtime_monitor_cert@1":
                # Case 5A merges the replay trace into the report's certificate row.
                extras = {"fallback_events", "mode_trace", "regime", "trace"}
                assert record.keys() - registry().schemas[record["schema"]]["properties"].keys() == extras
                record = {k: v for k, v in record.items() if k not in extras}
            migrate(record, case, tier, fixtures)
            counts[record["schema"]] += 1
    assert sum(counts.values()) == 195
    assert len(events) == 6 and all(e["ag_contract_id"] is None for e in events)
    print("Embedded records:", sum(counts.values()), dict(counts), "Case 5B: 6/6 null")

    # The other eight types are not serialized in the tracked reports. Use
    # extracted v1 generator fixtures and reconcile them with the audit data.
    extra = json.loads((PACKAGE / "contracts/legacy_fixtures.json").read_text())
    assert len(extra) == 8 and not (extra.keys() & counts.keys())
    m2 = reports["m2_case_a_audit"]
    comparison = m2["oed"]["comparison"]["set_disjointness"]
    task, result = extra["discrimination_task@1"], extra["discrimination_result@1"]
    assert task["candidate_ref_ids"] == list(comparison["empirical_verdict"])
    # Reconstruct the complete M2 contracts from the tracked pool and selection.
    domain, witnesses = {}, {}
    for i, axis in enumerate(m2["axes"]):
        vals = [Fraction(row["u"][i]) for row in m2["pool"]]
        unit = m2["axes"][axis]
        domain[axis] = dict(lower=str(min(vals)), upper=str(max(vals)), unit=unit)
        witnesses[axis] = dict(lower=comparison["u"][i], upper=comparison["u"][i], unit=unit)
    common = dict(candidate_ref_ids=list(comparison["empirical_verdict"]),
                  condition_domain=domain, criterion="set_disjointness")
    extra["discrimination_task@1"] = dict(schema="discrimination_task@1", **common)
    extra["discrimination_result@1"] = dict(schema="discrimination_result@1", **common,
        witness_conditions=witnesses, falsified_ref_ids=comparison["falsified_ref_ids"])
    assert task == extra["discrimination_task@1"] and result == extra["discrimination_result@1"]
    m3 = reports["m3_case3a_audit"]
    cert = extra["guardrail_cert@1"]
    assert extra["guardrail_spec@1"]["input_manifest_sha256"] == m3["input_manifest_sha256"]
    witness = m3["raw_dft"]["charge_witnesses"][0]
    assert cert["provenance_tier"] == m3["raw_dft"]["provenance_tier"] == "real_dft_benchmark"
    for key in ("row", "row_index", "idx", "nu"):
        assert cert["witness_payload"]["integer_witnesses"][key] == witness[key]
    m4 = reports["m4_case4c_audit"]["primary"]
    ag = extra["protocol_ag_contract@1"]
    for record in (ag, extra["protocol_cert@1"], extra["protocol_spec@1"]):
        for key in record.keys() & m4.keys() - {"phases", "stoessel"}:
            assert record[key] == m4[key], key
    # Restore the static certificate directly from the safe primary audit row.
    cert = extra["protocol_cert@1"]
    extra["protocol_cert@1"] = {k: m4.get(k, v) for k, v in cert.items()}
    assert [p["phase_id"] for p in ag["phases"]] == m4["phases"]
    assert obj_to_rat(ag["cbf_budget"]["held_margin_K_per_min"]) == Fraction(m4["held_margin"])
    assert extra["safety_filter_spec@1"]["source_manifest_sha256"] == reports["m5_case5b_audit"]["source_manifest_sha256"]
    linked = reports["target_c_audit"]["single_hold"]["contracts"]["model_discrepancy_cert"]
    assert linked["cert_id"] == ag["discrepancy_cert_id"]
    for name, item in extra.items():
        if name.startswith("discrimination"):
            case, tier = "2A", "wet_lab"
        elif name.startswith("guardrail"):
            case, tier = "3A", "real_dft_benchmark"
        elif name.startswith("protocol"):
            case, tier = "4C", "simulated_benchmark"
        else:
            case, tier = "5B", "real_experimental_time_series"
        migrate(item, case, tier, fixtures, sha256_anchor(linked) if item is ag else None)
    print("Audit-reconciled generator fixtures:", len(extra))
    return fixtures


def migrate(item, case, tier, fixtures, digest=None):
    system = {"4C": "sys-cstr", "target_c_audit": "sys-cstr", "5A": "sys-cstr",
              "5B": "sys-aem-20h-70C-2acm2"}.get(case, "sys-" + case)
    if item.get("observation_id", "").startswith("aem-"):
        system = "sys-aem-20h-70C-2acm2"
    new = migrate_v1_to_v2(item, system_id=system, provenance_tier=tier,
                           source_benchmark_id=case, discrepancy_cert_sha256=digest)
    assert recover_v1(new) == item
    meta = new["migration_metadata"]
    assert meta["original_provenance_tier"] == item.get("provenance_tier")
    assert meta["original_status"] == item.get("proof_status", item.get("lean_status", item.get("cert_status")))
    assert meta["source_benchmark_id"] == item.get("target_control_benchmark", item.get("benchmark_case", case))
    assert new.get("lean_status", "not_run") == "not_run"
    if item["schema"] == "fallback_event@1":
        assert new["ag_contract_id"] is new["ag_contract_sha256"] is None
    fixtures.setdefault(item["schema"], item)
    if item["schema"] in ("guardrail_cert@1", "discrimination_result@1"):
        fixtures[new["schema"]] = new
    else:
        fixtures.setdefault(new["schema"], new)


def templates(fixtures):
    doc = (ROOT / "docs/v2_refactor_architecture_plan.md").read_text().split("### 3.4 ")[1].split("## 4.")[0]
    ag, feedback = map(json.loads, re.findall(r"```json\s+(.*?)```", doc, re.S))
    validate_contract(ag)
    ledger = dict(schema="assumption_ledger@2", ledger_id=feedback["assumption_ledger_ref"]["id"],
                  system_id=feedback["system_id"], provenance_tier="wet_lab", parameters=[], mechanisms=[],
                  candidates=[{k: feedback[k] for k in ("candidate_id", "candidate_revision")}],
                  operating_windows=[], hypotheses=[], delta_bound=feedback["delta_bound"])
    manifest, = ROOT.glob("modules/m2*/data/manifest_2b_electrochem.json")
    feedback["evidence_ref"]["manifest_sha256"] = sha256_anchor(manifest)
    # A structural fixture, not a calibration on the experimental data.
    request = dict(ledger=ledger, feedback=feedback, bracket=["517/500", 2],
                   cross_system_event=fixtures["fallback_event@2"])
    if "--lean" in sys.argv:
        request["lean_dir"] = str(ROOT / "lean")
    response = json.loads(run(sys.executable, "-m", "formalchemlab.bridge", input=json.dumps(request)))
    fixtures["discovery_feedback@2"] = response.pop("feedback")
    assert response["rejected"] == 6
    if "catalog_meta" in response:
        anchor = response["catalog_meta"]
        assert response["entries"] == anchor["module_count"]
        assert response["catalog"] == anchor["sha256"] and response["split"] == anchor["reference_counts"]
    fixtures["assumption_ledger@2"] = ledger
    print("Bridge:", response, "proof:", fixtures["discovery_feedback@2"]["falsified_mechanisms"][0]["lean_status"])
    return ag, response["entries"]


def reject(record, **kw):
    try:
        validate_contract(record, **kw)
    except ValueError:
        return
    raise AssertionError("accepted invalid " + record["schema"])


def matrix(fixtures, ag):
    assert fixtures.keys() == {k for k, v in registry().schema_version_dir.items() if v != "v3"}
    for schema in registry().schemas.values():
        if registry().schema_version_dir[schema["title"]] == "v2":
            assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
            assert schema["$defs"]["exact_rational"] == registry().schemas["fallback_event@1"]["$defs"]["exact_rational"]
            for obj in walk(schema):
                if obj.get("type") == "object":
                    assert obj["additionalProperties"] is False
    counts = Counter()
    for name, record in fixtures.items():
        validate_contract(record)
        counts["positive"] += 1
        reject({**record, "unexpected": True})
        counts["extra"] += 1
        required = next(k for k in registry().schemas[name]["required"] if k != "schema")
        reject({k: v for k, v in record.items() if k != required})
        counts["missing"] += 1
        bad = deepcopy(record)
        rat = next((d for d in walk(bad) if d.keys() == {"num", "den"}), None)
        if rat is not None:
            for den in (4, 0, -1):
                rat.update(num=2, den=den)
                reject(bad)
                counts["rational"] += 1
            rat.update(num=1.25, den=2)
        else:
            key = next((k for k in ("lower", "value_lower", "delta_bound", "mechanism_ref_id",
                       "steps_total", "candidate_ref_ids", "parameters", "spec_id") if k in bad), None)
            assert key, name
            bad[key] = 1.25
        reject(bad)
        counts["float"] += 1
        if registry().schema_version_dir[name] == "v2":
            reject({**record, "provenance_tier": "unknown"})
            reject(record, system_id="different")
            counts["semantic"] += 2
            if "lean_status" in record:
                reject({**record, "lean_status": "verified"})
                counts["semantic"] += 1
    event = fixtures["fallback_event@2"].copy()
    del event["migration_metadata"]
    reject(event)
    reject({**event, "ag_contract_id": ag["contract_id"]})
    reject({**ag, "discrepancy_cert_id": "unpaired"})
    reject({**fixtures["assumption_ledger@2"], "uncertainty": "measured", "native_uncertainty_columns": 0})
    nested = deepcopy(fixtures["discovery_feedback@2"])
    nested["falsified_mechanisms"][0].update(lean_status="verified", proof_instance_ref=dict(
        proof_decl_ref=None, lean_file_sha256=None))
    reject(nested)
    counts["semantic"] += 5
    assert event["system_id"] == ag["system_id"]
    validate_contract({**event, "ag_contract_id": ag["contract_id"], "ag_contract_sha256": sha256_anchor(ag)})
    counts["positive"] += 2
    print("Matrix:", dict(counts), "negative:", sum(counts.values()) - counts["positive"], "mapped_fields:", lint_registry(registry().schemas))


def _subset(node):
    allowed = set("""
        $schema title $defs $ref type minimum maximum enum const minLength maxLength pattern
        required additionalProperties properties patternProperties dependentRequired items
        minItems maxItems uniqueItems anyOf oneOf allOf if then
    """.split())
    assert node.keys() <= allowed, node.keys() - allowed
    if node.get("type") == "object":
        assert node["additionalProperties"] is False
    for key in ("$defs", "properties", "patternProperties"):
        for child in node.get(key, {}).values():
            _subset(child)
    for key in ("items", "if", "then"):
        if key in node:
            _subset(node[key])
    for key in ("anyOf", "oneOf", "allOf"):
        for child in node.get(key, []):
            _subset(child)


def _require_failure(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(f"accepted invalid input to {fn.__name__}")


def v3_matrix():
    root = ROOT / "schemas/v3"
    records = strict_loads((root / "fixtures.json").read_bytes())
    vectors = strict_loads((root / "canonical_vectors.json").read_bytes())
    assert records.keys() == SELF_FIELDS.keys() and len(vectors) >= 3
    for v in vectors:
        data = canonical_bytes(v["input"], exclude=v["exclude"])
        assert data == v["canonical_json"].encode() and sha256_anchor(data) == v["sha256"]
    for text in ('{"id":1,"id":2}', '1.0', '1e2', 'NaN', 'Infinity', '-Infinity', str(2**256)):
        _require_failure(strict_loads, text)
    assert to_v2_provenance("lab_measured") == "wet_lab"
    _require_failure(to_v2_provenance, "wet_lab")
    assert convert_unit("273.15", "K", "C") == 0
    assert convert_unit("1/3", "A/cm^2", "mA", electrode_area_cm2=3) == 1000
    _require_failure(convert_unit, "1/3", "A/cm2", "mA")
    drive = dict(constraint_id="drive", terms=[["bed.T_K", "2"], ["bed.T_cool_K", "-2"]], rhs="40")
    assert not barrier_gaps([drive], max_thermal_drive_K=20)
    assert barrier_gaps([drive], max_thermal_drive_K=21)[0]["reason"] == "thermal_drive_limit_exceeded"
    for invalid in (dict(drive, terms=[]), dict(drive, rhs="-40"),
                    dict(drive, terms=[["bed.T_K", "-2"], ["bed.T_cool_K", "2"]]),
                    dict(drive, terms=[["bed.T_cool_K", "2"], ["bed.T_K", "-2"]])):
        assert barrier_gaps([invalid], max_thermal_drive_K=21)[0]["reason"] == "unsupported_barrier"
    for gap, expected in ((3, 1), (2, 0)):
        rows = [{"y": RatInterval.point(x)} for x in (0, gap, 10)]
        assert effective_separation(rows, {"y": 1}, {"y": 1}) == expected
    counts = Counter()

    def check(item, *, accepted=False, **kw):
        # Re-seal mutations to distinguish field semantics from stale digest rejection.
        key = SELF_FIELDS[item["schema"]]
        row = {**item, key: "fixture:" + self_digest(item)}
        if accepted:
            validate_contract(row, allow_test_fixtures=True, **kw)
            counts["positive"] += 1
        else:
            reject(row, allow_test_fixtures=True, **kw)
            counts["negative"] += 1

    for name, item in records.items():
        schema = registry().schemas[name]
        _subset(schema)
        assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert schema["$defs"]["exact_rational"] == registry().schemas["fallback_event@1"]["$defs"]["exact_rational"]
        validate_contract(item, allow_test_fixtures=True)
        counts["positive"] += 1
        reject(item)
        reject({**item, SELF_FIELDS[name]: "fixture:" + "0"*64}, allow_test_fixtures=True)
        reject({**item, "unexpected": True}, allow_test_fixtures=True)
        reject({**item, "producer_commit_sha": 1.0}, allow_test_fixtures=True)
        _require_failure(migrate_v1_to_v2, item, system_id="fixture:system")
        counts["negative"] += 5
        for key in schema["required"]:
            reject({k: v for k, v in item.items() if k != key}, allow_test_fixtures=True)
            counts["negative"] += 1
    bench = records["bench_capability@1"]
    check(dict(bench, manual_only_steps=["unsupported"]))
    check(dict(bench, allowed_material_ids=["A", "A"]))
    check(dict(bench, domain_profile=dict(voltage_basis="cell_voltage", reference_scale="RHE")))
    check(dict(bench, global_safety_limits=[dict(bench["global_safety_limits"][0], min=canonical_rat(11))]))
    check(dict(bench, measurement_channels=bench["measurement_channels"] * 2))
    check(dict(bench, allowed_material_ids=["A", "B"]), accepted=True)
    pkg = records["protocol_dispatch_package@1"]
    props = registry().schemas[pkg["schema"]]["properties"]
    assert props["blocked_reasons"]["items"]["properties"]["code"]["enum"] == list(REASON_CODES)
    assert len(set(REASON_CODES)) == 16
    for code in REASON_CODES:
        assert projection_status([code]) == ("blocked" if code.startswith("blocked_") else "draft_only")
    clear = dict(pkg, projection_status="dispatchable", blocked_reasons=[])
    check(clear, accepted=True)
    check(dict(clear, projected_steps=[]))
    check(dict(clear, projection_changed=True))
    changed = deepcopy(clear)
    changed["projected_steps"][0]["parameters"][0]["value"] = canonical_rat(6)
    check(changed)
    check(dict(clear, projected_steps=[dict(clear["projected_steps"][0], source_operation="catalyst_reduction")]))
    check(dict(clear, material_bindings=[dict(material_id="A", role="feed", bench_allowlisted=True),
                                         dict(material_id="B", role="electrode", bench_allowlisted=True)]))
    check(dict(clear, manual_parameters_completed=True))
    check(dict(clear, can_auto_dispatch=True))
    check(dict(clear, requires_human_approval=False))
    reason = dict(code=REASON_CODES[14], detail="Manual step", step_index=0)
    draft = dict(clear, projection_status="draft_only", blocked_reasons=[reason],
                 projected_steps=[dict(clear["projected_steps"][0], manual_required=True)])
    check(draft, accepted=True)
    check(dict(draft, projection_status="dispatchable", blocked_reasons=[]))
    mixed = dict(draft, blocked_reasons=pkg["blocked_reasons"] + [reason])
    check(mixed)
    check(dict(mixed, projection_status="blocked"), accepted=True)
    check(dict(pkg, blocked_reasons=[dict(reason, code="blocked_unknown")]))
    check(dict(pkg, blocked_reasons=pkg["blocked_reasons"] * 2))
    binding = clear["compile_binding"]
    no_steps = dict(binding["compile_inputs_canonical"])
    del no_steps["steps"]
    incomplete = dict(binding, compile_inputs_canonical=no_steps,
                      compile_inputs_sha256=sha256_anchor(canonical_bytes(no_steps)))
    check(dict(clear, compile_binding=incomplete))
    check(dict(pkg, compile_binding=dict(binding, safety_assumptions_complete={"unknown": True})))
    check(dict(pkg, projected_steps=[], compile_binding=dict(binding, safety_assumptions_complete={})), accepted=True)
    check(dict(clear, compile_binding=dict(binding, safety_assumptions_complete={})))
    check(dict(clear, compile_binding=dict(binding, compile_inputs_sha256="0"*64)))
    check(dict(clear, compile_binding=dict(binding, protocol_spec_sha256="0"*64)))
    digests = {k: sha256_anchor(k) for k in binding if k.startswith("recompiled_")}
    assert len(digests) == 4
    rebound = dict(binding, recompile_triggered=True, recompile_verdict="compiled_safe", **digests)
    check(dict(clear, projection_changed=True, compile_binding=rebound), accepted=True)
    check(dict(changed, projection_changed=True, compile_binding=rebound), accepted=True)
    for key in digests:
        check(dict(clear, compile_binding={**rebound, key: None}))
    check(dict(clear, compile_binding=dict(rebound, recompile_verdict="rejected")))
    for before, after, subcode in (
            (None, None, "discriminability_not_evaluated"), (0, 1, "discriminability_not_established"),
            (1, 0, "discriminability_zero_after_projection"), (3, 1, "discriminability_below_threshold")):
        result = discriminability_check(before, after, pkg["discriminability_policy"])
        assert result["status"] == "blocked" and result["subcode"] == subcode
        check(dict(clear, discriminability_check=result))
        loss = dict(reason, code=REASON_CODES[12], subcode=subcode)
        check(dict(pkg, blocked_reasons=[loss], discriminability_check=result), accepted=True)
    assert discriminability_check(2, 1, pkg["discriminability_policy"])["status"] == "retained"
    window = {"time": dict(lower=canonical_rat(1), upper=canonical_rat(10), unit="s")}
    contact = dict(clear, contact_pair_ids=["A::B"], operating_conditions=window)
    check(contact)
    att = dict(pair_id="A::B", materials=["B", "A"], conditions_window=window,
               status="compatible_under_conditions", evidence_sha256=sha256_anchor("fixture:evidence"),
               source_ref="fixture:source")
    compatible = dict(contact, material_compatibility_attestations=[att])
    check(compatible, accepted=True)
    check(dict(compatible, falsified_pair_ids=["A::B"]))
    outside = {"time": dict(window["time"], upper=canonical_rat(11))}
    assert unresolved_pairs(["A::B"], outside, [att]) == ["A::B"]

    bundle = records["wetlab_return_bundle@1"]
    row, = bundle["records"]
    objective, = row["measured_objectives"]
    for tier in ("wet_lab", "simulated_benchmark", "literature", "real_experimental_time_series"):
        check(dict(bundle, provenance_tier=tier))
        check(dict(bundle, source=tier))
    att = bundle["attestation"]
    for private in ("source=/" + "Users/me/secret.csv", "uri=file:/etc/passwd"):
        check(dict(bundle, attestation=dict(att, statement=private)))
    check(bundle, verified_at=att["attested_at"], accepted=True)
    check(bundle, verified_at="2025-12-31T23:59:59Z")
    for change in (dict(attested_by="fixture:name"), dict(attested_lab_measured=False),
                   dict(raw_file_count=2), dict(raw_files_sha256={"other.dat": "0"*64}),
                   dict(raw_files_sha256={**att["raw_files_sha256"], "extra.dat": "0"*64})):
        check(dict(bundle, attestation={**att, **change}))
    check(dict(bundle, raw_artifacts=bundle["raw_artifacts"]*2))
    check(dict(bundle, records=[row, row]))
    excluded = dict(test_event_id=row["lineage"]["test_event_id"], excluded=True, reason_code="fixture:invalid")
    check(dict(bundle, records=[dict(row, qc_status="quarantined")], anomaly_manifest=[excluded]), accepted=True)
    hard = dict(objective, bound_interpretation="hard_bound", coverage_factor=None)
    check(dict(bundle, records=[dict(row, measured_objectives=[hard])]), accepted=True)
    for change in (dict(data_sha256="0"*64), dict(anomaly=dict(row["anomaly"], anomaly_preserved=False)),
                   dict(lineage=dict(row["lineage"], test_event_id="a:b")), dict(qc_status="quarantined"),
                   dict(measured_objectives=[objective, objective]), dict(blank_control=dict(row["blank_control"], blank_verified=True)),
                   dict(replicate_group=dict(row["replicate_group"], index=2))):
        check(dict(bundle, records=[{**row, **change}]))
    for change in (dict(sigma=canonical_rat(0)), dict(channel_id="a:b"), dict(quantity="a:b"),
                   dict(bound_interpretation="hard_bound"), dict(coverage_factor=None)):
        check(dict(bundle, records=[dict(row, measured_objectives=[{**objective, **change}])]))
    receipt = records["wetlab_intake_receipt@1"]
    assert receipt["bundle_sha256"] == sha256_anchor(canonical_bytes(bundle))
    check(dict(receipt, verification_scope="verified"))
    check(dict(receipt, custody_gate_status="private_custody_attested"))
    check(dict(receipt, custody_gate_status="private_custody_attested",
               private_custody_receipt_ref="fixture:private"), accepted=True)
    check(dict(receipt, observation_digests={}))
    check(dict(receipt, quarantined_test_event_ids=[row["lineage"]["test_event_id"]]))
    oid, = receipt["accepted_observation_ids"]
    meta = receipt["observation_metadata"][oid]
    check(dict(receipt, observation_metadata={oid: dict(meta, channel_id="changed")}))
    unbound = dict(meta, order_binding=None)
    check(dict(receipt, observation_metadata={oid: unbound}), accepted=True)
    del unbound["order_binding"]
    check(dict(receipt, observation_metadata={oid: unbound}))
    print("v3:", dict(counts), "canonical vectors:", len(vectors), "fixture-only, private custody not verified")


def dag():
    facade = {"core", "contracts", "assumptions", "bridge", "engines", "adapters"}
    allowed = {None: facade, "cli": facade, "__main__": {"cli"},
               "core": set(), "contracts": {"core"}, "assumptions": {"core", "contracts"},
               "bridge": {"core", "contracts", "assumptions"},
               "engines": {"core", "contracts", "assumptions"},
               "adapters": {"core", "contracts"}}
    modules = {}
    for path in PACKAGE.rglob("*.py"):
        parts = list(path.relative_to(PACKAGE.parent).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        modules[".".join(parts)] = path
    graph = TopologicalSorter()
    for name, path in modules.items():
        package = name if path.stem == "__init__" else name.rpartition(".")[0]
        layer = name.split(".")[1] if "." in name else None
        deps = set()
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom):
                base = resolve_name("." * node.level + (node.module or ""), package)
                targets = [base] + [base + "." + a.name for a in node.names if base + "." + a.name in modules]
            elif isinstance(node, ast.Import):
                targets = [a.name for a in node.names]
            else:
                continue
            for target in targets:
                root = target.split(".")[0]
                if root == "formalchemlab":
                    if target == "formalchemlab":
                        assert layer == "cli", (name, target)
                        deps.add(target)
                        continue
                    assert target in modules, (name, target)
                    dest = target.split(".")[1]
                    assert dest == layer or dest in allowed[layer], (name, target)
                    if target != name:
                        deps.add(target)
                else:
                    assert root in sys.stdlib_module_names or (layer == "contracts" and root == "jsonschema"), target
        graph.add(name, *deps)
    size = len(tuple(graph.static_order()))
    assert size >= 44
    print("DAG:", size, "modules, no cycles or forbidden imports")


def _verify_pulses(ec):
    fixed = dict(temperature_K="333", feed_electrolyte="1M_KOH")
    channels = ("cell_voltage_V", "current_density_A_cm2")
    options = dict(system_id="cell-demo", spec_id="pulse-spec", cert_id="pulse-cert",
                   contract_id="pulse-ag", provenance_tier="simulated_benchmark",
                   operating_setpoints=fixed, measured_telemetry_channels=channels,
                   cell_voltage_V=("2.0", "3.8"), voltage_ceiling_V="4.2", horizon_s="180", dwell_s="10")
    pulse = ec.pulsed_chronoamperometry("3.8", "70", "2.0", "20", "2")

    def compile_pulse(step=pulse, *extra, **overrides):
        steps = [ec.electrolyte_dosing("50"), ec.electrode_conditioning("60"),
                 step, *extra, ec.safe_cell_shutdown()]
        return ec.compile_protocol(steps, **(options | overrides))

    spec, cert, ag = compile_pulse()
    assert spec["steps"][2] == pulse and cert["verdict"] == "compiled_safe"
    assert "current_density_A_cm2" not in ag["operating_setpoints"]
    assert ag["measured_telemetry_channels"] == list(channels)
    limits = ("0", "1")
    _, cert, ag = compile_pulse(operating_setpoints=dict(fixed, current_density_A_cm2="1/2"),
                                measured_telemetry_channels=("cell_voltage_V",), current_density_limits=limits)
    assert cert["verdict"] == "compiled_safe"
    assert ag["operating_setpoints"]["current_density_A_cm2"] == {"num": 1, "den": 2}

    def reject_pulse(expected, *steps, **overrides):
        try:
            compile_pulse(*steps, **overrides)
        except ValueError as error:
            assert str(error) == expected, error
            return
        raise AssertionError("expected rejection: " + expected)

    for window in (("2.0", "3.7"), ("2.5", "3.8"), ("-1.0", "3.8")):
        reject_pulse("voltage_limit_violation", cell_voltage_V=window)
    reject_pulse("degenerate_pulse_voltages", ec.pulsed_chronoamperometry("3.8", "70", "3.8", "20"))
    for operating, regeneration in (("9", "20"), ("70", "9")):
        reject_pulse("hold shorter than dwell", ec.pulsed_chronoamperometry("3.8", operating, "2.0", regeneration))
    for cycles in ("3/2", "0"):
        reject_pulse("expected positive integer cycles", ec.pulsed_chronoamperometry("3.8", "70", "2.0", "20", cycles))
    reject_pulse("measurement duration exceeds horizon", horizon_s="179")
    reject_pulse("current_density_limits requires fixed current_density_A_cm2", current_density_limits=limits)
    reject_pulse("invalid operating setpoints for measurement sequence",
                 pulse, ec.chronopotentiometry("1/2", "10"), horizon_s="190")


def _verify_fixed_bed(rt, sidecar):
    catalyst = "CuMn_Al2O3"
    fixed = dict(temperature_K=543, pressure_bar=90, space_velocity_per_h=35000)
    options = dict(system_id="bed-demo", spec_id="bed-spec", cert_id="bed-cert", contract_id="bed-ag",
                   provenance_tier="simulated_benchmark", operating_setpoints=fixed,
                   feed_material_ids=["CO2", "H2"], catalyst_material_ids=[catalyst],
                   bed_temp_K=(540, 550), temp_ceiling_K=560, reduction_temp_ceiling_K=673,
                   reactor_pressure_bar=(85, 95), pressure_ceiling_bar=100, max_thermal_drive_K=20,
                   horizon_s=120, dwell_s=30)
    hold = rt.fixed_bed_catalysis(**fixed, duration_s=60)
    steps = [rt.catalyst_reduction(673, 300, 1), rt.pressurize_reactor(90), hold, rt.depressurize_and_cool()]

    def compile_bed(sequence=steps, **overrides):
        return rt.compile_fixed_bed_protocol(sequence, **(options | overrides))

    spec, cert, ag = compile_bed()
    for record in (spec, cert, ag):
        validate_contract(record, system_id=options["system_id"])
    assert spec["protocol_domain"] == cert["protocol_domain"] == "reactor_thermal"
    assert spec["steps"] == steps and cert["steps_total"] == len(steps)
    assert cert["verdict"] == "compiled_safe" and cert["lean_status"] == "not_run"
    assert ag["primitive_pack"] == spec["primitive_pack"] == "reactor_thermal"
    assert ag["operating_setpoints"]["catalyst_material_ids"] == [catalyst]
    envelope = ag["operating_envelope"]
    assert envelope["max_thermal_drive_K"] == canonical_rat(20)
    assert [b["channel"] for b in envelope["bounds"]] == ["bed_temp_K", "reactor_pressure_bar"]
    assert [obj_to_rat(b["bound"]) for b in envelope["invariant_set"]] == [560, 100]

    ref = dict(schema="system_ref@2", system_ref_id="fcg:" + "a" * 64, system_sha256="a" * 64,
               spec_sha256="b" * 64, domain_tag="reactor_thermal", name="bed-demo", module_prefix="BedDemo",
               required_theorems=[], screen_status="not_run", cert_status="not_run", producer_version="fixture",
               material_ids=sorted(["CO2", "H2", catalyst]), compartments=["bed"],
               barrier_requirements=[dict(constraint_id="drive", terms=[["bed.T_K", "2"], ["bed.T_cool_K", "-2"]],
                                          rhs="40")],
               assumption_discharge=dict(lean_assumptions=[], literature_conditions=[], default_fallbacks=[],
                                         dropped_declarations=[], unmodeled_gaps=[]), claim_scope="partial_model_only")
    reconcile = sidecar.reconcile_system_ref_with_protocol
    result = reconcile(ref, ag)
    assert result["material_mismatches"] == {} and result["barrier_gaps"] == []
    assert {row["pair_id"] for row in result["incompatibility_evidence"]} == {
        sidecar.canonical_pair_id(catalyst, feed) for feed in ("CO2", "H2")}
    with_so2 = dict(ref, material_ids=sorted([*ref["material_ids"], "SO2"]))
    for protocol in (ag, compile_bed(feed_material_ids=["CO2", "H2", "SO2"])[2]):
        result = reconcile(with_so2, protocol)
        assert "CuMn_Al2O3::SO2" in {row["pair_id"] for row in result["incompatibility_evidence"]}

    def reject_bed(expected, sequence=steps, **overrides):
        try:
            compile_bed(sequence, **overrides)
        except ValueError as error:
            assert str(error) == expected, error
            return
        raise AssertionError("expected rejection: " + expected)

    reject_bed("missing_catalyst_reduction", steps[1:])
    reject_bed("missing_depressurize_and_cool", steps[:-1])
    reject_bed("temperature_out_of_bounds", bed_temp_K=(540, 560))
    reject_bed("temperature_out_of_bounds", bed_temp_K=(544, 550))
    reject_bed("temperature_out_of_bounds", reduction_temp_ceiling_K=None)
    reject_bed("pressure_limit_violation", reactor_pressure_bar=(85, 100))
    reject_bed("hold shorter than dwell", dwell_s=61)
    reject_bed("measurement duration exceeds horizon", [*steps[:-1], hold, steps[-1]], horizon_s=119)
    for limit, reason in ((25, "thermal_drive_limit_exceeded"), (None, "missing_thermal_drive_limit")):
        _, _, protocol = compile_bed(max_thermal_drive_K=limit)
        assert reconcile(ref, protocol)["barrier_gaps"] == [
            dict(constraint_id="drive", reason=reason, required_max_thermal_drive_K=canonical_rat(20),
                 max_thermal_drive_K=None if limit is None else canonical_rat(limit))]
    reject(dict(ag, operating_envelope=dict(envelope, max_thermal_drive_K=canonical_rat(-1))))
    for key in ("pressure_bar", "space_velocity_per_h"):
        reject(dict(ag, operating_setpoints={**ag["operating_setpoints"], key: canonical_rat(0)}))

    return ref


def _verify_cli(lab, main, ref):
    expected = {
        "__version__", "Interval", "canonical_rat", "obj_to_rat", "SchemaRegistry",
        "validate_contract", "migrate_v1_to_v2", "recover_v1", "sha256_anchor", "AssumptionLedger",
        "ChemlibCatalog", "reconcile_system_ref_with_protocol", "canonical_pair_id",
        "emit_assumption_ledger", "read_assumption_ledger", "emit_discovery_feedback",
        "read_discovery_feedback", "electrochem_cell", "reactor_thermal", "synthesis_xdl",
        "compile_electrochem_protocol", "compile_fixed_bed_protocol",
    }
    assert Path(lab.__file__).resolve().parent == Path.cwd() / "formalchemlab"
    assert expected <= set(lab.__all__) and all(hasattr(lab, key) for key in lab.__all__)
    assert lab.compile_electrochem_protocol is lab.electrochem_cell.compile_protocol
    assert lab.compile_fixed_bed_protocol is lab.reactor_thermal.compile_fixed_bed_protocol

    def invoke(*args):
        with redirect_stdout(StringIO()) as output:
            assert main([*args, "--json"]) == 0
        return json.loads(output.getvalue())

    def invoke_text(*args):
        with redirect_stdout(StringIO()) as output:
            assert main(list(args)) == 0
        return output.getvalue()

    def expect_fail(*args):
        with redirect_stderr(StringIO()) as errors:
            assert main(list(args)) == 1
        return errors.getvalue()

    info = invoke("info")
    assert info["version"] == lab.__version__ == "2.0.0"
    assert info["schemas"] == {**registry().counts, "total": len(registry().schemas)}
    assert info["chemlib_modules"] == len(lab.ChemlibCatalog().modules)
    v3_root = Path(lab.__file__).parent / "schemas/v3"
    examples = strict_loads((v3_root / "fixtures.json").read_bytes())
    package = examples["protocol_dispatch_package@1"]
    Path("package.json").write_bytes(canonical_bytes(package))
    assert "test fixture rejected" in expect_fail("validate", "package.json", "--system-id", package["system_id"])
    assert "expected a frozen v1 contract" in expect_fail(
        "migrate", "package.json", "--system-id", package["system_id"], "--provenance-tier", "wet_lab")
    # Exercise the production path with an in-memory, blocked simulation.
    demo = strict_loads(canonical_bytes(package).replace(b"fixture:", b"demo-"))
    binding = demo["compile_binding"]
    binding["compile_inputs_sha256"] = sha256_anchor(canonical_bytes(binding["compile_inputs_canonical"]))
    demo["package_id"] = self_digest(demo)
    Path("demo.json").write_bytes(canonical_bytes(demo))
    assert invoke("validate", "demo.json", "--system-id", demo["system_id"])["schema"] == package["schema"]
    assert "system mismatch" in expect_fail("validate", "demo.json", "--system-id", "wrong")
    assert "FormalChemLab 2.0.0" in invoke_text("info")
    for domain in ("electrochem", "pulsed", "fixed-bed"):
        result = invoke("demo-protocol", "--domain", domain, "--out", domain)
        assert (result["verdict"] == "compiled_safe" and result["lean_status"] == "not_run"
                and result["provenance_tier"] == "simulated_benchmark" and result["rejected_fault"])
        human = invoke_text("demo-protocol", "--domain", domain)
        assert "provenance: simulated_benchmark" in human and "Lean: not_run" in human
        for name in ("protocol_spec", "protocol_cert", "protocol_ag_contract"):
            assert invoke("validate", f"{domain}/{name}.json")["schema"] == name + "@2"
    assert "system mismatch" in expect_fail("validate", "fixed-bed/protocol_cert.json", "--system-id", "wrong-sys")
    Path("ref.json").write_text(json.dumps(ref))
    assert invoke("validate", "ref.json")["source"] == "FormalChemGen"
    Path("bad_ref.json").write_text(json.dumps({**ref, "claim_scope": "invalid_scope"}))
    assert "error:" in expect_fail("validate", "bad_ref.json")
    report = invoke("reconcile", "ref.json", "fixed-bed/protocol_ag_contract.json")
    assert not report["material_mismatches"] and not report["barrier_gaps"]
    assert len(report["incompatibility_evidence"]) == 2
    Path("invalid.json").write_text("{")
    assert "error:" in expect_fail("validate", "invalid.json")
    # Exercise v1 validate --system-id rejection and v1 -> v2 migration (plain, linked, and invalid tier).
    legacy_data = json.loads((Path(lab.__file__).resolve().parent / "contracts/legacy_fixtures.json").read_text())
    v1_task = legacy_data["discrimination_task@1"]
    Path("v1_task.json").write_text(json.dumps(v1_task))
    assert "has no system_id" in expect_fail("validate", "v1_task.json", "--system-id", "sys-demo")
    migrated_task = invoke("migrate", "v1_task.json", "--system-id", "sys-demo", "--provenance-tier", "wet_lab")
    assert migrated_task["schema"] == "falsification_oed@2" and lab.recover_v1(migrated_task) == v1_task
    assert "invalid provenance_tier" in expect_fail(
        "migrate", "v1_task.json", "--system-id", "sys-demo", "--provenance-tier", "bogus")
    v1_ag = legacy_data["protocol_ag_contract@1"]
    Path("v1_ag.json").write_text(json.dumps(v1_ag))
    assert "invalid provenance_tier" in expect_fail(
        "migrate", "v1_ag.json", "--system-id", "sys-demo", "--provenance-tier", "bogus")
    err_unlinked = expect_fail("migrate", "v1_ag.json", "--system-id", "sys-demo", "--provenance-tier", "wet_lab")
    assert "--discrepancy-cert-sha256" in err_unlinked and len(err_unlinked) < 300
    migrated_ag = invoke("migrate", "v1_ag.json", "--system-id", "sys-demo", "--provenance-tier", "wet_lab",
                         "--discrepancy-cert-sha256", "c" * 64)
    assert migrated_ag["schema"] == "protocol_ag_contract@2" and lab.recover_v1(migrated_ag) == v1_ag


def wheel(catalog_entries):
    with TemporaryDirectory() as tmp:
        run("uv", "build", "--wheel", "--out-dir", tmp, cwd=ROOT)
        path, = Path(tmp).glob("*.whl")
        with ZipFile(path) as archive:
            for version, expected in registry().counts.items():
                prefix = f"formalchemlab/schemas/{version}/"
                entries = [n for n in archive.namelist() if n.startswith(prefix)]
                assert sum(n.endswith(".schema.json") for n in entries) == expected
                for entry in entries:
                    assert archive.read(entry) == (ROOT / entry.split("/", 1)[1]).read_bytes()
            for source in (PACKAGE / "bridge/data").glob("*.json"):
                assert archive.read(source.relative_to(PACKAGE.parent).as_posix()) == source.read_bytes()
            for source in (ROOT / "schemas/v3").glob("*.json"):
                assert archive.read("formalchemlab/" + source.relative_to(ROOT).as_posix()) == source.read_bytes()
            archive.extractall(tmp)
        # Use the extracted wheel ahead of the editable installation.
        run(sys.executable, "-c",
            "from formalchemlab.contracts import SchemaRegistry; "
            "from formalchemlab.bridge import ChemlibCatalog; "
            "from formalchemlab.engines.protocols import electrochem_cell as ec; "
            f"assert SchemaRegistry().counts=={registry().counts!r}; "
            f"assert len(ChemlibCatalog().modules)=={catalog_entries}; "
            "steps=[ec.electrolyte_dosing('50'), ec.electrode_conditioning('60'), "
            "ec.lsv_polarization('1.2', '1.8', '1/100'), ec.chronopotentiometry('1/2', '60'), "
            "ec.eis_sweep('1/10', '10000'), ec.safe_cell_shutdown()]; "
            "s, c, a = ec.compile_protocol(steps, system_id='cell-demo', spec_id='ec-spec-1', "
            "cert_id='ec-cert-1', contract_id='ec-ag-1', provenance_tier='wet_lab', "
            "operating_setpoints={'current_density_A_cm2': '1/2', 'temperature_K': '333', 'feed_electrolyte': '1M_KOH'}, "
            "cell_voltage_V=('1.1', '1.9'), voltage_ceiling_V='2.2', horizon_s='200', dwell_s='30'); "
            "assert c['verdict']=='compiled_safe' and a['schema']=='protocol_ag_contract@2'; "
            "bad=False\n"
            "try:\n"
            "  ec.compile_protocol(steps[:-1], system_id='cell-demo', spec_id='ec-spec-2', "
            "cert_id='ec-cert-2', contract_id='ec-ag-2', provenance_tier='wet_lab', "
            "operating_setpoints={'current_density_A_cm2': '1/2', 'temperature_K': '333', 'feed_electrolyte': '1M_KOH'}, "
            "cell_voltage_V=('1.1', '1.9'), voltage_ceiling_V='2.2', horizon_s='200', dwell_s='30')\n"
            "except ValueError:\n"
            "  bad=True\n"
            "assert bad\n"
            "import formalchemlab as lab\n"
            "from formalchemlab.cli import main\n"
            "from formalchemlab.contracts.verify_contracts import _verify_cli, _verify_fixed_bed, _verify_pulses\n"
            "from formalchemlab.engines.protocols import reactor_thermal as rt\n"
            "from formalchemlab.bridge import formalchemgen_sidecar as sidecar\n"
            "_verify_pulses(ec)\n"
            "_verify_cli(lab, main, _verify_fixed_bed(rt, sidecar))", cwd=tmp)
        print("Wheel:", path.name, registry().counts, "schemas,", catalog_entries,
              "catalog entries, public API and CLI checks passed")


def hygiene():
    paths = [ROOT / "pyproject.toml", ROOT / "uv.lock", *PACKAGE.rglob("*.py"),
             *PACKAGE.rglob("*.json"), *(ROOT / "schemas").rglob("*.json")]
    local = ["/" + folder + "/" for folder in ("Users", "home", "mnt")]
    for path in paths:
        text = path.read_text()
        assert not re.search(r"[\u3400-\u9fff\uf900-\ufaff]", text), path
        assert not any(prefix in text for prefix in local), path
    docs = [
        p for p in (ROOT / "README.md", ROOT / "README.zh-CN.md", ROOT / "ROADMAP.md",
                    ROOT / "GOVERNANCE.md", ROOT / "DECISION_MAKING.md",
                    ROOT / "CONTRIBUTING.md", ROOT / "AI-POLICY.md") if p.exists()
    ]
    for folder in ("docs", "roadmap", "review"):
        if (ROOT / folder).is_dir():
            docs.extend(sorted((ROOT / folder).rglob("*.md")))
    for path in docs:
        text = path.read_text()
        assert not any(prefix in text for prefix in local), path
    private = re.compile(
        r"(?i)(?:file:/{2}|[a-z]:[\\/]+users[\\/]|\.formalchem\w*-meta|"
        r"\b(?:10|127)\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|\b(?:192\.168|172\.(?:1[6-9]|2\d|3[01]))"
        r"\.\d{1,3}\.\d{1,3}\b|\bbearer\s+[a-z0-9._-]{12,}|\b[a-z0-9_]+_pat_[a-z0-9_-]{8,})")
    for path in paths + docs:
        assert not private.search(path.read_text()), path
    for path in run("git", "ls-files", "--cached", "--others", "--exclude-standard", "-z",
                    cwd=ROOT).split("\0"):
        assert not private.search(path) and not re.search(
            r"(?i)(?:^|/)(?:\.env(?:\..*)?|id_rsa|credentials\.json)$|\.(?:pem|key|p12)$", path), path
    assert not run("git", "status", "--short", "--", "modules/", "lean/", cwd=ROOT)
    assert not any((ROOT / name).exists() for name in ("build", "dist"))
    assert not list(ROOT.glob("*.egg-info"))
    print("Hygiene:", len(paths) + len(docs), "files, protected paths clean")


def main():
    if not __debug__:
        raise RuntimeError("verification requires assertions enabled")
    frozen()
    fixtures = legacy()
    ag, catalog_entries = templates(fixtures)
    matrix(fixtures, ag)
    v3_matrix()
    dag()
    wheel(catalog_entries)
    hygiene()


if __name__ == "__main__":
    main()
