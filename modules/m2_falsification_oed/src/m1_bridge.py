"""Share one copy of the Module 1 package with repository and local entry points."""

import sys
from pathlib import Path

# When launched inside Module 2, "src" already refers to this package.
_root = str(Path(__file__).resolve().parents[3])
sys.path.insert(0, _root)
try:
    from modules.m1_uncertainty.src import contracts, intervals, transcendentals
finally:
    sys.path.remove(_root)

Interval = intervals.Interval
parse_rat = intervals.parse_rat
format_rat = intervals.format_rat
outward_round = intervals.outward_round
exp_interval = transcendentals.exp_interval
ln_interval = transcendentals.ln_interval
canonical_json_sha256 = contracts.canonical_json_sha256
evaluate_empirical_verdict = contracts.evaluate_empirical_verdict
