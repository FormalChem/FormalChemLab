"""Validate a ledger and a feedback example in an independent bridge process."""

import json
import sys
from collections import Counter

from .chemlib_catalog import CATALOG_SHA256, ChemlibCatalog
from .formalchemgen_sidecar import (emit_assumption_ledger, emit_discovery_feedback,
    read_assumption_ledger, read_candidate_mechanisms, read_discovery_feedback)
from .lean_verifier import verify_instance_in_lean


def main():
    catalog = ChemlibCatalog()
    data = json.load(sys.stdin)
    ledger = read_assumption_ledger(json.dumps(data["ledger"]))
    assert json.loads(emit_assumption_ledger(ledger)) == data["ledger"]
    packet = data["feedback"]
    packet["assumption_ledger_ref"] = ledger.reference
    mechanism, = packet["falsified_mechanisms"]
    if (mechanism["mechanism_class"] != "singleStepBVForward" or
            mechanism["upstream_theorem"] != "Chemlib.Electrochemistry.TafelIdentifiability."
            "EvidenceBounds.falsify_singleStepBVForward_of_alpha_ge_one"):
        raise ValueError("unsupported bracket theorem")
    proof = verify_instance_in_lean(*data["bracket"], lean_dir=data.get("lean_dir"))
    expected = "verified" if data.get("lean_dir") else "not_run"
    if proof.pop("lean_status") != expected:
        raise ValueError("unexpected kernel result")
    packet["falsified_mechanisms"][0].update(lean_status=expected, proof_instance_ref=proof)
    assert read_discovery_feedback(emit_discovery_feedback(packet, ledger), ledger) == packet
    candidate = {k: packet[k] for k in ("system_id", "candidate_id", "candidate_revision", "assumption_ledger_ref")}
    candidate["mechanisms"] = [packet["falsified_mechanisms"][0]["mechanism_class"]]
    assert read_candidate_mechanisms(json.dumps(candidate), ledger) == candidate["mechanisms"]
    rejected = 0
    for key in ("system_id", "candidate_revision"):
        for reader, obj in ((read_discovery_feedback, packet), (read_candidate_mechanisms, candidate)):
            try:
                reader(json.dumps({**obj, key: "unknown"}), ledger)
            except ValueError:
                rejected += 1
            else:
                raise AssertionError(f"accepted unknown {key}")
    for reader, obj in ((read_discovery_feedback, packet), (read_candidate_mechanisms, candidate)):
        try:
            reader(json.dumps(obj), ledger, [data["cross_system_event"]])
        except ValueError:
            rejected += 1
        else:
            raise AssertionError("accepted cross-system evidence")
    print(json.dumps(dict(feedback=packet, catalog=CATALOG_SHA256, entries=len(catalog.modules),
                          split=Counter(v["repo"] for v in catalog.references.values()), rejected=rejected)))


if __name__ == "__main__":
    main()
