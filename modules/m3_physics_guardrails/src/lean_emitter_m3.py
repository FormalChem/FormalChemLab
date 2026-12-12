"""Exact Lean literals, Lake builds and kernel dependency audits for Module 3."""

import os
import re
import subprocess
from pathlib import Path
from time import perf_counter

from .rational_linalg import to_rat

TARGETS = ("GuardrailFoundations", "GeneratedGuardCertA", "GeneratedGuardCertB", "GeneratedGuardCertC")
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def lean_env() -> dict[str, str]:
    env = os.environ.copy()
    elan = Path.home() / ".elan" / "bin"
    if elan.is_dir():
        env["PATH"] = os.pathsep.join([str(elan), env.get("PATH", "")])
    return env


def rat_to_lean(q) -> str:
    """Parenthesize signed and fractional terms for use as arguments."""
    q = to_rat(q)
    return str(q) if q.denominator == 1 and q >= 0 else f"({q})"


def vec_to_lean(vals) -> str:
    return "![" + ", ".join(map(rat_to_lean, vals)) + "]"


def run_lake_build(lean_dir, targets=TARGETS) -> dict:
    start = perf_counter()
    proc = subprocess.run(["lake", "build", *targets], cwd=lean_dir, env=lean_env(),
                          text=True, capture_output=True)
    return {
        "targets": list(targets), "exit_code": proc.returncode,
        "elapsed_sec": round(perf_counter() - start, 3),
        "stdout_tail": proc.stdout.splitlines()[-10:], "stderr_tail": proc.stderr.splitlines()[-10:],
    }


def public_theorems(lean_dir) -> dict[str, list[str]]:
    """Each M3 file has one namespace in a public section. Skip private helpers."""
    result = {}
    for module in TARGETS:
        source = (Path(lean_dir) / f"{module}.lean").read_text(encoding="utf-8")
        namespace, = re.findall(r"^namespace\s+([\w.]+)", source, re.M)
        names = re.findall(r"^[ \t]*(?:public )?(?:theorem|lemma)\s+([\w'.]+)", source, re.M)
        result[module] = [f"{namespace}.{name}" for name in names]
    return result


def scan_forbidden_lean_tokens(lean_dir) -> dict[str, int]:
    counts = dict.fromkeys(("sorry", "axiom", "native_decide", "sorryAx", "Lean.ofReduceBool"), 0)
    for module in TARGETS:
        source = (Path(lean_dir) / f"{module}.lean").read_text(encoding="utf-8")
        for token in counts:
            counts[token] += len(re.findall(rf"\b{re.escape(token)}\b", source))
    if any(counts.values()):
        raise ValueError(f"Forbidden Lean tokens: {counts}")
    return counts


def collect_module_axioms(lean_dir, modules_theorems) -> dict:
    """Check one independent Lean response per qualified theorem, retaining stdout."""
    names = [name for group in modules_theorems.values() for name in group]
    if not names or len(set(names)) != len(names):
        raise ValueError("Missing or duplicate theorem names")
    commands = ["module", *(f"import {module}" for module in modules_theorems)]
    commands.append('#guard Lean.versionString = "4.36.0"')
    commands.extend(f"#print axioms {name}" for name in names)
    start = perf_counter()
    proc = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=lean_dir, env=lean_env(),
                          text=True, capture_output=True, input="\n".join(commands) + "\n")
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr)
    pattern = re.compile(r"'([^']+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])")
    records = pattern.findall(proc.stdout)
    if [name for name, _ in records] != names:
        raise RuntimeError(f"Incomplete or unexpected Lean axiom output:\n{proc.stdout}")
    axioms = {}
    for name, raw in records:
        deps = [item.strip() for item in raw.split(",") if item.strip()]
        if set(deps) - ALLOWED_AXIOMS:
            raise ValueError(f"Unexpected axioms for {name}: {deps}")
        axioms[name] = deps
    return {
        "exit_code": proc.returncode, "elapsed_sec": round(perf_counter() - start, 3),
        "theorem_counts": {key: len(group) for key, group in modules_theorems.items()},
        "total_theorems": len(axioms), "axioms": axioms, "stdout": proc.stdout,
    }


def format_axioms_audit_txt(audit_data) -> str:
    """Preserve Lean's exact line breaks, including wrapped dependency lists."""
    return audit_data["stdout"]
