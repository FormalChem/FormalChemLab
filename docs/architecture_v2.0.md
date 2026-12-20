# FormalChemLab `v2.0.0` Architecture & Contract Reference

FormalChemLab `v2.0.0` consolidates the experimental-facing verification bridge into a single installable Python package, `formalchemlab`, while preserving the frozen `v1.0.0` module suite (`modules/m1_uncertainty` through `modules/m5_online_safety_filters`) and all `14` `@1` JSON schemas byte-for-byte. The package exposes exact-rational contracts, static protocol-as-proof compilers, verification engines, Lean 4 `v4.36.0` bridges, and zero-coupling reconciliation with `FormalChemGen`.

## 1. Package Layering & Import DAG

The source tree under `src/formalchemlab/` contains `44` Python modules across six layers plus a CLI facade. The import graph is acyclic and enforced by `verify_contracts.py`; only `contracts` may import `jsonschema`, and every other module uses the Python standard library.

```mermaid
flowchart TD
    CLI["cli facade: __init__.py, cli.py, __main__.py"]
    ADAPTERS["adapters (6 modules)"]
    ENGINES["engines (14 modules, incl. protocols/)"]
    BRIDGE["bridge (6 modules)"]
    ASSUMPTIONS["assumptions (2 modules)"]
    CONTRACTS["contracts (5 modules; only jsonschema user)"]
    CORE["core (8 modules; stdlib only)"]
    CLI --> ADAPTERS
    CLI --> ENGINES
    CLI --> BRIDGE
    CLI --> ASSUMPTIONS
    CLI --> CONTRACTS
    CLI --> CORE
    ADAPTERS --> CONTRACTS
    ADAPTERS --> CORE
    ENGINES --> ASSUMPTIONS
    ENGINES --> CONTRACTS
    ENGINES --> CORE
    BRIDGE --> ASSUMPTIONS
    BRIDGE --> CONTRACTS
    BRIDGE --> CORE
    ASSUMPTIONS --> CONTRACTS
    ASSUMPTIONS --> CORE
    CONTRACTS --> CORE
```

| Layer | Files | Responsibility |
| --- | --- | --- |
| `core` | `gronwall.py`, `intervals.py`, `rat_sqrt.py`, `rational_linalg.py`, `rationals.py`, `subdivision.py`, `transcendentals.py`, `__init__.py` | Exact `Fraction` codec (`canonical_rat`, `obj_to_rat`, `parse_rat`), `RatInterval`, rational Farkas witness checking, rational square-root bounds, box subdivision, rational `exp`/`ln` enclosures, and Gronwall bounds |
| `contracts` | `registry.py`, `migrate.py`, `provenance.py`, `verify_contracts.py`, `__init__.py` | `SchemaRegistry` loading `schemas/v1` and `schemas/v2`, semantic validation, canonical SHA-256 anchoring, lossless `migrate_v1_to_v2` / `recover_v1`, and the repository verification entry point |
| `assumptions` | `ledger.py`, `__init__.py` | `AssumptionLedger` snapshots, upstream hypothesis namespace binding (`Chemlib.`, `FormalChem.`, `ControlPaperLib.`), and `diff_assumptions_anti_weakening` |
| `bridge` | `formalchemgen_sidecar.py`, `pair_evidence.py`, `chemlib_catalog.py`, `lean_verifier.py`, `__init__.py`, `__main__.py` | `FormalChemGen` sidecar readers and reconciler, OpenAlex counter-evidence collection, pinned `ChemlibCatalog`, and Lean instance verification |
| `engines` | `uncertainty.py`, `falsification.py`, `guardrails.py`, `monitoring.py`, `_lean.py`, `protocols/{chemsop_ir,contracts,electrochem_cell,lean_emitter,reactor_thermal,rulebase,synthesis_xdl,__init__}.py`, `__init__.py` | Dataset-independent verification engines and the three protocol-as-proof compiler packs |
| `adapters` | `csv_kinetics.py`, `csv_polarization.py`, `csv_timeseries.py`, `extxyz_mlip.py`, `xdl_protocol.py`, `__init__.py` | Dataset-independent loaders for exact CSV kinetics/polarization/timeseries, extxyz MLIP frames, and bounded XDL XML extraction |
| `cli` facade | `__init__.py`, `cli.py`, `__main__.py` | Public exports, the `formalchemlab` subcommand dispatcher, and `python -m formalchemlab` |

