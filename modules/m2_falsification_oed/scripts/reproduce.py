"""Single-command end-to-end reproduction script for FormalChemLab Module 2.

Runs Case 2A (ODHE catalysis), Case 2B (dual-track electrochemistry), and
Case 2C (BFF83 sequential OED comparator), consolidates fault-injection and
Lean axiom audit artifacts, builds all Lean 4 v4.36.0 targets (unless
--skip-lean is passed), and writes reports/m2_summary.json.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parent.parent
LEAN_DIR = MODULE_ROOT / "lean"
REPORTS_DIR = MODULE_ROOT / "reports"

CASES = (
    ("case_2a", "src.case_2a_odhe", "m2_case_a_audit.json", "m2_case_a_axioms.txt"),
    ("case_2b", "src.case_2b_electrochem", "m2_case_b_audit.json", "m2_case_b_axioms.txt"),
    ("case_2c", "src.case_2c_bff83", "m2_case_c_audit.json", "m2_case_c_axioms.txt"),
)
LEAN_TARGETS = (
    "DiscriminationFoundations",
    "GeneratedDiscCertA",
    "GeneratedDiscCertB",
    "GeneratedDiscCertC",
)


def _env_with_elan() -> dict[str, str]:
    env = os.environ.copy()
    elan_bin = str(Path.home() / ".elan" / "bin")
    if elan_bin not in env.get("PATH", ""):
        env["PATH"] = f"{elan_bin}:{env.get('PATH', '')}"
    return env


def _find_lake() -> str | None:
    found = shutil.which("lake")
    if found:
        return found
    candidate = Path.home() / ".elan" / "bin" / "lake"
    return str(candidate) if candidate.is_file() else None


def _run_case(module_name: str) -> dict[str, object]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=MODULE_ROOT,
        env=_env_with_elan(),
        capture_output=True,
        text=True,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        raise RuntimeError(f"Case module {module_name} exited with code {proc.returncode}")
    return {
        "module": module_name,
        "exit_code": proc.returncode,
        "elapsed_sec": elapsed,
        "stdout_tail": proc.stdout.strip().splitlines()[-6:],
    }


def _run_lake_build() -> dict[str, object]:
    lake = _find_lake()
    if lake is None:
        return {"status": "not_run", "reason": "lake not found on PATH or ~/.elan/bin"}
    t0 = time.perf_counter()
    proc = subprocess.run(
        [lake, "build", *LEAN_TARGETS],
        cwd=LEAN_DIR,
        env=_env_with_elan(),
        capture_output=True,
        text=True,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        raise RuntimeError(f"lake build exited with code {proc.returncode}")
    return {
        "status": "verified",
        "targets": list(LEAN_TARGETS),
        "exit_code": proc.returncode,
        "elapsed_sec": elapsed,
    }


def _consolidate_reports() -> dict[str, object]:
    fault_summary: dict[str, object] = {}
    axiom_lines: list[str] = []
    axiom_counts: dict[str, int] = {}
    for key, _, audit_name, axioms_name in CASES:
        audit_data = json.loads((REPORTS_DIR / audit_name).read_text(encoding="utf-8"))
        faults = (
            audit_data.get("fault_injections")
            or audit_data.get("fault_injection")
            or audit_data.get("negative_checks")
            or {}
        )
        fault_summary[key] = faults
        ax_text = (REPORTS_DIR / axioms_name).read_text(encoding="utf-8").strip()
        lines = [ln for ln in ax_text.splitlines() if ln.strip()]
        axiom_counts[key] = len(lines)
        axiom_lines.append(f"# === {key} ({axioms_name}) ===")
        axiom_lines.extend(lines)
        axiom_lines.append("")

    (REPORTS_DIR / "m2_fault_injection.json").write_text(
        json.dumps(fault_summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (REPORTS_DIR / "m2_lean_axioms_audit.txt").write_text(
        "\n".join(axiom_lines).rstrip() + "\n", encoding="utf-8"
    )
    return {
        "fault_injection_file": "reports/m2_fault_injection.json",
        "axioms_audit_file": "reports/m2_lean_axioms_audit.txt",
        "theorem_axiom_lines": axiom_counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce FormalChemLab Module 2 (Cases 2A, 2B, 2C).")
    parser.add_argument("--skip-lean", action="store_true", help="Skip final lake build check.")
    args = parser.parse_args()

    summary: dict[str, object] = {"cases": {}}
    for key, mod, audit_name, axioms_name in CASES:
        print(f"[reproduce] running {key} ({mod}) ...")
        info = _run_case(mod)
        for req in (audit_name, axioms_name):
            if not (REPORTS_DIR / req).is_file():
                raise FileNotFoundError(f"Expected artifact missing: reports/{req}")
        info["audit_file"] = f"reports/{audit_name}"
        info["axioms_file"] = f"reports/{axioms_name}"
        summary["cases"][key] = info
        for line in info["stdout_tail"]:
            print(f"  {line}")

    summary["consolidated"] = _consolidate_reports()

    if args.skip_lean:
        summary["lean_build"] = {"status": "not_run", "reason": "--skip-lean"}
    else:
        print(f"[reproduce] running lake build {' '.join(LEAN_TARGETS)} ...")
        summary["lean_build"] = _run_lake_build()
        print(f"  lake build: {summary['lean_build']['status']} ({summary['lean_build'].get('elapsed_sec', 0)}s)")

    (REPORTS_DIR / "m2_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("[reproduce] wrote reports/m2_summary.json, reports/m2_fault_injection.json, reports/m2_lean_axioms_audit.txt")


if __name__ == "__main__":
    main()
