"""Kernel verification of rational transfer-coefficient brackets."""

import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from ..contracts.provenance import sha256_anchor
from ..core import parse_rat


def instance_source(lo, hi):
    lo, hi = map(parse_rat, (lo, hi))
    name = "FormalChemLab.Instance.bracket_" + sha256_anchor([str(lo), str(hi)])
    source = f"""import FormalChemLab.Bridge.ChemlibElectrochemBridge
open FormalChemLab.Bridge
open Chemlib.Electrochemistry Chemlib.Electrochemistry.TafelIdentifiability
open Chemlib.Electrochemistry.TafelIdentifiability.Foundations
private def bracket : AlphaBracket :=
  {{ lo := ({lo.numerator} : Rat) / {lo.denominator},
     hi := ({hi.numerator} : Rat) / {hi.denominator},
     h_valid := by decide +kernel }}
theorem {name} {{j : Real -> Real}} {{f eta : Real}}
    (hf : 0 < f) (hc : bracket.contains (apparentAlpha f j eta)) :
    forall k0 beta : Real, 0 < k0 -> 0 < beta -> beta < 1 ->
      apparentAlpha f j eta ≠ apparentAlpha f (bvForward k0 beta f) eta :=
  FormalChemLab.Bridge.rat_bracket_falsifies_singleStepBVForward bracket (by decide +kernel) hf hc
#print axioms {name}
"""
    return name, source


def verify_instance_in_lean(lo, hi, *, lean_dir=None):
    result = dict(lean_status="not_run", proof_decl_ref=None, lean_file_sha256=None)
    name, source = instance_source(lo, hi)
    if lean_dir is None:
        return result
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "Instance.lean"
        path.write_text(source, encoding="utf-8")
        try:
            run = subprocess.run(["lake", "env", "lean", str(path)], cwd=lean_dir,
                                 capture_output=True, text=True)
        except OSError:
            return {**result, "lean_status": "failed"}
        audit = re.search(re.escape(name) + r"' depends on axioms: \[([^\]]*)\]", run.stdout)
        if (run.returncode or not audit or
                set(audit[1].replace(",", " ").split()) - {"propext", "Classical.choice", "Quot.sound"}):
            return {**result, "lean_status": "failed"}
        return dict(lean_status="verified", proof_decl_ref=name, lean_file_sha256=sha256_anchor(path))
