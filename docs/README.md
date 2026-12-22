# FormalChemLab Documentation

This hub organizes the FormalChemLab `v2.0.0` documentation—including the completed `v3` bench-dispatch and wet-lab intake subsystem (`29` schemas, `59` modules, `577`-module `ChemlibCatalog`, and `SafeFalsify-LabBench`)—following the Diátaxis structure: tutorials for learning the workflow, reference material for architecture and contracts, and preserved `v1.0.0` module archives kept in place so existing links remain valid.

## Active Guides & Reference (`v2.0.0` + `v3` Subsystem)

| Goal | Document | Role |
| --- | --- | --- |
| Install the package and run the CLI and Python API | [Quickstart: CLI & Python API](quickstart.md) | Tutorial / how-to |
| Understand the `v3` dispatch/wet-lab architecture, 29-schema registry (`14 @1 + 11 @2 + 4 v3`), 59-module DAG, automated `577`-module `ChemlibCatalog`, and `SafeFalsify-LabBench` | [Architecture Reference `v3`](architecture_v3.md) | Reference |
| Understand the `v2.0.0` core layers, `@1`/`@2` contracts, protocol compilers, the `FormalChemGen` bridge, and the `v2.0` verification baseline | [Architecture Reference `v2.0.0`](architecture_v2.0.md) | Reference |
| Track completed `v2.0.0` / `v3` capabilities alongside the `v1.0` modules | [ROADMAP.md](../ROADMAP.md) | Roadmap |
| Browse the thematic research tracks | [roadmap/README.md](../roadmap/README.md) | Research roadmap |
| Read the Chinese homepage | [README.zh-CN.md](../README.zh-CN.md) | Overview |

## Verification & `SafeFalsify-LabBench` Baseline

### Contract, DAG, Catalog, & Wheel Verification

```bash
uv run python -B -m formalchemlab.contracts.verify_contracts
```

Checks the `14` frozen `@1` schemas (`schemas/v1/`, byte-identical to `v1.0.0`), `195` embedded records, `8` reconciled fixtures, the `v2` negative matrix (`158` checks over `655` fields), the `v3` matrix (`21` positive / `162` negative checks plus `3` canonical vectors, with `canonical_vectors.json` byte-identical to `FormalChemGen`), the `59`-module acyclic DAG (`engines` forbidden from importing `bridge`; only `contracts` imports `jsonschema`), the `577`-module automated `ChemlibCatalog` (`215` `chemlib v0.20.0 @ ac0b7dfe` + `362` `FormalChem @ 809c325a`, `521` legacy `ChemPaperLib.*` aliases preserved, `25` core references split `19` `chemlib` + `6` `formalchem`), isolated wheel build/unpack, and repository hygiene.

### `SafeFalsify-LabBench` (`synthetic_fixture_benchmark_only`, `lab_measured = 0`)

```bash
uv run python -B benchmarks/v3_safe_falsify/run_safe_falsify_bench.py
```

Synthetic fixture verification of the `v3` dispatch and wet-lab intake engines (`lab_measured = 0`):

- 4-domain unsafe protocol interception: `12/12` (`100%`)
- Safe protocol false blocks: `0/8` (`0%`)
- Hard-blocking reason codes covered: `14/14`
- Bench fault injections caught: `40/40`
- Discriminability retention: `47.50% -> 66.67%` (blocking accuracy `60% -> 100%`)
- Red-team wet-lab anomaly rejection: `7/7`
- Statistical-interval false falsification: `0/16` (`0%`)
- Hard-bound true falsification: `4/4` (`100%`)
- CLI flows verified: `4/4`

> **Scope & `not_run` boundaries:** `lab_measured = 0`; physical lab hardware actuation, real cryptographic signer identity / raw file custody (`verification_scope: "structural_and_digest_only_private_custody_required"`), and end-to-end Lean 4 proofs over `v3` protocols are `not_run`. Software verification never replaces hardware interlocks or EHS certification.

## Completed `v1.0` Benchmark Suite (Modules 1–5)

