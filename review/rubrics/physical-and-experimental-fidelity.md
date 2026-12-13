# Stage 2 Rubric: Physical & Experimental Fidelity

> **Protocol Stage**: Stage 2 of 3 ([Short-Circuiting Adversarial Review Protocol](./README.md)). Execute only after [Stage 1](./correctness-and-axioms.md) has zero `P0` failures. Any **`P0`** failure below immediately short-circuits the review to **`REJECT`**. Proceed to [Stage 3: Feasibility Scope & Epistemic Honesty](./feasibility-scope-and-honesty.md) only when every `P0` check passes.

Modeled on FormalChemLab's module-level `FIDELITY_REVIEW.md` transcription audits, this rubric verifies that Lean 4 theorem statements, numerical brackets, and empirical datasets faithfully represent physical chemistry under [AI-POLICY.md](../../AI-POLICY.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md).

---

## 1. Hard Short-Circuit (`P0`) Triggers

Every check below is a hard stop. If any trigger fires, emit `REJECT` immediately and skip Stage 3.

| Check ID | Requirement | Failure Condition (Immediate `REJECT`) |
| :---: | :--- | :--- |
| **`F-P0-1`** | **Explicit `ModelAssumptions`, Zero Physical Axioms** | Any physical law, operating window, sensor noise model, or model-discrepancy parameter ($\delta$, including explicit `delta_space` and `delta_semantics`) is encoded as a hidden Lean `axiom`, hardcoded as an unattributed constant, or omitted from theorem hypotheses. Every formal theorem must state its conditional implication ($M \wedge \text{Assumptions} \implies Y$) explicitly. |
| **`F-P0-2`** | **Anti-Weakening Gate** | A diff silently narrows operating or test domains, inflates $\delta$ or residual tolerances, drops inconvenient or anomalous data rows (such as the `6` real formal-charge imbalances in `wb97xd3.csv` or infeasible operating corners), or weakens theorem conclusions to make a failing proof pass. |
| **`F-P0-3`** | **Primary Data & Wet-Lab vs. Simulation Integrity** | Synthetic or simulated trajectories are presented as `wet_lab` experimental data; missing constants or replicate error bars are fabricated without explicit attribution; or a primary dataset is redistributed without a verified permissive SPDX license compatible with Apache-2.0 clean-room rules. |
| **`F-P0-4`** | **Explicit Trust-Boundary Disclosure** | Untrusted Python pre-processing (CSV/XML ingestion, unit conversion, binary64 ODE integration, OLS fitting, or quantization) is presented as proved inside the Lean 4 kernel rather than separated into an explicit trust-boundary table in `FIDELITY_REVIEW.md`. |

---

## 2. Blocking (`P1`) Checks

Complete all Stage 2 checks before issuing `REQUEST_CHANGES` for any blocking item below.

| Check ID | Requirement | Blocking Condition (`REQUEST_CHANGES`) |
| :---: | :--- | :--- |
| **`F-P1-1`** | **Measured vs. Assumed Uncertainty Attribution** | When a primary archive lacks replicate standard deviations or native uncertainty columns (for example, raw XML/Excel tables with `std_column = false` or `native_uncertainty_columns = 0`), the manifest or review fails to tag brackets as explicitly `assumed` with declared coverage semantics rather than measured error bars. |
| **`F-P1-2`** | **Verifiable Provenance & Clean-Room Exclusions** | Dataset manifests omit persistent DOIs/URLs, pinned commit hashes, exact byte sizes, SHA-256 digests, or SPDX license provenance—or fail to document why candidate datasets with missing, mutable, or incompatible licenses were excluded. |
| **`F-P1-3`** | **Physical Unit & Sign Consistency** | Dimensional analysis, thermodynamic sign conventions (e.g., $\Delta_r H$, $E_a^+ - E_a^- = \Delta_r H$, standard-state concentration conversion when $\Delta \nu_r \neq 0$), or torque/force coordinate frames are inconsistent between Python pre-processing, JSON contracts, and Lean theorems. |
| **`F-P1-4`** | **Upstream Correspondence & Verified Gap Ledger** | Definitions bridged conceptually from `FormalChem` or `FormalControl` diverge silently from upstream semantics, or verified upstream gaps (such as missing bidirectional Arrhenius coupling or multi-reaction Gibbs minimization) are glossed over instead of documented explicitly in `FIDELITY_REVIEW.md` and [chemlib-v05-integration.md](../../roadmap/chemlib-v05-integration.md). |
| **`F-P1-5`** | **Epistemic Separation of Definitional vs. Empirical Checks** | Algebraic or quantization consistency checks (such as checking $C^\top S^\top g = 0$ on species-derived potentials, derived reverse barriers $E_a^- = E_a^+ - \Delta_r H$, or synthetic closing legs) are framed as independent experimental validations rather than numerical consistency tests. |