Static compilation and reconciliation follow a one-way flow from typed steps to validated contracts and a structural report:

```mermaid
flowchart LR
    STEPS["Typed step list"] --> COMPILER["Static protocol compiler"]
    COMPILER --> SPEC["protocol_spec@2"]
    COMPILER --> CERT["protocol_cert@2"]
    COMPILER --> AG["protocol_ag_contract@2"]
    SPEC --> REGISTRY["SchemaRegistry validation"]
    CERT --> REGISTRY
    AG --> REGISTRY
    AG --> RECONCILE["reconcile_system_ref_with_protocol"]
    REF["FormalChemGen system_ref@2"] --> RECONCILE
    RECONCILE --> REPORT["Report: admissible, mismatches, barrier gaps, pair evidence"]
```

## 2. Contract Registry: 25 Draft 2020-12 Schemas

`SchemaRegistry` loads `schemas/v1/*.schema.json` (14 files) and `schemas/v2/*.schema.json` (11 files) from package resources, validates each with `Draft202012Validator.check_schema`, and rejects every contract whose `schema` field is unknown or absent. All `@2` schemas use `additionalProperties: false`, share the `$defs.exact_rational` definition of frozen `fallback_event@1` (`{"num": <integer>, "den": <integer >= 1>}` reduced to lowest terms with positive denominator), and are serialized without binary floats.

| Generation | Schemas | Purpose |
| --- | --- | --- |
| Frozen `@1` (`14`, `v1.0.0` baseline) | `mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`, `guardrail_spec@1`, `guardrail_cert@1`, `protocol_spec@1`, `protocol_cert@1`, `protocol_ag_contract@1`, `safety_filter_spec@1`, `runtime_monitor_cert@1`, `fallback_event@1` | Module 0 core (`6`), Module 3 guardrails (`2`), Module 4 protocols (`3`), Module 5 filters and fallback (`3`); identical to the `modules/*/schemas/` copies and to tag `v1.0.0` |
| Additive `@2` (`11`) | `assumption_ledger@2`, `experiment_observation@2`, `discrepancy_cert@2`, `falsification_oed@2`, `guardrail_cert@2`, `runtime_monitor_cert@2`, `protocol_spec@2`, `protocol_cert@2`, `protocol_ag_contract@2`, `fallback_event@2`, `discovery_feedback@2` | Unified `system_id` identity, explicit `provenance_tier`, exact rational objects, `migration_metadata`, and `FormalChemGen` sidecar exchange |

Validation beyond JSON Schema runs in `registry()`:

- No JSON binary float may appear anywhere in a contract; rational objects must be reduced integer pairs with `den >= 1`.
- Every nested `system_id`, when present, must match the validated system ID; paired references (`*_id` and `*_sha256`) must be both null or both non-null; inverted bounds (`lower/upper`, `lo/hi`, `value_lower/value_upper`, `envelope_L/envelope_H`) are rejected.
- Any `@2` record with `lean_status == "verified"` must name a kernel instance (`proof_decl_ref` and `lean_file_sha256`); `fallback_event@2` requires a governing A–G contract unless migrated from `fallback_event@1`; `assumption_ledger@2` with `uncertainty == "measured"` requires `native_uncertainty_columns`.
- `protocol_ag_contract@2` checks trajectory timing, non-negative transmembrane pressure and thermal-drive limits, canonical material IDs, positive operating setpoints, and forbids measured telemetry channels from duplicating setpoints.
- `discovery_feedback@2` checks canonical pair IDs (`A::B`, sorted), duplicate detection, evidence presence for `falsified_at_conditions`, and evidence absence for `not_checked`; the same rule validates cached `incompatibility_evidence`.