The five modules below are reproducible, end-to-end formally verified feasibility prototypes preserved unchanged since tag `v1.0.0`. Module 0 defines the baseline landscape and the six immutable `@1` schemas in [m0_baseline.md](m0_baseline.md).

| Module | Benchmark domains | Audited Lean 4 theorems | Documentation | Reproduction |
| --- | --- | :---: | --- | --- |
| Module 1 | ReSpecTh Arrhenius kinetics, PEM/AEM electrolysis, exothermic CSTR | `36` | [README](../modules/m1_uncertainty/README.md) · [Fidelity Review](../modules/m1_uncertainty/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m1_uncertainty/scripts/reproduce.py) |
| Module 2 | MoVTeNb ODHE, PEMWE/NiFe LDH OER, BFF83 sequential OED | `50` | [README](../modules/m2_falsification_oed/README.md) · [Fidelity Review](../modules/m2_falsification_oed/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m2_falsification_oed/scripts/reproduce.py) |
| Module 3 | Grambow DFT reactions, RMG Wegscheider/Hess cycles, rMD17 uracil MLIP | `64` | [README](../modules/m3_physics_guardrails/README.md) · [Fidelity Review](../modules/m3_physics_guardrails/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m3_physics_guardrails/scripts/reproduce.py) |
| Module 4 | Zenodo XDL synthesis, CAMEO/PubChem incompatibility, exothermic CSTR SOP | `59` | [README](../modules/m4_protocol_as_proof/README.md) · [Fidelity Review](../modules/m4_protocol_as_proof/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m4_protocol_as_proof/scripts/reproduce.py) |
| Module 5 | Exothermic CSTR filter, 20-h AEM durability, distillation mini-plant | `36` | [README](../modules/m5_online_safety_filters/README.md) · [Fidelity Review](../modules/m5_online_safety_filters/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m5_online_safety_filters/scripts/reproduce.py) |

Total audited Lean 4 `v4.36.0` theorems: `36 + 50 + 64 + 59 + 36 = 245`. Each module reproduces end to end on CPU from tracked data slices (`<= 300 KB` per file):

```bash
cd modules/<module_dir>
uv sync
uv run python scripts/reproduce.py
```

Add `--skip-lean` to run only the Python pipelines and JSON contract checks. For a standalone kernel build, run `cd lean && lake build` inside the module directory with Lean `v4.36.0` on `PATH`.

## Governance & Review

- [GOVERNANCE.md](../GOVERNANCE.md) — repository stewardship, two-tier quality and promotion model, and ecosystem boundaries.
- [DECISION_MAKING.md](../DECISION_MAKING.md) — Tier 1–3 change-control gates, anti-weakening invariant, and versioning policy.
- [CONTRIBUTING.md](../CONTRIBUTING.md) — contribution workflow, clean-room provenance, and review expectations.
- [AI-POLICY.md](../AI-POLICY.md) — immutable statements, evidence-versus-proof separation, and zero-fabrication policy.
- [review/rubrics/README.md](../review/rubrics/README.md) — short-circuiting adversarial review rubrics.

## Historical Design & Milestone Plans

The documents below are preserved as planning and baseline archives for provenance. For current behavior, use [architecture_v3.md](architecture_v3.md), [architecture_v2.0.md](architecture_v2.0.md), and [quickstart.md](quickstart.md).

| Document | Role |
| --- | --- |
| [m0_baseline.md](m0_baseline.md) | Module 0 landscape audit and immutable core `@1` schema baseline |
| [m1_uncertainty_plan.md](m1_uncertainty_plan.md) | Module 1 research plan (uncertainty, intervals, discrepancy) |
| [m2_falsification_oed_plan.md](m2_falsification_oed_plan.md) | Module 2 research plan (falsification and OED) |
| [m3_physics_guardrails_plan.md](m3_physics_guardrails_plan.md) | Module 3 research plan (physics guardrails) |
| [m4_protocol_as_proof_plan.md](m4_protocol_as_proof_plan.md) | Module 4 research plan (protocol-as-proof) |
| [m5_online_safety_filters_plan.md](m5_online_safety_filters_plan.md) | Module 5 research plan (online safety filters) |
| [v2_refactor_architecture_plan.md](v2_refactor_architecture_plan.md) | `v2.0` refactoring design plan superseded by the implemented package |
| [v2_spike_report.md](v2_spike_report.md) | `PR-V2-1` Lean 4 dual-target build spike report |

