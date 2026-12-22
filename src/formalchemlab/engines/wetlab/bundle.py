"""Structural intake and caller-owned replay state for wet-lab returns."""

from datetime import datetime, timezone

from formalchemlab.contracts import canonical_bytes, sha256_anchor, validate_contract


def _stage(bundle, verified_at, seen_events, seen_nonces, allow_test_fixtures):
    if not isinstance(bundle, dict) or bundle.get("schema") != "wetlab_return_bundle@1":
        raise ValueError("expected wetlab_return_bundle@1")
    if verified_at is None:
        verified_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    # The contract binds the raw manifest, signature fields, QC exclusions,
    # blank evidence, replicate structure, key components and uncertainty.
    fixture = str(bundle.get("bundle_id")).startswith("fixture:")
    validate_contract(bundle, verified_at=verified_at,
                      allow_test_fixtures=fixture and allow_test_fixtures is True)
    if fixture and not bundle["bench_id"].startswith("fixture:"):
        raise ValueError("fixture_bench_required")

    nonce = bundle["bundle_nonce"]
    if seen_nonces is not None and nonce in seen_nonces:
        raise ValueError("bundle_nonce_replay")
    fresh, duplicates = {}, []
    for row in bundle["records"]:
        event = row["lineage"]["test_event_id"]
        digest = sha256_anchor(canonical_bytes(row))
        if seen_events is not None and event in seen_events:
            if seen_events[event] != digest:
                raise ValueError(f"test_event_id_conflict_quarantined: {event}")
            duplicates.append(event)
        else:
            fresh[event] = digest
    return dict(bundle_id=bundle["bundle_id"], bundle_sha256=sha256_anchor(canonical_bytes(bundle)),
                verified_at=verified_at, bundle_nonce=nonce, new_event_digests=fresh,
                duplicate_test_event_ids=duplicates)


def _register(report, seen_events, seen_nonces):
    if seen_events is not None:
        seen_events.update(report["new_event_digests"])
    if seen_nonces is not None:
        seen_nonces.add(report["bundle_nonce"])


def validate_wetlab_return_bundle(bundle, *, verified_at=None, seen_events=None,
                                  seen_nonces=None, allow_test_fixtures=False):
    """Validate and register a bundle, returning new digests and duplicate IDs.

    Reuse a dict of event digests and a set of nonces across calls for replay
    protection. Callers serialize access and persist these stores. Omit them
    for a stateless check before ingestion, which performs its own validation.
    """
    report = _stage(bundle, verified_at, seen_events, seen_nonces, allow_test_fixtures)
    _register(report, seen_events, seen_nonces)
    return report
