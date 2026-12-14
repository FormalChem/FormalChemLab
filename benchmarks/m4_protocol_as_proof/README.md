# Module 4: Protocol-as-Proof (Formal Chemical SOP Compiler & Assume–Guarantee Handoff)

Module 4 (`modules/m4_protocol_as_proof/`) implements a zero-actuation, proof-carrying compiler for chemical standard operating procedures (SOPs) and an explicit compile-time-to-runtime assume–guarantee (A–G) handoff interface for exothermic reactor control. Extending the two-tier verification architecture established in [Module 1](../m1_uncertainty/README.md), [Module 2](../m2_falsification_oed/README.md), and [Module 3](../m3_physics_guardrails/README.md), Python lowers untrusted protocol inputs into an exact-rational intermediate representation (`ChemSOP-IR`, built on `fractions.Fraction`) and checks six global safety invariants (I1–I6), while the Lean 4 `v4.36.0` kernel independently verifies trace soundness, completeness, monotonic residue taint, Stoessel thermal criticality, multi-phase box chaining, and counterexample refutation over exact `Rat`:

- **Exact-Rational `ChemSOP-IR` Operational Semantics**: Models 14 typed primitive operations (`Purge`, `SetVent`, `EnableJacket`, `Add`, `ControlledQuench`, `Transfer`, `HeatChill`, `Stir`, `Evaporate`, `Separate`, `Filter`, `CleanVessel`, `React`, `EnterControlPhase`) across vessel capacities, molar inventories, ideal-gas headspace pressures, atmospheres, vents, jacket saturation limits, monotonic reactive-group residue taint, and multi-phase reactor schedules, reporting deterministic failures under canonical invariant precedence **I1 → I6** (`21` invariant codes).
- **Case 4A (`xdl_synthesis`) — Real Zenodo XDL Hardware, Mass & Headspace Compilation**: Hardened clean-room Python XML parser (`<= 300,000` B limit, pre-parse rejection of `<!DOCTYPE` and `<!ENTITY`) lowering real `CC-BY-4.0` synthesis deposits (`10.5281/zenodo.15080399`) without importing `AGPL-3.0` code, preserving `missing_input` gaps honestly (`not_run`) and verifying real procedure verdicts plus `5/5` hardware, thermal, pressure, inventory, and inert-purge fault mutations.
- **Case 4B (`incompatibility_quench`) — Clean-Room CAMEO/PubChem Chemical Incompatibility & Transitive Taint**: Evaluates `2` safe multi-step wash/quench protocols and `13` five-class fault protocols against a clean-room rulebase spanning `68` NOAA CAMEO public-domain reactive groups (`17 U.S.C. § 105`), `71` reviewed reactivity pairs (`51` incompatible, `48` gas-evolving, `1` mediated quenchable pair), and `20` reagents keyed strictly by IUPAC name, InChIKey, and PubChem CID, with kernel-proved transitive residue persistence (`acidTaintPersistsWithoutClean`).
- **Case 4C (`reactor_ag_handoff`) — Exothermic CSTR Multi-Phase SOP, Stoessel Criticality, Module 1 CBF A–G Handoff & 12-Item Adversarial LLM Fault Suite**: Anchors a 5-phase, 10-step Henson–Seborg `ExothermicCSTR` SOP on Module 1 Target C's verified local hold certificate (`cstr-single_hold`, `FormalControl@cb298e6018301cc8ae07d4428750f751ffae3a71`), cross-checks structural box chaining against upstream `FormalControl` `cstrExample` (`31578b895c2adef39962ae1d083af10fedde10d7`), emits a single validated `protocol_ag_contract@1` handoff for Module 5 on the safe SOP, and rejects `12/12` adversarial LLM faults plus the global-box/local-cert domain mismatch with `0` A–G contracts emitted on faults.

Design specification: [docs/m4_protocol_as_proof_plan.md](../../docs/m4_protocol_as_proof_plan.md). Governance policy: [AI-POLICY.md](../../AI-POLICY.md). License: [Apache-2.0](../../LICENSE).