`migrate_v1_to_v2` upgrades one `@1` record per call: `mechanism_ref@1` and `parameter_interval@1` map to `assumption_ledger@2`; `observable_observation@1` to `experiment_observation@2`; `model_discrepancy_cert@1` to `discrepancy_cert@2`; both `discrimination_*@1` contracts to `falsification_oed@2`; `guardrail_spec@1` and `safety_filter_spec@1` embed as `spec` / `filter_spec` inside `guardrail_cert@2` and `runtime_monitor_cert@2`; `protocol_*@1` map to their `@2` counterparts (with `protocol_ag_contract@1` flattened into a `reactor_thermal` handoff); and `fallback_event@1` maps to `fallback_event@2`. Untagged sources require an explicit `provenance_tier`; non-null linked IDs require the caller-supplied SHA-256 digest. `migration_metadata` stores the original schema and digest, `original_provenance_tier`, `original_status`, `source_benchmark_id`, and every original rational text token; `recover_v1` rebuilds the source record and checks its canonical digest.

## 3. Protocol-as-Proof Compilers

`electrochem_cell.compile_protocol` and `reactor_thermal.compile_fixed_bed_protocol` accept a step list built from non-actuating step constructors and return `(protocol_spec@2, protocol_cert@2, protocol_ag_contract@2)` only after every static check passes (setting `verdict = "compiled_safe"` and `lean_status = "not_run"`). For bounded XDL synthesis, `synthesis_xdl.parse_xdl` returns a `ParsedProtocol`, and `synthesis_xdl.compile_protocol` returns the 2-tuple `(ParsedProtocol, check_trace_result)`. Static checks never execute hardware actions.

| Pack | Operations | Static obligations |
| --- | --- | --- |
| `electrochem_cell` | `electrolyte_dosing(volume_mL)`, `electrode_conditioning(duration_s)`, `lsv_polarization(start_V, stop_V, scan_rate_V_s)`, `chronopotentiometry(current_density_A_cm2, duration_s)`, `pulsed_chronoamperometry(operating_voltage_V, operating_duration_s, regeneration_voltage_V, regeneration_duration_s, cycles=1)`, `eis_sweep(low_Hz, high_Hz)`, `safe_cell_shutdown()` | First step dosing, second conditioning, last `safe_cell_shutdown`, at least one measurement step; every voltage inside `cell_voltage_V` and below `voltage_ceiling_V`; current-density limit; positive fixed quantities; sweep ranges; dwell and horizon |
| `reactor_thermal` | `catalyst_reduction(temperature_K, duration_s, pressure_bar)`, `pressurize_reactor(pressure_bar)`, `fixed_bed_catalysis(temperature_K, pressure_bar, space_velocity_per_h, duration_s)`, `depressurize_and_cool()` | Fixed-bed sequence order, bed temperature and pressure windows, GHSV setpoint match, separate reduction ceiling, ceiling strictness, dwell, and horizon (catalytic holds only) |
| `synthesis_xdl` | `parse_xdl(source, hardware_graph=None, *, rules=None, defaults=None, projection=False)` with `chemsop_ir` | `<= 300000`-byte input, UTF-8 XML without `DOCTYPE`/`ENTITY`/NUL, blueprint and repeat expansion with cycle and `10000`-operation limits, vessel capacity, inventory, and incompatibility rules; missing hardware limits are disclosed as XDL simulation defaults |

Pulsed electrochemistry (`pulsed_chronoamperometry`) checks that both potentials are contained in the non-negative voltage window, are distinct, each plateau is at least `dwell_s`, `cycles` is a positive integer, and total pulse time fits `horizon_s`. A potentiostatic protocol containing only pulses may omit `current_density_A_cm2` from `operating_setpoints` and declare measured channels such as `("cell_voltage_V", "current_density_A_cm2")`; `domain_profile` defaults to `electrochem_water_electrolysis` and the bundled MEA demo uses `electrochem_mea`.