## Reading Paths

| If you want to... | Start with | Then read |
| --- | --- | --- |
| Run FormalChemLab in five minutes | [Quickstart](quickstart.md) | [Architecture Reference `v3`](architecture_v3.md), [Architecture Reference `v2.0.0`](architecture_v2.0.md) |
| Inspect `v3` bench-capability dispatch, attested wet-lab intake, and `SafeFalsify-LabBench` | [Architecture Reference `v3`](architecture_v3.md) | [GOVERNANCE.md](../GOVERNANCE.md), [Review Rubrics](../review/rubrics/README.md) |
| Audit `@1`/`@2` contracts and compiler invariants | [Architecture Reference `v2.0.0`](architecture_v2.0.md) | [GOVERNANCE.md](../GOVERNANCE.md), [Review Rubrics](../review/rubrics/README.md) |
| Reproduce the `v1.0` benchmarks | Module 1–5 table above | [ROADMAP.md](../ROADMAP.md) |
| Propose a new capability | [roadmap/README.md](../roadmap/README.md) | [DECISION_MAKING.md](../DECISION_MAKING.md) |

## Command-Line Quick Reference

| Command | Purpose |
| --- | --- |
| `formalchemlab info [--json]` | Show version (`2.0.0`), schema counts (`14 v1 + 11 v2 + 4 v3 = 29`), pinned Chemlib module count (`577`), and protocol domains (`--json` also emits `catalog_meta`) |
| `formalchemlab demo-protocol --domain {electrochem,pulsed,fixed-bed} [--out DIR]` | Compile a simulated protocol, validate all three `@2` contracts, and confirm fault rejection |
| `formalchemlab validate PATH [--system-id ID]` | Validate a FormalChemLab contract or external `FormalChemGen` `system_ref@2` |
| `formalchemlab migrate PATH --system-id ID --provenance-tier TIER [--out FILE]` | Upgrade a frozen `@1` contract to `@2` with explicit provenance and linked digests |
| `formalchemlab reconcile SYSTEM_REF PROTOCOL [--out FILE]` | Compare a `FormalChemGen` `system_ref@2` with a `protocol_ag_contract@2` |
| `formalchemlab protocol-compile --domain {electrochem_cell,reactor_thermal} --inputs INPUTS_JSON [--out DIR] [--json]` | Compile `protocol_spec@2`, `protocol_cert@2`, and `protocol_ag_contract@2` from a JSON input bundle, stripping dispatch context keys and validating all three records against `system_id` |
| `formalchemlab dispatch-compile` | Forward bench-capability projection against `bench_capability@1` with mandatory domain recompilation, 4-digest rebinding, 16-code taxonomy, `blocked > draft_only > dispatchable` status hierarchy, `can_auto_dispatch=false`, `requires_human_approval=true`, and discriminability retention check |
| `formalchemlab wetlab-validate` | Structural, digest, attestation, and hygiene validation for `wetlab_return_bundle@1` (defaults to `allow_test_fixtures=False`) |
| `formalchemlab wetlab-ingest` | Validated wet-lab intake emitting `experiment_observation@2` records and `wetlab_intake_receipt@1` (defaults to `allow_test_fixtures=False`; `--verified-at` clock overrides require `--allow-test-fixtures`; zero `include_quarantined` bypass) |
| `formalchemlab wetlab-falsify` | Receipt-bound graded falsification (`falsify_wetlab_observations`) over exact rational intervals emitting `discrepancy_cert@2`, `falsification_oed@2`, and `discovery_feedback@2` (hard-bound disjointness yields deterministic falsification while statistical intervals yield `inconsistent_at_coverage` only; JSON `allow_unattested_fixture_simulation` hard-rejected, gated exclusively by `--allow-test-fixtures`) |

Return to the [project README](../README.md).
