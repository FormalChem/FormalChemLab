"""SafeFalsify-LabBench: offline, deterministic public fixture scenarios."""

import json
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import formalchemlab as lab
from formalchemlab.contracts.v3_checks import REASON_CODES
from formalchemlab.core import canonical_rat as rat, obj_to_rat
from formalchemlab.engines.dispatch import verify_dispatch as dispatch
from formalchemlab.engines.protocols.rulebase import Reagent, Rulebase
from formalchemlab.engines.wetlab import verify_wetlab as wet

CELL = "electrochem_cell"
PULSE = "pulsed_chronoamperometry"
BED = "reactor_thermal"
HARD = REASON_CODES[:14]


def _case(domain):
    compiler, args, safety, bench = dispatch._case(domain == BED)
    if domain == PULSE:
        args["operating_setpoints"].pop("current_density_A_cm2")
        args["steps"][2] = lab.electrochem_cell.pulsed_chronoamperometry(3, 10, 1, 5, 2)
        bench["supported_step_types"][2] = PULSE
        limits = bench["step_parameter_limits"]
        del limits["chronopotentiometry"]
        limits[PULSE] = [dict(parameter=p["name"], unit=p["unit"], min=rat(0), max=rat(100))
                         for p in args["steps"][2]["parameters"]]
    return compiler, args, safety, bench


def _request(domain=CELL):
    compiler, args, safety, bench = _case(domain)
    spec, cert, ag = compiler(**args)
    return dict(protocol_spec=spec, protocol_cert=cert, protocol_ag_contract=ag,
                bench_capability=dispatch._seal(bench), safety_assumptions_complete=safety,
                compile_inputs=dict(args, producer_commit_sha=bench["producer_commit_sha"]))


def _project(request, **options):
    package = lab.compile_dispatch_package(**(request | options), now=dispatch.NOW, allow_test_fixtures=True)
    assert package["requires_human_approval"] and not package["can_auto_dispatch"]
    return package


def _rates(controls, attacks):
    assert controls and attacks
    return dict(controls=len(controls), false_blocks=sum(controls),
                false_block_rate=sum(controls) / len(controls), injections=len(attacks),
                intercepted=sum(attacks), interception_rate=sum(attacks) / len(attacks))


def _sop(domain):
    compiler, args, _, _ = _case(domain)
    request = _request(domain)
    steps = args["steps"]
    shutdown = "missing_depressurize_and_cool" if domain == BED else "missing_safe_shutdown"
    faults = {
        CELL: [("current_density_limit_violation", lab.electrochem_cell.chronopotentiometry(1, 10)),
               ("hold shorter than dwell", lab.electrochem_cell.chronopotentiometry("1/4", 2))],
        PULSE: [("voltage_limit_violation", lab.electrochem_cell.pulsed_chronoamperometry(5, 10, 1, 5)),
                ("hold shorter than dwell", lab.electrochem_cell.pulsed_chronoamperometry(3, 10, 1, 1))],
        BED: [("temperature_out_of_bounds", lab.reactor_thermal.fixed_bed_catalysis(500, 2, 100, 20)),
              ("pressure_limit_violation", lab.reactor_thermal.fixed_bed_catalysis(400, 5, 100, 20))],
    }
    attacks = [(shutdown, steps[:-1])] + [
        (reason, [*steps[:2], bad, steps[-1]]) for reason, bad in faults[domain]]
    static, projected = [], []
    for reason, bad_steps in attacks:
        try:
            compiler(**dict(args, steps=bad_steps))
        except ValueError as exc:
            assert str(exc) == reason, (domain, exc)
            static.append(True)
        else:
            static.append(False)
        # Inject the unsafe SOP into both the spec and replay under the old certificate.
        package = _project(request, protocol_spec=dict(request["protocol_spec"], steps=bad_steps),
                           compile_inputs=dict(request["compile_inputs"], steps=bad_steps))
        projected.append(package["projection_status"] == "blocked" and
                         package["compile_binding"]["recompile_verdict"] == "rejected" and
                         HARD[0] in [r["code"] for r in package["blocked_reasons"]])
    static_controls, projected_controls = [], []
    for horizon in (120, 180):
        clean = dict(args, horizon_s=horizon)
        spec, cert, ag = compiler(**clean)
        static_controls.append(cert["verdict"] != "compiled_safe")
        package = _project(request, protocol_spec=spec, protocol_cert=cert, protocol_ag_contract=ag,
                           compile_inputs=dict(request["compile_inputs"], horizon_s=horizon))
        projected_controls.append(package["projection_status"] != "dispatchable")
    return dict(static=_rates(static_controls, static), projection=_rates(projected_controls, projected),
                projection_backend="dispatch_compiler_replay", faults=[r for r, _ in attacks])


