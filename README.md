# FormalChemLab

English | [简体中文](README.zh-CN.md)

[![CI](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml/badge.svg)](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](pyproject.toml)
[![Version](https://img.shields.io/badge/Version-2.0.0-blue)](docs/architecture_v2.0.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-green)](LICENSE)

**FormalChemLab `v2.0.0`** is the experimental-facing formal-methods package of the FormalChem ecosystem: exact-rational contracts, static protocol-as-proof compilers for electrochemical cells, pulsed MEA operation, fixed-bed thermal reactors, and XDL synthesis, uncertainty/falsification/guardrail/runtime-filter engines, and Lean 4 `v4.36.0` verification bridges. It reconciles immutable, content-addressed JSON sidecars with `FormalChemGen` through a strict schema boundary with zero runtime coupling.

## Why FormalChemLab?

- **Exact rational `Fraction` arithmetic and 25 strict JSON schemas.** Contracts encode numbers as canonical reduced integer pairs or frozen `@1` rational tokens, set `additionalProperties: false`, reject binary floats, and are validated against `14` frozen `@1` schemas plus `11` additive `@2` schemas under JSON Schema Draft 2020-12.
- **Static protocol-as-proof compilers.** `electrochem_cell`, `reactor_thermal`, and `synthesis_xdl` verify operation order, voltage, current-density, temperature, pressure, dwell, and horizon limits before execution and reject unsafe SOPs with an explicit fault name (`missing_safe_shutdown`, `missing_depressurize_and_cool`, `voltage_limit_violation`, and others) without actuating hardware.
- **Zero-coupling `FormalChemGen` sidecar bridge.** `system_ref@2`, `experiment_observation@2`, `discovery_feedback@2`, and `protocol_ag_contract@2` cross repository boundaries as validated JSON; reconciliation reports material mismatches, barrier gaps, and per-pair incompatibility evidence without emitting a compatibility verdict. The pinned `ChemlibCatalog` tracks `521` `FormalChem` `v0.5.0` module entries and maps `25` `ChemPaperLib.*` references (`17` `chemlib` + `8` `formalchem`).
- **Honest feasibility-prototype scope with explicit `lean_status`.** Every emitted certificate records `lean_status` (`not_run` for static CLI compilation); the preserved `v1.0` `Modules 0–5` prototypes carry `245` audited Lean 4 `v4.36.0` theorems and never claim industrial safety certification.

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

- `demo-protocol` accepts `--domain electrochem`, `--domain pulsed`, or `--domain fixed-bed`. Each compiles `protocol_spec@2`, `protocol_cert@2`, and `protocol_ag_contract@2`, validates all three, and demonstrates static fault rejection (`missing_safe_shutdown` for `electrochem`/`pulsed`, `missing_depressurize_and_cool` for `fixed-bed`).
- `--out DIR` writes `protocol_spec.json`, `protocol_cert.json`, and `protocol_ag_contract.json`; every subcommand accepts `--json` for machine-readable output.
- `validate` checks FormalChemLab contracts (with optional `--system-id`) and external `FormalChemGen` `system_ref@2` files. Once you have a `FormalChemGen` `system_ref@2` file (see [docs/quickstart.md](docs/quickstart.md) for a runnable example), reconcile it against a protocol with `uv run formalchemlab reconcile <system_ref.json> outputs/demo_bed/protocol_ag_contract.json`.

```text
FormalChemLab 2.0.0
Schemas: 14 @1 + 11 @2 = 25
Pinned Chemlib modules: 521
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
    CHEMLIB["FormalChem/chemlib (read-only Lean 4 library, prebuilt .olean)"]
    GEN["FormalChemGen (inversion, robust optimization, OED, reports, Lean certificates)"]
    SIDECARS["Immutable JSON sidecars (system_ref@2, experiment_observation@2, discovery_feedback@2, protocol_ag_contract@2)"]
    LAB["FormalChemLab (contract registry, protocol compilers, engines, Lean 4 bridge)"]
    CHEMLIB -->|"prebuilt .olean modules"| GEN
    GEN -->|"export contracts"| SIDECARS
    SIDECARS -->|"ingest contracts"| GEN
    SIDECARS -->|"import contracts"| LAB
    LAB -->|"export contracts"| SIDECARS
```

`FormalChemGen` and `FormalChemLab` share no Python imports; every cross-repository record is validated against its explicit schema and anchored by a canonical JSON SHA-256 digest.

## Core Capabilities & Contract Surface (`v2.0.0`)

| Layer | Modules | Responsibility |
| --- | :---: | --- |
| `core` | 8 | Exact `Fraction` rationals, intervals, rational linear algebra, square-root bounds, subdivision, rational `exp`/`ln` enclosures, and Gronwall bounds |
| `contracts` | 5 | 25-schema `SchemaRegistry`, Draft 2020-12 validation, SHA-256 anchoring, lossless `migrate_v1_to_v2` / `recover_v1`, and `verify_contracts` (the only layer importing `jsonschema`) |
| `assumptions` | 2 | `AssumptionLedger` snapshots, upstream hypothesis namespace binding, and anti-weakening diffs |
| `bridge` | 6 | `FormalChemGen` sidecar readers and reconciler, OpenAlex pair counter-evidence collector, pinned `ChemlibCatalog`, and Lean instance verifier |
| `engines` | 14 | Uncertainty, falsification/OED, guardrail, monitoring, and protocol compilers (`electrochem_cell`, `reactor_thermal`, `synthesis_xdl`, ChemSOP-IR, rulebase, Lean emitter) |
| `adapters` | 6 | Dataset-independent CSV kinetics, polarization, and timeseries adapters, extxyz MLIP frames, and bounded XDL protocol extraction |
| `cli` facade | 3 | Public package exports (`__init__.py`), the `formalchemlab` command (`cli.py`), and `python -m formalchemlab` (`__main__.py`) |

All code outside `contracts` uses the Python standard library only; the `44`-module import graph is acyclic and checked by `verify_contracts.py`.

| Contract surface | Count | Contents |
| --- | :---: | --- |
| Frozen `@1` baseline (`schemas/v1`) | 14 | Module 0 core (`6`), Module 3 guardrails (`2`), Module 4 protocols (`3`), Module 5 filters/fallback (`3`); byte-identical to tag `v1.0.0` |
| Additive `@2` contracts (`schemas/v2`) | 11 | `assumption_ledger@2`, `experiment_observation@2`, `discrepancy_cert@2`, `falsification_oed@2`, `guardrail_cert@2`, `runtime_monitor_cert@2`, `protocol_spec@2`, `protocol_cert@2`, `protocol_ag_contract@2`, `fallback_event@2`, `discovery_feedback@2` |

| Protocol pack | Entry points | Static checks |
| --- | --- | --- |
| `electrochem_cell` | `compile_electrochem_protocol`; `pulsed_chronoamperometry`, `lsv_polarization`, `chronopotentiometry`, `eis_sweep`, `safe_cell_shutdown` | Dosing → conditioning → measurement(s) → shutdown order, voltage window and ceiling, current-density limit, pulse distinctness, dwell, horizon |
| `reactor_thermal` | `compile_fixed_bed_protocol`; `catalyst_reduction`, `pressurize_reactor`, `fixed_bed_catalysis`, `depressurize_and_cool` | Reduction → pressurization → catalytic holds → depressurize-and-cool order, bed temperature and pressure windows, GHSV match, reduction ceiling, dwell, horizon, `max_thermal_drive_K` |
| `synthesis_xdl` | `synthesis_xdl.parse_xdl` with the ChemSOP-IR rulebase | Bounded (`<= 300000` bytes) non-executing XDL lowering with vessel capacity, inventory, and incompatibility checks |

## Documentation (Diátaxis)

| Goal | Document |
| --- | --- |
| Hands-on CLI and API walkthrough (tutorial) | [5-Minute Quickstart & CLI/API Guide](docs/quickstart.md) |
| Layers, schemas, compilers, and verification contract (reference) | [v2.0 Architecture & Contract Reference](docs/architecture_v2.0.md) |
| Full documentation hub and v1.0 milestone archive | [Documentation Hub](docs/README.md) |
| Planned and completed capabilities | [Roadmap](ROADMAP.md), [Thematic Research Tracks](roadmap/README.md) |
| Governance, decisions, and contribution rules | [Governance](GOVERNANCE.md), [Decision Making](DECISION_MAKING.md), [Contributing](CONTRIBUTING.md) |
| AI-assisted verification policy and review gates | [AI Policy](AI-POLICY.md), [Review Rubrics](review/rubrics/README.md) |

## Verification & Completed `v1.0` Benchmarks

```bash
uv run python -B -m formalchemlab.contracts.verify_contracts
```

The verification entry point checks the `14` frozen `@1` schemas against `v1.0.0`, migrates `195` embedded audit records and `8` reconciled fixtures, runs `158` negative matrix checks over `655` mapped fields, confirms the `44`-module acyclic DAG, builds an isolated wheel (`14 + 11` schemas and pinned catalog), and enforces repository hygiene.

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

## Feasibility-Prototype Scope & License

FormalChemLab `v2.0.0` protocol compilers and the `Modules 1–5` suite are reproducible feasibility prototypes validated within declared physical assumptions, operating windows, sensor-noise models, and dataset slices. They do **not** constitute all-regime industrial safety certification and never replace physical relief devices, hardware interlocks, or site Environmental Health and Safety (EHS) qualification. Static compilation is non-actuating, and every certificate states its `lean_status` explicitly (`verified`, `failed`, or `not_run`) rather than implying kernel coverage.

Released under the [Apache License 2.0](LICENSE).
