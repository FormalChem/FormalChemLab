# Module 3: Physics Guardrails for Chemical Foundation Models and MLIPs

Module 3 (`modules/m3_physics_guardrails/`) implements a model-agnostic, inference-time physics guardrail layer for chemical large language models, reaction property predictors, and machine-learning interatomic potentials (MLIPs). Following the two-tier verification architecture established in [Module 1](../m1_uncertainty/README.md) and [Module 2](../m2_falsification_oed/README.md), Python computes exact integer/rational residuals, minimum-norm Karush–Kuhn–Tucker (KKT) projections, and dual witnesses using `fractions.Fraction`, while the Lean 4 `v4.36.0` kernel independently verifies feasibility, global optimality, and negative-case rejection across four invariant classes:

- **Class I (`stoichiometry_charge`, `filter_only`)**: Exact integer element and formal-charge conservation ($E\nu = 0$) with concrete row-imbalance and constant-sign unbalanceable-template witnesses. Discrete stoichiometric violations are strictly rejected without fabricating atoms or counterions.
- **Class II (`barrier_enthalpy_cone`, `certified_projection`)**: Elementary forward/reverse barrier–enthalpy coupling ($E_a^+ - E_a^- = \Delta_r H$) under both `affine_only` and closed-form 4-region KKT `nonnegative_cone` Euclidean projections.
- **Class III (`wegscheider_hess_cycle`, `certified_projection`)**: Thermodynamic Hess and Wegscheider detailed-balance cycle closure ($C^\top x = 0$) over exact integer spanning cycle bases ($SC = 0$, $\operatorname{rank}_{\mathbb{Q}} C = n_r - \operatorname{rank}_{\mathbb{Q}} S$), supporting unweighted $L_2$ and inverse-variance weighted projections with constructive species-potential recovery ($S^\top \mu^* = x^*$) and full-kernel open-system checks.
- **Class IV (`mlip_rigid_body_momentum` & `mlip_path_work_conservatism`)**: Structural separation between pointwise rigid-body momentum projection (`certified_projection`, enforcing $\sum_i \mathbf{F}_i^* = \mathbf{0}$ and origin-invariant $\sum_i (\mathbf{R}_i - \mathbf{O}) \times \mathbf{F}_i^* = \mathbf{0}$) and sample-local non-conservatism filtering (`filter_only`, evaluating exact trapezoidal path/loop work against calibrated tolerances and analytical antisymmetric force-Jacobian ratios $\lambda^2 = \|\mathbf{J}_{\text{anti}}\|_F^2 / \|\mathbf{J}\|_F^2$).

Design specification: [docs/m3_physics_guardrails_plan.md](../../docs/m3_physics_guardrails_plan.md). Governance policy: [AI-POLICY.md](../../AI-POLICY.md).

---

## Master Summary Table: Cases 3A, 3B, and 3C

All counts and timings below are measured directly from [reports/m3_summary.json](reports/m3_summary.json), [reports/m3_fault_injection.json](reports/m3_fault_injection.json), and [reports/m3_lean_axioms_audit.txt](reports/m3_lean_axioms_audit.txt).

