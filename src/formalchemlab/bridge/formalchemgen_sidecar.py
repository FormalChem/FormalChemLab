"""JSON interchange only. No dependency on the candidate generator."""

import json

from ..assumptions import AssumptionLedger
from ..contracts import sha256_anchor, validate_contract


def read_assumption_ledger(payload):
    return AssumptionLedger(json.loads(payload))


def emit_assumption_ledger(ledger):
    return json.dumps(ledger.record, sort_keys=True, allow_nan=False)


def _check(packet, ledger, linked):
    ledger.check_candidate(packet)
    events = {}
    for record in linked:
        validate_contract(record, system_id=packet["system_id"])
        if record["schema"] not in ("experiment_observation@2", "discrepancy_cert@2", "fallback_event@2"):
            raise ValueError("unexpected evidence type")
        if record["schema"] == "fallback_event@2":
            events[record["event_id"]] = sha256_anchor(record)
    for event in packet.get("runtime_breach_events", []):
        if event["system_id"] != packet["system_id"] or events.get(event["event_id"]) != event["sha256"]:
            raise ValueError("unresolved runtime breach")


def read_candidate_mechanisms(payload, ledger, linked=()):
    packet = json.loads(payload)
    _check(packet, ledger, linked)
    if not isinstance(packet.get("mechanisms"), list) or not packet["mechanisms"]:
        raise ValueError("missing candidate mechanisms")
    return packet["mechanisms"]


def read_discovery_feedback(payload, ledger, linked=()):
    packet = json.loads(payload)
    validate_contract(packet)
    if packet["schema"] != "discovery_feedback@2":
        raise ValueError("expected discovery feedback")
    _check(packet, ledger, linked)
    return packet


def emit_discovery_feedback(packet, ledger, linked=()):
    payload = json.dumps(packet, sort_keys=True, allow_nan=False)
    read_discovery_feedback(payload, ledger, linked)
    return payload