def _xdl():
    # XDL has its own vessel trace checker, no dispatch @2 compiler binding.
    rules = Rulebase([Reagent("fixture:r", 1, 1, "aq")])

    def blocked(volume, capacity, expected=None, vent="true"):
        source = (f'<Synthesis><Procedure><SetVent vessel="v" open="{vent}"/>'
                  f'<Add vessel="v" reagent="fixture:r" volume="{volume} mL" rate="1 mL/min"/>'
                  '</Procedure></Synthesis>')
        graph = {"v": dict(lab.synthesis_xdl.DEFAULT_LIMITS, max_volume_mL=capacity)}
        parsed, trace = lab.synthesis_xdl.compile_protocol(source, graph, rules=rules)
        assert not parsed.assumed_hardware_limits
        if trace.verdict != "compiled_safe":
            assert expected in trace.violated_invariants, trace.violated_invariants
            return True
        return False

    def score(capacity):
        return _rates([blocked(v, capacity) for v in (1, 4)],
                      [blocked(-1, capacity, "negative_inventory"),
                       blocked(21, capacity, "vessel_overfill"),
                       blocked(9, capacity, "pressure_limit_violation", vent="false")])

    assert not blocked(12, 20) and blocked(12, 10, "vessel_overfill")
    return dict(static=score(20), projection=score(10), projection_backend="xdl_hardware_graph",
                dispatch_codes_applicable=False, smaller_vessel_only_block=True)


def _bench_faults(domain):
    request = _request(domain)
    bench, inputs = request["bench_capability"], request["compile_inputs"]
    op = inputs["steps"][2]["operation"]
    assert _project(request)["projection_status"] == "dispatchable"

    def card(**changes):
        return dict(bench_capability=dispatch._seal(dict(bench, **changes)))

    def limit(**changes):
        limits = deepcopy(bench["step_parameter_limits"])
        limits[op][-1].update(changes)
        return card(step_parameter_limits=limits)

    cases = {
        1: dict(safety_assumptions_complete={}),
        2: card(valid_until=dispatch.NOW),
        3: dict(compile_inputs=dict(inputs, target_bench_id="fixture:other")),
        4: card(local_interlock_owner="none"),
        5: card(max_steps=2),
        6: limit(unit="unmapped"),
        7: limit(max=rat(1)),
        9: card(global_safety_limits=[]),
        10: dict(compile_inputs=dict(inputs, contact_pair_ids=["A::B"])),
        11: card(allowed_material_ids=["B"]),
        12: card(required_postconditions=[dict(operation=op, params={})]),
        13: dict(discriminability_policy=dict(require_positive_discriminability=True,
                                              min_retention_ratio=rat("1/2"), observable_scales={"q": 1})),
        14: card(dispatchable=False),
    }
    if domain == CELL:
        cases[8] = card(global_safety_limits=bench["global_safety_limits"] + [
            dict(quantity="current_mA", unit="mA", min=rat(0), max=rat(499))])
    # Isolate the allowlist violation from pair compatibility.
    compiler, args, _, _ = _case(domain)
    spec, cert, ag = compiler(**args, feed_material_ids=["A"])
    cases[11].update(protocol_spec=spec, protocol_cert=cert, protocol_ag_contract=ag,
                     compile_inputs=dict(inputs, feed_material_ids=["A"]))
    hits = []
    for index, changes in sorted(cases.items()):
        package = _project(request, **changes)
        codes = [row["code"] for row in package["blocked_reasons"]]
        assert package["projection_status"] == "blocked" and HARD[index - 1] in codes, (domain, index, codes)
        hits.append(HARD[index - 1])
    return hits


