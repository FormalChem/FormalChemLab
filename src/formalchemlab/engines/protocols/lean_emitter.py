"""Protocol Lean build and audit helpers."""

from functools import partial

import formalchemlab.engines._lean as _lean
from formalchemlab.engines._lean import ALLOWED_AXIOMS, format_axioms_audit_txt, lean_env

TARGETS = ("ProtocolFoundations", "GeneratedProtoCertA", "GeneratedProtoCertB", "GeneratedProtoCertC")
public_theorems = partial(_lean.public_theorems, targets=TARGETS)
scan_forbidden_lean_tokens = partial(_lean.scan_forbidden_lean_tokens, targets=TARGETS)
collect_module_axioms = partial(_lean.collect_module_axioms, targets=TARGETS)


def run_lake_build(lean_dir, targets=TARGETS):
    return _lean.run_lake_build(lean_dir, targets)
