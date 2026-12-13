# Module 5: Online Safety Filters & Residual Monitoring for Automated Labs

> **Verified Feasibility Prototype**: Module 5 (`modules/m5_online_safety_filters/`) is an **end-to-end formally verified feasibility prototype** evaluated under declared operating windows, sensor noise and calibration models, and explicit assumption boundaries (a 63-step held-out continuous distillation run, 20-h anion-exchange-membrane [AEM] water electrolyzer durability trajectories, and 5-step/40-step simulated exothermic CSTR runs). It is **not** an all-regime industrial safety certification and does not replace hardware interlocks, physical relief devices, or site Environmental Health and Safety (EHS) qualification.

Module 5 implements a proof-carrying runtime safety filter, a dual-layer exact-rational online residual monitor, and a 4-mode Runtime Assurance (RTA) Simplex/ModelPlex fallback automaton. Extending the two-tier verification architecture established in [Module 1](../m1_uncertainty/README.md), [Module 2](../m2_falsification_oed/README.md), [Module 3](../m3_physics_guardrails/README.md), and [Module 4](../m4_protocol_as_proof/README.md), Python executes exact-rational (`fractions.Fraction`) filtering, monitoring, and mode transitions while the Lean 4 `v4.36.0` kernel independently verifies the mathematical soundness and concrete execution certificates over exact `Rat`.

Module 5 consumes Module 1's verified discrepancy certificate (`model_discrepancy_cert@1`, `cstr-single_hold`) and Module 4's compile-time assume-guarantee handoff (`protocol_ag_contract@1`, `ag-4C-cert-canonical`), and closes **five audited runtime interface gaps** identified against upstream `FormalControl@31578b895c2adef39962ae1d083af10fedde10d7` (`Apache-2.0`, read-only audit; not required locally or as a Lake dependency):

1. **Box-Saturated Half-Space Filtering, Multi-Input Weighted KKT & Farkas Infeasibility**: Extends unconstrained half-space projection to simultaneous actuator box constraints $u \in [\ell, \bar{u}]$, exact $m$-D positive-weighted KKT optimality certification, and named-barrier Farkas infeasibility escalation.
2. **Explicit Model Discrepancy & Untrusted Nominal Commands under Delay/Dropouts**: Couples additive vector-field discrepancy $\delta > 0$, measurement error $\epsilon_y$, per-channel actuator error $d_{u,i}$, single-step delay $d \le d_{\max}$, and bounded packet dropouts $m \le m_{\max}$ via the pre-committed worst-case hold horizon $\tau_{\text{eff}}^{\max} = (m_{\max} + 1)\tau + d_{\max}$.
3. **Input-to-State Safety (ISSf) Inflated-Set Invariance**: Formalizes forward invariance of $\{x \mid h(x) \ge -\delta_{\text{excess}}/\gamma\}$ bound to tightened `Degraded` transient clearance.
4. **Dual-Layer Online Residual Monitoring & Anytime-Valid Drift Detection**: Combines deterministic Layer-1 contrapositive model refutation (open-loop time-indexed Gronwall, time-uniform quadratic ISS Lyapunov, or empirical burn-in baselines) with Layer-2 step-wise floored exact-rational betting supermartingales (backed by a self-contained Lean 4 `v4.36.0` Ville maximal inequality), comparative exact-rational CUSUM tracking, and dropout/stuck-sensor watchdogs.
5. **4-Mode RTA Fallback Automaton & Real Electrochemical / Mini-Plant Telemetry**: Formalizes `Nominal -> Filtered -> Degraded -> Fallback` with ordered trigger precedence, an absorbing `Fallback` latch, and hysteresis + dwell anti-chattering across exothermic CSTR, AEM electrolyzer, and distillation mini-plant domains.

Design specification: [docs/m5_online_safety_filters_plan.md](../../docs/m5_online_safety_filters_plan.md). Governance policy: [AI-POLICY.md](../../AI-POLICY.md). License: [Apache-2.0](../../LICENSE). Third-party attributions: [NOTICE](NOTICE).

---

## Master Verification Summary: Cases 5A, 5B, and 5C

