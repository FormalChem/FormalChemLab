"""Check generated case witnesses in the repository Lake environment."""

import re
import subprocess
from pathlib import Path

from formalchemlab.engines._lean import lean_env
from formalchemlab.engines.uncertainty import write_case_certificate

REPO_ROOT = Path(__file__).resolve().parents[3]
LEAN_DIR = REPO_ROOT / "lean"


def lake(argument):
    return subprocess.run(["lake", "env", "lean", str(argument)], cwd=LEAN_DIR,
                          env=lean_env(), text=True, capture_output=True)


def verify_certificate(path, source, audit, count):
    if re.search(r"\b(sorry|native_decide)\b", source):
        raise ValueError("Unsupported proof token")
    source = write_case_certificate(path, source)
    result = lake(path)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    lines = [line for line in result.stdout.splitlines() if "depends on axioms:" in line]
    if (len(lines) != count or source.count("#print axioms") != count or
            any(not line.endswith("depends on axioms: [propext, Classical.choice, Quot.sound]")
                for line in lines)):
        raise ValueError(result.stdout + result.stderr)
    audit.parent.mkdir(exist_ok=True)
    audit.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines
