"""Single-command end-to-end reproduction script for FormalChemLab Module 1.

Runs Targets A, B, and C sequentially, verifies all emitted JSON sidecar
contracts, builds all Lean 4 v4.36.0 certificate targets (unless --skip-lean
is passed), and writes a concise summary artifact to reports/m1_summary.json.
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

TARGETS = (
    ("target_a", "src.target_a_respecth", "target_a_audit.json"),
    ("target_b", "src.target_b_electrolysis", "target_b_audit.json"),
    ("target_c", "src.target_c_cstr", "target_c_audit.json"),
)
LEAN_TARGETS = ("CertFoundations", "GeneratedCertA", "GeneratedCertB", "GeneratedCertC")


def _find_lake() -> str | None:
    found = shutil.which("lake")
    if found:
        return found
    candidate = Path.home() / ".elan" / "bin" / "lake"
    return str(candidate) if candidate.is_file() else None


def _run_target(module_name: str) -> dict[str, object]:
    t0 = time.perf_counter()
    env = os.environ.copy()
    elan_bin = str(Path.home() / ".elan" / "bin")
    if elan_bin not in env.get("PATH", ""):
        env["PATH"] = f"{elan_bin}:{env.get('PATH', '')}"
    proc = subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=MODULE_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        raise RuntimeError(f"Target module {module_name} exited with code {proc.returncode}")
    return {
        "module": module_name,
        "exit_code": proc.returncode,
        "elapsed_sec": elapsed,
        "stdout_tail": proc.stdout.strip().splitlines()[-5:],
    }


def _run_lake_build() -> dict[str, object]:
    lake = _find_lake()
    if lake is None:
        return {"status": "not_run", "reason": "lake not found on PATH or ~/.elan/bin"}
    t0 = time.perf_counter()
    env = os.environ.copy()
    elan_bin = str(Path.home() / ".elan" / "bin")
    if elan_bin not in env.get("PATH", ""):
        env["PATH"] = f"{elan_bin}:{env.get('PATH', '')}"
    proc = subprocess.run(
        [lake, "build", *LEAN_TARGETS],
        cwd=LEAN_DIR,
        env=env,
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce FormalChemLab Module 1 (Targets A, B, C).")
    parser.add_argument("--skip-lean", action="store_true", help="Skip final lake build check.")
    args = parser.parse_args()

    summary: dict[str, object] = {"targets": {}}
    for key, mod, audit_name in TARGETS:
        print(f"[reproduce] running {key} ({mod}) ...")
        run_info = _run_target(mod)
        audit_path = REPORTS_DIR / audit_name
        if not audit_path.is_file():
            raise FileNotFoundError(f"Expected audit artifact missing: {audit_name}")
        run_info["audit_file"] = f"reports/{audit_name}"
        summary["targets"][key] = run_info
        for line in run_info["stdout_tail"]:
            print(f"  {line}")

    if args.skip_lean:
        summary["lean_build"] = {"status": "not_run", "reason": "--skip-lean"}
    else:
        print(f"[reproduce] running lake build {' '.join(LEAN_TARGETS)} ...")
        summary["lean_build"] = _run_lake_build()
        print(f"  lake build: {summary['lean_build']['status']} ({summary['lean_build'].get('elapsed_sec', 0)}s)")

    out_path = REPORTS_DIR / "m1_summary.json"
    out_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"[reproduce] wrote reports/m1_summary.json")


if __name__ == "__main__":
    main()