All counts and outcomes below are read verbatim from [reports/m5_summary.json](reports/m5_summary.json), [reports/m5_case5a_audit.json](reports/m5_case5a_audit.json), [reports/m5_case5b_audit.json](reports/m5_case5b_audit.json), [reports/m5_case5c_audit.json](reports/m5_case5c_audit.json), [reports/m5_fault_injection.json](reports/m5_fault_injection.json), and [reports/m5_lean_axioms_audit.txt](reports/m5_lean_axioms_audit.txt).

| Dimension | Case 5A: Exothermic CSTR Closed-Loop Filter | Case 5B: 20-h AEM Electrolyzer Drift | Case 5C: Distillation Mini-Plant Monitor |
| :--- | :--- | :--- | :--- |
| **Primary Data / Anchor & License** | M1 `cstr-single_hold` + M4 `ag-4C-cert-canonical` + Manipal pilot CSTR RTD noise (`10.5281/zenodo.22753301`, `CC-BY-4.0`) | Hou et al. 20-h AEM durability (`10.5281/zenodo.14868077`, `CC-BY-4.0`, `10.1126/science.adw7100`); cross-system PEM ref (`10.5281/zenodo.23086317`) | Muraleedharan et al. continuous distillation mini-plant (`10.5281/zenodo.17628963`, `CC-BY-4.0`, preprint `10.31224/5631`) |
| **Tracked Data Footprint** | `101,890` B (`1` file under `data/raw/case_5a/`; manifest [manifest_5a_cstr.json](data/manifest_5a_cstr.json)) | `101,113` B (`1` file under `data/raw/case_5b/`; manifest [manifest_5b_aem.json](data/manifest_5b_aem.json)) | `197,198` B (`4` verbatim files under `data/raw/case_5c/`; max slice `112,143` B; manifest [manifest_5c_miniplant.json](data/manifest_5c_miniplant.json)) |
| **Emitted Sidecar Contracts** | `9` `safety_filter_spec@1`, `9` `runtime_monitor_cert@1`, `6` `fallback_event@1` | `11` `safety_filter_spec@1`, `11` `runtime_monitor_cert@1`, `6` `fallback_event@1` | `3` `safety_filter_spec@1`, `3` `runtime_monitor_cert@1`, `2` `fallback_event@1` |
| **Runtime Verdicts** | `1` `certified_nominal`, `2` `certified_filtered`, `4` `certified_fallback_latched`, `2` `rejected_assumption_violation` | `5` `certified_nominal` (`5,400` stabilized steps, `0` false warnings/alarms), `6` `certified_fallback_latched` (`5/5` degrading betting-first + `1` synthetic freeze) | `1` `certified_nominal` (`63` held-out rows, `0` false fallbacks), `1` `rejected_assumption_violation` (real anomaly row `103`), `1` `certified_fallback_latched` (synthetic dropout) |
| **Lean 4 `v4.36.0` Coverage** | `10` theorems ([GeneratedFilterCertA.lean](lean/GeneratedFilterCertA.lean)); `9/9` emitted certs `verified` | `5` theorems ([GeneratedFilterCertB.lean](lean/GeneratedFilterCertB.lean)); `3/11` emitted certs `verified`, `8/11` `not_run` | `4` theorems ([GeneratedFilterCertC.lean](lean/GeneratedFilterCertC.lean)); `3/3` emitted certs `verified` |
| **AC4 Fault Injection (`3/3` per Case)** | `FI-5A-1` kinetics shift Layer-1 breach, `FI-5A-2` delay Farkas infeasibility (`0.0827415 K/min`), `FI-5A-3` Lean tamper (`exit 1`) — **`3/3` passed** | `FI-5B-1` real `irox_deg_rep1` betting alarm (min `128`, `215 min` before Layer-1), `FI-5B-2` synthetic stuck sensor, `FI-5B-3` Lean tamper (`exit 1`) — **`3/3` passed** | `FI-5C-1` real `test_anormal` Layer-1 mass-balance breach (row `103`, `16:23:30`), `FI-5C-2` synthetic 2-step dropout, `FI-5C-3` Lean tamper (`exit 1`) — **`3/3` passed** |

