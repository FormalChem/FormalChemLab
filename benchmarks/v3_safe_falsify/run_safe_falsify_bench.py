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

        flag = "--allow-test-fixtures"
        request = _request()
        request["bench_capability"] = dispatch._seal(dict(request["bench_capability"], valid_until=None))
        req = save("request", request)
        out = root / "package.json"
        compile_args = ("dispatch-compile", "--bundle", req)
        invoke(*compile_args, error="test fixture rejected")
        spoof = save("spoof", dict(request, allow_test_fixtures=True))
        invoke("dispatch-compile", "--bundle", spoof, error="fixture permission")
        package = invoke(*compile_args, flag, "--out", out)
        assert package == json.loads(out.read_text()) and package["projection_status"] == "dispatchable"
        paths = {key: save(key, value) for key, value in request.items()}
        separate = invoke("dispatch-compile", paths["protocol_spec"], paths["protocol_cert"],
                          paths["protocol_ag_contract"], paths["bench_capability"],
                          "--compile-inputs", paths["compile_inputs"],
                          "--assumptions", paths["safety_assumptions_complete"], flag)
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
        assert not (root / "intake").exists()
        report = invoke(*validate, flag)
        assert report == lab.validate_wetlab_return_bundle(data, verified_at=wet.NOW, allow_test_fixtures=True)
        intake = invoke(*ingest, flag, "--custody-ref", "fixture:custody")
        for key in ("receipt", "observations"):
            assert intake[key] == json.loads((root / "intake" / (key + ".json")).read_text())
        assert intake["receipt"]["private_custody_receipt_ref"] == "fixture:custody"
        assert intake["receipt"]["bundle_sha256"] == report["bundle_sha256"]
        assert len(intake["observations"]) == 2
    return dict(commands=["info", "dispatch-compile", "wetlab-validate", "wetlab-ingest"],
                dispatch_inputs=["bundle", "separate"], fixture_rejections=3, status="passed")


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
