# Quickstart: CLI & Python API (`v2.0.0`)

This guide takes about five minutes. It installs **FormalChemLab `v2.0.0`**, exercises every CLI subcommand, runs three Python API examples, and shows how to run the repository verification entry point. Every command and snippet below has been executed against the `v2.0.0` package.

## 1. Installation

FormalChemLab requires Python 3.11+ and has one runtime dependency, `jsonschema>=4.23`. Lean 4 is not needed for contract validation, migration, static protocol compilation, or reconciliation.

```bash
git clone https://github.com/FormalChem/FormalChemLab.git
cd FormalChemLab
uv sync          # recommended; installs from the locked uv.lock
# without uv:   pip install -e .
```

Confirm the installation:

```bash
uv run formalchemlab info
```

```text
FormalChemLab 2.0.0
Schemas: 14 @1 + 11 @2 = 25
Pinned Chemlib modules: 521
Protocol domains: electrochem_cell, reactor_thermal, synthesis_xdl
```

Add `--json` to any subcommand for machine-readable output. After `pip install -e .`, the `formalchemlab` command and `python -m formalchemlab` are available directly.

## 2. CLI Walkthrough

Every subcommand accepts `--json`; `info` prints the version, schema counts, pinned `ChemlibCatalog` module count, and protocol domains.

### `demo-protocol --domain {electrochem,pulsed,fixed-bed} [--out DIR]`

Compiles a simulated protocol with the selected domain compiler, validates the emitted `protocol_spec@2`, `protocol_cert@2`, and `protocol_ag_contract@2`, and verifies that the compiler rejects one deliberate static fault. `--out DIR` writes the three contracts as `protocol_spec.json`, `protocol_cert.json`, and `protocol_ag_contract.json`.

```bash
uv run formalchemlab demo-protocol --domain electrochem --out outputs/demo_ec
uv run formalchemlab demo-protocol --domain pulsed --out outputs/demo_pulse
uv run formalchemlab demo-protocol --domain fixed-bed --out outputs/demo_bed
```

| Domain | Compiler pack | Sequence exercised | Rejected fault |
| --- | --- | --- | --- |
| `electrochem` | `electrochem_cell` | `electrolyte_dosing` → `electrode_conditioning` → `lsv_polarization` → `chronopotentiometry` → `eis_sweep` → `safe_cell_shutdown` | `missing_safe_shutdown` |
| `pulsed` | `electrochem_cell` (`domain_profile="electrochem_mea"`) | Dosing → conditioning → `pulsed_chronoamperometry` (dual potential) → `safe_cell_shutdown` | `missing_safe_shutdown` |
| `fixed-bed` | `reactor_thermal` | `catalyst_reduction` → `pressurize_reactor` → `fixed_bed_catalysis` → `depressurize_and_cool` | `missing_depressurize_and_cool` |

`compiled_safe` refers to static checks only; the demo certificates set `lean_status = "not_run"` and `provenance_tier = "simulated_benchmark"`.

### `validate PATH [--system-id ID]`

Validates one JSON contract and prints its source, schema name, and canonical JSON SHA-256 digest.

```bash
uv run formalchemlab validate outputs/demo_bed/protocol_cert.json --system-id bed-demo
uv run formalchemlab validate path/to/system_ref.json
```

- For FormalChemLab contracts, the registry checks the Draft 2020-12 schema, semantic invariants, and (with `--system-id`) that every nested `system_id` matches the expected ID.
- External `FormalChemGen` `system_ref@2` records are validated by `read_system_ref_v2` and reported as `Valid FormalChemGen system_ref@2`; `--system-id` must be omitted because `system_ref@2` carries no `system_id`.
- Frozen `@1` contracts are accepted without `--system-id`; supplying `--system-id` for a `@1` contract is rejected with `protocol_ag_contract@1 has no system_id field; omit --system-id for v1 contracts`.
- Invalid files exit with status `1` and print `error: ...` to stderr (`{"error": "..."}` with `--json`).

### `migrate PATH --system-id ID --provenance-tier TIER [--out FILE]`