Across all three cases, Module 5 validates **`65`** contract records (`60` Module 5 sidecars [`23` `safety_filter_spec@1`, `23` `runtime_monitor_cert@1`, `14` `fallback_event@1`] plus `5` reused upstream records [`1` `mechanism_ref@1`, `1` `model_discrepancy_cert@1`, `1` `protocol_spec@1`, `1` `protocol_cert@1`, `1` `protocol_ag_contract@1`]), passes **`66`** positive (including `1` synthetic `certified_degraded` schema control) and **`261`** negative schema and cross-field checks, audits **`36`** public Lean 4 `v4.36.0` theorems (`17` in `SafetyFilterFoundations`, `10` in `GeneratedFilterCertA`, `5` in `GeneratedFilterCertB`, `4` in `GeneratedFilterCertC`; `15` distinct certificate theorems) depending exclusively on standard axioms `[propext, Classical.choice, Quot.sound]` with `0` forbidden tokens (`sorry`, `sorryAx`, `axiom`, `native_decide`, `Lean.ofReduceBool`), matches **`16/16`** Python-vs-Lean differential kernel checks, passes **`9/9`** AC4 fault-injection checks (`3/3` Lean tamper checks returning exit code `1`), resolves **`25/25`** primary literature citations ([data/bib_resolution.json](data/bib_resolution.json)), maintains **`0`** CJK characters and **`0`** local absolute paths across `39` scanned files, keeps every tracked raw slice within **`112,143` B `<= 300,000` B** (`300 KB` cap), and achieves byte-identical reproducibility across repeated CPU runs.

---

## Quickstart Reproduction Commands

All commands below execute on CPU from `modules/m5_online_safety_filters/`.

### 1. Environment Setup

```bash
uv sync
```

### 2. Full End-to-End CPU Reproduction & Audit

```bash
uv run python scripts/reproduce.py
```

[scripts/reproduce.py](scripts/reproduce.py) performs Draft 2020-12 meta-schema validation, builds `SafetyFilterFoundations`, executes Cases 5A, 5B, and 5C (emitting Lean certificate modules and running all `9/9` AC4 fault injections including `3/3` tampered Lean builds), validates all `65` contract records (`66` positive / `261` negative schema checks), builds all four Lean 4 `v4.36.0` targets, runs the `36`-theorem `#print axioms` and forbidden-token audit, runs the `16/16` Python-vs-Lean differential kernel audit, verifies `25/25` citation resolutions and repository hygiene (`0` CJK characters, `0` local absolute paths, max raw slice `112,143` B `<= 300,000` B), and regenerates the tracked audit artifacts under `reports/` with byte-identical reproducibility.

### 3. Standalone Lean 4 `v4.36.0` Kernel Build

```bash
cd lean && lake build SafetyFilterFoundations GeneratedFilterCertA GeneratedFilterCertB GeneratedFilterCertC
```

### 4. Per-Case Execution

```bash
uv run python -m src.case_5a_cstr_filter
uv run python -m src.case_5b_electrolyzer_drift
uv run python -m src.case_5c_miniplant_monitor
```

---

## Directory Layout & Contract Schema Overview

