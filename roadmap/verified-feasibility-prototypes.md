# Track: Verified Feasibility Prototypes & Composition

- **Status**: `completed-v1.0 + active-post-v1.0`
- **Governance**: Human-steered under [GOVERNANCE.md](../GOVERNANCE.md) and [DECISION_MAKING.md](../DECISION_MAKING.md)
- **Review Gates**: [correctness-and-axioms.md](../review/rubrics/correctness-and-axioms.md), [physical-and-experimental-fidelity.md](../review/rubrics/physical-and-experimental-fidelity.md), [feasibility-scope-and-honesty.md](../review/rubrics/feasibility-scope-and-honesty.md)

---

## 1. Completed v1.0 Audited Feasibility-Prototype Baseline

The v1.0 milestone delivers all six sequential roadmap stages ([ROADMAP.md](../ROADMAP.md)) as standalone, CPU-reproducible, formally verified feasibility prototypes built on a decoupled two-tier architecture: **exact rational computation (`fractions.Fraction`) in Python** paired with **independent kernel checking in Lean 4 `v4.36.0` over `Rat`**.

| Metric | Verified v1.0 Baseline |
| :--- | :--- |
| **Executable Modules** | `5` (`Modules 1–5`) plus `Module 0` baseline landscape and interface contract |
| **Normative Sidecar Schemas** | **`14`** Draft 2020-12 JSON Schemas (`additionalProperties: false`): `6` immutable Module 0 (`"p/q"` rationals) + `2` Module 3 + `3` Module 4 + `3` Module 5 (`{"num", "den"}` rationals) |
| **Audited Lean 4 `v4.36.0` Theorems** | **`245`** total across Modules 1–5: `[36, 50, 64, 59, 36]` (`M1` & `M2` audited over generated certificates; `M3`–`M5` audited over both foundations and generated public theorems) |
| **Axiom Discipline** | Standard axioms `[propext, Classical.choice, Quot.sound]` only — **`0`** `sorry`, **`0`** custom `axiom`, **`0`** `native_decide` |
| **Negative Fault-Injection Rejections** | **`45 / 45`** rejected (`9 / 9` per module across `M1`–`M5`) |
| **Python-vs-Lean Differential Checks** | **`10 / 10`** in Module 4 and **`16 / 16`** in Module 5 (`100%` exact operational match) |
| **Tracked Raw Data Cap** | Every tracked raw experimental slice is strictly `<= 300 KB` under clean-room open licenses |

> **Honest Feasibility-Prototype Scope**: Modules 1–5 are **reproducible, end-to-end formally verified feasibility prototypes** validated strictly within declared physical assumptions, operating windows, sensor noise models, and dataset slices. They do **not** constitute all-regime industrial safety certification, Safety Integrity Level (SIL) qualification, or plant-wide hazard clearance, and never replace hardware interlocks, physical relief valves, or site Environmental Health and Safety (EHS) qualification. Every emitted certificate reports its exact `lean_status` (`verified` vs. `not_run`) rather than overclaiming kernel coverage.

---

## 2. Verified v1.0 Lean 4 Build & Lakefile Topology

Direct inspection of `modules/m1_uncertainty/lean/lakefile.toml` through `modules/m5_online_safety_filters/lean/lakefile.toml` confirms the exact v1.0 build graph:

| Module Package | `lakefile.toml` Link | `leanOptions` | Upstream Lake Dependency | Lean Libraries |
| :--- | :--- | :--- | :--- | :--- |
| `FormalChemLabM1` | [m1 lakefile.toml](../modules/m1_uncertainty/lean/lakefile.toml) | `autoImplicit = false` | `mathlib` (`leanprover-community`, `rev = "v4.36.0"`) | `CertFoundations`, `GeneratedCertA/B/C` |
| `FormalChemLabM2` | [m2 lakefile.toml](../modules/m2_falsification_oed/lean/lakefile.toml) | `autoImplicit = false` | `FormalChemLabM1` (`../../m1_uncertainty/lean`) | `DiscriminationFoundations`, `GeneratedDiscCertA/B/C` |
| `FormalChemLabM3` | [m3 lakefile.toml](../modules/m3_physics_guardrails/lean/lakefile.toml) | `autoImplicit = false` | `FormalChemLabM1` (`../../m1_uncertainty/lean`) | `GuardrailFoundations`, `GeneratedGuardCertA/B/C` |
| `FormalChemLabM4` | [m4 lakefile.toml](../modules/m4_protocol_as_proof/lean/lakefile.toml) | `autoImplicit = false` | `FormalChemLabM3` (`../../m3_physics_guardrails/lean`) | `ProtocolFoundations`, `GeneratedProtoCertA/B/C` |
| `FormalChemLabM5` | [m5 lakefile.toml](../modules/m5_online_safety_filters/lean/lakefile.toml) | `autoImplicit = false` | `FormalChemLabM4` (`../../m4_protocol_as_proof/lean`) | `SafetyFilterFoundations`, `GeneratedFilterCertA/B/C` |