| Dimension | Case 3A: Reaction Stoichiometry & Barrier–Enthalpy | Case 3B: Wegscheider & Hess Cycle Closure | Case 3C: MLIP Rigid-Body Momentum & Path-Work |
| :--- | :--- | :--- | :--- |
| **Primary Dataset & SPDX License** | Grambow, Pattanaik & Green (2020) `wb97xd3.csv` (`10.5281/zenodo.3715478`, `CC-BY-4.0`) | RMG-database `BurkeH2O2inN2` + `BurkeH2O2.py` NASA7 (`MIT`, commit `2cb99fa455b0cd65663bb85e84ecde81b38bf1bd`) | rMD17 `uracil` PBE/def2-SVP (`10.6084/m9.figshare.12672038.v4`, `CC0-1.0`) |
| **Tracked Slice Size** | `42,114` B (`200` reactions; manifest [manifest_3a_grambow.json](data/manifest_3a_grambow.json)) | `21,309` B (`8` species, `18` reactions, `12` cycles; manifest [manifest_3b_rmg.json](data/manifest_3b_rmg.json)) | `20,909` B (`12` atoms, `30` contiguous frames `110453..110482`; manifest [manifest_3c_rmd17.json](data/manifest_3c_rmd17.json)) |
| **Emitted Contracts** | `3` specs, `1,570` certs, `1` mech ref (+ `2` reused M0 `@1` records) | `4` specs, `10` certs, `1` mech ref | `9` specs, `96` certs, `0` mech refs |
| **Certificate Verdicts** | `394` `pass`, `394` `repaired_certified`, `782` `rejected_hard_invariant` | `4` `pass`, `4` `repaired_certified`, `2` `rejected_hard_invariant` | `62` `pass`, `31` `repaired_certified`, `1` `rejected_hard_invariant`, `2` `rejected_non_conservative` |
| **Lean 4 `v4.36.0` Coverage** | `11` theorems ([GeneratedGuardCertA.lean](lean/GeneratedGuardCertA.lean)); `11` certs `verified`, `1,559` `not_run` | `12` theorems ([GeneratedGuardCertB.lean](lean/GeneratedGuardCertB.lean)); `6` certs `verified`, `4` `not_run` | `12` theorems ([GeneratedGuardCertC.lean](lean/GeneratedGuardCertC.lean)); `3` certs `verified`, `93` `not_run` |
| **Fault Injection (`3/3` per Case)** | `3A-i` atom/charge rejection, `3A-ii` naive clip rejection, `3A-iii` tampered Lean `mu_x` (`exit 1`) — **`3/3` rejected** | `3B-i` open-system pseudo-cycle rejection, `3B-ii` cycle witnesses, `3B-iii` tampered Lean `lambda` (`exit 1`) — **`3/3` rejected** | `3C-i` coincident hard-reject + drift repair, `3C-ii` equivariant curl rejection, `3C-iii` tampered Lean `aStar` (`exit 1`) — **`3/3` rejected** |

Across all three cases, Module 3 validates **`1,696 / 1,696`** contract records (`16` `guardrail_spec@1`, `1,676` `guardrail_cert@1`, `2` `mechanism_ref@1`, and `2` reused M0 `@1` records), passes **`11 / 11`** positive and **`45 / 45`** negative schema checks, rejects **`9 / 9`** adversarial fault injections, resolves **`22 / 22`** literature citations ([data/bib_resolution.json](data/bib_resolution.json)), and verifies **`64 / 64`** public Lean 4 theorems (`29` in `GuardrailFoundations` + `35` across `GeneratedGuardCertA/B/C`) with standard axioms only (`[propext, Classical.choice, Quot.sound]`).

---

## Reproduction Commands & Measured CPU Timings

All commands below execute from `modules/m3_physics_guardrails/` on CPU.

### 1. Environment Setup

```bash
uv sync
```

### 2. Full End-to-End CPU Reproduction

```bash
uv run python scripts/reproduce.py
```

[scripts/reproduce.py](scripts/reproduce.py) executes the positive/negative contract suite (`11` positive + `45` negative), builds `GuardrailFoundations`, runs Cases 3A, 3B, and 3C (including all `9` fault-injection checks and certificate emission), builds all four Lean 4 targets, runs the `64`-theorem `#print axioms` and forbidden-token audit, validates citation resolution and repository hygiene, and regenerates all tracked JSON/text audit files under `reports/`. All scientific, contract, fault-injection, and Lean certificate outputs are deterministic; `elapsed_sec` fields in `reports/m3_summary.json` record measured wall-clock timing metadata (matching the Module 1 and Module 2 summary convention).

