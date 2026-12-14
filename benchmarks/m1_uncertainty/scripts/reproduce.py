"""Reproduce the three uncertainty benchmarks against the shared Lean project."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from formalchemlab.engines._lean import lean_env

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1] / "lean"
FOUNDATION = "FormalChemLab.Uncertainty.CertFoundations"
TARGETS = ("target_a_respecth", "target_b_electrolysis", "target_c_cstr")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-lean", action="store_true",
                        help="Skip rebuilding the foundation. Case kernel checks still run.")
    args = parser.parse_args()
    if not args.skip_lean:
        subprocess.run(["lake", "build", FOUNDATION], cwd=PROJECT, env=lean_env(), check=True)
    targets = {}
    for target in TARGETS:
        key = target.rsplit("_", 1)[0]
        module = f"src.{target}"
        print(f"[reproduce] running {module}", flush=True)
        proc = subprocess.run([sys.executable, "-m", module], cwd=ROOT, text=True,
                              stdout=subprocess.PIPE, check=True)
        audit = Path("reports") / f"{key}_audit.json"
        if json.loads((ROOT / audit).read_text())["lean"]["exit_code"] != 0:
            raise RuntimeError(f"Unverified certificate for {key}")
        tail = proc.stdout.splitlines()[-5:]
        print(*tail, sep="\n")
        targets[key] = dict(module=module, exit_code=proc.returncode,
                            stdout_tail=tail, audit_file=str(audit))
    build = (dict(status="not_run", reason="--skip-lean") if args.skip_lean else
             dict(status="verified", exit_code=0, targets=["CertFoundations",
                  "GeneratedCertA", "GeneratedCertB", "GeneratedCertC"]))
    summary = dict(targets=targets, lean_build=build)
    (ROOT / "reports/m1_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