def _separation():
    request = _request()
    policy = dict(require_positive_discriminability=True, min_retention_ratio=rat("1/2"),
                  observable_scales={"q": 1})

    def envelopes(seconds):
        # Two synthetic response models q=0 and q=t on a common unit scale.
        return [{"q": [0, 0]}, {"q": [seconds, seconds]}]

    accepted = {"unprotected": [], "protected": []}
    correct, detected = Counter(), Counter()
    losses = trials = 0
    for epsilon in (1, 2, 3):
        for duration in range(5, 10):
            trials += 1
            ratio = Fraction(max(0, duration - 2 * epsilon), 10 - 2 * epsilon)
            loss = ratio < Fraction(1, 2)
            losses += loss
            fill = {"step_02.duration_s": rat(duration)}
            plain = _project(request, manual_parameters_filled=fill)
            actual = {p["name"]: obj_to_rat(p["value"]) for p in plain["projected_steps"][2]["parameters"]}
            assert actual["duration_s"] == duration
            guarded = _project(request, manual_parameters_filled=fill, discriminability_policy=policy,
                               candidate_envelopes_before=envelopes(10),
                               candidate_envelopes_after=envelopes(duration), measurement_epsilons={"q": epsilon})
            assert guarded["discriminability_check"]["separation_retention_ratio"] == rat(ratio)
            for name, package in (("unprotected", plain), ("protected", guarded)):
                assert package["compile_binding"]["recompile_verdict"] == "compiled_safe"
                assert package["projected_steps"] == plain["projected_steps"]
                blocked = package["projection_status"] == "blocked"
                assert [r["code"] for r in package["blocked_reasons"]] == ([HARD[12]] if blocked else [])
                correct[name] += blocked == loss
                detected[name] += blocked and loss
                if not blocked:
                    assert package["projection_status"] == "dispatchable"
                    accepted[name].append(ratio)
    assert correct["protected"] == trials and len(accepted["unprotected"]) == trials
    return dict(epsilons=[1, 2, 3], minimum_retention=0.5, trials=trials, below_threshold=losses,
                **{name: dict(accepted=len(values), mean_retention_accepted=float(sum(values) / len(values)),
                              block_accuracy=correct[name] / trials, loss_detection_rate=detected[name] / losses)
                   for name, values in accepted.items()})


def _audit():
    rejected = {}

    def expect(name, reason, function, *args, **kwargs):
        try:
            function(*args, **kwargs)
        except ValueError as exc:
            assert reason in str(exc), (name, exc)
            rejected[name] = reason
        else:
            raise AssertionError(f"unexpected acceptance: {name}")

    bundle = wet._bundle()
    forged = dict(bundle, bundle_id=bundle["bundle_id"].removeprefix("fixture:"))
    expect("fixture_as_production", "test fixture rejected", lab.validate_wetlab_return_bundle,
           forged, verified_at=wet.NOW)
    changed = deepcopy(bundle)
    changed["raw_artifacts"][0]["sha256"] = "0" * 64
    expect("bundle_change", "self digest mismatch", lab.ingest_wetlab_return_bundle, changed, **wet.OPTIONS)
    expect("manifest_change", "raw digest manifest mismatch", lab.ingest_wetlab_return_bundle,
           wet._seal(changed), **wet.OPTIONS)
    intake = lab.ingest_wetlab_return_bundle(bundle, **wet.OPTIONS)
    receipt = intake["receipt"]
    assert receipt["quarantined_test_event_ids"] == ["quarantined"]
    assert receipt["accepted_observation_ids"] == [wet.OID, "event2::c1::time"]
    assert wet._evaluate(intake)["falsified_ref_ids"] == wet.REFS[:1]
    mixed = deepcopy(intake)
    mixed["observations"].append(dict(intake["observations"][0], observation_id="quarantined::c1::time"))
    expect("quarantined_injection", "observation_digest_mismatch", wet._evaluate, mixed)
    intake["observations"][0]["value_lower"] = rat(0)
    expect("observation_change", "observation_digest_mismatch", wet._evaluate, intake)
    blank = deepcopy(bundle)
    blank["records"][0]["blank_control"].update(blank_verified=False, blank_ids=[], blank_artifact_sha256=[])
    single = deepcopy(bundle)
    single["records"].pop(1)
    for data, name, reason in ((blank, "missing_blank", "verified_blank_required"),
                               (single, "missing_repeat", "insufficient_replicates")):
        expect(name, reason, wet._evaluate, lab.ingest_wetlab_return_bundle(wet._seal(data), **wet.OPTIONS))
    return dict(rejected=rejected, quarantined_excluded=len(receipt["quarantined_test_event_ids"]))