- **`schemas/`** — Three additive Draft 2020-12 sidecar JSON Schemas using reduced integer-pair exact rational encoding (`{"num": <int>, "den": <int >= 1>}`, `additionalProperties: false`), leaving all six immutable Module 0 `@1` schemas ([docs/m0_baseline.md](../../docs/m0_baseline.md)), both Module 3 `@1` schemas ([modules/m3_physics_guardrails/README.md](../m3_physics_guardrails/README.md)), and all three Module 4 `@1` schemas ([modules/m4_protocol_as_proof/README.md](../m4_protocol_as_proof/README.md)) untouched:
  - [schemas/safety_filter_spec.v1.schema.json](schemas/safety_filter_spec.v1.schema.json) (`safety_filter_spec@1`): Benchmark domain, provenance manifests, optional `linked_m1_audit_ref` / `linked_m4_contract_ref` and `mechanism_ref_id` / `graph_sha256` hooks, input channels with certified box limits and QP weights, sampling/delay/dropout budgets (`max_age_min`, `tau_eff_max_min`), MR-CBF and ISSf parameters, dual-layer residual monitor configuration (Layer-1 mode/basis, betting grid, CUSUM thresholds, stuck-sensor watchdogs), and RTA policy.
  - [schemas/runtime_monitor_cert.v1.schema.json](schemas/runtime_monitor_cert.v1.schema.json) (`runtime_monitor_cert@1`): Runtime verdict (`certified_nominal`, `certified_filtered`, `certified_degraded`, `certified_fallback_latched`, or `rejected_assumption_violation`), `steps_evaluated`, `final_mode`, `mode_counts`, `filter_summary` (interventions, infeasibilities, KKT and Farkas witnesses), `monitor_summary` (per-channel max residuals, Layer-1 breaches, betting/CUSUM statistics, dropouts, stuck-sensor counts), latch/hysteresis preservation flags, `lean_theorem_name`, and honest `lean_status` (`verified` or `not_run`).
  - [schemas/fallback_event.v1.schema.json](schemas/fallback_event.v1.schema.json) (`fallback_event@1`): Immutable incident record emitted on absorbing `Fallback` entry, linking `spec_id`, `cert_id`, optional upstream contract IDs, step index, rational timestamp, mode transition, ordered `active_triggers` and `primary_trigger`, commanded safe fallback action, exact rational and symbolic evidence, and `recalibration_required` flag.
- **`src/`** — Exact-rational filter, residual monitor, RTA automaton, contract validators, Lean emitter, and case drivers:
  - [src/safety_filter.py](src/safety_filter.py): Single-face 1-D closed-form box+barrier projection, $m$-D positive-weighted box-QP KKT solver, and Farkas infeasibility witness generator.
  - [src/residual_monitor.py](src/residual_monitor.py): Layer-1 deterministic breach checker, Layer-2 floored exact-rational betting supermartingale and CUSUM detectors, and dropout/stuck-sensor watchdogs.
  - [src/rta_automaton.py](src/rta_automaton.py): 4-mode RTA Simplex/ModelPlex supervisory automaton with ordered trigger precedence, absorbing latch, and hysteresis + dwell recovery.
  - [src/contracts_m5.py](src/contracts_m5.py): Draft 2020-12 and cross-field validators across Module 5, Module 4, and Module 0 records.
  - [src/lean_emitter_m5.py](src/lean_emitter_m5.py): Lean 4 `v4.36.0` certificate emitter, `lake build` runner, `#print axioms` auditor, and forbidden-token scanner.
  - [src/case_5a_cstr_filter.py](src/case_5a_cstr_filter.py), [src/case_5b_electrolyzer_drift.py](src/case_5b_electrolyzer_drift.py), [src/case_5c_miniplant_monitor.py](src/case_5c_miniplant_monitor.py): End-to-end benchmark pipelines and AC4 fault-injection suites.
- **`lean/`** — Lean 4 `v4.36.0` + Mathlib `v4.36.0` kernel checker (`autoImplicit = false`, single local path dependency on `FormalChemLabM4` in [lean/lakefile.toml](lean/lakefile.toml)):
  - [lean/SafetyFilterFoundations.lean](lean/SafetyFilterFoundations.lean): `17` core theorems covering 1-D saturated half-space soundness, Farkas infeasibility iff, $m$-D box-QP KKT optimality, ISSf inflated-set invariance, single-step and multi-step delay MR-CBF soundness, single-step tube/barrier soundness, quadratic ISS Lyapunov ultimate bounds, Layer-1 model refutation, self-contained `ville_maximal_ineq_v436`, floored supermartingale Type-I bounds, deterministic betting/CUSUM replay soundness, and RTA latch/hysteresis/closed-loop step invariants.
  - [lean/GeneratedFilterCertA.lean](lean/GeneratedFilterCertA.lean) (`10` theorems), [lean/GeneratedFilterCertB.lean](lean/GeneratedFilterCertB.lean) (`5` theorems), [lean/GeneratedFilterCertC.lean](lean/GeneratedFilterCertC.lean) (`4` theorems): Concrete per-case verification certificates.
