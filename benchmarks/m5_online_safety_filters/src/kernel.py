"""Check generated certificates against the shared Lean project."""

import re
import subprocess
from pathlib import Path

from formalchemlab.engines.monitoring import ALLOWED_AXIOMS, lean_env

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT.parents[1] / "lean"
OUTPUTS = ROOT / "outputs"
FOUNDATION = "FormalChemLab.Monitoring.SafetyFilterFoundations"


def check(path):
    return subprocess.run(["lake", "env", "lean", str(path)], cwd=LEAN, env=lean_env(),
                          text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def audit(path, names):
    result = check(path)
    if result.returncode:
        raise RuntimeError(result.stdout)
    records = re.findall(r"^'([\w'.]+)' depends on axioms:\s*\[([^\]]*)\]$", result.stdout, re.M)
    groups = {name: [item.strip() for item in deps.split(",")] for name, deps in records}
    if len(records) != len(groups) or set(groups) != set(names) or any(
            set(group) != ALLOWED_AXIOMS for group in groups.values()):
        raise ValueError("Unexpected kernel dependencies: " + result.stdout)
    path.with_suffix(".stdout").write_text(result.stdout)
    return groups
