"""Check case-specific theorems in the repository's Lean project."""

import re
import subprocess
from pathlib import Path

from formalchemlab.engines._lean import lean_env
from formalchemlab.engines.uncertainty import write_case_certificate

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1] / "lean"
AXIOMS = ["propext", "Classical.choice", "Quot.sound"]


def run(path):
    return subprocess.run(["lake", "env", "lean", str(path)], cwd=PROJECT, env=lean_env(),
                          capture_output=True, text=True)


def check(path, source, target, names):
    if re.search(r"\b(sorry|native_decide|admit|axiom)\b", source):
        raise ValueError("Unexpected proof bypass")
    version = run("--version")
    if version.returncode or "version 4.36.0," not in version.stdout:
        raise RuntimeError(version.stdout + version.stderr)
    path.parent.mkdir(exist_ok=True)
    source = write_case_certificate(path, source)
    result = run(path)
    expected = [f"'FormalChemLab.M1.Target{target}.{name}' depends on axioms: "
                f"[{', '.join(AXIOMS)}]" for name in names]
    if not expected or result.returncode or result.stdout.splitlines() != expected:
        raise RuntimeError("Unexpected axiom audit: " + result.stdout + result.stderr)
    report = ROOT / "reports" / f"target_{target.lower()}_axioms.txt"
    report.parent.mkdir(exist_ok=True)
    report.write_text(result.stdout, encoding="utf-8")
    return source, result