---

## Master Verification Summary: Cases 4A, 4B, and 4C

All counts and outcomes below are measured directly from [reports/m4_summary.json](reports/m4_summary.json), [reports/m4_case4a_audit.json](reports/m4_case4a_audit.json), [reports/m4_case4b_audit.json](reports/m4_case4b_audit.json), [reports/m4_case4c_audit.json](reports/m4_case4c_audit.json), [reports/m4_fault_injection.json](reports/m4_fault_injection.json), and [reports/m4_lean_axioms_audit.txt](reports/m4_lean_axioms_audit.txt).

| Dimension | Case 4A: Real Zenodo XDL Compilation | Case 4B: Incompatibility & Transitive Taint | Case 4C: Exothermic CSTR A–G Handoff |
| :--- | :--- | :--- | :--- |
| **Primary Data / Anchor & License** | Cronin et al. Zenodo XDL + hardware graphs (`10.5281/zenodo.15080399`, `CC-BY-4.0`) | NOAA CAMEO reactive groups (`17 U.S.C. § 105`) + PubChem PUG-View UN GHS + EU Reg. 2018/669 (`NaH`) | Module 1 Target C Henson–Seborg `ExothermicCSTR` (`FormalControl@cb298e60...`) + `cstrExample` structural cross-check (`31578b89...`) |
| **Tracked Data Footprint** | `137,670` B (`8` files under `data/raw/case_4a/`; manifest [manifest_4a_xdl.json](data/manifest_4a_xdl.json)) | `69,801` B (`2` files under `data/raw/case_4b/`; manifest [manifest_4b_rulebase.json](data/manifest_4b_rulebase.json)) | `20,077` B (`1` file under `data/raw/case_4c/`; manifest [manifest_4c_reactor.json](data/manifest_4c_reactor.json)) |
| **Emitted Sidecar Contracts** | `7` `protocol_spec@1`, `7` `protocol_cert@1`, `0` `protocol_ag_contract@1` | `15` `protocol_spec@1`, `15` `protocol_cert@1`, `0` `protocol_ag_contract@1` | `14` `protocol_spec@1`, `14` `protocol_cert@1`, `1` `protocol_ag_contract@1`, `1` `mechanism_ref@1` |
| **Compilation Verdicts** | `2` unlowered (`missing_input` / `not_run`); `7` `rejected_compile_error` (`2` lowered real XDL + `5` fault mutations) | `2` `compiled_safe`, `13` `rejected_compile_error` (`5` failure classes) | `1` `compiled_safe`, `13` `rejected_compile_error` (`12` LLM faults + `1` global-box/local-cert domain check) |
| **Lean 4 `v4.36.0` Coverage** | `6` theorems ([GeneratedProtoCertA.lean](lean/GeneratedProtoCertA.lean)); `7/7` emitted certs `verified` | `16` theorems ([GeneratedProtoCertB.lean](lean/GeneratedProtoCertB.lean)); `15/15` emitted certs `verified` | `21` theorems ([GeneratedProtoCertC.lean](lean/GeneratedProtoCertC.lean)); `14/14` emitted certs `verified` |
| **AC4 Fault Injection (`3/3` per Case)** | `FI-4A-1` overfill, `FI-4A-2` sealed overpressure, `FI-4A-3` Lean tamper (`exit 1`) — **`3/3` passed** | `FI-4B-1` transitive taint, `FI-4B-2` incompatible wash, `FI-4B-3` Lean tamper (`exit 1`) — **`3/3` passed** | `FI-4C-1` global `"cstr-full"` negative slack, `FI-4C-2` Stoessel `MTSR >= MTT`, `FI-4C-3` Lean tamper (`exit 1`) — **`3/3` passed** |

