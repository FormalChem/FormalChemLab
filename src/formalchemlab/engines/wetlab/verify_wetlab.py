"""Deterministic public fixture checks. No measurements or signatures."""

from copy import deepcopy
from importlib.resources import files
from pathlib import Path

from formalchemlab.contracts import self_digest, sha256_anchor, strict_loads, validate_contract
from formalchemlab.core import RatInterval, canonical_rat as rat

from .bundle import validate_wetlab_return_bundle
from .falsify import falsify_wetlab_observations, rank_wetlab_designs
from .observation_builder import ingest_wetlab_return_bundle


NOW = "2026-01-01T00:00:00Z"
OPTIONS = dict(verified_at=NOW, allow_test_fixtures=True, dataset_license="fixture:only")
OID = "event1::c1::time"
REFS = ["fixture:A", "fixture:B", "fixture:C", "fixture:D"]


def _reject(reason, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except ValueError as exc:
        assert reason in str(exc), exc
    else:
        raise AssertionError("expected rejection " + reason)


def _seal(bundle):
    bundle["bundle_id"] = "fixture:" + self_digest(bundle)
    return bundle


def _bundle(kind="hard_bound", value=3, sigma=1):
    root = files("formalchemlab").joinpath("schemas")
    if not root.is_dir():
        root = Path(__file__).resolve().parents[4] / "schemas"
    bundle = strict_loads(root.joinpath("v3/fixtures.json").read_bytes())["wetlab_return_bundle@1"]
    row, = bundle["records"]
    objective, = row["measured_objectives"]
    objective.update(value=rat(value), sigma=rat(sigma), bound_interpretation=kind,
                     coverage_factor=None if kind == "hard_bound" else rat(2))
    blank = dict(bundle["raw_artifacts"][0], role="blank", artifact_id="fixture:blank",
                 logical_name="blank.dat", sha256=sha256_anchor(b"fixture:blank"))
    bundle["raw_artifacts"].append(blank)
    bundle["attestation"]["raw_file_count"] = 2
    bundle["attestation"]["raw_files_sha256"]["blank.dat"] = blank["sha256"]
    row["blank_control"].update(blank_verified=True, blank_ids=[blank["artifact_id"]],
                                blank_artifact_sha256=[blank["sha256"]])
    row["conditions"]["temperature_K"] = dict(param_state="given", value=rat(300), unit="K")
    row["replicate_group"]["count"] = 2
    row["evidence_strength"] = "replicate_measured"
    other = deepcopy(row)
    other["lineage"]["test_event_id"] = "event2"
    other["replicate_group"]["index"] = 2
    bundle["records"].append(other)
    for status in ("quarantined", "failed"):
        excluded = deepcopy(row)
        excluded.update(qc_status=status, failure_code="fixture:excluded")
        excluded["lineage"]["test_event_id"] = status
        excluded["measured_objectives"][0].update(value=rat(100), bound_interpretation="hard_bound",
                                                  coverage_factor=None)
        bundle["records"].append(excluded)
        bundle["anomaly_manifest"].append(dict(test_event_id=status, excluded=True,
                                               reason_code="fixture:excluded"))
    return _seal(bundle)


def _design(values, temp):
    return dict(conditions={"temperature_K": dict(lower=rat(temp), upper=rat(temp), unit="K")},
                errors={"time": 1}, envelopes={
                    ref: {"time": RatInterval.point(value)} for ref, value in zip(REFS, values, strict=True)
                })


def _evaluate(intake, *, delta=0, **changes):
    candidate = dict(candidate_id="fixture:candidate", candidate_revision="fixture:revision")
    mechanisms = [
        dict(mechanism_ref_id=ref, source_type="standalone_literature", graph_sha256=None,
             spec_sha256=None, equation_sha256=sha256_anchor(ref), family="elementary_kinetics",
             name=ref, module_prefix=None, required_theorems=["fixture:forward"],
             sibling_repo_ref="fixture:only", screen_status="unknown", cert_status="not_run")
        for ref in REFS
    ]
    ledger = dict(schema="assumption_ledger@2", ledger_id="fixture:ledger", system_id="fixture:system",
                  provenance_tier="simulated_benchmark", candidates=[candidate], mechanisms=mechanisms,
                  parameters=[], hypotheses=[], operating_windows=[
                      dict(channel="temperature_K", lo=rat(290), hi=rat(310), unit="K")],
                  delta_bound=dict(value=rat(delta), delta_space="linear", unit="s",
                                   delta_semantics="observable_residual"))
    options = dict(
        **candidate, ledger=ledger, group_id="fixture:group", channel_id="c1", quantity="time",
        condition_tokens={"mode": "manual"}, allow_unattested_fixture_simulation=True,
        models={ref: dict(prediction=RatInterval(0, 1) if ref == REFS[0] else RatInterval(2, 4),
                          upstream_theorem="fixture:forward") for ref in REFS},
        designs=[_design([0, 0, 2, 4], 300), _design([20, 0, 2, 4], 305)],
        observable_scales={"time": 2}, collision_witness=dict(
            upstream_theorem="fixture:collision", recommended_oed_observable="fixture:alternative"),
    )
    return falsify_wetlab_observations(**intake, **(options | changes))


def _replay():
    bundle = _bundle()
    events, nonces = {}, set()
    opts = dict(OPTIONS, seen_events=events, seen_nonces=nonces)
    _reject("test fixture rejected", validate_wetlab_return_bundle, bundle)
    _reject("attestation after verification", validate_wetlab_return_bundle, bundle,
            verified_at="2025-12-31T23:59:59Z", allow_test_fixtures=True)
    _reject("private_custody_receipt_ref", ingest_wetlab_return_bundle, bundle,
            private_custody_receipt_ref=" ", **opts)
    assert not events and not nonces
    intake = ingest_wetlab_return_bundle(bundle, private_custody_receipt_ref="fixture:custody", **opts)
    assert intake["receipt"]["custody_gate_status"] == "private_custody_attested"
    assert len(events) == 4 and nonces == {bundle["bundle_nonce"]}
    _reject("bundle_nonce_replay", ingest_wetlab_return_bundle, bundle, **opts)
    duplicate = _seal(dict(bundle, bundle_nonce="fixture:second"))
    skipped = ingest_wetlab_return_bundle(duplicate, **opts)
    assert not skipped["observations"]
    assert {r["test_event_id"] for r in skipped["receipt"]["rejected_records"]} == events.keys()
    conflict = _seal(dict(_bundle(value=4), bundle_nonce="fixture:third"))
    _reject("test_event_id_conflict_quarantined", ingest_wetlab_return_bundle, conflict, **opts)
    assert len(nonces) == 2 and len(events) == 4
    print("Intake passed: fixture isolation, timestamps, nonce replay, idempotence, conflict quarantine")


def _gates():
    bundle = _bundle()
    intake = ingest_wetlab_return_bundle(bundle, **OPTIONS)
    receipt = intake["receipt"]
    assert receipt["custody_gate_status"] == "structural_only_pending_custody"
    assert receipt["quarantined_test_event_ids"] == ["quarantined"]
    assert receipt["rejected_records"] == [dict(test_event_id="failed", reason_code="fixture:excluded")]
    assert receipt["accepted_observation_ids"] == [OID, "event2::c1::time"]
    meta = receipt["observation_metadata"][OID]
    assert meta["condition_tokens"] == {"mode": "manual"}
    for field in ("order_binding", "lineage", "blank_control", "replicate_group", "anomaly"):
        assert meta[field] == bundle["records"][0][field]
    _reject("private_custody_required", _evaluate, intake, allow_unattested_fixture_simulation=False)
    _reject("condition_tokens_mismatch", _evaluate, intake, condition_tokens={})
    _reject("insufficient_replicates", _evaluate, intake, min_replicates=3)
    intake["observations"][0]["value_lower"] = rat(0)
    _reject("observation_digest_mismatch", _evaluate, intake)
    bundle["records"][0]["blank_control"]["blank_verified"] = False
    _reject("verified_blank_required", _evaluate, ingest_wetlab_return_bundle(_seal(bundle), **OPTIONS))
    missing = _bundle()
    missing["records"].pop(1)
    _reject("insufficient_replicates", _evaluate, ingest_wetlab_return_bundle(_seal(missing), **OPTIONS))
    channels = _bundle()
    objectives = channels["records"][0]["measured_objectives"]
    objectives.append(dict(objectives[0], channel_id="c2"))
    multiple = ingest_wetlab_return_bundle(_seal(channels), **OPTIONS)
    assert set(multiple["receipt"]["accepted_observation_ids"]) == {OID, "event1::c2::time", "event2::c1::time"}
    objectives[1]["channel_id"] = "c:2"
    _reject("channel_id", ingest_wetlab_return_bundle, _seal(channels), **OPTIONS)
    print("Gates passed: custody, QC exclusions, observation binding, blanks, distinct replicates")


def _grades():
    for kind, value, sigma, verdict in (
        ("standard_uncertainty", 3, "1/2", "inconsistent_at_coverage"),
        ("expanded_uncertainty", 3, 1, "inconsistent_at_coverage"),
        ("hard_bound", 3, 1, "falsified_hard_bound"),
        ("hard_bound", "3/2", "1/2", "consistent"),
    ):
        intake = ingest_wetlab_return_bundle(_bundle(kind, value, sigma), **OPTIONS)
        hard = verdict == "falsified_hard_bound"
        claim = dict(mechanism_ref_id=REFS[0], materials=["B", "A"], conditions={"temperature_K": rat(300)})
        result = _evaluate(intake, incompatibility_claims=[claim] if hard else [])
        feedback, oed = result["discovery_feedback"], result["falsification_oed"]
        for record in [*intake["observations"], *result["discrepancy_certs"], feedback, oed]:
            validate_contract(record)
            assert record["provenance_tier"] == "wet_lab"
        obs = intake["observations"][0]
        bounds = (obs["value_lower"], obs["value_upper"])
        assert bounds == ((rat(2), rat(4)) if value == 3 else (rat(1), rat(2)))
        assert obs["dataset_doi"] == "internal:wetlab/" + intake["receipt"]["bundle_id"]
        assert result["discrepancy_certs"][0]["empirical_verdict"] == verdict
        assert result["residuals"][0]["envelope_gap"] == rat(1 if value == 3 else 0)
        expected = REFS[:1] if hard else []
        assert result["falsified_ref_ids"] == oed["verdict"]["falsified_ref_ids"] == expected
        assert [m["mechanism_class"] for m in feedback["falsified_mechanisms"]] == expected
        assert result["inconsistent_at_coverage"] == (REFS[:1] if kind != "hard_bound" else [])
        anchor = "internal:wetlab-receipt/" + intake["receipt"]["receipt_id"]
        assert feedback["evidence_ref"]["doi"] == anchor
        if hard:
            assert feedback["incompatibility_evidence"][0]["evidence_ref"]["doi"] == anchor
            assert not _evaluate(intake, delta=1)["falsified_ref_ids"]
            other = dict(claim, conditions={"temperature_K": rat(310)})
            _reject("pair_condition_mismatch", _evaluate, intake, incompatibility_claims=[other])
        else:
            _reject("hard_refutation_required", _evaluate, intake, incompatibility_claims=[claim])
        ranking = result["design_ranking"]
        assert ranking["scores"] == [rat(0), rat(0)]
        assert ranking["indistinguishable_groups"] == [REFS[1:]]
        assert [REFS[1], REFS[3]] in ranking["separable_pairs"]
        assert feedback["non_identifiability_witnesses"][0]["upstream_theorem"] == "fixture:collision"
        print(kind, "[2,4]" if value == 3 else "[1,2]", "vs [0,1]:", verdict, "falsified", expected)

    design = _design([0, 5, 12, 20], 300)
    ranking = rank_wetlab_designs(REFS, [design], {"time": 2}, design["conditions"])
    assert ranking["scores"] == [rat("3/2")] and not ranking["indistinguishable_groups"]
    print("OED passed: exact margins, pairwise graph, structured witnesses, validated @2 outputs")


def main():
    if not __debug__:
        raise RuntimeError("verification requires assertions enabled")
    _replay()
    _gates()
    _grades()


if __name__ == "__main__":
    main()
