"""Validated snapshots and conservative change detection for physical assumptions."""

from copy import deepcopy

from ..contracts import sha256_anchor, validate_contract


def bind_upstream_hypotheses(record):
    prefixes = {"chemlib_core": "Chemlib.", "formalchem_incubator": "FormalChem.",
                "control_paper_lib": "ControlPaperLib."}
    bindings = {}
    for row in record["hypotheses"]:
        name, theorem = row["hypothesis"], row["upstream_theorem"]
        if name in bindings or not theorem.startswith(prefixes[row["origin"]]):
            raise ValueError("duplicate hypothesis or inconsistent upstream namespace")
        bindings[name] = theorem
    return bindings


class AssumptionLedger:
    def __init__(self, record):
        validate_contract(record)
        if record["schema"] != "assumption_ledger@2":
            raise ValueError("expected assumption ledger")
        self._record = deepcopy(record)
        self.bindings = bind_upstream_hypotheses(record)

    @property
    def record(self):
        return deepcopy(self._record)

    @property
    def reference(self):
        return {"id": self._record["ledger_id"], "sha256": sha256_anchor(self._record)}

    def check_candidate(self, packet):
        if packet.get("system_id") != self._record["system_id"]:
            raise ValueError("cross-system candidate")
        if packet.get("assumption_ledger_ref") != self.reference:
            raise ValueError("unrecognized ledger reference")
        if {k: packet.get(k) for k in ("candidate_id", "candidate_revision")} not in self._record["candidates"]:
            raise ValueError("unknown candidate revision")


def diff_assumptions_anti_weakening(before, after):
    """Flag all substantive changes for review, including incomparable windows."""
    left, right = before.record, after.record
    return sorted(k for k in left.keys() | right.keys() if k != "ledger_id" and left.get(k) != right.get(k))
