"""Deterministic public simulations. No hardware, network or measured evidence."""

from copy import deepcopy

from formalchemlab.contracts import canonical_bytes, self_digest, sha256_anchor, validate_contract
from formalchemlab.contracts.v3_checks import REASON_CODES
from formalchemlab.core import RatInterval, canonical_rat as rat
from formalchemlab.engines.protocols import electrochem_cell as cell, reactor_thermal as bed

from .capability import load_bench_capability
from .projector import compile_dispatch_package

NOW = "2026-01-01T00:00:00Z"


def _case(thermal):
    common = dict(system_id="fixture:system", spec_id="fixture:spec", cert_id="fixture:cert",
                  contract_id="fixture:contract", provenance_tier="simulated_benchmark",
                  horizon_s=120, dwell_s=5)
    if thermal:
        compiler = bed.compile_fixed_bed_protocol
        fixed = dict(temperature_K=400, pressure_bar=2, space_velocity_per_h=100)
        steps = [bed.catalyst_reduction(450, 10, 1), bed.pressurize_reactor(2),
                 bed.fixed_bed_catalysis(**fixed, duration_s=20), bed.depressurize_and_cool()]
        safety = dict(bed_temp_K=[390, 410], temp_ceiling_K=420, reduction_temp_ceiling_K=450,
                      reactor_pressure_bar=[1, 3], pressure_ceiling_bar=4, max_thermal_drive_K=10)
        profile = dict(bed_type="fixed_bed", pressure_basis="absolute")
        barrier, unit = "max_thermal_drive_K", "K"
    else:
        compiler = cell.compile_protocol
        fixed = dict(temperature_K=300, feed_electrolyte="fixture:feed", current_density_A_cm2="1/4")
        steps = [cell.electrolyte_dosing(5), cell.electrode_conditioning(10),
                 cell.chronopotentiometry("1/4", 10), cell.safe_cell_shutdown()]
        safety = dict(cell_voltage_V=[1, 3], voltage_ceiling_V=4, max_transmembrane_dp_bar=10)
        profile = dict(electrode_area_cm2=rat(2), voltage_basis="cell_voltage")
        barrier, unit = "max_transmembrane_dp_bar", "bar"
    args = dict(common, **safety, steps=steps, operating_setpoints=fixed)
    limits = {s["operation"]: [dict(parameter=p["name"], unit=p["unit"], min=rat(0), max=rat(1000))
                               for p in s["parameters"]] for s in steps}
    bench = dict(schema="bench_capability@1", producer_commit_sha="0" * 40,
                 bench_id="fixture:bench", bench_class="generic", protocol_version="bench-capability/1.0",
                 transport_class="simulated_sdk", dispatchable=True, local_interlock_owner="hardware_or_terminal",
                 control_granularity=["L2_step"], supported_step_types=list(limits), manual_only_steps=[],
                 step_parameter_limits=limits, measurement_channels=[], domain_profile=profile,
                 global_safety_limits=[dict(quantity=barrier, unit=unit, min=rat(0), max=rat(10))],
                 max_steps=8, required_preconditions=[], required_postconditions=[],
                 approval_policy=dict(human_approval_required=True, allow_auto_dispatch_without_manual_steps=False),
                 valid_until="2026-01-02T00:00:00Z", source_digest=sha256_anchor("fixture:bench"))
    return compiler, args, safety, bench


def _seal(bench):
    return dict(bench, capability_id="fixture:" + self_digest(bench))