Measured CPU wall-clock timings from [reports/m3_summary.json](reports/m3_summary.json):

| Reproduction Stage | Measured Wall-Clock Time | Exit / Status |
| :--- | :---: | :---: |
| Foundations build (`lake build GuardrailFoundations`) | `9.447 s` | `exit 0` |
| Case 3A pipeline + inline Lean check + 3 fault injections | `127.744 s` | `verified` (`3/3` faults rejected) |
| Case 3B pipeline + inline Lean check + 3 fault injections | `119.455 s` | `verified` (`3/3` faults rejected) |
| Case 3C pipeline + inline Lean check + 3 fault injections | `138.556 s` | `verified` (`3/3` faults rejected) |
| Full Lean 4 `v4.36.0` build (all 4 targets, cached) | `8.098 s` | `exit 0` |
| Full Lean `#print axioms` audit (`64` public theorems) | `50.311 s` | `exit 0` (`0` forbidden tokens) |
| **Total `scripts/reproduce.py` end-to-end run** | **`454.506 s`** | **`exit 0`** |

### 3. Per-Case Execution

```bash
uv run python -m src.case_3a_barrier_stoich
uv run python -m src.case_3b_cycle_closure
uv run python -m src.case_3c_mlip_forces
```

### 4. Standalone Lean 4 `v4.36.0` Kernel Build

```bash
cd lean && lake build GuardrailFoundations GeneratedGuardCertA GeneratedGuardCertB GeneratedGuardCertC
```

---

## Directory Guide

- **`schemas/`** — Two additive Draft 2020-12 sidecar JSON Schemas with canonical reduced integer-pair rationals (`{"num": <int>, "den": <int >= 1>}`):
  - [schemas/guardrail_spec.v1.schema.json](schemas/guardrail_spec.v1.schema.json) (`guardrail_spec@1`)
  - [schemas/guardrail_cert.v1.schema.json](schemas/guardrail_cert.v1.schema.json) (`guardrail_cert@1`)
- **`src/`** — Exact rational linear algebra, contract validation, guardrail engines, Lean emitter, and case pipelines:
  - [src/rational_linalg.py](src/rational_linalg.py): Exact `Fraction` Gaussian elimination, RREF nullspace/cycle basis, and 3x3 inertia solves.
  - [src/contracts_m3.py](src/contracts_m3.py): Draft 2020-12 and cross-field invariant validators for `guardrail_spec@1`, `guardrail_cert@1`, and reused M0 `@1` records.
  - [src/guard_stoich_barrier.py](src/guard_stoich_barrier.py): Class I SMILES stoichiometry/charge filter and Class II affine + 4-region KKT cone projection.
  - [src/guard_cycle_closure.py](src/guard_cycle_closure.py): Class III integer kernel basis, open-system full-kernel checks, and weighted/unweighted orthogonal projection.
  - [src/guard_mlip_forces.py](src/guard_mlip_forces.py): Class IV-A rigid-body momentum projection (rank-3, rank-2 collinear, rank-0 rejection) and Class IV-B trapezoidal path-work + analytical $\mathbf{J}_{\text{anti}}$ filter.
  - [src/lean_emitter_m3.py](src/lean_emitter_m3.py): Lean 4 `v4.36.0` certificate emitter, `lake build` runner, `#print axioms` collector, and forbidden-token scanner.
  - [src/case_3a_barrier_stoich.py](src/case_3a_barrier_stoich.py), [src/case_3b_cycle_closure.py](src/case_3b_cycle_closure.py), [src/case_3c_mlip_forces.py](src/case_3c_mlip_forces.py): End-to-end case drivers and fault-injection suites.
