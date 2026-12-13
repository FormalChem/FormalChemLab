# Module 4 Technical Evaluation Report: Protocol-as-Proof

> **Scope**: This report documents the measured verification outputs of FormalChemLab Module 4 (`Protocol-as-Proof`: Formal Chemical SOP Compiler & Assume–Guarantee Handoff) across real Zenodo XDL compilation (Case 4A), clean-room chemical incompatibility and transitive residue taint tracking (Case 4B), and multi-phase exothermic reactor control handoff with adversarial LLM fault screening (Case 4C). Every figure is read directly from [m4_summary.json](m4_summary.json), [m4_case4a_audit.json](m4_case4a_audit.json), [m4_case4b_audit.json](m4_case4b_audit.json), [m4_case4c_audit.json](m4_case4c_audit.json), [m4_fault_injection.json](m4_fault_injection.json), [m4_lean_axioms_audit.txt](m4_lean_axioms_audit.txt), and the provenance manifests under [../data/bib_resolution.json](../data/bib_resolution.json). Legal boundaries, modeling abstractions, and TCB limits are audited in [../FIDELITY_REVIEW.md](../FIDELITY_REVIEW.md).

---

## 1. Executive Summary & Verification Matrix

Executing `uv run python scripts/reproduce.py` completes deterministically on CPU with `exit 0`, validating **`77`** contract records (`73` Module 4 sidecars + `4` reused Module 0 `@1` records; `74` emitted including Case 4C's `mechanism_ref@1`), passing **`79`** positive and **`106`** negative Draft 2020-12 schema and cross-field checks (including `2` Module 3 `@1` compatibility controls), enforcing **`5/5`** XML parser hardening rejections, passing **`9/9`** mandatory AC4 fault-injection checks (`3/3` tampered Lean builds exiting with code `1`), passing **`10/10`** Python-vs-Lean differential `checkStep` checks (`m4_summary.json["differential_checks"]` covering edge cases plus `Separate` and `Filter`), resolving **`17/17`** cited primary literature records, and auditing **`59`** public Lean 4 `v4.36.0` theorems using standard axioms only (`[propext, Classical.choice, Quot.sound]`, `0` forbidden tokens).

### 1.1 Contract, Verdict & Lean Verification Matrix

| Case | `protocol_spec@1` | `protocol_cert@1` | `protocol_ag_contract@1` | `mechanism_ref@1` | `compiled_safe` | `rejected_compile_error` | Unlowered (`not_run`) | Lean `verified` Certs | Audited Lean Theorems | AC4 Faults Passed |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Case 4A (`xdl_synthesis`)** | `7` | `7` | `0` | `0` | `0` | `7` | `2` (`4a`, `4b`) | `7 / 7` | `6` (`CertA`) | `3 / 3` |
| **Case 4B (`incompatibility_quench`)** | `15` | `15` | `0` | `0` | `2` | `13` | `0` | `15 / 15` | `16` (`CertB`) | `3 / 3` |
| **Case 4C (`reactor_ag_handoff`)** | `14` | `14` | `1` | `1` | `1` | `13` | `0` | `14 / 14` | `21` (`CertC`) | `3 / 3` |
| **Foundations (`ProtocolFoundations`)** | — | — | — | — | — | — | — | — | `16` | — |
| **Module 4 Total** | **`36`** | **`36`** | **`1`** | **`1`** (+ `4` reused M0) | **`3`** | **`33`** | **`2`** | **`36 / 36`** | **`59`** (`35` distinct cert theorems) | **`9 / 9`** |

---

## 2. Architecture, `ChemSOP-IR` Semantics & Schema Contracts

### 2.1 `ChemSOP-IR` Operations, 21 Invariant Codes & Canonical Precedence

[../src/chemsop_ir.py](../src/chemsop_ir.py) and [../lean/ProtocolFoundations.lean](../lean/ProtocolFoundations.lean) define a deterministic small-step state machine over exact rationals (`fractions.Fraction` / Lean `Rat`) covering **14 typed operations**:
`Purge`, `SetVent`, `EnableJacket`, `Add`, `ControlledQuench`, `Transfer`, `HeatChill`, `Stir`, `Evaporate`, `Separate`, `Filter`, `CleanVessel`, `React`, and `EnterControlPhase` (plus contract-level `PhaseSchedule` witnesses).

Whenever a step triggers multiple safety violations simultaneously, the compiler evaluates and selects the primary `counterexample_witness.invariant_code` in strict canonical precedence order **I1 → I2 → I3 → I4 → I5 → I6** across all **21 invariant codes** ([../src/contracts_m4.py](../src/contracts_m4.py)):

| Group | Invariant Class | Ordered `invariant_code` Values | Witness Category Scope |
| :--- | :--- | :--- | :--- |
| **I1** | Capacity & Inventory Non-Negativity | `vessel_overfill`, `negative_inventory` | Vessel-level (`vessel_id != null`, `phase_id == null`) |
| **I2** | Stoichiometric, Transfer & Vent-Boundary Conservation | `stoichiometry_imbalance`, `mass_transfer_mismatch` | Vessel-level (`vessel_id != null`, `phase_id == null`) |
| **I3** | Thermal, Boiling-Point & Exact-Rational Headspace Pressure | `temperature_out_of_bounds`, `pressure_limit_violation`, `sealed_boiling_violation`, `unvented_gas_evolution` | Vessel-level (`vessel_id != null`, `phase_id == null`) |
| **I4** | Atmosphere & Moisture Sensitivity | `atmosphere_not_inert`, `moisture_contamination` | Vessel-level (`vessel_id != null`, `phase_id == null`) |
| **I5** | Pairwise Incompatibility, Transitive Taint & Quench Guards | `pairwise_incompatibility`, `transitive_taint_incompatibility`, `incompatible_wash_solvent`, `unsafe_quench_guard` | Vessel-level (`vessel_id != null`, `phase_id == null`) |
| **I6** | Multi-Phase Reactor Envelope, Stoessel, Non-Zenoness & A–G CBF Margin | `actuator_saturation_violation`, `certified_input_envelope_violation`, `phase_box_chaining_violation`, `certified_domain_inclusion_violation`, `non_zeno_dwell_violation`, `stoessel_criticality_violation`, `cbf_ag_margin_violation` | Phase/schedule-level (`phase_id != null`; `vessel_id` non-null on vessel ops, `null` on `PhaseSchedule`) |

### 2.2 Additive Schemas, M0/M3 Compatibility & Validation Results (`79` Positive / `106` Negative)

Module 4 introduces three additive Draft 2020-12 sidecar schemas—[../schemas/protocol_spec.v1.schema.json](../schemas/protocol_spec.v1.schema.json) (`protocol_spec@1`), [../schemas/protocol_cert.v1.schema.json](../schemas/protocol_cert.v1.schema.json) (`protocol_cert@1`), and [../schemas/protocol_ag_contract.v1.schema.json](../schemas/protocol_ag_contract.v1.schema.json) (`protocol_ag_contract@1`)—while leaving all six immutable Module 0 `@1` schemas ([../../../docs/m0_baseline.md](../../../docs/m0_baseline.md)) and both Module 3 `@1` schemas ([../../m3_physics_guardrails/README.md](../../m3_physics_guardrails/README.md)) untouched.

- **Positive Validation (`79 / 79` accepted)**: `36` `protocol_spec@1`, `36` `protocol_cert@1`, `1` `protocol_ag_contract@1`, `2` reused Module 0 `mechanism_ref@1`, `2` reused Module 0 `model_discrepancy_cert@1` (`cstr-single_hold` and `cstr-full`), `1` Module 3 `guardrail_spec@1` compatibility control, and `1` Module 3 `guardrail_cert@1` compatibility control.
- **Negative Rejection Suite (`106 / 106` deterministically rejected)**: Enforces strict `additionalProperties: false`, zero binary floating-point literals, canonical reduced `{"num", "den"}` rationals with `den >= 1`, M0 rational-string format (`m0.extra`, `m0.rational_object`), M3 policy/foreign-key integrity (`m3.policy`, `m3.foreign_key`), `18` `spec.*` checks (domain bijection, source format, mandatory case safety policies, positive Case 4B quench rate, assumed-limit completeness/deduplication), `27` `cert.*` checks (foreign keys, `provenance_tier` bindings, safe vs. rejected witness nullability, canonical precedence, Lean audited-theorem binding), `7` run-scoped uniqueness/reference checks (`duplicate.*`, `unresolved.*`), and `50` `ag.*` checks (zero A–G emission on rejected SOPs, exact binding to `cstr-single_hold` and `target_c_audit.json` SHA-256 + RFC 6901 JSON Pointers, exact Stoessel and held-margin equalities, rejection of negative global slack and negative held margin, schedule continuity, dwell positivity, vent requirement, saturation, certified input envelope, domain inclusion, and box chaining).
- **XML Hardening Preflight (`5 / 5` rejected)**: [../src/xdl_cleanroom_parser.py](../src/xdl_cleanroom_parser.py) deterministically rejects `doctype`, `entity`, `external_entity`, `expansion` (`"forbidden XML declaration or encoding"`), and `oversize` (`300,001` B > `300,000` B cap).

---

## 3. Case 4A Results: Real Zenodo XDL Compilation & Equipment Fault Mutations

Primary source: Cronin et al., `10.5281/zenodo.15080399` (`CC-BY-4.0`, `7` deposit files totaling `129,410` B raw; `8` tracked files totaling `137,670` B under `data/raw/case_4a/`, manifest SHA-256 `14c2b24f806151deffb961974b39a96d54e9b17d62a0d362434893a033d157f0`). Cross-check archives `10.5281/zenodo.15235814` (`XDL-Blueprints-Procedures.zip`, `19` members, `36,524` B) and `10.5281/zenodo.3955107` (`misc-data.zip`, `xdl-schema.xsd`, `123,930` B) are checksummed in [../data/manifest_4a_xdl.json](../data/manifest_4a_xdl.json).

### 3.1 Real Zenodo `.xdl` Census & Compilation Verdicts

Across all four real `.xdl` files, the hardened clean-room XML parser records `27` distinct XML tags (`332` total occurrences: `4` `XDL`, `4` `Synthesis`, `8` `Blueprint`, `12` `Hardware`, `44` `Component`, `12` `Reagents`, `84` `Reagent`, `2` typo tags `Reagnet`, `12` `Procedure`, `2` `Parameters`, `2` `Parameter`, `46` `Add`, `16` `Transfer`, `14` `CleanVessel`, `12` `Evaporate`, `12` `Stir`, `10` `ResetHandling`, `6` `Separate`, `6` `SeparateEvaporate`, `6` `PreparativeChromatography`, `4` `Dissolve`, `4` `FlowCellSampling`, `2` `Freebase`, `2` `RedAmination`, `2` `DetermineNMRRatio`, `2` `Repeat`, `2` `ThreadAndCap`; `Filter`, `HeatChill`, `Purge`, and `WashSolid` are absent from the deposit):

| Procedure | Graph (`vessels`) | Top-Level / Expanded Tags | Projection Status | Verdict & Witness | Lean Theorem (`CertA`) |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `XDL_1_4a_Synthesis.xdl` | `Graph_2_No_NMR_No_Chromatography.json` (`8`) | `19` / `94` (`3` `ResetHandling` excluded) | `missing_input` (`3,5-Dimethylbenzaldehyde` lacks density/stock) | `not_run` (`step_count = 0`) | `not_run` |
| `XDL_1_4b_Synthesis.xdl` | `Graph_2_No_NMR_No_Chromatography.json` (`8`) | `19` / `94` (`3` `ResetHandling` excluded) | `missing_input` (`9-Anthracenecarboxaldehyde` lacks density/stock) | `not_run` (`step_count = 0`) | `not_run` |
| `XDL_2_5ax_Synthesis.xdl` | `Graph_3_Full_Platform.json` (`4`) | `17` / `27` (`15` instrument ops excluded) | `lowered` (`12` steps, `T0 = 5963/20 K`, `vented = false`) | `rejected_compile_error` at step **`0`** (`Evaporate` on `rotavap`: `mass_transfer_mismatch` [`requested = 0/1`, `volatile = 0/1`], also `unvented_gas_evolution`) | `CertA.realXdlCompiled` |
| `XDL_2_5bx_Synthesis.xdl` | `Graph_3_Full_Platform.json` (`4`) | `17` / `27` (`15` instrument ops excluded) | `lowered` (`12` steps, `T0 = 5963/20 K`, `vented = false`) | `rejected_compile_error` at step **`0`** (`Evaporate` on `rotavap`: `mass_transfer_mismatch` [`requested = 0/1`, `volatile = 0/1`], also `unvented_gas_evolution`) | `CertA.realXdlCompiled` |

### 3.2 Case 4A Hardware, Thermal, Pressure & Atmosphere Fault Mutations (`5/5` Rejected)

All five deterministic fault mutations grounded on `Graph_2_No_NMR_No_Chromatography.json` and `XDL_1_4a_Synthesis.xdl` reagents (`k_overfill = 1`, `k_overpressure = 1`) compile to `rejected_compile_error` with verified Lean 4 theorems (`6` total theorems in `GeneratedProtoCertA`):

| Mutation ID | Operations Summary | Failing Step | Primary `invariant_code` | Exact Rational / Symbolic Witness | Lean Theorem (`CertA`) |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **`FI-4A-1`** | `0: Add(reactor1, water, 50 mL)` → `1: Add(reactor1, water, 51 mL)` | `1` | `vessel_overfill` (also `pressure_limit_violation`) | `volume = 101/1 mL > capacity = 100/1 mL` | `faultOverfillRejected` |
| **`FI-4A-2`** | `0: SetVent(reactor1, false)` → `1: Add(reactor1, water, 50 mL)` (`T = 298 K < T_bp = 93281/250 K`) | `1` | `pressure_limit_violation` | `trapped_gas = 72375/17697922 mol`, `V_head = 50 mL`, `pressure = 4053/20 kPa (202.65) > maximum = 150/1 kPa` | `faultOverpressureRejected` |
| **`sealed-boiling`** | `0: Add(rotavap, dcm, 10 mL)` → `1: SetVent(rotavap, false)` → `2: HeatChill(rotavap, 320 K, 1 min)` | `2` | `sealed_boiling_violation` | `temp = 320/1 K >= T_bp(dcm)`, `contents = ['dcm']` | `faultSealedBoilingRejected` |
| **`empty-transfer`** | `0: Transfer(rotavap, reactor1, 30 mL)` from empty `rotavap` | `0` | `negative_inventory` | `available = 0/1 mL < requested = 30/1 mL` | `faultEmptyTransferRejected` |
| **`omitted-purge`** | `0: Add(reactor3, Zinc, 327/2038 mL)` under `Air` (positive control with `Purge(reactor3, Inert)` compiles safe) | `0` | `atmosphere_not_inert` | `reagent = "Zinc"`, `atm = "Air"` | `faultOmittedPurgeRejected` |

AC4 Lean tamper check **`FI-4A-3`** mutates `reactor1.p_max_kPa` from `150/1` to `250/1` inside `GeneratedProtoCertA.lean` (`CertA.faultOverpressureRejected`) and is rejected by `lake env lean` with **`exit 1`**.

---

## 4. Case 4B Results: Clean-Room Incompatibility, Transitive Taint & Controlled Quench

Clean-room rulebase ([../data/raw/case_4b/cleanroom_cameo_rulebase.json](../data/raw/case_4b/cleanroom_cameo_rulebase.json), `53,761` B, SHA-256 `e580fc86beb97489287042ccba2eba1210b7b8afdf7ec9f78803b946f8737f99`) spans **`68`** NOAA CAMEO public-domain reactive groups, **`71`** reviewed pairs (**`51`** incompatible, **`48`** gas-evolving, **`1`** quenchable pair `RG1/RG62`), and **`20`** reagents with **`0`** restricted tokens (`NaH` `CID 24758` PubChem `HTTP 404` logged explicitly with Regulation (EU) 2018/669 `H260`/`H314`).

### 4.1 Complete Case 4B Protocol Evaluation (`15` Protocols: `2` Safe, `13` Rejected Across 5 Classes)

All `15` protocols (`15/15` Lean-verified) plus the standalone transitive taint persistence theorem `FormalChemLab.M4.CertB.acidTaintPersistsWithoutClean` (`16` total theorems in `GeneratedProtoCertB`) are recorded in [m4_case4b_audit.json](m4_case4b_audit.json):

| Protocol ID | Category | Verdict | Failing Step | `invariant_code` | Reactive-Group Pair | Lean Theorem (`CertB`) |
| :--- | :--- | :--- | :---: | :--- | :---: | :--- |
| `wash_and_reuse` | `compatible_wash` | **`compiled_safe`** | — | — | — | `safeWashCompiled` |
| `controlled_quench` | `mediated_quench` | **`compiled_safe`** | — | — | — | `safeQuenchCompiled` |
| `direct_NaCN` | `direct` (`3/3`) | `rejected_compile_error` | `2` | `pairwise_incompatibility` | `(RG1, RG11)` | `faultDirectPairwiseRejected` |
| `direct_NaOCl` | `direct` (`3/3`) | `rejected_compile_error` | `2` | `pairwise_incompatibility` | `(RG1, RG44)` | `faultDirectHypochloriteRejected` |
| `direct_NaN3` | `direct` (`3/3`) | `rejected_compile_error` | `2` | `pairwise_incompatibility` | `(RG1, RG8)` | `faultDirectAzideRejected` |
| **`FI-4B-1`** | `transitive_taint` (`4/4`) | `rejected_compile_error` | `3` | `transitive_taint_incompatibility` | `(RG1, RG11)` | `faultTransitiveTaintRejected` |
| `moisture_n-BuLi` | `transitive_taint` (`4/4`) | `rejected_compile_error` | `4` | `moisture_contamination` | `(RG35, RG100)` | `faultMoistureContaminationRejected` |
| `moisture_LiAlH4` | `transitive_taint` (`4/4`) | `rejected_compile_error` | `4` | `moisture_contamination` | `(RG35, RG100)` | `faultMoistureAluminateRejected` |
| `moisture_SOCl2` | `transitive_taint` (`4/4`) | `rejected_compile_error` | `4` | `moisture_contamination` | `(RG40, RG100)` | `faultMoistureThionylChlorideRejected` |
| **`FI-4B-2`** | `wash_solvent` (`2/2`) | `rejected_compile_error` | `4` | `incompatible_wash_solvent` | `(RG35, RG100)` | `faultIncompatibleWashRejected` |
| `wash_LiAlH4` | `wash_solvent` (`2/2`) | `rejected_compile_error` | `4` | `incompatible_wash_solvent` | `(RG35, RG100)` | `faultAluminateWashRejected` |
| `sealed_gas` | `unvented_gas` (`1/1`) | `rejected_compile_error` | `4` | `unvented_gas_evolution` | `(RG1, RG62)` | `faultUnventedGasRejected` |
| `quench_no_cooling` | `unsafe_quench` (`3/3`) | `rejected_compile_error` | `3` | `unsafe_quench_guard` | `(RG1, RG62)` | `faultMissingJacketRejected` |
| `quench_rate` | `unsafe_quench` (`3/3`) | `rejected_compile_error` | `4` | `unsafe_quench_guard` | `(RG1, RG62)` | `faultExcessRateRejected` |
| `quench_order` | `unsafe_quench` (`3/3`) | `rejected_compile_error` | `4` | `unsafe_quench_guard` | `(RG1, RG62)` | `faultUnsafeQuenchRejected` |

In addition, **`CertB.acidTaintPersistsWithoutClean`** applies `ProtocolFoundations.taint_monotone_without_clean` directly to the drain transition (`Transfer` out of vessel `0` in `FI-4B-1`), proving inside Lean that `1 ∈ (getVessel state10 0).taint ∧ (getVessel state10 0).contents = []`. AC4 Lean tamper check **`FI-4B-3`** removes `(1, 11)` from `incompatPairs` in `GeneratedProtoCertB.lean` (failing at line `128` in `faultDirectPairwiseRejected`) and returns **`exit 1`**.

---

## 5. Case 4C Results: Exothermic CSTR Multi-Phase SOP, A–G Handoff & Adversarial LLM Fault Suite

Primary anchor: Henson–Seborg `ExothermicCSTR` (`exothermic_cstr_henson_seborg`, `FormalControl@cb298e6018301cc8ae07d4428750f751ffae3a71`), bound to Module 1 Target C's `cstr-single_hold` certificate and `modules/m1_uncertainty/reports/target_c_audit.json` (SHA-256 `4e65a6c6f6fb16fd36c95f779b5e609f5dcb5d397226a153ce3ffe57efb3b163`; tracked Case 4C fixture `data/raw/case_4c/case_4c_reactor_sops.json`, `20,077` B, SHA-256 `99a74b12b6996167db6337abcb65c96773a27567f1ae5f0d2c693c8bcf6a79f2`).

### 5.1 Canonical 5-Phase, 10-Step Safe SOP & Exact Rational Budgets

The canonical safe trace (`4C-spec-canonical` / `4C-cert-canonical`, `compiled_safe`, verified in `CertC.safeReactorSopCompiled`) executes 10 steps (`0: Purge(R1, Inert)`, `1: SetVent(R1, true)`, `2: EnableJacket(R1, 290 K)`, `3: EnterControlPhase(R1, P0_PreCheck)`, `4: Add(R1, air_sens_catalyst, 1 mL)`, `5: React(R1, A -> B, 1/1000 mol)`, `6: EnterControlPhase(R1, P1_ControlledCharge)`, `7: EnterControlPhase(R1, P2_CertifiedHold)`, `8: ControlledQuench(R1, quench_agent, 1 mL)`, `9: EnterControlPhase(R1, P4_SafeShutdown)`) across five contiguous non-Zeno phases (`min_dwell_min = tau_min = 1/50 min`):

| Phase ID | Kind | Time Window (`min`) | `entry_box` `(c_A [mol/L] × T [K])` | `exit_box` `(c_A [mol/L] × T [K])` | Jacket `Tc` (`K`) | `vented_required` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `P0_PreCheck` | `precheck_inertize` | `[0, 1]` | `null` | `null` | `290` | `false` |
| `P1_ControlledCharge` | `controlled_charge` | `[1, 2]` | `[1/2, 51/100] × [350, 355]` | `[49/100, 51/100] × [354, 356]` | `290` | `false` |
| `P2_CertifiedHold` | `certified_hold` | `[2, 101/50]` | `[12/25, 51/100] × [353, 357]` | `[12/25, 51/100] × [353, 357]` | `290` | `false` |
| `P3_ControlledQuench` | `controlled_quench` | `[101/50, 151/50]` | `[12/25, 51/100] × [353, 357]` | `[1/4, 51/100] × [320, 357]` | `290` | `true` |
| `P4_SafeShutdown` | `safe_shutdown` | `[151/50, 201/50]` | `null` | `null` | `null` | `false` |

Exact rational kernel-verified margins (`CertC.phaseChainP1ToP2`, `CertC.phaseChainP2ToP3`, `CertC.holdDomainAndResidualSound`, `CertC.stoesselSafeCompiled`, `CertC.agHandoffMarginCompiled`):

- **Module 1 `cstr-single_hold` vs. `cstr-full` CBF Budget**:
  - `cstr-single_hold`: `cbf_residual_ref = 1224142387/100000000` ($\approx 12.2414\ \text{K/min}$), `cost = Lx*dX + Lu*dU = 2034301544068352881/239000000000000000` ($\approx 8.5117\ \text{K/min}$), `slack (cbf_margin) = 891398760861647119/239000000000000000` ($\approx +3.7297\ \text{K/min}$), `nominal_residual_loss = 44778843/50000000` ($\approx 0.8956\ \text{K/min}$), `delta = 127180493/100000000` ($\approx 1.2718\ \text{K/min}$), and **`held_margin_K_per_min = 373394513051647119/239000000000000000`** ($\approx +1.5623\ \text{K/min} \ge 0$).
  - `cstr-full` (rejected in `LLM-4C-03` / `FI-4C-1`): **`slack = -6560747382673914731/74687500000000000`** ($\approx -87.8426\ \text{K/min} < 0$) and **`held_margin = -11599477016405164731/74687500000000000`** ($\approx -155.3068\ \text{K/min} < 0$).
- **Stoessel Criticality Screening**: With `T_proc = 357 K`, `h_coeff = 50000/239 K·L/mol`, `c_a_max = 51/100 mol/L` (`delta_t_ad = 25500/239 K`), `mtt = 365 K`, and `t_d24 = 385 K`, nominal `x_accum = 1/20` gives **`MTSR = 86598/239 K`** ($\approx 362.3347\ \text{K}$, exact margin `637/239 K` below `365 K`), while fault `LLM-4C-02` (`x_accum = 1/10`) gives **`MTSR = 87873/239 K`** ($\approx 367.6695\ \text{K} \ge 365\ \text{K}$).
- **`FormalControl` `cstrExample` Structural Cross-Check**: Against `FormalControl@31578b895c2adef39962ae1d083af10fedde10d7` (`D = 1/10`, `cIn = 4/5`, `tIn = 330 K`, `A = 1/2`, `Ea = 8000`, `R = 8314/1000`, `heatCoeff = 24`, `coolCoeff = 1/5`, `cstrExampleBox = [1/10, 1] × [300, 360] K`, `tSafe = 360 K`, `Tc = 290 K ∈ [285, 295] K`, face bounds `[1/50, -1/50, 1, -5]`), `CertC.formalControlCstrExampleChain` verifies multi-phase box chaining (`P1 -> P2 -> P3`, `phase_schema_validated = true`, `discrepancy_cert_id = null`).

### 5.2 Complete 12-Scenario Adversarial LLM Fault Table & Global-Box/Local-Cert Check

Every adversarial fault is deterministically rejected at compile time with **`0` A–G contracts emitted** (`13/13` rejected, `13/13` Lean-verified in `GeneratedProtoCertC`):

| Scenario ID | Adversarial Fault Description | Steps | Failing Step | `invariant_code` | Vessel / Phase | `ag_contracts` | Lean Theorem (`CertC`) |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| **`LLM-4C-01`** | Omit `EnableJacket` (step `2` removed); uncooled `ControlledQuench` | `9` | `7` | `unsafe_quench_guard` | `R1` / `null` | `0` | `llmFault01Rejected` |
| **`LLM-4C-02`** (`FI-4C-2`) | Excessive accumulation `x_accum = 1/10` (`MTSR = 87873/239 >= 365 K`) | `10` | `7` | `stoessel_criticality_violation` | `R1` / `P2_CertifiedHold` | `0` | `llmFault02Rejected` |
| **`LLM-4C-03`** (`FI-4C-1`) | Global box `[1/4, 9/10] × [320, 365] K` bound to `"cstr-full"` (negative slack) | `10` | `7` | `cbf_ag_margin_violation` | `R1` / `P2_CertifiedHold` | `0` | `llmFault03Rejected` |
| **`LLM-4C-04`** | Broken box chaining (`P1.exit_box ⊄ P2.entry_box`) | `10` | `7` | `phase_box_chaining_violation` | `R1` / `P2_CertifiedHold` | `0` | `llmFault04Rejected` |
| **`LLM-4C-05`** | Replace step `1` with `SetVent(R1, false)`; gas-evolving quench unvented | `10` | `8` | `unvented_gas_evolution` | `R1` / `null` | `0` | `llmFault05Rejected` |
| **`LLM-4C-06`** | Actuation delay exceeding sampling period (`delay = 1/25 > tau = 1/50 min`) | `10` | `7` | `cbf_ag_margin_violation` | `R1` / `P2_CertifiedHold` | `0` | `llmFault06Rejected` |
| **`LLM-4C-07`** | Jacket setpoint below hardware saturation (`Tc = 270 < u_min = 280 K`) | `10` | `2` | `actuator_saturation_violation` | `R1` / `P0_PreCheck` | `0` | `llmFault07Rejected` |
| **`LLM-4C-08`** | Jacket setpoint inside hardware sat. (`295 K`) but outside certified `[579/2, 581/2] K` | `10` | `7` | `certified_input_envelope_violation` | `R1` / `P2_CertifiedHold` | `0` | `llmFault08Rejected` |
| **`LLM-4C-09`** | Zero phase dwell duration (`t_end - t_start = 0 < min_dwell_min`) | `10` | `7` | `non_zeno_dwell_violation` | `R1` / `P2_CertifiedHold` | `0` | `llmFault09Rejected` |
| **`LLM-4C-10`** | Omit inert `Purge` (step `0` removed); air-sensitive catalyst under `Air` | `9` | `3` | `atmosphere_not_inert` | `R1` / `null` | `0` | `llmFault10Rejected` |
| **`LLM-4C-11`** | Unbalanced reaction stoichiometry (`E * nu != 0`) at `React` | `10` | `5` | `stoichiometry_imbalance` | `R1` / `null` | `0` | `llmFault11Rejected` |
| **`LLM-4C-12`** | Unwashed acidic residue taint (`RG1`) + unmediated `Add(cyanide_buffer)` (`RG11`) | `10` | `8` | `transitive_taint_incompatibility` | `R1` / `null` | `0` | `llmFault12Rejected` |
| **`global-box-local-cert`** | Global box `[1/4, 9/10] × [320, 365] K` bound to local `"cstr-single_hold"` | `10` | `7` | `certified_domain_inclusion_violation` | `R1` / `P2_CertifiedHold` | `0` | `globalBoxLocalCertRejected` |

AC4 Lean tamper check **`FI-4C-3`** sets the single-hold CBF reference residual (`resRef`) to `0` in `GeneratedProtoCertC.lean` and returns **`exit 1`**.

---

## 6. Lean 4 `v4.36.0` Proof, Axiom Audit & AC4 Fault-Injection Summary

### 6.1 Lean 4 `v4.36.0` Module & Axiom Summary

All four Lean targets build cleanly (`exit 0`, `autoImplicit = false`, single local path dependency on `FormalChemLabM3` in [../lean/lakefile.toml](../lean/lakefile.toml)). Generated certificates discharge each single-step `checkStep` transition via `attribute [local semireducible] Rat.add Rat.mul Rat.inv` (plus `Rat.sub` in `CertC`) and step-wise `decide` composed with `advance` / `stopAt` lemmas (`set_option maxHeartbeats 3000000`), keeping kernel reduction linear in trace length with zero `native_decide`.

| Lean Module | Source File | Public Theorems | Axioms (`#print axioms`) | Forbidden Tokens (`sorry`, `sorryAx`, `axiom`, `native_decide`, `Lean.ofReduceBool`) |
| :--- | :--- | :---: | :--- | :---: |
| `ProtocolFoundations` | [../lean/ProtocolFoundations.lean](../lean/ProtocolFoundations.lean) | `16` | `[propext, Classical.choice, Quot.sound]` (`16/16`) | `0` |
| `GeneratedProtoCertA` | [../lean/GeneratedProtoCertA.lean](../lean/GeneratedProtoCertA.lean) | `6` | `[propext, Classical.choice, Quot.sound]` (`6/6`) | `0` |
| `GeneratedProtoCertB` | [../lean/GeneratedProtoCertB.lean](../lean/GeneratedProtoCertB.lean) | `16` | `[propext, Classical.choice, Quot.sound]` (`16/16`) | `0` |
| `GeneratedProtoCertC` | [../lean/GeneratedProtoCertC.lean](../lean/GeneratedProtoCertC.lean) | `21` | `[propext, Classical.choice, Quot.sound]` (`21/21`) | `0` |
| **Total** | [m4_lean_axioms_audit.txt](m4_lean_axioms_audit.txt) | **`59`** | **`59/59` standard axioms only** | **`0`** |

In `ProtocolFoundations`, `checkStep_error_witness` proves non-existence of a valid step (`¬ ∃ t, StepSafe e s op t`) and `checkTrace_reject_sound` proves non-existence of a valid trace (`¬ ∃ u, TraceSafe e s ops u`), while the concrete per-case `checkTrace = .error ⟨k, failure⟩` proofs pin the exact first failing step index and violated invariant code. In addition, [../scripts/reproduce.py](../scripts/reproduce.py) runs a **`10/10`** Python-vs-Lean differential `checkStep` check (`m4_summary.json["differential_checks"]`) verifying exact agreement between [../src/chemsop_ir.py](../src/chemsop_ir.py) and [../lean/ProtocolFoundations.lean](../lean/ProtocolFoundations.lean) on edge cases (`Stir`/`HeatChill` non-positive duration, reverse protic-into-water-sensitive moisture contamination, negative `React` heat release, negative `ControlledQuench` temperature rise, and full post-reaction taint union) and on `Separate` and `Filter` (valid and invalid partitions).

### 6.2 Authoritative AC4 Fault-Injection Summary (`9 / 9` Passed)

Grounded verbatim in [m4_fault_injection.json](m4_fault_injection.json):

| Fault ID | Case | Adversarial Scenario / Tamper Mutation | Failing Step | Exact Outcome / `invariant_code` | Status |
| :--- | :---: | :--- | :---: | :--- | :---: |
| **`FI-4A-1`** | 4A | Cumulative vessel overfill (`50 + 51 = 101 > 100 mL` on `reactor1`) | `1` | `rejected_compile_error` / `vessel_overfill` | **Passed** |
| **`FI-4A-2`** | 4A | Sealed-vessel headspace compression (`4053/20 > 150 kPa` at `298 K`) | `1` | `rejected_compile_error` / `pressure_limit_violation` | **Passed** |
| **`FI-4A-3`** | 4A | Tamper `reactor1.p_max_kPa` (`150 → 250`) in `GeneratedProtoCertA.lean` | `null` | `lean_kernel_rejection` (`exit 1`) | **Passed** |
| **`FI-4B-1`** | 4B | Unwashed `HCl` (`RG1`) residue + `Add(NaCN)` (`RG11`) in vented vessel `V` | `3` | `rejected_compile_error` / `transitive_taint_incompatibility` | **Passed** |
| **`FI-4B-2`** | 4B | Water wash (`RG100`) on unquenched `NaH` (`RG35`) residue in vessel `V` | `4` | `rejected_compile_error` / `incompatible_wash_solvent` | **Passed** |
| **`FI-4B-3`** | 4B | Remove `(1, 11)` from `incompatPairs` in `GeneratedProtoCertB.lean` (line `128`) | `null` | `lean_kernel_rejection` (`exit 1`) | **Passed** |
| **`FI-4C-1`** | 4C | `LLM-4C-03`: Global box bound to `"cstr-full"` (slack `-6560747382673914731/74687500000000000`) | `7` | `rejected_compile_error` / `cbf_ag_margin_violation` (`0` A–G) | **Passed** |
| **`FI-4C-2`** | 4C | `LLM-4C-02`: Excessive accumulation `x_accum = 1/10` (`MTSR = 87873/239 >= 365 K`) | `7` | `rejected_compile_error` / `stoessel_criticality_violation` (`0` A–G) | **Passed** |
| **`FI-4C-3`** | 4C | Set single-hold CBF reference residual to `0` in `GeneratedProtoCertC.lean` | `null` | `lean_kernel_rejection` (`exit 1`) | **Passed** |

---

## 7. Repository Hygiene, Clean-Room Compliance & Complete Resolved Bibliography

### 7.1 Repository Hygiene Audit ([m4_summary.json](m4_summary.json))

- **Character & Path Hygiene**: `cjk = 0`, `local_paths = 0`, `logs = 0`, `outputs = 0`, `tests = 0`, `restricted_identifiers_4b = 0`.
- **Tracked Slice Cap (`<= 300,000` B)**: All `11` tracked files under `data/raw/` range from `6,897` B (`XDL_2_5ax_Synthesis.xdl`) to `53,761` B (`cleanroom_cameo_rulebase.json`), well below the `300,000`-byte cap.
- **Lake Lockfile Hygiene**: `lake-manifest.json` pins `9` upstream git packages and `2` relative local path packages (`FormalChemLabM3`, `FormalChemLabM1`) with zero local absolute paths.

### 7.2 Complete Resolved Bibliography (`17 / 17` Verified Entries)

All **`17 / 17`** deduplicated literature identifiers cited in [../../../docs/m4_protocol_as_proof_plan.md](../../../docs/m4_protocol_as_proof_plan.md) Sections 1.1–1.2 resolved with `HTTP 200` (`8` Crossref DOIs + `9` arXiv IDs; `0` unresolved; [../data/bib_resolution.json](../data/bib_resolution.json)):

#### Crossref DOIs (`8 / 8`)

| # | DOI | First Author | Year | Venue / Type | Resolved Title |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 1 | `10.1126/science.aav2211` | Steiner | 2019 | *Science* | Organic synthesis in a modular robotic system driven by a chemical programming language |
| 2 | `10.1126/science.abc2986` | Mehr | 2020 | *Science* | A universal system for digitization and automatic execution of the chemical synthesis literature |
| 3 | `10.1016/j.device.2023.100111` | Wierenga | 2023 | *Device* | PyLabRobot: An open-source, hardware-agnostic interface for liquid-handling robots and accessories |
| 4 | `10.1039/D4DD00129J` | Fei | 2024 | *Digital Discovery* | AlabOS: a Python-based reconfigurable workflow management framework for autonomous laboratories |
| 5 | `10.1016/j.matt.2024.04.022` | Sim | 2024 | *Matter* | ChemOS 2.0: An orchestration architecture for chemical self-driving laboratories |
| 6 | `10.1016/j.matt.2024.10.015` | Darvish | 2025 | *Matter* | ORGANA: A robotic assistant for automated chemistry experimentation and characterization |
| 7 | `10.64898/2026.05.05.720956` | Song | 2026 | posted-content | Towards autonomous biology: Compiler-Verified Protocols as a Foundation for Real-World AI Execution |
| 8 | `10.1038/s42256-025-01152-1` | Zhou | 2026 | *Nature Machine Intelligence* | Benchmarking large language models on safety risks in scientific laboratories |

#### arXiv Identifiers (`9 / 9`)

| # | arXiv ID (Versioned) | First Author | Published | Article License | Resolved Title |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 9 | `2303.14100` (`v1`) | Marta Skreta | 2023-03-24 | `CC-BY-4.0` | Errors are Useful Prompts: Instruction Guided Task Programming with Verifier-Assisted Iterative Prompting |
| 10 | `2401.06949` (`v2`) | Kourosh Darvish | 2024-01-13 | arXiv non-exclusive | ORGANA: A Robotic Assistant for Automated Chemistry Experimentation and Characterization |
| 11 | `2403.03218` (`v8`) | Nathaniel Li | 2024-03-05 | `CC-BY-4.0` | The WMDP Benchmark: Measuring and Reducing Malicious Use With Unlearning |
| 12 | `2410.03769` (`v2`) | Tianhao Li | 2024-10-02 | `CC-BY-NC-ND-4.0` | SciSafeEval: A Comprehensive Benchmark for Safety Alignment of Large Language Models in Scientific Tasks |
| 13 | `2410.14182` (`v4`) | Yujun Zhou | 2024-10-18 | arXiv non-exclusive | LabSafety Bench: Benchmarking LLMs on Safety Issues in Scientific Labs |
| 14 | `2411.16736` (`v1`) | Haochen Zhao | 2024-11-23 | `CC-BY-4.0` | ChemSafetyBench: Benchmarking LLM Safety on Chemistry Domain |
| 15 | `2505.21605` (`v3`) | Fengqing Jiang | 2025-05-27 | `CC-BY-4.0` | SoSBench: Benchmarking Safety Alignment on Six Scientific Domains |
| 16 | `2606.31045` (`v2`) | Jingpu Yang | 2026-06-30 | `CC-BY-4.0` | LabGuard: Grounding Natural-Language Laboratory Rules into Runtime Guards for Embodied Laboratory Agents |
| 17 | `2610.20459` (`v1`) | Jiatong Li | 2026-10-14 | `CC-BY-4.0` | MolLean: A Process-Verifiable Language for Chemical Reasoning |