Upgrades one frozen `@1` contract to its additive `@2` target and validates the result. Without `--out`, the migrated JSON is printed to stdout; with `--out`, it is written to the file.

```bash
uv run formalchemlab migrate v1_task.json --system-id sys-demo --provenance-tier wet_lab --out falsification_oed.json
# linked digests when the source ID is non-null:
uv run formalchemlab migrate protocol_ag_contract_v1.json --system-id sys-demo \
  --provenance-tier wet_lab --discrepancy-cert-sha256 <HEX64> --out protocol_ag_contract_v2.json
```

Pass `--discrepancy-cert-sha256 HEX64` for `protocol_ag_contract@1` or `fallback_event@1` when `discrepancy_cert_id` is non-null, and pass `--ag-contract-sha256 HEX64` for `fallback_event@1` when `ag_contract_id` is non-null; omit each flag when the corresponding ID is null.

`--provenance-tier` is required and must be one of the schema enum values: `wet_lab`, `real_experimental_time_series`, `real_dft_benchmark`, `real_curated_mechanism`, `real_ab_initio_md`, `real_xdl_protocol`, `clean_room_rulebase_benchmark`, `simulated_benchmark`, `synthetic_perturbation_over_real_data`, `synthetic_fault_over_real_data`, `synthetic_fault_over_real_protocol`, `synthetic_fault_over_simulated_benchmark`.

Migration is lossless. `migration_metadata` stores the source schema and canonical digest, the original provenance tier and status, and every original rational text token under `raw_rational_tokens`; `recover_v1` reconstructs the exact source record and verifies its digest:

```python
import json
from importlib.resources import files
from formalchemlab import migrate_v1_to_v2, recover_v1

fixtures = json.loads(files("formalchemlab.contracts").joinpath("legacy_fixtures.json").read_text(encoding="utf-8"))
record_v1 = fixtures["discrimination_task@1"]
record_v2 = migrate_v1_to_v2(record_v1, system_id="sys-demo", provenance_tier="wet_lab")
assert record_v2["schema"] == "falsification_oed@2" and recover_v1(record_v2) == record_v1
```

### `reconcile SYSTEM_REF PROTOCOL [--out FILE] [--json]`

Compares a `FormalChemGen` `system_ref@2` record with a compiled `protocol_ag_contract@2` and reports whether the protocol is eligible for lab protocol review. Example 3(c) below constructs a complete `system_ref@2` record in Python.

```bash
uv run formalchemlab reconcile path/to/system_ref.json outputs/demo_bed/protocol_ag_contract.json
```

The text report prints `Protocol admissible: False` for a `partial_model_only` reference, empty `Material mismatches: {}` and `Barrier gaps: []`, and `Incompatibility evidence: CO2::CuMn_Al2O3 (not_checked), CuMn_Al2O3::H2 (not_checked)`.

- `protocol_admissible` is `true` only when `claim_scope == "candidate_for_lab_protocol_review"` and there are no unresolved assumptions, material mismatches, barrier gaps, or pairs marked `falsified_at_conditions`.
- `material_mismatches` reports `undeclared_system_materials`, `undeclared_protocol_materials`, and `unmatched_system_materials`.
- `barrier_gaps` reports pressure limits (`max_transmembrane_dp_bar`) and reactor-to-coolant thermal drive limits (`max_thermal_drive_K`) with reasons such as `missing_thermal_drive_limit` or `thermal_drive_limit_exceeded`.
- `incompatibility_evidence` lists canonical pair IDs (`A::B`, sorted) with status `not_checked`, `evidence_gap`, or `falsified_at_conditions`; the report never emits a boolean compatibility verdict.

## 3. Python API Examples

The public surface is exported from `formalchemlab` (`__all__` in `src/formalchemlab/__init__.py`).

### (a) Dual-Potential Pulsed Electrochemical Protocol