- **`lean/`** — Lean 4 `v4.36.0` + Mathlib `v4.36.0` kernel checker (`autoImplicit = false`, local path dependency on Module 1 `CertFoundations`):
  - [lean/GuardrailFoundations.lean](lean/GuardrailFoundations.lean): `29` reusable public theorems across Classes I–IV.
  - [lean/GeneratedGuardCertA.lean](lean/GeneratedGuardCertA.lean), [lean/GeneratedGuardCertB.lean](lean/GeneratedGuardCertB.lean), [lean/GeneratedGuardCertC.lean](lean/GeneratedGuardCertC.lean): `35` concrete instance theorems (`11` + `12` + `12`).
- **`data/`** — Provenance manifests, citation resolution ledger, and compact tracked slices (`<= 300 KB` each; large raw archives reside only in gitignored `outputs/cache/`):
  - [data/manifest_3a_grambow.json](data/manifest_3a_grambow.json), [data/manifest_3b_rmg.json](data/manifest_3b_rmg.json), [data/manifest_3c_rmd17.json](data/manifest_3c_rmd17.json), [data/bib_resolution.json](data/bib_resolution.json)
  - `data/raw/case_3a/grambow_wb97xd3_slice200.csv`, `data/raw/case_3b/rmg_h2o2_subnetwork.json`, `data/raw/case_3c/rmd17_uracil_slice.json`
- **`scripts/`** — [scripts/reproduce.py](scripts/reproduce.py): Single-command CPU reproduction, validation, Lean audit, and hygiene check.
- **`reports/`** — Tracked empirical report and machine-readable audits:
  - [reports/m3_guardrails_report.md](reports/m3_guardrails_report.md) — Quantitative empirical report across Cases 3A, 3B, and 3C
  - [reports/m3_summary.json](reports/m3_summary.json), [reports/m3_case3a_audit.json](reports/m3_case3a_audit.json), [reports/m3_case3b_audit.json](reports/m3_case3b_audit.json), [reports/m3_case3c_audit.json](reports/m3_case3c_audit.json)
  - [reports/m3_fault_injection.json](reports/m3_fault_injection.json), [reports/m3_lean_axioms_audit.txt](reports/m3_lean_axioms_audit.txt)
- **[FIDELITY_REVIEW.md](FIDELITY_REVIEW.md)** — Full physical-to-mathematical transcription audit, upstream `FormalChem` gap ledger, epistemic boundaries, provenance manifests, and Lean kernel axiom audit.

---

## Scope & Non-Mutation Boundaries

- **Immutable Module 0 Contracts**: The six normative `@1` schemas defined in [docs/m0_baseline.md](../../docs/m0_baseline.md) Section 4.2 are never altered. Module 3 adds only `guardrail_spec@1` and `guardrail_cert@1` sidecar schemas and validates reused M0 records using M0's original rational-string format.
- **Zero Sibling-Repository Mutations**: `FormalChem/FormalChem`, `FormalChem/FormalChemGen`, and `FormalControl/FormalControl` remain untouched. Upstream theorem anchors and verified gaps (including the Arrhenius forward/reverse barrier–enthalpy gap closed locally in [lean/GuardrailFoundations.lean](lean/GuardrailFoundations.lean)) are documented in [FIDELITY_REVIEW.md](FIDELITY_REVIEW.md).
- **Honest Lean Verification Accounting**: Among `1,676` emitted `guardrail_cert@1` records, **`20`** representative certificates (`11` in Case 3A, `6` in Case 3B, `3` in Case 3C) are marked `lean_status = "verified"` after successful Lean 4 `v4.36.0` kernel compilation and axiom auditing, while the remaining **`1,656`** records (`1,559` in Case 3A, `4` in Case 3B, `93` in Case 3C) are explicitly marked `lean_status = "not_run"` (verified by exact-rational Python arithmetic and JSON contract validation only).
- **Strict Epistemic Repair Policy**: Hard discrete conservation failures (Class I) and non-conservative force fields (Class IV-B) are strictly `filter_only`; Module 3 never invents atoms to balance a reaction and never claims pointwise repair of a curl-nonzero vector field.
