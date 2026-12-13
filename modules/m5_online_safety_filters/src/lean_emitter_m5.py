"""Lake builds and kernel dependency audits for Module 5."""

import os
import re
import subprocess
from pathlib import Path
from time import perf_counter

TARGETS = ("SafetyFilterFoundations", "GeneratedFilterCertA", "GeneratedFilterCertB", "GeneratedFilterCertC")
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def lean_env() -> dict[str, str]:
    env = os.environ.copy()
    elan = Path.home() / ".elan" / "bin"
    if elan.is_dir():
        env["PATH"] = os.pathsep.join([str(elan), env.get("PATH", "")])
    return env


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
    """Named sections, unlike namespaces, do not qualify theorem names."""
    declaration = re.compile(
        r"^[ \t]*(namespace|section|end|(?:public[ \t]+)?(?:theorem|lemma))[ \t]+([\w'.]+)", re.M)
    result = {}
    for module in TARGETS:
        source = (Path(lean_dir) / f"{module}.lean").read_text(encoding="utf-8")
        scopes, names = [], []
        for kind, name in declaration.findall(source):
            if kind in ("namespace", "section"):
                scopes.append((kind, name))
            elif kind == "end":
                if not scopes or scopes.pop()[1] != name:
                    raise ValueError(f"Unmatched scope end in {module}: {name}")
            else:
                namespace = [part for scope, part in scopes if scope == "namespace"]
                names.append(".".join([*namespace, name]))
        if scopes or not names:
            raise ValueError(f"Unclosed scope or missing theorems in {module}")
        result[module] = names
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
    if set(modules_theorems) != set(TARGETS) or not all(modules_theorems.values()):
        raise ValueError("Incomplete module inventory")
    names = [name for module in TARGETS for name in modules_theorems[module]]
    if not names or len(set(names)) != len(names):
        raise ValueError("Missing or duplicate theorem names")
    commands = ["module", *(f"import {module}" for module in TARGETS)]
    commands.append('#guard Lean.versionString = "4.36.0"')
    commands.extend(f"#print axioms {name}" for name in names)
    start = perf_counter()
    proc = subprocess.run(["lake", "env", "lean", "--stdin"], cwd=lean_dir, env=lean_env(),
                          text=True, capture_output=True, input="\n".join(commands) + "\n")
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr)
    pattern = re.compile(r"^'([\w'.]+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])$", re.M)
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