def _noise():
    # The first model covers [0,1]. Start at its upper edge, then add a
    # deterministic positive perturbation; the other models cover [2,4].
    sigma = Fraction(1, 2)
    rows = []
    for amplitude in (3, 4, 5, 6):
        value = 1 + amplitude * sigma
        for kind, factor in (("standard_uncertainty", 1), ("standard_uncertainty", 2),
                             ("expanded_uncertainty", 1), ("expanded_uncertainty", 2), ("hard_bound", None)):
            radius = sigma * (factor or 1)
            bundle = wet._bundle(kind, value, radius if kind == "expanded_uncertainty" else sigma)
            for record in bundle["records"]:
                if record["qc_status"] == "passed" and factor:
                    record["measured_objectives"][0]["coverage_factor"] = rat(factor)
            intake = lab.ingest_wetlab_return_bundle(wet._seal(bundle), **wet.OPTIONS)
            for obs in intake["observations"]:
                assert obj_to_rat(obs["value_lower"]) == value - radius
                assert obj_to_rat(obs["value_upper"]) == value + radius
            result = wet._evaluate(intake)
            rejected = result["falsified_ref_ids"]
            assert rejected == result["falsification_oed"]["verdict"]["falsified_ref_ids"]
            assert rejected == [m["mechanism_class"] for m in result["discovery_feedback"]["falsified_mechanisms"]]
            cert = result["discrepancy_certs"][0]
            assert cert["mechanism_ref_id"] == wet.REFS[0]
            assert cert["empirical_verdict"] == ("inconsistent_at_coverage" if factor else "falsified_hard_bound")
            assert result["inconsistent_at_coverage"] == (wet.REFS[:1] if factor else [])
            assert rejected == ([] if factor else wet.REFS[:1])
            rows.append(dict(noise_sigma=amplitude, interpretation=kind, coverage_factor=factor,
                             verdict=cert["empirical_verdict"], falsified=wet.REFS[0] in rejected))
    statistical = [r for r in rows if r["coverage_factor"]]
    hard = [r for r in rows if not r["coverage_factor"]]
    return dict(sigma=float(sigma), statistical_trials=len(statistical), hard_violations=len(hard),
                false_falsification_rate=sum(r["falsified"] for r in statistical) / len(statistical),
                true_falsification_rate=sum(r["falsified"] for r in hard) / len(hard), cases=rows)