Across all three cases, Module 4 validates **`77`** contract records (`73` Module 4 sidecars [`36` `protocol_spec@1`, `36` `protocol_cert@1`, `1` `protocol_ag_contract@1`] plus `4` reused Module 0 `@1` records [`2` `mechanism_ref@1` and `2` `model_discrepancy_cert@1`], with `74` emitted records including Case 4C's `mechanism_ref@1`), passes **`79`** positive and **`106`** negative schema and cross-field checks (including `2` Module 3 `@1` compatibility controls), enforces **`5/5`** XML parser hardening rejections (`doctype`, `entity`, `external_entity`, `expansion`, `oversize` > `300,000` B), passes **`9/9`** AC4 fault injections (with **`3/3`** Lean tamper checks returning exit code `1`), passes **`10/10`** Python-vs-Lean differential `checkStep` audits (`reports/m4_summary.json["differential_checks"]`, covering edge cases plus `Separate` and `Filter`), resolves **`17/17`** primary literature citations ([data/bib_resolution.json](data/bib_resolution.json)), and audits **`59`** public Lean 4 `v4.36.0` theorems (`16` in `ProtocolFoundations`, `6` in `GeneratedProtoCertA`, `16` in `GeneratedProtoCertB`, `21` in `GeneratedProtoCertC`; `35` distinct certificate theorems across `36` verified certificates) depending exclusively on standard axioms `[propext, Classical.choice, Quot.sound]` with `0` forbidden tokens (`sorry`, `sorryAx`, `axiom`, `native_decide`, `Lean.ofReduceBool`).

---

## Quickstart Reproduction Commands

All commands below execute on CPU from `modules/m4_protocol_as_proof/`.

### 1. Environment Setup

```bash
uv sync
```

### 2. Full End-to-End CPU Reproduction & Audit

```bash
uv run python scripts/reproduce.py
```

[scripts/reproduce.py](scripts/reproduce.py) performs Draft 2020-12 meta-schema validation, runs the `5/5` XML hardening rejection suite, builds `ProtocolFoundations`, executes Cases 4A, 4B, and 4C (emitting Lean certificate modules, running all `9/9` AC4 fault injections including `3/3` tampered Lean builds), validates all `77` contract records (`79` positive / `106` negative schema checks), builds all four Lean 4 `v4.36.0` targets, runs the `59`-theorem `#print axioms` and forbidden-token audit, runs the `10/10` Python-vs-Lean differential `checkStep` audit (edge cases plus `Separate` and `Filter`), verifies citation resolution and repository hygiene (`0` CJK characters, `0` local absolute paths, `0` restricted Case 4B tokens, all tracked slices `<= 300,000` B), and regenerates the tracked audit files under `reports/`.

### 3. Standalone Lean 4 `v4.36.0` Kernel Build

```bash
cd lean && lake build ProtocolFoundations GeneratedProtoCertA GeneratedProtoCertB GeneratedProtoCertC
```

### 4. Per-Case Execution

```bash
uv run python -m src.case_4a_xdl_compiler
uv run python -m src.case_4b_incompatibility
uv run python -m src.case_4c_reactor_ag_handoff
```

---

## Directory Layout & Contract Schema Overview

- **`schemas/`** — Three additive Draft 2020-12 sidecar JSON Schemas reusing Module 3's reduced integer-pair exact rational encoding (`{"num": <int>, "den": <int >= 1>}`, `additionalProperties: false`), leaving all six immutable Module 0 `@1` schemas ([docs/m0_baseline.md](../../docs/m0_baseline.md)) and both Module 3 `@1` schemas ([modules/m3_physics_guardrails/README.md](../m3_physics_guardrails/README.md)) untouched:
  - [schemas/protocol_spec.v1.schema.json](schemas/protocol_spec.v1.schema.json) (`protocol_spec@1`): Benchmark domain, source format, manifest/rulebase SHA-256 digests, vessel/reagent/step counts, mandatory quench rate (Case 4B), `assumed_hardware_limits`, safety policy flags, and optional `mechanism_ref_id`/`graph_sha256`.
  - [schemas/protocol_cert.v1.schema.json](schemas/protocol_cert.v1.schema.json) (`protocol_cert@1`): Compile verdict (`compiled_safe` or `rejected_compile_error`), `steps_total`, `first_failing_step`, `violated_invariants`, deterministic `counterexample_witness`, `lean_theorem_name`, `lean_status`, and `provenance_tier`.
  - [schemas/protocol_ag_contract.v1.schema.json](schemas/protocol_ag_contract.v1.schema.json) (`protocol_ag_contract@1`): Normative Module 4 → Module 5 reactor handoff emitted strictly for `compiled_safe` reactor SOPs, binding `discrepancy_cert_id` and `linked_m1_audit_ref` JSON pointers, multi-phase `RatBox2` schedules, exact Stoessel parameters, single-hold ZOH-CBF/dropout budgets, compile-time guarantees, runtime assumptions, and emergency fallback trigger.
- **`src/`** — Clean-room parser, exact-rational operational engine, contract validators, Lean emitter, and case pipelines:
  - [src/contracts_m4.py](src/contracts_m4.py): Draft 2020-12 and cross-field validators for Module 4, Module 0, and Module 3 records.
  - [src/chemsop_ir.py](src/chemsop_ir.py): Exact-rational `ChemSOP-IR` AST, ideal-gas headspace pressure/thermal model, and small-step semantics engine.
  - [src/xdl_cleanroom_parser.py](src/xdl_cleanroom_parser.py): Hardened stdlib XML parser (`<= 300,000` B, pre-parse `<!DOCTYPE`/`<!ENTITY` rejection) and XDL-to-`ChemSOP-IR` lowering.
  - [src/rulebase_cleanroom.py](src/rulebase_cleanroom.py): Clean-room NOAA CAMEO reactive-group matrix and PubChem UN GHS loader with restricted-token hygiene assertion.
  - [src/reactor_ag_engine.py](src/reactor_ag_engine.py): Multi-phase `RatBox2` chaining, linked Module 1 Target C audit binding, Stoessel criticality, and A–G contract builder.
  - [src/lean_emitter_m4.py](src/lean_emitter_m4.py): Lean 4 `v4.36.0` module emitter, `lake build` runner, `#print axioms` collector, and forbidden-token scanner.
  - [src/case_4a_xdl_compiler.py](src/case_4a_xdl_compiler.py), [src/case_4b_incompatibility.py](src/case_4b_incompatibility.py), [src/case_4c_reactor_ag_handoff.py](src/case_4c_reactor_ag_handoff.py): End-to-end case drivers and AC4 fault-injection suites.
- **`lean/`** — Lean 4 `v4.36.0` + Mathlib `v4.36.0` kernel checker (`autoImplicit = false`, single local path dependency on `FormalChemLabM3` in [lean/lakefile.toml](lean/lakefile.toml)):
  - [lean/ProtocolFoundations.lean](lean/ProtocolFoundations.lean): `16` public theorems covering `RatBox2` containment/chaining, linked domain/residual soundness, Stoessel criticality, A–G handoff margins, step/trace soundness, completeness, refutation, capacity/pressure preservation, and monotonic taint propagation.
  - [lean/GeneratedProtoCertA.lean](lean/GeneratedProtoCertA.lean) (`6` theorems), [lean/GeneratedProtoCertB.lean](lean/GeneratedProtoCertB.lean) (`16` theorems), [lean/GeneratedProtoCertC.lean](lean/GeneratedProtoCertC.lean) (`21` theorems): Concrete per-case certificates using step-wise `decide` composition.
- **`data/`** — Provenance manifests, resolved bibliography, and tracked slices (every file strictly `<= 300,000` B; raw caches live only in gitignored `outputs/cache/`):
  - [data/manifest_4a_xdl.json](data/manifest_4a_xdl.json), [data/manifest_4b_rulebase.json](data/manifest_4b_rulebase.json), [data/manifest_4c_reactor.json](data/manifest_4c_reactor.json), [data/bib_resolution.json](data/bib_resolution.json)
  - `data/raw/case_4a/`, `data/raw/case_4b/`, `data/raw/case_4c/`
- **`scripts/`** — [scripts/reproduce.py](scripts/reproduce.py): Single-command CPU reproduction and hygiene checker.
- **`reports/`** — Tracked technical report and machine-readable verification audits:
  - [reports/m4_protocol_report.md](reports/m4_protocol_report.md) — Quantitative technical report across Cases 4A, 4B, and 4C
  - [reports/m4_summary.json](reports/m4_summary.json), [reports/m4_case4a_audit.json](reports/m4_case4a_audit.json), [reports/m4_case4b_audit.json](reports/m4_case4b_audit.json), [reports/m4_case4c_audit.json](reports/m4_case4c_audit.json)
  - [reports/m4_fault_injection.json](reports/m4_fault_injection.json), [reports/m4_lean_axioms_audit.txt](reports/m4_lean_axioms_audit.txt)
- **[FIDELITY_REVIEW.md](FIDELITY_REVIEW.md)** — Complete AC5 legal, scientific, modeling, and Trusted Computing Base fidelity audit.

---

## Licensing & Clean-Room Attribution

Module 4 maintains strict [Apache-2.0](../../LICENSE) compatibility across all code and tracked data:

- **Zenodo Real XDL Deposits (`CC-BY-4.0`)**: Primary procedures and hardware graphs originate from Cronin et al., *A Programmable Modular Robot for the Synthesis of Molecular Machines* (`10.5281/zenodo.15080399`, `CC-BY-4.0`, `7` source files totaling `129,410` B before credential stripping and invertible ASCII XML degree-sign encoding). Structural schema and dialect cross-checks reference `10.5281/zenodo.15235814` (`CC-BY-4.0`, `36,524` B) and `10.5281/zenodo.3955107` (`CC-BY-4.0`, `200,405` B), archived in gitignored `outputs/cache/` and checksummed in [data/manifest_4a_xdl.json](data/manifest_4a_xdl.json).
- **NOAA CAMEO Chemicals Public-Domain Reactivity Rules (`17 U.S.C. § 105`)**: Only US federal government public-domain reactive-group definitions (`68` groups) and pairwise reactivity documentation (`71` reviewed pairs) are used. All five third-party copyrighted subsets bundled in the CAMEO web application—**CAS Registry Numbers**, **NFPA 704**, **AEGLs**, **ERPGs**, and **DuPont** protective clothing data—are strictly excluded (`restricted_token_count = 0`).
- **PubChem PUG-View UN GHS & EU CLP Annex VI (`NaH`)**: Factual identifiers (IUPAC name, InChIKey, PubChem CID), standardized UN GHS H-code identifiers, and selected physical constants carry per-record provenance and SHA-256 digests in [data/manifest_4b_rulebase.json](data/manifest_4b_rulebase.json). Zero copyrighted ECHA narrative text or NITE-CMC regulatory tables are redistributed. Where PubChem PUG-View returns `HTTP 404` for GHS on `sodium hydride` (`CID 24758`), the missing status is logged verbatim (`pubchem_ghs_status = "http_404_missing"`) and `H260`/`H314` are attributed to Regulation (EC) 1272/2008 Annex VI as amended by Regulation (EU) 2018/669.
- **Explicitly Excluded Sources**: Module 4 never imports, forks, or redistributes `gitlab.com/croningroup/chemputer/xdl` (`AGPL-3.0` / commercial dual), `ord-data` (`CC-BY-SA-4.0`), `Opentrons/Protocols` (no license), `NFPA 704`, or *Bretherick's Handbook of Reactive Chemical Hazards*. The optional `ac-rad/xdl-generation` repository (`MIT`) was audited and omitted because file-level and upstream dataset rights were not independently established ([data/bib_resolution.json](data/bib_resolution.json)).

For the full assumption register, Lean kernel trust boundary, and empirical disclosures, see [FIDELITY_REVIEW.md](FIDELITY_REVIEW.md) and [reports/m4_protocol_report.md](reports/m4_protocol_report.md).