---

## 3. Non-Blocking (`P2`) Improvements

- **`F-P2-1`**: Bibliographic identifier resolution records (DOIs and arXiv IDs in `data/bib_resolution.json`) can be expanded or cross-linked to distinguish paper licenses from companion software licenses.
- **`F-P2-2`**: Upstream data caveats (such as NASA7 lower-bound `300 K -> 298 K` extensions, duplicate CSV headers, or missing raw workbook unit columns) can be surfaced briefly in module READMEs in addition to `FIDELITY_REVIEW.md`.
- **`F-P2-3`**: Cross-system empirical context comparisons (such as comparing 60 °C PEM discrepancy scales against 70 °C AEM trajectories) can include an explicit inline reminder that no cross-chemistry bound transfer is claimed.

---

## 4. Adversarial Audit Procedure

Reviewers should inspect every submission in this order before advancing to Stage 3:

1. **Diff-First Weakening Check**: Inspect diffs of Lean theorem signatures, `delta` parameters, operating boxes, and row filters before reading proof bodies. Confirm no assumption became weaker and no inconvenient row was silently dropped.
2. **Manifest & License Verification**: Cross-check `data/manifest_*.json` and `NOTICE` against tracked files under `data/raw/`. Verify exact byte counts, SHA-256 digests, SPDX tags, and explicit exclusion notes for rejected datasets.
3. **Physical-to-Lean Transcription Check**: Trace at least one concrete physical quantity (units, sign convention, and rational quantization factor) from the raw tracked slice through Python exact-rational code into the generated Lean theorem statement.
4. **Anomaly & Gap Audit**: Confirm that real upstream anomalies (formal-charge imbalances, unit/reference mismatches, missing per-step temperature/HFR telemetry, or ADC quantization plateaus) and upstream library gaps are preserved verbatim in `FIDELITY_REVIEW.md`.

---

## 5. Reference Precedents & Verification Commands

The table below anchors Stage 2 expectations to audited precedents in Modules 1–5:

| Audit Dimension | Expected Standard (Audited Precedent) |
| :--- | :--- |
| **Preserving Real Anomalies** | Retain all `6` real formal-charge imbalances in `wb97xd3.csv` (`rejected_hard_invariant`) rather than silently filtering rows. |
| **Assumed vs. Measured Uncertainty** | Explicitly mark `uncertainty_type = "assumed"` when raw archives lack replicate standard deviations (`k10003002.xml`, `Polarization_DataPoint_End10Mean.xlsx`). |
| **Clean-Room Dataset Exclusions** | Record explicit exclusions for datasets lacking verifiable permissive SPDX licenses (e.g., mutable terms or null API license fields). |
| **Definitional vs. Empirical Split** | Tag species-derived Hess checks (`C^T S^T g = 0`) and derived reverse barriers (`ea - dh`) as numerical/definitional checks, not independent empirical tests. |
| **Upstream Gap Ledger** | Document verified upstream gaps (e.g., bidirectional Arrhenius coupling, multi-reaction Gibbs minimization) explicitly rather than glossing over them. |

```bash
# 1. Verify tracked raw slices match manifest SHA-256 digests and exact byte sizes
python3 -c '
import hashlib, json, pathlib
for m in sorted(pathlib.Path("data").glob("manifest_*.json")):
    data = json.loads(m.read_text(encoding="utf-8"))
    print(f"Loaded manifest: {m.name} (keys={sorted(data.keys())[:6]})")
'

# 2. Verify every module FIDELITY_REVIEW.md documents trust boundaries and provenance
ls -l FIDELITY_REVIEW.md NOTICE data/manifest_*.json
```

*Short-circuit reminder:* If any check above exposes an `F-P0-*` violation, stop immediately and issue `REJECT`.