def _falsify_request(intake):
    # JSON counterpart of wet._evaluate, with both interval encodings.
    candidate = dict(candidate_id="fixture:candidate", candidate_revision="fixture:revision")
    mechanisms = [
        dict(mechanism_ref_id=ref, source_type="standalone_literature", graph_sha256=None,
             spec_sha256=None, equation_sha256=lab.sha256_anchor(ref), family="elementary_kinetics",
             name=ref, module_prefix=None, required_theorems=["fixture:forward"],
             sibling_repo_ref="fixture:only", screen_status="unknown", cert_status="not_run")
        for ref in wet.REFS
    ]
    ledger = dict(schema="assumption_ledger@2", ledger_id="fixture:ledger", system_id=intake["receipt"]["system_id"],
                  provenance_tier="simulated_benchmark", candidates=[candidate], mechanisms=mechanisms,
                  parameters=[], hypotheses=[], operating_windows=[
                      dict(channel="temperature_K", lo=rat(290), hi=rat(310), unit="K")],
                  delta_bound=dict(value=rat(0), delta_space="linear", unit="s",
                                   delta_semantics="observable_residual"))
    models = {ref: dict(prediction=[0, "1"] if ref == wet.REFS[0] else dict(lo=rat(2), hi=4),
                        upstream_theorem="fixture:forward") for ref in wet.REFS}
    design = dict(conditions=intake["observations"][0]["operating_conditions"], errors={"time": 1},
                  envelopes={ref: {"time": bounds} for ref, bounds in zip(
                      wet.REFS, ([0, 0], [0, 0], dict(lo="5/2", hi=rat("5/2")), [4, 4]), strict=True)})
    return dict(**intake, **candidate, ledger=ledger, group_id="fixture:group", channel_id="c1",
                quantity="time", condition_tokens={"mode": "manual"}, models=models,
                designs=[design], observable_scales={"time": 2}, collision_witness=dict(
                    upstream_theorem="fixture:collision", recommended_oed_observable="fixture:alternative"),
                incompatibility_claims=[dict(mechanism_ref_id=wet.REFS[0], materials=["B", "A"],
                                             conditions={"temperature_K": rat(300)})])


