# Stage 3 Rubric: Feasibility Scope, Observability & Public Hygiene

> **Protocol Stage**: Stage 3 of 3 ([Short-Circuiting Adversarial Review Protocol](./README.md)). Execute only after [Stage 1](./correctness-and-axioms.md) and [Stage 2](./physical-and-experimental-fidelity.md) pass with zero `P0` failures. Any **`P0`** failure below still immediately short-circuits the review to **`REJECT`**.

This rubric enforces epistemic honesty, explicit observability limits, exact verification accounting, deterministic reproduction, and public repository hygiene across [FormalChemLab](../../README.md), aligned with [AI-POLICY.md](../../AI-POLICY.md), [GOVERNANCE.md](../../GOVERNANCE.md), [DECISION_MAKING.md](../../DECISION_MAKING.md), and the [roadmap](../../roadmap/README.md).

---

## 1. Hard Short-Circuit (`P0`) Triggers

Every check below is a hard stop. Any violation emits `REJECT`.

| Check ID | Requirement | Failure Condition (Immediate `REJECT`) |
| :---: | :--- | :--- |
| **`S-P0-1`** | **Honest Feasibility-Prototype Framing** | Documentation, docstrings, or claims overstate bounded prototype runs (e.g., fixed-horizon reactor windows, 20-h electrolyzer trajectories, or 63-row mini-plant holdouts) as all-regime industrial safety certification, SIL qualification, or a replacement for hardware interlocks, relief valves, or site EHS review (see [verified-feasibility-prototypes.md](../../roadmap/verified-feasibility-prototypes.md)). |
| **`S-P0-2`** | **Truthful `lean_status` & Zero Inflated Counts** | Any emitted certificate reports `lean_status = "verified"` without a corresponding audited Lean 4 theorem; `not_run` Python-only replicates are counted as kernel-verified; or summary tables contradict raw audit JSON counts or project unexecuted runs as passed. |
| **`S-P0-3`** | **Public Repository Hygiene & Privacy** | Any tracked file contains non-English CJK characters, local absolute filesystem paths, internal hostnames, personal identifiers, credentials, or tracked raw data files exceeding `300 KB` (`300,000` bytes). |
| **`S-P0-4`** | **No Tracked Transient Outputs or Unauthorized Suites** | Transient `outputs/` artifacts, `*.log` files, caches, or unauthorized standalone test suites are committed to version control. |

---

## 2. Blocking (`P1`) Checks

Complete all Stage 3 checks before issuing `REQUEST_CHANGES` for any blocking item below.

| Check ID | Requirement | Blocking Condition (`REQUEST_CHANGES`) |
| :---: | :--- | :--- |
| **`S-P1-1`** | **Observability & Negative-Result Honesty** | Negative or non-identifiable outcomes—such as non-separable mechanisms in `Case 2A`, global CBF box infeasibility in `Target C`, or sensor-bias/drift non-identifiability floors in `Module 5`—are omitted, softened, or buried instead of reported verbatim alongside positive certificates (see [observability-and-non-identifiability.md](../../roadmap/observability-and-non-identifiability.md)). |
| **`S-P1-2`** | **Statistical vs. Deterministic Epistemic Separation** | Conditional probabilistic guarantees (such as martingale Type-I bounds requiring $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$) are applied without caveat to autocorrelated physical laboratory traces, instead of separating conditional probabilistic bounds from deterministic exact-rational trace replay. |
| **`S-P1-3`** | **Deterministic End-to-End Reproduction** | Running `uv run python scripts/reproduce.py` twice in sequence produces non-deterministic JSON reports, fluctuating certificate counts, or unstable SHA-256 digests. |
| **`S-P1-4`** | **Byte-for-Byte Summary Alignment** | Numbers cited in `README.md`, `FIDELITY_REVIEW.md`, or roadmap documents drift from the exact integers, rationals, and theorem counts recorded in `reports/*_summary.json` and `reports/*_audit.json`. |
| **`S-P1-5`** | **Relative Link Integrity** | Markdown links inside documentation or rubrics point to nonexistent paths, use local absolute paths, or break when viewed from the repository root or subdirectory. |

---

## 3. Non-Blocking (`P2`) Improvements

- **`S-P2-1`**: Tightening prose to keep scope disclaimers concise, front-loaded, and free of hedging or internal workflow jargon.
- **`S-P2-2`**: Adding cross-links between module `FIDELITY_REVIEW.md` tables and [observability-and-non-identifiability.md](../../roadmap/observability-and-non-identifiability.md) or [verified-feasibility-prototypes.md](../../roadmap/verified-feasibility-prototypes.md).
- **`S-P2-3`**: Documenting minimal additional sensors needed to resolve newly identified observability limits in future work.

---

## 4. Required Verification Commands

Reviewers must execute these checks from the repository root before issuing `APPROVE` or `APPROVE_WITH_MINOR_FIXES`:

```bash
# 1. Confirm 100% pure English (zero CJK) and zero local filesystem paths
python3 -c '
import pathlib, re, subprocess
files = subprocess.check_output(["git", "ls-files"], text=True).splitlines()
cjk = re.compile(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")
abs_home = re.compile(r"/(?:Users|home)/")
exts = {".md", ".py", ".lean", ".json", ".yaml", ".yml", ".txt", ".toml"}
for f in files:
    p = pathlib.Path(f)
    if p.suffix in exts:
        text = p.read_text(encoding="utf-8", errors="ignore")
        assert not cjk.search(text), f"CJK found in {f}"
        assert not abs_home.search(text), f"Local path in {f}"
print("Text hygiene passed.")
'

# 2. Confirm all tracked raw data files are <= 300,000 bytes
python3 -c '
import pathlib, subprocess
files = subprocess.check_output(["git", "ls-files", "modules/*/data/raw/*"], text=True).splitlines()
for f in files:
    size = pathlib.Path(f).stat().st_size
    assert size <= 300_000, f"Oversized raw file ({size} B): {f}"
print(f"Raw data cap passed ({len(files)} files <= 300,000 B).")
'

# 3. Confirm zero tracked transient outputs or log files
git ls-files '*outputs/*' '*.log'

# 4. Confirm deterministic reproduction across two consecutive runs (inside target module)
(cd modules/<module_dir> && uv run python scripts/reproduce.py && uv run python scripts/reproduce.py && git status --short)
```

*Final gate:* Only when Stages 1, 2, and 3 report zero `P0` and zero `P1` findings may the reviewer emit `APPROVE` or `APPROVE_WITH_MINOR_FIXES`.