`compile_fixed_bed_protocol` writes `operating_setpoints` (`temperature_K`, `pressure_bar`, `space_velocity_per_h`, optional `jacket_setpoint_K`, plus `feed_material_ids` and `catalyst_material_ids`) and an envelope with `bounds` for `bed_temp_K` and `reactor_pressure_bar`, upper safety ceilings, and optional `max_thermal_drive_K`. `depressurize_and_cool()` is a static sequence guard; runtime interlocks remain responsible for cooldown and depressurization ramp rates. The legacy CSTR handoff helpers (`reactor_plan`, `build_protocol_ag_contract`, `compile_protocol`) remain available in `reactor_thermal` for `v1.0`-style handoff migration.

## 4. Engines, Assumptions & Adapters

- `engines/uncertainty.py`, `falsification.py`, `guardrails.py`, and `monitoring.py` provide dataset-independent exact-rational calculations over the `@2` contracts.
- `assumptions.AssumptionLedger` validates `assumption_ledger@2`, binds hypothesis names to upstream theorem namespaces, exposes `{id, sha256}` references for candidate packets and discovery feedback, and `diff_assumptions_anti_weakening` flags every substantive change.
- `adapters` load tracked CSV and extxyz inputs into exact rational observations without filtering or silent unit conversion; `xdl_protocol` enforces a `300_000`-byte XML ceiling and depth limit.

## 5. `FormalChemGen` Sidecar Bridge & `ChemlibCatalog`

`bridge/formalchemgen_sidecar.py` contains JSON interchange only and never imports `FormalChemGen`:

- `read_system_ref_v2` validates the exact field set of `system_ref@2`, including `system_ref_id == "fcg:" + system_sha256`, sorted `material_ids` and `compartments`, barrier requirement terms (`constraint_id`, `terms`, `rhs`), and the `assumption_discharge` object (`lean_assumptions`, `literature_conditions`, `default_fallbacks`, `dropped_declarations`, `unmodeled_gaps`). `claim_scope` must be `candidate_for_lab_protocol_review` only when `cert_status == "certificate_verified"` and the three unresolved lists are empty; otherwise it must be `partial_model_only`.
- `reconcile_system_ref_with_protocol(system_ref, ag_contract, *, ledger=None, evidence_cache=None)` checks candidate/ledger consistency when a ledger is supplied, computes `material_mismatches` (`undeclared_system_materials`, `undeclared_protocol_materials`, `unmatched_system_materials`), `barrier_gaps` (pressure difference in bar via `max_transmembrane_dp_bar` and reactor-to-coolant temperature difference in K via `max_thermal_drive_K`, with reasons `missing_pressure_limit`, `pressure_limit_exceeded`, `missing_thermal_drive_limit`, `thermal_drive_limit_exceeded`, or `unsupported_barrier`), and `incompatibility_evidence` over feed/solid material pairs with status `not_checked`, `evidence_gap`, or `falsified_at_conditions`. `protocol_admissible` requires a review-scope reference, no unresolved assumptions, no material mismatch, no barrier gap, and no falsified pair. The report never emits a boolean compatibility verdict.
- `read_discovery_feedback`, `emit_discovery_feedback`, `read_candidate_mechanisms`, `read_assumption_ledger`, and `emit_assumption_ledger` validate `discovery_feedback@2` packets against the ledger and linked `experiment_observation@2`, `discrepancy_cert@2`, and `fallback_event@2` records.
- `pair_evidence.py` builds deterministic negative-evidence queries and queries `https://api.openalex.org` only (allowlisted host, `2 MB` response cap, `12` pairs, `25` results per pair, atomic cache writes). Hits are stored as `evidence_gap` unless `promote_falsified=True`; no compatibility verdict is emitted.
- `ChemlibCatalog` verifies the pinned `v05_module_map.json` digest (`SHA-256 878ed4527b74c74d336d4837044251aaff71a59458f5a686bc03dc9105facbf7`, `FormalChem v0.5.0` commit `e026ef25f9dd85b5f789b6a0e67d4844372c9755`), exposes `521` module entries, and resolves `25` `ChemPaperLib.*` references (`17` `chemlib` + `8` `formalchem`).

## 6. Lean 4 `v4.36.0` Verification Bridge