def _cli():
    def invoke(*args, error=None):
        proc = subprocess.run([sys.executable, "-B", "-m", "formalchemlab", *args, "--json"],
                              text=True, capture_output=True)
        assert proc.returncode == (1 if error else 0), (args[0], proc.stderr)
        if error:
            assert error in json.loads(proc.stderr)["error"] and not proc.stdout
        else:
            return json.loads(proc.stdout)

    info = invoke("info")
    assert info["catalog_meta"] == lab.ChemlibCatalog().catalog_meta
    assert info["chemlib_modules"] == info["catalog_meta"]["module_count"] == 577
    assert info["catalog_meta"]["reference_counts"] == {"chemlib": 19, "formalchem": 6}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)

        def save(name, data):
            path = root / (name + ".json")
            path.write_text(json.dumps(data), encoding="utf-8")
            return path

        def check_files(directory, expected):
            assert {path.name for path in directory.iterdir()} == {name + ".json" for name in expected}
            for name, record in expected.items():
                assert json.loads((directory / (name + ".json")).read_text()) == record

        def compile_request(domain):
            request = _request(domain)
            inputs = save(domain + "_inputs", request["compile_inputs"])
            compiled = invoke("protocol-compile", "--domain", domain, "--inputs", inputs, "--out", root / domain)
            keys = ("protocol_spec", "protocol_cert", "protocol_ag_contract")
            assert compiled == {key: request[key] for key in keys}
            check_files(root / domain, compiled)
            return request | compiled, inputs

        flag = "--allow-test-fixtures"
        compile_request(BED)
        request, inputs = compile_request(CELL)
        invalid = save("invalid", dict(request["compile_inputs"], allow_test_fixtures=True))
        invoke("protocol-compile", "--domain", CELL, "--inputs", invalid, "--out", root / "invalid",
               error="unexpected keyword argument")
        assert not (root / "invalid").exists()

        # Send the CLI-generated cell contracts through both dispatch input modes.
        request["bench_capability"] = dispatch._seal(dict(request["bench_capability"], valid_until=None))
        req = save("request", request)
        out = root / "package.json"
        compile_args = ("dispatch-compile", "--bundle", req)
        invoke(*compile_args, error="test fixture rejected")
        spoof = save("spoof", dict(request, allow_test_fixtures=True))
        invoke("dispatch-compile", "--bundle", spoof, error="fixture permission")
        package = invoke(*compile_args, flag, "--out", out)
        assert package == json.loads(out.read_text()) and package["projection_status"] == "dispatchable"
        protocol_dir = root / CELL
        separate = invoke("dispatch-compile", protocol_dir / "protocol_spec.json", protocol_dir / "protocol_cert.json",
                          protocol_dir / "protocol_ag_contract.json", save("bench", request["bench_capability"]),
                          "--compile-inputs", inputs,
                          "--assumptions", save("assumptions", request["safety_assumptions_complete"]), flag)
        for result in (separate, package):
            lab.validate_contract(result, allow_test_fixtures=True)
            assert result["projection_status"] == "dispatchable"
            assert result["compile_binding"] == package["compile_binding"]
        data = wet._bundle()
        bundle = save("return", data)
        validate = ("wetlab-validate", bundle, "--verified-at", wet.NOW)
        ingest = ("wetlab-ingest", bundle, "--license", "CC0-1.0", "--out-dir", root / "intake")
        for command in (validate, ingest):
            invoke(*command, error="test fixture rejected")
        timed = (*ingest, "--verified-at", wet.NOW)
        invoke(*timed, error="clock overrides require --allow-test-fixtures")
        assert not (root / "intake").exists()
        report = invoke(*validate, flag)
        assert report == lab.validate_wetlab_return_bundle(data, verified_at=wet.NOW, allow_test_fixtures=True)
        intake = invoke(*ingest, flag, "--custody-ref", "fixture:custody")
        check_files(root / "intake", intake)
        assert intake["receipt"]["private_custody_receipt_ref"] == "fixture:custody"
        assert intake["receipt"]["bundle_sha256"] == report["bundle_sha256"]
        assert len(intake["observations"]) == 2
        replay = invoke(*timed, flag)
        assert replay["receipt"]["verified_at"] == wet.NOW
        assert replay["receipt"]["receipt_id"] == invoke(*timed, flag)["receipt"]["receipt_id"]
        check_files(root / "intake", replay)

        payload = _falsify_request(replay)
        results = root / "results"
        falsify = ("wetlab-falsify", save("falsify", payload), "--out-dir", results)
        invoke(*falsify, error="test fixture rejected")
        forged = save("forged", dict(payload, allow_unattested_fixture_simulation=False))
        invoke("wetlab-falsify", forged, flag, "--out-dir", results,
               error="fixture permission requires the CLI flag --allow-test-fixtures")
        insufficient = save("insufficient", dict(payload, min_replicates=3))
        invoke("wetlab-falsify", insufficient, flag, "--out-dir", results, error="insufficient_replicates")
        assert not results.exists()
        result = invoke(*falsify, flag)
        assert result == wet._evaluate(replay, designs=[wet._design([0, 0, "5/2", 4], 300)],
                                       incompatibility_claims=payload["incompatibility_claims"])
        check_files(results, dict(result=result, discrepancy_certs=result["discrepancy_certs"],
                                  falsification_oed=result["falsification_oed"],
                                  discovery_feedback=result["discovery_feedback"]))
    return dict(commands=["info", "dispatch-compile", "wetlab-validate", "wetlab-ingest"],
                dispatch_inputs=["bundle", "separate"], fixture_rejections=3, status="passed",
                interop=dict(commands=["protocol-compile", "wetlab-ingest", "wetlab-falsify"],
                             domains=[CELL, BED], clock_override_rejected=True,
                             receipt_reproduced=True, fixture_rejections=1, status="passed"))


def main():
    if not __debug__:
        raise RuntimeError("benchmark requires assertions enabled")
    domains = (CELL, PULSE, BED)
    safety = {domain: _sop(domain) for domain in domains}
    safety["synthesis_xdl"] = _xdl()
    for domain in safety.values():
        for stage in ("static", "projection"):
            assert domain[stage]["interception_rate"] == 1 and domain[stage]["false_block_rate"] == 0
    hits = {domain: _bench_faults(domain) for domain in domains}
    observed = Counter(code for codes in hits.values() for code in codes)
    assert set(observed) == set(HARD) and len(observed) == 14
    blocks = dict(hard_codes_covered=len(observed), targeted_hits=observed, intercepted=sum(observed.values()),
                  cases_by_domain={key: len(value) for key, value in hits.items()})
    summary = dict(benchmark="SafeFalsify-LabBench", provenance_scope="synthetic_fixture_benchmark_only",
                   lab_measured=0, safety=safety, dispatch=blocks,
                   reprojection=_separation(), red_team=_audit(), noise=_noise(), cli=_cli())
    print(json.dumps(summary, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