```python
from formalchemlab import compile_electrochem_protocol, electrochem_cell as ec
steps = [
    ec.electrolyte_dosing("50"),
    ec.electrode_conditioning("60"),
    ec.pulsed_chronoamperometry("3.8", "70", "2.0", "20", "2"),
    ec.safe_cell_shutdown(),
]
spec, cert, ag = compile_electrochem_protocol(
    steps, system_id="cell-demo", spec_id="pulse-spec", cert_id="pulse-cert",
    contract_id="pulse-ag", provenance_tier="simulated_benchmark",
    operating_setpoints={"temperature_K": "333", "feed_electrolyte": "1M_KOH"},
    measured_telemetry_channels=("cell_voltage_V", "current_density_A_cm2"),
    cell_voltage_V=("2.0", "3.8"), voltage_ceiling_V="4.2",
    horizon_s="180", dwell_s="10", domain_profile="electrochem_mea",
)
assert cert["verdict"] == "compiled_safe" and cert["lean_status"] == "not_run"
assert "current_density_A_cm2" not in ag["operating_setpoints"]
```

`pulsed_chronoamperometry` takes `(operating_voltage_V, operating_duration_s, regeneration_voltage_V, regeneration_duration_s, cycles=1)`. Both potentials must lie inside `cell_voltage_V` (whose lower bound must be non-negative for pulsed protocols), the two potentials must differ, each hold must be at least `dwell_s`, `cycles` must be a positive integer, and total pulse time (`cycles × (operating + regeneration)`) must fit `horizon_s`. A potentiostatic protocol that contains only `pulsed_chronoamperometry` may omit `current_density_A_cm2` from `operating_setpoints`.

### (b) Fixed-Bed Thermal Protocol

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
    horizon_s=120, dwell_s=30,
)
for record in (spec, cert, ag):
    validate_contract(record, system_id="bed-demo")
assert cert["verdict"] == "compiled_safe"
assert ag["operating_setpoints"]["catalyst_material_ids"] == ["CuMn_Al2O3"]
assert ag["operating_envelope"]["max_thermal_drive_K"] == {"num": 20, "den": 1}
```

`compile_fixed_bed_protocol` requires `catalyst_reduction` first, `pressurize_reactor` second, one or more `fixed_bed_catalysis` holds, and `depressurize_and_cool` last. Only catalytic holds count toward `horizon_s`; reduction has a separate `reduction_temp_ceiling_K`. `max_thermal_drive_K` and `catalyst_material_ids` are emitted symmetrically into the `protocol_ag_contract@2` envelope and setpoints, so `reconcile` can check reactor thermal-drive barriers and catalyst/feed incompatibility pairs. `depressurize_and_cool()` is a static sequence guard; runtime interlocks enforce cooldown and depressurization ramp rates.

### (c) Reconcile a `FormalChemGen` `system_ref@2` with a Compiled Protocol

```python
from formalchemlab import compile_fixed_bed_protocol, reconcile_system_ref_with_protocol, reactor_thermal as rt
fixed = dict(temperature_K=543, pressure_bar=90, space_velocity_per_h=35000)
steps = [rt.catalyst_reduction(673, 300, 1), rt.pressurize_reactor(90),
         rt.fixed_bed_catalysis(**fixed, duration_s=60), rt.depressurize_and_cool()]
_, _, contract = compile_fixed_bed_protocol(
    steps, system_id="bed-demo", spec_id="bed-spec", cert_id="bed-cert", contract_id="bed-ag",
    provenance_tier="simulated_benchmark", operating_setpoints=fixed,
    feed_material_ids=["CO2", "H2"], catalyst_material_ids=["CuMn_Al2O3"],
    bed_temp_K=(540, 550), temp_ceiling_K=560, reduction_temp_ceiling_K=673,
    reactor_pressure_bar=(85, 95), pressure_ceiling_bar=100, max_thermal_drive_K=20,
    horizon_s=120, dwell_s=30,
)
system_ref = {
    "schema": "system_ref@2",
    "system_ref_id": "fcg:" + "a" * 64, "system_sha256": "a" * 64, "spec_sha256": "b" * 64,
    "domain_tag": "reactor_thermal", "name": "bed-demo", "module_prefix": "BedDemo",
    "required_theorems": [], "screen_status": "not_run", "cert_status": "certificate_verified",
    "producer_version": "example", "material_ids": sorted(["CO2", "H2", "CuMn_Al2O3"]),
    "compartments": ["bed"],
    "barrier_requirements": [
        {"constraint_id": "drive", "terms": [["bed.T_K", "2"], ["bed.T_cool_K", "-2"]], "rhs": "40"}],
    "assumption_discharge": {
        "lean_assumptions": [], "literature_conditions": [], "default_fallbacks": [],
        "dropped_declarations": [], "unmodeled_gaps": []},
    "claim_scope": "candidate_for_lab_protocol_review",
}
report = reconcile_system_ref_with_protocol(system_ref, contract)
assert report["protocol_admissible"] is True
assert report["material_mismatches"] == {} and report["barrier_gaps"] == []
assert {row["pair_id"] for row in report["incompatibility_evidence"]} == {
    "CO2::CuMn_Al2O3", "CuMn_Al2O3::H2"}