def _reject(func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("invalid input accepted")


def main():
    if not __debug__:
        raise RuntimeError("verification requires assertions enabled")
    observed = set()
    counts = dict(dispatchable=0, draft_only=0, blocked=0)

    for thermal in (False, True):
        compiler, args, safety, bench = _case(thermal)
        records = compiler(**args)
        inputs = dict(args, producer_commit_sha="0" * 40)
        op = args["steps"][2]["operation"]

        def run(expected=(), card=bench, source=records, invocation=inputs, assumptions=safety, **kwargs):
            result = compile_dispatch_package(
                *source, _seal(card), compile_inputs=invocation, safety_assumptions_complete=assumptions,
                now=NOW, allow_test_fixtures=True, **kwargs)
            validate_contract(result, allow_test_fixtures=True)
            assert not result["can_auto_dispatch"] and result["requires_human_approval"]
            found = [REASON_CODES.index(row["code"]) + 1 for row in result["blocked_reasons"]]
            assert found == list(expected), (found, expected, result["blocked_reasons"])
            status = "blocked" if any(n <= 14 for n in expected) else "draft_only" if expected else "dispatchable"
            assert result["projection_status"] == status and result["projected_steps"]
            observed.update(found)
            counts[status] += 1
            return result

        direct = run()
        assert direct == run() and direct["compile_binding"]["recompile_verdict"] == "not_needed"
        _reject(load_bench_capability, _seal(bench), now=NOW)
        _reject(load_bench_capability, dict(_seal(bench), max_steps=1), now=NOW, allow_test_fixtures=True)
        _reject(load_bench_capability, _seal(dict(bench, manual_only_steps=["unknown"])),
                now=NOW, allow_test_fixtures=True)
        _reject(run, invocation={k: v for k, v in inputs.items() if k != "steps"})
        _reject(run, assumptions=dict(safety, dwell_s=7))
        run([1], assumptions={})
        run([1], source=(records[0], dict(records[1], cert_id="other"), records[2]))
        run([2], dict(bench, valid_until=NOW))
        run([3], invocation=dict(inputs, target_bench_id="other"))
        run([4], dict(bench, local_interlock_owner="none"))
        run([5], dict(bench, max_steps=2))
        omitted = deepcopy(bench)
        omitted["supported_step_types"].remove(op)
        del omitted["step_parameter_limits"][op]
        run([1, 5], omitted)
        manual = dict(bench, manual_only_steps=[op])
        run([15], manual)
        run([2, 14, 15], dict(manual, valid_until=NOW, dispatchable=False))
        pending = deepcopy(bench)
        pending["step_parameter_limits"][op].append(dict(parameter="aux", unit="s", min=rat(1), max=rat(5)))
        assert run([16], pending)["manual_parameters_required"] == ["step_02.aux"]
        run([12], dict(bench, required_postconditions=[dict(operation=op, params={})]))
        first = args["steps"][0]
        item = first["parameters"][0]
        run(card=dict(bench, required_preconditions=[
            dict(operation=first["operation"], params={item["name"]: item["lo"]})]))
        run([14], dict(bench, dispatchable=False))
        run([9], dict(bench, global_safety_limits=[]))
        run([9], invocation=dict(inputs, barrier_requirements=[
            dict(constraint_id="other", terms=[["x", 1], ["y", -1]], rhs=1)]))
        for field, value, reason in (("unit", "unmapped", 6), ("max", rat(1), 7)):
            invalid = deepcopy(bench)
            invalid["step_parameter_limits"][op][-1][field] = value
            run([1, 6] if reason == 6 else [7], invalid)

        # A successful manual change must bind the actual new compiler artifacts.
        result = run(manual_parameters_filled={"step_02.duration_s": rat(30)})
        binding = result["compile_binding"]
        replay = deepcopy(args)
        param = replay["steps"][2]["parameters"][-1]
        param.update(lo=rat(30), hi=rat(30))
        assert result["manual_parameters_completed"] and binding["recompile_verdict"] == "compiled_safe"
        for key, value in zip(("inputs", "spec", "cert", "ag_contract"), (replay, *compiler(**replay))):
            assert binding[f"recompiled_{key}_sha256"] == sha256_anchor(canonical_bytes(value))
        run([1], manual_parameters_filled={"step_02.duration_s": rat(1)})

        converted = deepcopy(bench)
        if thermal:
            converted["step_parameter_limits"]["catalyst_reduction"][0].update(unit="C", parameter="temperature_C")
            assert run(card=converted)["projected_steps"][0]["parameters"][0]["value"] == rat("176.85")
            tampered = deepcopy(records)
            tampered[0]["steps"][0]["parameters"][0].update(lo=rat(451), hi=rat(451))
            for rejected in (run([1], source=tampered),
                             run([1], card=converted, manual_parameters_filled={"step_00.temperature_C": rat(177)})):
                assert rejected["compile_binding"]["recompile_verdict"] == "rejected"
            run([1], assumptions={k: v for k, v in safety.items() if k != "reduction_temp_ceiling_K"})
        else:
            limit = converted["step_parameter_limits"][op][0]
            limit.update(parameter="current_mA", unit="mA", max=rat(500))
            assert run(card=converted)["projected_steps"][2]["parameters"][0]["value"] == rat(500)
            limit["max"] = rat(499)
            run([8], converted)
            run([8], dict(bench, global_safety_limits=bench["global_safety_limits"] + [
                dict(quantity="current_mA", unit="mA", min=rat(0), max=rat(499))]))
            channel = dict(channel_id="current", quantity="current_mA", unit="mA", sampling_hz=None,
                           range=dict(lower=rat(0), upper=rat(499)),
                           uncertainty=dict(kind="resolution", unit="mA", value=None))
            run([8], dict(bench, measurement_channels=[channel]))
            run([1, 8], dict(converted, domain_profile={}))
            sweep = deepcopy(args)
            sweep["steps"].insert(2, cell.lsv_polarization(1, 2, 1))
            extended = deepcopy(bench)
            extended["supported_step_types"].append("linear_sweep")
            extended["step_parameter_limits"]["linear_sweep"] = [
                dict(parameter="potential_mV", unit="mV", min=rat(0), max=rat(2000)),
                dict(parameter="scan_rate_V_s", unit="V/s", min=rat(0), max=rat(1))]
            result = run(card=extended, source=compiler(**sweep), invocation=dict(inputs, steps=sweep["steps"]))
            assert [p["value"] for p in result["projected_steps"][2]["parameters"][:2]] == [rat(1000), rat(2000)]

        ids = dict(feed_material_ids=["A"], **{"catalyst_material_ids" if thermal else "electrode_material_ids": ["B"]})
        contact = dict(source=compiler(**args, **ids), invocation=dict(inputs, **ids))
        allowed = dict(bench, allowed_material_ids=["A", "B"])
        missing = run([10], allowed, **contact)
        att = dict(materials=["B", "A"], pair_id="A::B", status="compatible_under_conditions",
                   source_ref="fixture:source", evidence_sha256=sha256_anchor("fixture:evidence"),
                   conditions_window=missing["operating_conditions"])
        run(card=allowed, **contact, material_compatibility_attestations=[att])
        run([10], allowed, **contact, material_compatibility_attestations=[att], falsified_pair_ids=["A::B"])
        run([11], dict(allowed, allowed_material_ids=["A"]), **contact, material_compatibility_attestations=[att])
        outside = deepcopy(att)
        outside["conditions_window"]["temperature_K"].update(lower=rat(1), upper=rat(1))
        run([10], allowed, **contact, material_compatibility_attestations=[outside])

        policy = dict(require_positive_discriminability=True, min_retention_ratio=rat("1/2"),
                      observable_scales={"q": rat(1)})

        def rows(gap):
            return [{"q": RatInterval.point(0)}, {"q": RatInterval.point(gap)}]

        for before, after, code in ((3, 2, "zero_after_projection"), (2, 3, "not_established"),
                                    (5, 3, "below_threshold"), (3, None, "not_evaluated"), (4, 3, None)):
            result = run([13] if code else [], discriminability_policy=policy,
                         candidate_envelopes_before=rows(before),
                         candidate_envelopes_after=rows(after) if after else None, measurement_epsilons={"q": 1})
            check = result["discriminability_check"]
            assert check["subcode"] == ("discriminability_" + code if code else None)
            if after == 2:
                assert (check["D_before"], check["D_after"], check["separation_retention_ratio"]) == (
                    rat(1), rat(0), rat(0))
        run([13], discriminability_policy=policy)
        candidates = dict(zip(("a", "b"), rows(3)))
        run([13], discriminability_policy=policy, candidate_envelopes_before=candidates,
            measurement_epsilons={"q": 1})
        run([13], discriminability_policy=policy, candidate_envelopes_before=candidates,
            candidate_envelopes_after=candidates, measurement_epsilons={"before": {"q": 1}})
        run([13], discriminability_policy=policy, candidate_envelopes_before=candidates,
            candidate_envelopes_after=candidates, measurement_epsilons={"before": {"q": 1}, "after": {"q": 2}})
        print(records[0]["protocol_domain"], "replay, projection, materials and discrimination passed")
    assert observed == set(range(1, 17))
    print("Dispatch:", counts, "14/14 hard blocks, 2/2 draft codes, 4/4 discrimination subcodes")


if __name__ == "__main__":
    main()
