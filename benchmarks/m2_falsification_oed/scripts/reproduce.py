"""Single-command end-to-end reproduction script for FormalChemLab Module 2.

Runs Case 2A (ODHE catalysis), Case 2B (dual-track electrochemistry), and
Case 2C (BFF83 sequential OED comparator), consolidates fault-injection and
Lean axiom audit artifacts, builds the shared Lean foundation (unless
--skip-lean is passed), and writes reports/m2_summary.json.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from formalchemlab.engines._lean import lean_env, run_lake_build

MODULE_ROOT = Path(__file__).resolve().parent.parent
LEAN_DIR = MODULE_ROOT.parents[1] / "lean"
REPORTS_DIR = MODULE_ROOT / "reports"

CASES = (
    ("case_2a", "src.case_2a_odhe", "m2_case_a_audit.json", "m2_case_a_axioms.txt"),
    ("case_2b", "src.case_2b_electrochem", "m2_case_b_audit.json", "m2_case_b_axioms.txt"),
    ("case_2c", "src.case_2c_bff83", "m2_case_c_audit.json", "m2_case_c_axioms.txt"),
)
LEAN_TARGETS = ("FormalChemLab.Falsification.DiscriminationFoundations",)


def _run_case(module_name: str) -> dict[str, object]:
    proc = subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=MODULE_ROOT,
        env=lean_env(),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        raise RuntimeError(f"Case module {module_name} exited with code {proc.returncode}")
    return {
        "module": module_name,
        "exit_code": proc.returncode,
        "stdout_tail": proc.stdout.strip().splitlines()[-6:],
    }


def _consolidate_reports() -> dict[str, object]:
    fault_summary: dict[str, object] = {}
    axiom_lines: list[str] = []
    axiom_counts: dict[str, int] = {}
    for key, _, audit_name, axioms_name in CASES:
        audit_data = json.loads((REPORTS_DIR / audit_name).read_text(encoding="utf-8"))
        fault_summary[key] = audit_data["fault_injection"]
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
    parser.add_argument("--skip-lean", action="store_true", help="Use an already built Lean foundation. Case proofs are always checked.")
    args = parser.parse_args()

    summary: dict[str, object] = {"cases": {}}
    if args.skip_lean:
        summary["lean_build"] = {"status": "not_run", "reason": "--skip-lean"}
    else:
        build = run_lake_build(LEAN_DIR, LEAN_TARGETS)
        if build["exit_code"]:
            raise RuntimeError(build)
        print(f"  lake build: verified ({build['elapsed_sec']}s)")
        summary["lean_build"] = {"status": "verified", "targets": build["targets"],
                                 "exit_code": build["exit_code"]}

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

    (REPORTS_DIR / "m2_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("[reproduce] wrote reports/m2_summary.json, reports/m2_fault_injection.json, reports/m2_lean_axioms_audit.txt")


if __name__ == "__main__":
    main()
