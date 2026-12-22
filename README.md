# FormalChemLab

English | [简体中文](README.zh-CN.md)

[![CI](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml/badge.svg)](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](pyproject.toml)
[![Version](https://img.shields.io/badge/Version-2.0.0-blue)](docs/architecture_v2.0.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-green)](LICENSE)

**FormalChemLab `v2.0.0`** (including the completed **`v3` bench-dispatch and wet-lab intake contract & execution subsystem**, see [docs/architecture_v3.md](docs/architecture_v3.md)) is the experimental-facing formal-methods package of the FormalChem ecosystem: exact-rational contracts, static protocol-as-proof compilers for electrochemical cells, pulsed MEA operation, fixed-bed thermal reactors, and XDL synthesis, uncertainty/falsification/guardrail/runtime-filter engines, forward bench-capability dispatch projection, replay-resistant attested wet-lab intake with graded falsification, and Lean 4 `v4.36.0` verification bridges. It reconciles immutable, content-addressed JSON sidecars with `FormalChemGen` and external laboratory platforms through a strict schema boundary with zero runtime coupling.

## Why FormalChemLab?

- **Exact rational `{num, den}` arithmetic and 29 strict JSON schemas.** Contracts encode numbers as canonical reduced `{num, den}` integer pairs or frozen `@1` rational tokens, set `additionalProperties: false`, reject binary floats, and validate against `14` frozen `@1` schemas (`schemas/v1/`), `11` additive `@2` schemas (`schemas/v2/`), and `4` public `v3` schemas (`schemas/v3/`: `bench_capability@1`, `protocol_dispatch_package@1`, `wetlab_return_bundle@1`, `wetlab_intake_receipt@1`) under a restricted 26-keyword JSON Schema Draft 2020-12 subset, with cross-repo `canonical_vectors.json` byte-identical with `FormalChemGen`.
- **Static protocol-as-proof compilers and `v3` forward bench-capability dispatch.** `electrochem_cell`, `reactor_thermal`, and `synthesis_xdl` verify operation order, voltage, current-density, temperature, pressure, dwell, and horizon limits before execution and reject unsafe SOPs with an explicit fault name (`missing_safe_shutdown`, `missing_depressurize_and_cool`, `voltage_limit_violation`, and others) without actuating hardware. The `v3` `engines/dispatch/` subsystem projects candidate protocols against declared `bench_capability@1` envelopes with mandatory domain recompilation, 4-digest rebinding, a 16-code reason taxonomy, strict `blocked > draft_only > dispatchable` status ordering, `can_auto_dispatch=false`, `requires_human_approval=true`, and discriminability retention checks.
- **Zero-coupling `FormalChemGen` sidecar bridge, attested wet-lab intake, and automated `ChemlibCatalog`.** `system_ref@2`, `experiment_observation@2`, `discovery_feedback@2`, and `protocol_ag_contract@2` cross repository boundaries as validated JSON; reconciliation reports material mismatches, barrier gaps, and per-pair incompatibility evidence without emitting a compatibility verdict. On the return path, `engines/wetlab/` validates `wetlab_return_bundle@1` artifacts (defaulting to `allow_test_fixtures=False` with zero `include_quarantined` bypass), issues `wetlab_intake_receipt@1`, and performs graded falsification into `@2` artifacts—distinguishing deterministic hard-bound disjointness from statistical intervals (`inconsistent_at_coverage` only). The automated `ChemlibCatalog` (`bridge/refresh_catalog.py`) pins `577` modules (`215` `chemlib v0.20.0 @ ac0b7dfe` + `362` `FormalChem @ 809c325a`), preserves `100%` of `521` legacy `ChemPaperLib.*` aliases, and splits `25` core references (`19` `chemlib` + `6` `formalchem`).
- **Honest feasibility-prototype scope with explicit `lean_status` and `not_run` boundaries.** Every emitted certificate records `lean_status` (`not_run` for static CLI compilation); the preserved `v1.0` `Modules 1–5` prototypes carry `245` audited Lean 4 `v4.36.0` theorems. The `SafeFalsify-LabBench` suite is explicitly `synthetic_fixture_benchmark_only` (`lab_measured = 0`), while physical lab hardware actuation, real cryptographic signer identity / raw file custody (`verification_scope: "structural_and_digest_only_private_custody_required"`), and end-to-end Lean 4 proofs over `v3` protocols remain `not_run`.

## 60-Second Quickstart (CLI & Python API)

```bash
git clone https://github.com/FormalChem/FormalChemLab.git
cd FormalChemLab
uv sync
```

`uv sync` installs Python 3.11+ and the single runtime dependency `jsonschema>=4.23`; `pip install -e .` installs the same package and the `formalchemlab` command without `uv`.

```bash
uv run formalchemlab info
uv run formalchemlab demo-protocol --domain fixed-bed --out outputs/demo_bed
uv run formalchemlab validate outputs/demo_bed/protocol_cert.json
```

- `info` displays version, schema totals (`14 v1 + 11 v2 + 4 v3 = 29`), pinned Chemlib module count (`577`), and protocol domains; `formalchemlab info --json` also emits `catalog_meta`.
- `demo-protocol` accepts `--domain electrochem`, `--domain pulsed`, or `--domain fixed-bed`. Each compiles `protocol_spec@2`, `protocol_cert@2`, and `protocol_ag_contract@2`, validates all three, and demonstrates static fault rejection (`missing_safe_shutdown` for `electrochem`/`pulsed`, `missing_depressurize_and_cool` for `fixed-bed`).
- `--out DIR` writes `protocol_spec.json`, `protocol_cert.json`, and `protocol_ag_contract.json`; every subcommand accepts `--json` for machine-readable output.
- `validate` checks FormalChemLab contracts (with optional `--system-id`) and external `FormalChemGen` `system_ref@2` files. Once you have a `FormalChemGen` `system_ref@2` file (see [docs/quickstart.md](docs/quickstart.md) for a runnable example), reconcile it against a protocol with `uv run formalchemlab reconcile <system_ref.json> outputs/demo_bed/protocol_ag_contract.json`.
- For `v3` cross-engine protocol compilation, bench-capability projection, wet-lab return intake, and receipt-bound graded falsification, the CLI provides `formalchemlab protocol-compile`, `formalchemlab dispatch-compile`, `formalchemlab wetlab-validate`, `formalchemlab wetlab-ingest`, and `formalchemlab wetlab-falsify` (see [docs/architecture_v3.md](docs/architecture_v3.md) and [docs/README.md](docs/README.md)).

```text
FormalChemLab 2.0.0
Schemas: 14 v1 + 11 v2 + 4 v3 = 29
Pinned Chemlib modules: 577
Protocol domains: electrochem_cell, reactor_thermal, synthesis_xdl
fixed-bed: compiled_safe (static checks, provenance: simulated_benchmark, Lean: not_run)
Validated: protocol_spec@2, protocol_cert@2, protocol_ag_contract@2
Rejected fault: missing_depressurize_and_cool
```

```python
from formalchemlab import compile_fixed_bed_protocol, reactor_thermal as rt, validate_contract

fixed = dict(temperature_K=543, pressure_bar=90, space_velocity_per_h=35000)
steps = [rt.catalyst_reduction(673, 300, 1), rt.pressurize_reactor(90),
         rt.fixed_bed_catalysis(**fixed, duration_s=60), rt.depressurize_and_cool()]
spec, cert, ag = compile_fixed_bed_protocol(
    steps, system_id="bed-demo", spec_id="bed-spec", cert_id="bed-cert", contract_id="bed-ag",
    provenance_tier="simulated_benchmark", operating_setpoints=fixed,
    feed_material_ids=["CO2", "H2"], catalyst_material_ids=["CuMn_Al2O3"],
    bed_temp_K=(540, 550), temp_ceiling_K=560, reduction_temp_ceiling_K=673,
    reactor_pressure_bar=(85, 95), pressure_ceiling_bar=100, max_thermal_drive_K=20,
    horizon_s=120, dwell_s=30)
assert cert["verdict"] == "compiled_safe" and ag["schema"] == "protocol_ag_contract@2"
for record in (spec, cert, ag):
    validate_contract(record, system_id="bed-demo")
```

## How FormalChemLab Fits the FormalChem Ecosystem

```mermaid
flowchart LR
    CHEMLIB["FormalChem/chemlib & FormalChem/FormalChem (pinned Lean 4 libraries, prebuilt .olean)"]
    GEN["FormalChemGen (inversion, robust optimization, OED, reports, Lean certificates)"]
    SIDECARS["Immutable JSON sidecars (system_ref@2, experiment_observation@2, discovery_feedback@2, protocol_ag_contract@2)"]
    LAB["FormalChemLab (29-schema registry, protocol compilers, v3 dispatch & wet-lab engines, Lean 4 bridge)"]
    EXT["External laboratory platforms (bench_capability@1, protocol_dispatch_package@1, wetlab_return_bundle@1, wetlab_intake_receipt@1)"]
    CHEMLIB -->|"prebuilt .olean modules"| GEN
    CHEMLIB -->|"577-module ChemlibCatalog"| LAB
    GEN -->|"export contracts"| SIDECARS
    SIDECARS -->|"ingest contracts"| GEN
    SIDECARS -->|"import contracts"| LAB
    LAB -->|"export contracts"| SIDECARS
    EXT -->|"bench_capability@1 & wetlab_return_bundle@1"| LAB
    LAB -->|"protocol_dispatch_package@1 & wetlab_intake_receipt@1"| EXT
```

`FormalChemGen` and `FormalChemLab` share no Python imports; every cross-repository record is validated against its explicit schema, anchored by a canonical JSON SHA-256 digest, and verified against a cross-repo `canonical_vectors.json` byte-identical with `FormalChemGen`.

## Core Capabilities & Contract Surface (`v2.0.0` + `v3` Subsystem)

| Layer | Modules | Responsibility |
| --- | :---: | --- |
| `core` | 8 | Exact `Fraction` rationals, intervals, rational linear algebra, square-root bounds, subdivision, rational `exp`/`ln` enclosures, and Gronwall bounds |
| `contracts` | 7 | 29-schema `SchemaRegistry` (`registry.py`), restricted 26-keyword Draft 2020-12 validation, SHA-256 anchoring, lossless `migrate_v1_to_v2` / `recover_v1`, `v3_checks.py`, `compatibility.py`, and `verify_contracts.py` (the only layer importing `jsonschema`) |
| `assumptions` | 2 | `AssumptionLedger` snapshots, upstream hypothesis namespace binding, and anti-weakening diffs |
| `bridge` | 8 | `FormalChemGen` sidecar readers and reconciler, OpenAlex pair counter-evidence collector, automated `ChemlibCatalog` (`refresh_catalog.py`, `_catalog.py`, `chemlib_catalog.py` with `catalog_anchor.json` & `module_map.json`), and Lean instance verifier |
| `engines` | 25 | Uncertainty, falsification/OED, guardrail, monitoring, protocol compilers (`electrochem_cell`, `reactor_thermal`, `synthesis_xdl`, ChemSOP-IR, rulebase, Lean emitter), `engines/dispatch/` (forward bench-capability projection & discriminability-preserving compilation), and `engines/wetlab/` (replay-resistant attested intake & graded falsification) |
| `adapters` | 6 | Dataset-independent CSV kinetics, polarization, and timeseries adapters, extxyz MLIP frames, and bounded XDL protocol extraction |
| `cli` facade | 3 | Public package exports (`__init__.py`), the `formalchemlab` command (`cli.py`), and `python -m formalchemlab` (`__main__.py`) |

All code outside `contracts` uses the Python standard library only; `engines` is forbidden from importing `bridge`; the `59`-module import graph is an acyclic DAG verified by `verify_contracts.py`.

| Contract surface | Count | Contents |
| --- | :---: | --- |
| Frozen `@1` baseline (`schemas/v1/`) | 14 | Module 0 core (`6`), Module 3 guardrails (`2`), Module 4 protocols (`3`), Module 5 filters/fallback (`3`); byte-identical to tag `v1.0.0` |
| Additive `@2` contracts (`schemas/v2/`) | 11 | `assumption_ledger@2`, `experiment_observation@2`, `discrepancy_cert@2`, `falsification_oed@2`, `guardrail_cert@2`, `runtime_monitor_cert@2`, `protocol_spec@2`, `protocol_cert@2`, `protocol_ag_contract@2`, `fallback_event@2`, `discovery_feedback@2` |
| Public `v3` dispatch & wet-lab contracts (`schemas/v3/`) | 4 | `bench_capability@1`, `protocol_dispatch_package@1`, `wetlab_return_bundle@1`, `wetlab_intake_receipt@1` (restricted 26-keyword Draft 2020-12 subset, exact `{num, den}` rationals, `additionalProperties: false`, zero binary floats) |

| Protocol pack | Entry points | Static checks |
| --- | --- | --- |
| `electrochem_cell` | `compile_electrochem_protocol`; `pulsed_chronoamperometry`, `lsv_polarization`, `chronopotentiometry`, `eis_sweep`, `safe_cell_shutdown` | Dosing → conditioning → measurement(s) → shutdown order, voltage window and ceiling, current-density limit, pulse distinctness, dwell, horizon |
| `reactor_thermal` | `compile_fixed_bed_protocol`; `catalyst_reduction`, `pressurize_reactor`, `fixed_bed_catalysis`, `depressurize_and_cool` | Reduction → pressurization → catalytic holds → depressurize-and-cool order, bed temperature and pressure windows, GHSV match, reduction ceiling, dwell, horizon, `max_thermal_drive_K` |
| `synthesis_xdl` | `synthesis_xdl.parse_xdl` with the ChemSOP-IR rulebase | Bounded (`<= 300000` bytes) non-executing XDL lowering with vessel capacity, inventory, and incompatibility checks |

### `v3` Bench-Dispatch & Wet-Lab Intake CLI Subcommands

| Subcommand | Role & enforced invariants |
| --- | --- |
| `formalchemlab protocol-compile` | `--domain {electrochem_cell,reactor_thermal} --inputs INPUTS_JSON [--out DIR] [--json]`: compiles `protocol_spec@2`, `protocol_cert@2`, and `protocol_ag_contract@2` from a JSON input bundle, stripping dispatch context metadata keys consistently with `engines/dispatch/_binding.py`, rejecting unknown keys and private-path fields, and validating all three `@2` records against `system_id` |
| `formalchemlab dispatch-compile` | Forward bench-capability projection against `bench_capability@1` with mandatory domain recompilation and 4-digest rebinding, 16-code taxonomy, `blocked > draft_only > dispatchable` precedence, `can_auto_dispatch=false`, `requires_human_approval=true`, and discriminability retention check |
| `formalchemlab wetlab-validate` | Structural, digest, attestation, and hygiene validation for `wetlab_return_bundle@1`; defaults to `allow_test_fixtures=False` |
| `formalchemlab wetlab-ingest` | `BUNDLE_JSON --license LICENSE [--custody-ref CUSTODY_REF] [--verified-at ISO] [--allow-test-fixtures] [--out-dir DIR] [--json]`: validated intake emitting `experiment_observation@2` records and `wetlab_intake_receipt@1`; defaults to `allow_test_fixtures=False`, provides zero `include_quarantined` bypass, and requires `--allow-test-fixtures` for `--verified-at` clock overrides (otherwise hard-rejected with `ValueError`) to support deterministic `receipt_id` reproduction on offline synthetic fixtures |
| `formalchemlab wetlab-falsify` | `BUNDLE_JSON [--allow-test-fixtures] [--out-dir DIR] [--json]`: receipt-bound graded falsification (`falsify_wetlab_observations`) over exact rational intervals (`models` and optional `designs`), emitting `discrepancy_cert@2`, `falsification_oed@2`, and `discovery_feedback@2`; separates hard-bound contrapositive refutation (`falsified_ref_ids`) from statistical coverage tension (`inconsistent_at_coverage` only), hard-rejects any `allow_unattested_fixture_simulation` key inside the JSON payload, and gates fixture simulation exclusively via `--allow-test-fixtures` (default `False`) |
| `formalchemlab info --json` | Emits machine-readable package metadata including schema counts (`14 + 11 + 4 = 29`), protocol domains, and `catalog_meta` (`577` modules across `chemlib v0.20.0 @ ac0b7dfe` and `FormalChem @ 809c325a`) |

## Documentation (Diátaxis)

| Goal | Document |
| --- | --- |
| Hands-on CLI and API walkthrough (tutorial) | [5-Minute Quickstart & CLI/API Guide](docs/quickstart.md) |
| `v3` dispatch/wet-lab contracts, 59-module DAG, catalog automation, and `SafeFalsify-LabBench` (reference) | [v3 Architecture & Contract Reference](docs/architecture_v3.md) |
| `v2.0` core layers, `@1`/`@2` schemas, compilers, and verification baseline (reference) | [v2.0 Architecture & Contract Reference](docs/architecture_v2.0.md) |
| Full documentation hub and v1.0 milestone archive | [Documentation Hub](docs/README.md) |
| Planned and completed capabilities | [Roadmap](ROADMAP.md), [Thematic Research Tracks](roadmap/README.md) |
| Governance, decisions, and contribution rules | [Governance](GOVERNANCE.md), [Decision Making](DECISION_MAKING.md), [Contributing](CONTRIBUTING.md) |
| AI-assisted verification policy and review gates | [AI Policy](AI-POLICY.md), [Review Rubrics](review/rubrics/README.md) |

## Verification, `SafeFalsify-LabBench`, & Completed `v1.0` Benchmarks

```bash
uv run python -B -m formalchemlab.contracts.verify_contracts
```

The verification entry point checks the `14` frozen `@1` schemas against `v1.0.0`, migrates `195` embedded audit records and `8` reconciled fixtures, runs the `v2` negative matrix (`158` checks over `655` fields) and the `v3` matrix (`21` positive / `162` negative checks plus `3` canonical vectors), confirms the `59`-module acyclic DAG (including `engines` isolation from `bridge`) and the `577`-module `ChemlibCatalog`, builds and unpacks an isolated wheel (`14 + 11 + 4 = 29` schemas and pinned catalog), and enforces repository hygiene.

### `SafeFalsify-LabBench` (`synthetic_fixture_benchmark_only`, `lab_measured = 0`)

```bash
uv run python -B benchmarks/v3_safe_falsify/run_safe_falsify_bench.py
```

All metrics below are measured on deterministic synthetic fixtures (`lab_measured = 0`; no physical laboratory hardware actuation):

| Metric | Result |
| --- | --- |
| 4-domain unsafe protocol interception | `12/12` (`100%`) |
| Safe protocol false blocks | `0/8` (`0%`) |
| Hard-blocking reason codes exercised | `14/14` |
| Bench fault injections caught | `40/40` |
| Discriminability retention (blocking accuracy) | `47.50% -> 66.67%` (`60% -> 100%`) |
| Red-team wet-lab anomaly rejection | `7/7` |
| Statistical-interval false falsification | `0/16` (`0%`) |
| Hard-bound true falsification | `4/4` (`100%`) |
| CLI flows verified | `4/4` |
| Cross-engine CLI interop (`cli.interop`) | Verified in `run_safe_falsify_bench.py` (`protocol-compile`, `wetlab-ingest --verified-at` clock-override rejection & deterministic `receipt_id` reproduction, and `wetlab-falsify` default fixture rejection + explicit authorized falsification; byte-identical across consecutive reruns at `8,951` bytes, `lab_measured = 0`) |

### Completed `v1.0` Lean 4 Benchmark Suite (`Modules 1–5`)

The preserved `v1.0` feasibility-prototype benchmark suite under `modules/` contains `245` audited Lean 4 `v4.36.0` theorems across five modules, each reproducible on CPU from tracked data slices (`<= 300 KB` per file). Full links, reproduction commands, and fidelity reviews are in [docs/README.md](docs/README.md).

| Module | Scope | Audited Lean 4 theorems | Links |
| --- | --- | :---: | --- |
| Module 1 | Measurement uncertainty, interval arithmetic, model discrepancy | `36` | [README](modules/m1_uncertainty/README.md) |
| Module 2 | Contrapositive falsification and discriminative OED | `50` | [README](modules/m2_falsification_oed/README.md) |
| Module 3 | Physics guardrails for chemical foundation models and MLIPs | `64` | [README](modules/m3_physics_guardrails/README.md) |
| Module 4 | Protocol-as-proof chemical SOP compiler and A–G handoff | `59` | [README](modules/m4_protocol_as_proof/README.md) |
| Module 5 | Online safety filters and runtime residual monitoring | `36` | [README](modules/m5_online_safety_filters/README.md) |

```bash
cd modules/<module_dir>
uv sync
uv run python scripts/reproduce.py
```

## Feasibility-Prototype Scope, `not_run` Boundaries, & License

FormalChemLab `v2.0.0` (including the `v3` dispatch and wet-lab intake subsystem) and the `Modules 1–5` suite are reproducible feasibility prototypes validated within declared physical assumptions, operating windows, sensor-noise models, and dataset or synthetic fixture slices. They do **not** constitute all-regime industrial safety certification and never replace physical relief devices, hardware interlocks, or site Environmental Health and Safety (EHS) qualification. Static compilation and `dispatch-compile` are non-actuating (`can_auto_dispatch=false`, `requires_human_approval=true`), and every certificate states its `lean_status` explicitly (`verified`, `failed`, or `not_run`) rather than implying kernel coverage.

Explicit `not_run` and non-measured boundaries for the current `v3` subsystem:
- `lab_measured = 0`: `SafeFalsify-LabBench` is `synthetic_fixture_benchmark_only`.
- Physical laboratory hardware actuation: `not_run`.
- Real cryptographic signer identity and raw file custody (`verification_scope: "structural_and_digest_only_private_custody_required"`): `not_run`.
- End-to-end Lean 4 proofs over `v3` protocols: `not_run`.

Released under the [Apache License 2.0](LICENSE).