The `lean/` directory is a dual-target Lake package (`FormalChemLab` and `FormalChemLabControl`) pinned to `leanprover/lean4:v4.36.0`; the co-hosted layout follows the `PR-V2-1` build spike decision recorded in [v2_spike_report.md](v2_spike_report.md). The Python bridge `lean_verifier.verify_instance_in_lean(lo, hi, *, lean_dir=None)` generates an instance for `Chemlib.Electrochemistry.TafelIdentifiability.rat_bracket_falsifies_singleStepBVForward`, runs `lake env lean`, and accepts only axiom audits whose dependencies are a subset of `[propext, Classical.choice, Quot.sound]`; it returns `lean_status = "not_run"` without `lean_dir` and `"failed"` on kernel or audit failure.

## 7. Repository Verification Contract

`uv run python -B -m formalchemlab.contracts.verify_contracts` runs six stages from the checkout:

| Stage | Check |
| --- | --- |
| Frozen schemas | `14` `@1` schemas in `schemas/v1` are byte-identical to `modules/*/schemas/` and to tag `v1.0.0` |
| Legacy migration | `195` embedded audit records from `modules/*/reports/*audit.json` plus `8` reconciled generator fixtures migrate to `@2` and pass `recover_v1` |
| Validation matrix | Positive and negative checks across all `25` schemas (`158` negative checks over `655` mapped `@2` fields with `engine_input`, `provenance_anchor`, `lean_hypothesis`, and `feedback_output` consumers) |
| Import DAG | `44` modules, no cycles and no forbidden imports (stdlib only outside `contracts`) |
| Isolated wheel | `uv build --wheel` bundles `14 + 11` schemas and the pinned catalog; extracted wheel passes public API and CLI checks |
| Hygiene | No CJK or local machine path prefixes in code, schemas, or config (`pyproject.toml`, `uv.lock`); no local machine path prefixes in Markdown docs (`README.zh-CN.md` permits CJK); `modules/` and `lean/` have no working-tree changes; no `build/`, `dist/`, or `*.egg-info` |

Compatibility rules: `14` frozen `@1` schemas are immutable; additive `@2` changes must keep `additionalProperties: false`, canonical rational encoding, and round-trip migration checks; `modules/` and `lean/` are protected paths and must remain unchanged by package work.

## 8. Packaging, CLI & Public API

The package is built with Hatchling (`pyproject.toml`, `requires-python = ">=3.11"`) and declares one runtime dependency, `jsonschema>=4.23`. The wheel bundles `src/formalchemlab` (including `bridge/data/v05_module_map.json`) and maps the top-level `schemas/` directory to `formalchemlab/schemas/` via `force-include`, so no checkout-relative path is required at runtime. The console entry point is `formalchemlab = "formalchemlab.cli:main"`; `python -m formalchemlab` dispatches to the same function.

| Surface | Contents |
| --- | --- |
| CLI subcommands | `info`, `validate`, `migrate`, `demo-protocol`, `reconcile`; each accepts `--json`, and `migrate` / `reconcile` accept `--out` |
| Public exports (`formalchemlab.__all__`) | `__version__`, `Interval`, `canonical_rat`, `obj_to_rat`, `SchemaRegistry`, `validate_contract`, `migrate_v1_to_v2`, `recover_v1`, `sha256_anchor`, `AssumptionLedger`, `ChemlibCatalog`, `reconcile_system_ref_with_protocol`, `canonical_pair_id`, ledger and feedback codecs, protocol packs, `compile_electrochem_protocol`, `compile_fixed_bed_protocol` |
| Optional dependencies | `benchmarks` extra / `dev` group: `mpmath>=1.3`, `numpy>=1.26`, `openpyxl>=3.1`, `scipy>=1.11` (used by the `v1.0` module suites, not by the core package) |
| CI workflow | `.github/workflows/ci.yml` runs `git diff --check` and `uv run python -B -m formalchemlab.contracts.verify_contracts` after `uv sync --locked` |

Return to the [documentation hub](README.md) or the [project README](../README.md).
