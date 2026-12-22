"""Expand passed objectives and bind every observation to a public receipt."""

from copy import deepcopy

from formalchemlab.contracts import observation_id, self_digest, sha256_anchor, validate_contract
from formalchemlab.contracts.compatibility import to_v2_provenance
from formalchemlab.core import canonical_rat, obj_to_rat

from .bundle import _register, _stage


def _conditions(row):
    numeric, tokens = {}, {}
    for key, condition in row["conditions"].items():
        value = condition["value"]
        if isinstance(value, dict):
            if condition["unit"] is None:
                raise ValueError("missing_numeric_condition_unit")
            numeric[key] = dict(lower=value, upper=value, unit=condition["unit"])
        elif value is not None:
            tokens[key] = value
    return numeric, tokens


def _observation(bundle, row, objective, numeric, dataset_license):
    event = row["lineage"]["test_event_id"]
    oid = observation_id(event, objective["channel_id"], objective["quantity"])
    value, radius = map(obj_to_rat, (objective["value"], objective["sigma"]))
    kind, factor = objective["bound_interpretation"], objective["coverage_factor"]
    # An expanded uncertainty already includes its stated coverage factor.
    if kind == "standard_uncertainty":
        radius *= obj_to_rat(factor)
    observation = dict(
        schema="experiment_observation@2", system_id=bundle["system_id"],
        provenance_tier=to_v2_provenance(bundle["provenance_tier"]), source=bundle["source"],
        observation_id=oid, quantity=objective["quantity"], unit=objective["unit"],
        operating_conditions=numeric, value_lower=canonical_rat(value - radius),
        value_upper=canonical_rat(value + radius), bound_interpretation=kind,
        coverage_factor=factor, uncertainty_type="reported_error_bar",
        dataset_doi="internal:wetlab/" + bundle["bundle_id"], dataset_license=dataset_license,
        data_sha256=row["data_sha256"], evidence_strength=row["evidence_strength"],
        anomaly_preserved=row["anomaly"]["anomaly_preserved"],
    )
    validate_contract(observation)
    return deepcopy(observation)


def ingest_wetlab_return_bundle(bundle, *, dataset_license, verified_at=None,
                                 private_custody_receipt_ref=None, seen_events=None,
                                 seen_nonces=None, allow_test_fixtures=False):
    """Return observations and receipt. Register replay state only on success.

    A custody reference is an opaque public identifier supplied by the private
    custodian. This engine cannot verify signatures or inspect private files.
    """
    report = _stage(bundle, verified_at, seen_events, seen_nonces, allow_test_fixtures)
    if not isinstance(dataset_license, str) or not dataset_license.strip():
        raise ValueError("missing_dataset_license")
    fixture = bundle["bundle_id"].startswith("fixture:")
    if not fixture and dataset_license.startswith("fixture:"):
        raise ValueError("test fixture rejected")
    receipt = dict(
        schema="wetlab_intake_receipt@1", producer_commit_sha=bundle["producer_commit_sha"],
        builder_version="wetlab/1", system_id=bundle["system_id"], bundle_id=bundle["bundle_id"],
        bundle_sha256=report["bundle_sha256"], verified_at=report["verified_at"],
        attested_at=bundle["attestation"]["attested_at"],
        verification_scope="structural_and_digest_only_private_custody_required",
        custody_gate_status="structural_only_pending_custody", accepted_observation_ids=[],
        observation_digests={}, observation_metadata={}, quarantined_test_event_ids=[],
        rejected_records=[], anomaly_manifest=deepcopy(bundle["anomaly_manifest"]),
    )
    if private_custody_receipt_ref is not None:
        receipt.update(private_custody_receipt_ref=private_custody_receipt_ref,
                       custody_gate_status="private_custody_attested")

    observations = []
    for row in bundle["records"]:
        event = row["lineage"]["test_event_id"]
        if event not in report["new_event_digests"]:
            skipped = dict(test_event_id=event, reason_code="duplicate_test_event_id")
            receipt["rejected_records"].append(skipped)
            receipt["anomaly_manifest"].append(dict(skipped, excluded=True))
        elif row["qc_status"] == "quarantined":
            receipt["quarantined_test_event_ids"].append(event)
        elif row["qc_status"] == "failed":
            receipt["rejected_records"].append(dict(test_event_id=event, reason_code=row["failure_code"]))
        else:
            numeric, tokens = _conditions(row)
            for objective in row["measured_objectives"]:
                obs = _observation(bundle, row, objective, numeric, dataset_license)
                oid = obs["observation_id"]
                observations.append(obs)
                receipt["accepted_observation_ids"].append(oid)
                receipt["observation_digests"][oid] = sha256_anchor(obs)
                receipt["observation_metadata"][oid] = deepcopy(dict(
                    lineage=row["lineage"], order_binding=row.get("order_binding"),
                    blank_control=row["blank_control"], replicate_group=row["replicate_group"],
                    anomaly=row["anomaly"], condition_tokens=tokens,
                    channel_id=objective["channel_id"], quantity=objective["quantity"],
                ))

    receipt["receipt_id"] = ("fixture:" if fixture else "") + self_digest(receipt)
    validate_contract(receipt, allow_test_fixtures=fixture)
    _register(report, seen_events, seen_nonces)
    return dict(observations=observations, receipt=receipt)