```

In production, `FormalChemGen` emits `system_ref@2`; `system_ref_id` must equal `"fcg:" + system_sha256`, and `claim_scope` is `candidate_for_lab_protocol_review` only when `cert_status == "certificate_verified"` and `default_fallbacks`, `dropped_declarations`, and `unmodeled_gaps` are all empty (otherwise `partial_model_only`, which makes `protocol_admissible` false). Reconcile checks structural eligibility only; `not_checked` pairs remain visible without asserting compatibility. Pass `ledger=AssumptionLedger(...)` to verify candidate and ledger identity, or `evidence_cache={pair_id: row}` to attach condition-scoped literature evidence.

## 4. Verification & Optional Lean Builds

Run the repository verification entry point from the checkout root:

```bash
uv run python -B -m formalchemlab.contracts.verify_contracts
```

It executes six stages: frozen `@1` schema comparison against `v1.0.0`, migration of `195` embedded audit records plus `8` reconciled fixtures (`recover_v1` round-trip checked), a positive/negative validation matrix (`158` negative checks over `655` mapped fields), the `44`-module DAG check, an isolated wheel build with CLI and public-API checks, and repository hygiene.

Optional standalone Lean 4 `v4.36.0` kernel builds for the frozen `v1.0` modules:

```bash
cd modules/m1_uncertainty
uv sync
uv run python scripts/reproduce.py
cd lean && lake build
```

Substitute any module directory: `m1_uncertainty`, `m2_falsification_oed`, `m3_physics_guardrails`, `m4_protocol_as_proof`, or `m5_online_safety_filters`. Add `--skip-lean` to `scripts/reproduce.py` to skip the Lake build. Passing `lean_dir` to `formalchemlab.bridge.verify_instance_in_lean(lo, hi, lean_dir=...)` compiles and axiom-audits a generated `Chemlib.Electrochemistry.TafelIdentifiability` bracket instance; without `lean_dir`, it returns `lean_status="not_run"`.

## 5. Common Static Compiler Faults

| Fault name | Compiler | Cause |
| --- | --- | --- |
| `missing_electrolyte_dosing` | `electrochem_cell` | First step is not `electrolyte_dosing` |
| `missing_safe_shutdown` | `electrochem_cell` | Last step is not `safe_cell_shutdown` |
| `voltage_limit_violation` | `electrochem_cell` | A voltage step or pulse potential lies outside the window or reaches the ceiling |
| `temperature_out_of_bounds` | `electrochem_cell`, `reactor_thermal` | Temperature setpoint outside the declared window or above the ceiling |
| `missing_catalyst_reduction` | `reactor_thermal` | Fixed-bed sequence does not start with `catalyst_reduction` |
| `missing_depressurize_and_cool` | `reactor_thermal` | Last step is not `depressurize_and_cool` |
| `pressure_limit_violation` | `reactor_thermal` | Pressure step outside `reactor_pressure_bar` or at/above the ceiling |
| `hold shorter than dwell` | `electrochem_cell`, `reactor_thermal` | A hold or pulse plateau is shorter than `dwell_s` |
| `measurement duration exceeds horizon` | `electrochem_cell`, `reactor_thermal` | Counted measurement or catalytic time exceeds `horizon_s` |