- **`data/`** — Provenance manifests, resolved bibliography, and tracked slices (`<= 112,143` B each):
  - [data/manifest_5a_cstr.json](data/manifest_5a_cstr.json), [data/manifest_5b_aem.json](data/manifest_5b_aem.json), [data/manifest_5c_miniplant.json](data/manifest_5c_miniplant.json), [data/bib_resolution.json](data/bib_resolution.json)
  - `data/raw/case_5a/`, `data/raw/case_5b/`, `data/raw/case_5c/`
- **`scripts/`** — [scripts/reproduce.py](scripts/reproduce.py): Single-command CPU reproduction, differential check, and hygiene audit.
- **`reports/`** — Tracked technical report and machine-readable verification audits:
  - [reports/m5_online_safety_report.md](reports/m5_online_safety_report.md) — Quantitative technical report across Cases 5A, 5B, and 5C
  - [reports/m5_summary.json](reports/m5_summary.json), [reports/m5_case5a_audit.json](reports/m5_case5a_audit.json), [reports/m5_case5b_audit.json](reports/m5_case5b_audit.json), [reports/m5_case5c_audit.json](reports/m5_case5c_audit.json)
  - [reports/m5_fault_injection.json](reports/m5_fault_injection.json), [reports/m5_lean_axioms_audit.txt](reports/m5_lean_axioms_audit.txt)
- **[FIDELITY_REVIEW.md](FIDELITY_REVIEW.md)** — Complete AC5 legal, statistical, physical observability, modeling, and Trusted Computing Base fidelity audit.

---

## Licensing & Clean-Room Attribution

Module 5 maintains strict [Apache-2.0](../../LICENSE) compatibility across all code and tracked data (complete notices in [NOTICE](NOTICE)):

- **Open-License Experimental Datasets (`CC-BY-4.0`)**:
  - **Case 5A**: Manipal pilot-plant CSTR PRBS thermal-mixing dataset (`10.5281/zenodo.22753301`, `CC-BY-4.0`, `3,131` valid rows extracted to `data/raw/case_5a/manipal_cstr_rtd_noise.csv`, `101,890` B) used strictly to ground RTD sensor noise scale.
  - **Case 5B**: Hou et al. 20-h pure-water AEM electrolyzer durability dataset (`10.5281/zenodo.14868077`, `CC-BY-4.0`, `Science` `10.1126/science.adw7100`, 10 trajectories downsampled to 1-minute bin means in `data/raw/case_5b/aem_durability_1min.csv`, `101,113` B), with cross-system comparison referencing Module 1 Target B's 60 °C PEM dataset (`10.5281/zenodo.23086317`, `CC-BY-4.0`, no raw data redistributed in Module 5).
  - **Case 5C**: Muraleedharan et al. continuous distillation mini-plant dataset (`10.5281/zenodo.17628963`, `CC-BY-4.0`, preprint `10.31224/5631`, 4 files from `operating_point_001/` redistributed verbatim with zero downsampling under `data/raw/case_5c/`, max slice `112,143` B).
- **Upstream Software Audit & Methodological Attribution**:
  - **`FormalControl/FormalControl`** (`Apache-2.0`, commits `31578b895c2adef39962ae1d083af10fedde10d7` and `cb298e6018301cc8ae07d4428750f751ffae3a71`): Referenced via recorded read-only interface audit; never vendored, copied, or imported as a Lake dependency.
  - **`Robby955/FormalSLT`** (`MIT`): Cited solely for methodological inspiration on finite-horizon sequential concentration inequalities in Lean 4; zero code or files copied or imported.
- **Explicitly Excluded Datasets**:
  - **Tennessee Eastman Process (`10.7910/DVN/6C3JR1`)**: Excluded due to missing SPDX `CC0` license tag, mutable Dataverse `TermsOfUse`, `1.40 GB` opaque binary `.RData` archive, and Fortran 77 DAE simulator provenance rather than physical mini-plant telemetry.
  - **UCI Gas Sensor Drift Dataset (`UCI ML Repository ID 224 / 270`)**: Excluded due to null API license metadata preventing verifiable `Apache-2.0` redistribution compatibility.

For the full assumption register, epistemic boundary, physical fault non-identifiability analysis, and Lean kernel trust boundary, see [FIDELITY_REVIEW.md](FIDELITY_REVIEW.md) and [reports/m5_online_safety_report.md](reports/m5_online_safety_report.md).