- **Local DAG**: `M5 -> M4 -> M3 -> M1` and `M2 -> M1`, rooted at `mathlib@v4.36.0`.
- **Zero External Sibling Coupling**: None of the five `lakefile.toml` files import `ChemPaperLib` (`FormalChem`) or `FormalControl` directly; every v1.0 module builds completely standalone.

### Normative Sidecar Contract Inventory (`14` Schemas)

All cross-module data exchange in v1.0 flows through `14` strict Draft 2020-12 JSON Schemas (`additionalProperties: false`) documented in [README.md](../README.md) and [docs/m0_baseline.md](../docs/m0_baseline.md):
- **Module 0 Immutable Core (`6`, `"p/q"` rationals)**: `mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`.
- **Module 3 Additive (`2`, `{"num", "den"}`)**: `guardrail_spec@1`, `guardrail_cert@1`.
- **Module 4 Additive (`3`, `{"num", "den"}`)**: `protocol_spec@1`, `protocol_cert@1`, `protocol_ag_contract@1`.
- **Module 5 Additive (`3`, `{"num", "den"}`)**: `safety_filter_spec@1`, `runtime_monitor_cert@1`, `fallback_event@1`.

Post-v1.0 milestones must preserve the immutability of the six Module 0 schemas and keep any downstream schema evolution strictly additive.

---

## 3. Open Post-v1.0 Engineering & Benchmark Milestones

### Milestone 1: Lakefile & Toolchain Standardization Evaluation
- **Goal**: Evaluate alignment with modern Lean 4 / Mathlib package hygiene without breaking or invalidating v1.0 certificate reproducibility.
- **Technical Scope**:
  - Benchmark enabling `platformIndependent = true` and `mathlibStandardSet` linter compliance across `FormalChemLabM1`–`FormalChemLabM5` in an isolated evaluation branch.
  - Document any tactic, elaboration, or lint deltas required across all `245` audited theorems and verify that every `reproduce.py` and fault-injection suite remains `100%` green.
  - Preserve frozen v1.0 toolchain reproducibility (`leanprover/lean4:v4.36.0`) until a coordinated toolchain bump is approved under [DECISION_MAKING.md](../DECISION_MAKING.md).
- **Acceptance Criteria**: Non-breaking evaluation report with exact build timings, zero new axioms, zero weakened theorem statements, and reproducible CI verification on clean checkouts.

### Milestone 2: Expanded Open-License Wet-Lab Benchmark Coverage
- **Goal**: Broaden real experimental benchmark diversity across catalysis, electrochemistry, reaction calorimetry / reactor operation, and automated synthesis protocols.
- **Technical Scope**:
  - Enforce strict clean-room SPDX license auditing (`CC-BY-4.0`, `CC0-1.0`, `Apache-2.0`, `MIT`), explicitly excluding datasets with missing license metadata, mutable terms of use, or opaque binary formats (following Module 5's documented exclusion of Tennessee Eastman `10.7910/DVN/6C3JR1` and UCI Gas Sensor Drift).
  - Maintain the `<= 300 KB` per-file raw-slice discipline with deterministic SHA-256 manifests and verbatim anomaly retention (never silently editing upstream CSVs).
  - Expand Lean kernel coverage where practical while preserving explicit `verified` vs. `not_run` accounting when full sweep verification is computationally bounded.
- **Acceptance Criteria**: Full `FIDELITY_REVIEW.md` per new benchmark passing [physical-and-experimental-fidelity.md](../review/rubrics/physical-and-experimental-fidelity.md), complete `NOTICE` attribution, and CPU-only end-to-end `reproduce.py`.

### Milestone 3: End-to-End Multi-Module Composition Benchmarks
- **Goal**: Demonstrate a unified `M1 -> M2 -> M3 -> M4 -> M5` sidecar pipeline operating on a single shared chemical system rather than disjoint per-module benchmarks.
- **Technical Scope**:
  - Chain Module 1's `model_discrepancy_cert@1`, Module 2's `discrimination_result@1`, Module 3's `guardrail_cert@1`, Module 4's `protocol_ag_contract@1`, and Module 5's `runtime_monitor_cert@1` / `fallback_event@1` using only the normative `@1` JSON schemas (or strictly additive `@1` extensions).
  - Verify machine-checked assume–guarantee handoff compatibility at every boundary: compile-time SOP assumptions discharged by M1/M3/M4 must match the exact runtime monitor invariants enforced by M5.
  - Include end-to-end cross-module fault injection (e.g., tampering with an upstream M1 discrepancy bound or M4 A–G contract and confirming downstream M5 rejection).
- **Acceptance Criteria**: Zero mutation of the six immutable Module 0 schemas; end-to-end negative fault-injection suite; honest disclosure of any remaining Python TCB boundaries between sidecar stages.

---

## 4. Non-Goals

- Representing any feasibility prototype as all-regime industrial safety certification, SIL qualification, or a substitute for physical relief devices and site EHS review.
- Silently tightening physical bounds or omitting `not_run` records to inflate reported Lean kernel coverage.
