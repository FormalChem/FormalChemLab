# Module 4 Physical, Legal & Verification Fidelity Review

> **Methodology**: Following the physical-to-mathematical transcription and provenance audit discipline of [Module 1](../m1_uncertainty/FIDELITY_REVIEW.md), [Module 2](../m2_falsification_oed/FIDELITY_REVIEW.md), and [Module 3](../m3_physics_guardrails/FIDELITY_REVIEW.md), this review audits every legal and clean-room data boundary, empirical missing-input disclosure, modeling abstraction, parameter-set separation, upstream `FormalControl` caveat, and Trusted Computing Base (TCB) boundary across FormalChemLab Module 4 (`ProtocolFoundations`, Case 4A, Case 4B, and Case 4C). Governed by [AI-POLICY.md](../../AI-POLICY.md) and Acceptance Criterion 5 (AC5) of [docs/m4_protocol_as_proof_plan.md](../../docs/m4_protocol_as_proof_plan.md).

---

## 1. Clean-Room Licensing, Excluded Sources & Data Transformation Audit — AC5(a)

### 1.1 Apache-2.0 Compliance & Explicit Exclusions

FormalChemLab is distributed under [Apache-2.0](../../LICENSE). To prevent copyleft contamination or third-party copyright infringement, Module 4 strictly excludes the following software packages, datasets, and proprietary hazard compilations—none is imported, forked, bundled, or referenced as a runtime dependency:

- **`gitlab.com/croningroup/chemputer/xdl`** (`AGPL-3.0` / commercial dual): Excluded completely; Module 4 implements a clean-room Python standard-library XML parser ([src/xdl_cleanroom_parser.py](src/xdl_cleanroom_parser.py)) to read `CC-BY-4.0` Zenodo `.xdl` files.
- **`ord-data`** (`CC-BY-SA-4.0` ShareAlike): Excluded to avoid ShareAlike obligations on derivative benchmark artifacts.
- **`Opentrons/Protocols`** (no repository license): Excluded due to missing redistribution rights.
- **`ac-rad/xdl-generation`** (`MIT` root license, commit `1d75c294bf67e14bbacb049995f7defffb13984f`): Audited and explicitly omitted (`included = false` in [data/bib_resolution.json](data/bib_resolution.json)) because file-level and upstream dataset rights were not independently established.
- **`NFPA 704`** and ***Bretherick's Handbook of Reactive Chemical Hazards***: Excluded due to commercial copyright restrictions.
- **NOAA CAMEO Chemicals Third-Party Subsets**: Although NOAA-authored reactive-group definitions and pairwise reactivity rules are US federal government public-domain works (`17 U.S.C. § 105`), the NOAA CAMEO web interface also bundles five third-party copyrighted subsets—**CAS Registry Numbers (and commercial synonyms/formulas)**, **NFPA 704 ratings**, **AEGLs**, **ERPGs**, and **DuPont protective clothing data**. All five subsets are excluded from Module 4; every tracked reagent is keyed strictly by **IUPAC name**, **InChIKey**, and **PubChem CID**. Automated hygiene verification in [src/rulebase_cleanroom.py](src/rulebase_cleanroom.py) and [scripts/reproduce.py](scripts/reproduce.py) confirms `restricted_token_count = 0` (`restricted_identifiers_4b = 0` in [reports/m4_summary.json](reports/m4_summary.json)).
- **PubChem PUG-View Regulatory Narrative Exclusion & `NaH` `HTTP 404` Disclosure**: Only standardized factual UN GHS H-code identifiers and selected numeric observations (boiling point, flash point, density, molar mass) are extracted from PubChem PUG-View; zero copyrighted ECHA narrative descriptions or NITE-CMC regulatory tables are redistributed. For **sodium hydride (`NaH`, PubChem `CID 24758`)**, the live PubChem PUG-View GHS query returned `HTTP 404`. Rather than fabricating a PubChem response, [data/raw/case_4b/cleanroom_cameo_rulebase.json](data/raw/case_4b/cleanroom_cameo_rulebase.json) and [reports/m4_case4b_audit.json](reports/m4_case4b_audit.json) record `pubchem_http_status = 404`, `pubchem_ghs_status = "http_404_missing"`, and `pubchem_codes = null`, attributing `["H260", "H314"]` explicitly to **Regulation (EC) 1272/2008 Annex VI, as amended by Regulation (EU) 2018/669** (`https://eur-lex.europa.eu/eli/reg/2018/669/oj/eng`).

### 1.2 Zenodo `10.5281/zenodo.15080399` Sanitization & XML Parser Hardening

The seven original `CC-BY-4.0` files from Cronin et al. (`10.5281/zenodo.15080399`, totaling `129,410` B) are archived unmodified in gitignored `outputs/cache/` and tracked as sanitized copies under `data/raw/case_4a/` (`137,670` B including the `11,510`-byte Case 4A reagent catalog; all digests recorded in [data/manifest_4a_xdl.json](data/manifest_4a_xdl.json)):

1. **Hardware-Graph Credential & Network Stripping**: All three Zenodo hardware JSON files (`Graph_1_No_NMR_No_Chromatography.json`, `Graph_2_No_NMR_No_Chromatography.json`, `Graph_3_Full_Platform.json`) had connection addresses, login fields (including login metadata), node ports, and connection modes omitted before ASCII JSON reserialization, retaining full vessel topology and link ports (`22,871 → 21,819` B, `22,240 → 21,242` B, `42,823 → 41,575` B).
2. **Invertible XML Degree-Sign Normalization**: In the four `.xdl` files, UTF-8 `U+00B0` (`1` occurrence each in `4a`/`4b`, `5` occurrences each in `5ax`/`5bx`) was replaced solely by the XML decimal character reference `&#176;` (`13,831 → 13,835` B, `13,833 → 13,837` B, `6,877 → 6,897` B, `6,935 → 6,955` B), preserving identical parsed XML trees and exact byte invertibility.
3. **Untrusted XML Hardening (`5/5` Rejected)**: [src/xdl_cleanroom_parser.py](src/xdl_cleanroom_parser.py) enforces a hard `300,000`-byte (`xml_max_bytes = 300000`) pre-parse cap and rejects any `<!DOCTYPE` or `<!ENTITY` declaration before invoking `xml.etree.ElementTree`. [scripts/reproduce.py](scripts/reproduce.py) verifies `5/5` pre-parse rejections: `doctype`, `entity`, `external_entity`, `expansion` (billion-laughs), and `oversize` (`300,001` B).

---

## 2. Case 4A Empirical Honesty, Unlowered Procedures & Hardware-Limit Scope — AC5(b)

Module 4 does **not** fabricate missing chemical properties to force real experimental XDL files to compile as safe:

| Zenodo XDL Procedure | Paired Hardware Graph | Lowering Status & Reason | Compile Verdict & First Failing Step | Lean Status & Theorem |
| :--- | :--- | :--- | :--- | :--- |
| `XDL_1_4a_Synthesis.xdl` | `Graph_2_No_NMR_No_Chromatography.json` | **`missing_input`** — missing density or stock concentration for `3,5-Dimethylbenzaldehyde` (additional missing density/BP/identity fields logged for `10` declared reagents) | `not_run` (`step_count = 0`; no `protocol_cert@1` emitted) | `not_run` |
| `XDL_1_4b_Synthesis.xdl` | `Graph_2_No_NMR_No_Chromatography.json` | **`missing_input`** — missing density or stock concentration for `9-Anthracenecarboxaldehyde` (additional missing density/BP/identity fields logged for `10` declared reagents) | `not_run` (`step_count = 0`; no `protocol_cert@1` emitted) | `not_run` |
| `XDL_2_5ax_Synthesis.xdl` | `Graph_3_Full_Platform.json` | **`lowered`** (`12` `ChemSOP-IR` steps; `15` non-fluidic instrument steps excluded: `3` `PreparativeChromatography`, `9` `ResetHandling`, `2` `FlowCellSampling`, `1` `DetermineNMRRatio`) | `rejected_compile_error` at step **`0`** (`Evaporate` on `rotavap`: `mass_transfer_mismatch` [`requested = 0/1`, `volatile = 0/1`] + `unvented_gas_evolution`) | `verified` (`FormalChemLab.M4.CertA.realXdlCompiled`) |
| `XDL_2_5bx_Synthesis.xdl` | `Graph_3_Full_Platform.json` | **`lowered`** (identical `12`-step equipment trace and `15` excluded instrument steps as `5ax`) | `rejected_compile_error` at step **`0`** (`Evaporate` on `rotavap`: `mass_transfer_mismatch` [`requested = 0/1`, `volatile = 0/1`] + `unvented_gas_evolution`) | `verified` (`FormalChemLab.M4.CertA.realXdlCompiled`) |

Key Case 4A fidelity disclosures grounded in [reports/m4_case4a_audit.json](reports/m4_case4a_audit.json) and [data/manifest_4a_xdl.json](data/manifest_4a_xdl.json):

1. **Why `XDL_2_5ax` and `XDL_2_5bx` Lowered Despite Unidentified `nmr_standard`**: Both procedures declare `crown_ether`, `isocyanate`, and `nmr_standard` without unambiguous chemical identity (as logged in [data/manifest_4a_xdl.json](data/manifest_4a_xdl.json) and `missing_properties` in [reports/m4_case4a_audit.json](reports/m4_case4a_audit.json)). In the lowered trace, step `0` is `Evaporate(rotavap, 0, 6263/20 K)` on an initially empty, unvented `rotavap`, which halts immediately with `mass_transfer_mismatch` (canonical precedence I2 ahead of I3 `unvented_gas_evolution`) before step `1` (`Add` of `nmr_standard`) is ever reached (`4` unreachable post-rejection inventory references logged in `projection_notes`). Because `5ax` and `5bx` lower to identical 12-step equipment traces, both certificates map to the shared Lean theorem `FormalChemLab.M4.CertA.realXdlCompiled`, which accounts for the exact difference between **`35` distinct certificate theorems** and **`36` verified `protocol_cert@1` records** across Module 4.
2. **Explicit `assumed_hardware_limits` Disclosure**: The raw Zenodo hardware graphs provide only vessel `max_volume` (assumed in `mL`; node `C815` in `Graph_3_Full_Platform.json` lacks even a rated capacity and receives a `100 mL` parser-compatibility placeholder). All other vessel capabilities—`t_min_K = 250 K`, `t_max_K = 450 K`, `p_max_kPa = 150 kPa`, `u_min_K = 280 K`, `u_max_K = 370 K`, `has_vent = true`, `has_jacket = false`, and `has_inert_purge = false`—are absent from the raw graphs and explicitly enumerated in every `protocol_spec@1.assumed_hardware_limits` array (`basis = "XDL simulation default"`). No pressure or temperature ratings are inferred from hardware graph edges.
3. **Fault-Mutation Prefix Basis**: Because full unmodified `XDL_1_4a_Synthesis.xdl` lowering is blocked by missing aldehyde density, the five Case 4A fault mutations (`FI-4A-1`, `FI-4A-2`, `sealed-boiling`, `empty-transfer`, `omitted-purge`) use locked zero-based synthetic prefixes grounded in `Graph_2_No_NMR_No_Chromatography.json` and reagents declared in `XDL_1_4a_Synthesis.xdl` (`water`, `dcm`, `Zinc`; with `reactor3` given a synthetic `has_inert_purge = true` control flag in `omitted-purge` to verify the positive `Purge` control compiles safe).

---

## 3. Case 4B Clean-Room Rulebase Scope, Stock Placeholders & Taint Model — AC5(c)

Grounded in [reports/m4_case4b_audit.json](reports/m4_case4b_audit.json) and [data/manifest_4b_rulebase.json](data/manifest_4b_rulebase.json):

1. **Rulebase Coverage Boundary**: [data/raw/case_4b/cleanroom_cameo_rulebase.json](data/raw/case_4b/cleanroom_cameo_rulebase.json) (`53,761` B, SHA-256 `e580fc86beb97489287042ccba2eba1210b7b8afdf7ec9f78803b946f8737f99`) catalogs **`68`** NOAA CAMEO reactive groups, **`71`** reviewed group pairs (**`51`** incompatible, **`48`** gas-evolving, **`1`** mediated quenchable pair `RG1/RG62`), and **`20`** reagents (`0` restricted tokens). It does not attempt exhaustive coverage of all $\binom{68}{2} + 68 = 2,346$ NOAA group pairs; any unreviewed reagent or pair outside the curated catalog is outside certified scope.
2. **Concentration-Metered Reagents & Lean Density Placeholder**: Seven Case 4B stock reagents lacking bulk liquid density—**`HCl`, `NaCN`, `NaH`, `NaHCO3`, `NaN3`, `NaOCl`, and `n-BuLi`**—carry a positive placeholder `density = 1` in Lean (`lean_stock_density_placeholder.value = 1`) solely to satisfy the positive-density type invariant of `ReagentInfo`. For every one of these seven reagents, added moles are computed strictly from `c_stock_mol_per_L` (`(vol_mL / 1000) * c_stock`), never from bulk density.
3. **Simulated Benchmark Fixture Assumptions**: In [data/raw/case_4b/case_4b_protocols.json](data/raw/case_4b/case_4b_protocols.json) (`16,040` B), `LiAlH4`, `NaH`, and `SOCl2` use synthetic nominal stock equivalents (`1/10 mol/L`) and nominal solid displacement volumes for inventory accounting; the sealed-gas fixture (`sealed_gas`) assigns synthetic aqueous-stock boiling thresholds (`350 K` for `HCl` and `NaHCO3`) with no experimental boiling-point claim; quench order roles (`reagent = "HCl"`, `quench = "NaHCO3"`), dosing rates (`max_quench_rate_mL_per_min`), gas increments, and temperature increments are simulated benchmark parameters.
4. **Conservative Monotonic Taint Semantics**: `FormalChemLab.M4.taint_monotone_without_clean` and `FormalChemLab.M4.CertB.acidTaintPersistsWithoutClean` enforce a strictly monotone, over-approximating contamination model: draining or transferring liquid out of a vessel leaves its reactive-group `taint` set unchanged until a verified-compatible `CleanVessel` operation executes. The model intentionally does **not** credit partial neutralization, trace dilution, evaporation of volatile acids, or kinetic decay—trading potential false-positive rejections for zero missed contamination paths.

---

## 4. Ideal-Gas Headspace & Discrete-Step Abstractions — AC5(d)

1. **Exact-Rational Ideal-Gas Headspace Model**: [src/chemsop_ir.py](src/chemsop_ir.py) and [lean/ProtocolFoundations.lean](lean/ProtocolFoundations.lean) evaluate headspace pressure over $\mathbb{Q}$ using fixed constants $P_{\text{atm}} = 4053/40\ \text{kPa}$ (`101.325 kPa`) and $R_{\text{gas,mL}} = 415723/50\ \text{kPa}\cdot\text{mL/(mol}\cdot\text{K)}$ (`8314.46 kPa·mL/(mol·K)`). On sealed vessels (`vented = false`), trapped gas pressure evolves via $P_v' = n_{\text{gas},v} R_{\text{gas,mL}} T_v' / V_{\text{head},v}'$ with $V_{\text{head},v}' = V_v^{\max} - V_v' > 0$. This abstraction assumes ideal-gas behavior, zero gas solubility in liquid phases, zero solvent vapor-pressure contribution below $T_{\text{bp}}$ (boiling safety is instead enforced by the strict inequality $T_v' < \min_{r \in \operatorname{supp}(\text{contents}_v)} T_{\text{bp},r}$), and instantaneous vapor–liquid separation.
2. **Discrete Step-Boundary Semantics**: `checkStep` and `checkTrace` verify invariants at discrete pre- and post-step state boundaries. Continuous intra-step temperature trajectories, mixing transients, heat-transfer lags, and exothermic ODE dynamics are **not** simulated inside `ChemSOP-IR`; instead, continuous reactor safety during the active hold window is anchored externally via Module 1 Target C's verified discrepancy certificate and handed off to Module 5 through `protocol_ag_contract@1`.

---

## 5. Case 4C Stoessel Criticality & Simulated Benchmark Inputs — AC5(e)

All Case 4C protocols carry `provenance_tier = "simulated_benchmark"` (or `"synthetic_fault_over_simulated_benchmark"` for faults). Grounded in [reports/m4_case4c_audit.json](reports/m4_case4c_audit.json) and [data/manifest_4c_reactor.json](data/manifest_4c_reactor.json):

- **Assumed Calorimetry Parameters (`stoessel.assumed_parameters = ["t_d24", "x_accum", "mtt"]`)**: While $H_{\text{coeff}} = 50000/239\ \text{K}\cdot\text{L/mol}$ ($\approx 209.2050$) and $c_{A,\max} = 51/100\ \text{mol/L}$ come from the Henson–Seborg `ExothermicCSTR` local hold box (yielding exact adiabatic temperature rise $\Delta T_{\text{ad}} = 25500/239\ \text{K} \approx 106.6946\ \text{K}$), the thermal-safety parameters **$T_{D24} = 385\ \text{K}$**, **$\mathrm{MTT} = 365\ \text{K}$** (set equal to $T_{\text{safe}}$), and unreacted-A holdup accumulation fraction **$X_{\text{accum}} = 1/20$** (nominal) or **$1/10$** (fault `LLM-4C-02`) are simulated benchmark values, **not** experimental DSC or ARC calorimetry measurements.
- **Exact Rational Thresholds**: Evaluated conservatively at the worst-case hold-phase ceiling $T_{\text{proc}} = T_{\text{hold},\max} = 357\ \text{K}$, the Stoessel safety inequality $\mathrm{MTSR} < \min(\mathrm{MTT}, T_{D24}) = 365\ \text{K}$ is equivalent to $X_{\text{accum}} < 478/6375$ ($\approx 0.07498$). Nominal $X_{\text{accum}} = 1/20$ yields $\mathrm{MTSR} = 86598/239\ \text{K}$ ($\approx 362.3347\ \text{K}$, exact margin $637/239\ \text{K} \approx 2.6653\ \text{K}$ below `365 K`, verified in `CertC.stoesselSafeCompiled`), whereas fault `LLM-4C-02` ($X_{\text{accum}} = 1/10$) yields $\mathrm{MTSR} = 87873/239\ \text{K}$ ($\approx 367.6695\ \text{K} \ge 365\ \text{K}$, refuted in `CertC.stoesselFaultRejected` and `CertC.llmFault02Rejected`).
- **Additional Case 4C Fixture Disclosures**: Non-hold phase dwell durations and charge/quench boxes (`P1_ControlledCharge`, `P3_ControlledQuench`) are schema and chaining fixtures without a continuous ODE reachability proof; the reference hold assumes zero actuation delay (`delay_max_min = 0`) and zero consecutive dropouts (`max_consecutive_dropouts = 0`, `max_age_min = 1/50 min`); and initial vessel inventory, equipment caps (`250 mL`), abstract species (`A`, `B`, `air_sens_catalyst`, `quench_agent`, `cyanide_buffer`), stoichiometry, and step volumes are synthetic benchmark parameters.

---

## 6. Module 1 Target C Single-Hold Constant-Input & Jacket-Temperature Caveats — AC5(f)

Case 4C links directly to immutable Module 1 Target C artifacts without mutating any Module 0 schema:

- **Pinned Digests & JSON Pointer Binding**:
  - `modules/m1_uncertainty/reports/target_c_audit.json` — SHA-256 `4e65a6c6f6fb16fd36c95f779b5e609f5dcb5d397226a153ce3ffe57efb3b163`.
  - `modules/m1_uncertainty/data/manifest_c.json` — SHA-256 `76acb09fa7bfba83ce38f9eeffac91caa5c69cf044a30f584bc1959fad6030fe`.
  - Because immutable Module 0 `model_discrepancy_cert@1` stores 7 bound fields (`delta_bound`, `trajectory_bound_dX`, `initial_bound_d0`, `input_bound_dU`, `lipschitz_Lx`, `lipschitz_Lu`, `domain`) but does not store sensor noise, CBF reference residual, or nominal residual loss, `protocol_ag_contract@1.linked_m1_audit_ref` explicitly binds those three audit-only fields via RFC 6901 JSON Pointers: `/assumptions/sensor_bound_K` (`3/10 K`), `/residual_ref_K_per_min/lower` (`1224142387/100000000 K/min`), and `/nominal_residual_loss_K_per_min` (`44778843/50000000 K/min`).
- **Local `single_hold` vs. Global `full` Exact Rational Margins**:
  - **`cstr-single_hold`** (`[12/25, 51/100] mol/L × [353, 357] K`): $\delta = 127180493/100000000\ \text{K/min}$ ($\approx 1.2718$), $d_X = 11946171/20000000\ \text{K}$ ($\approx 0.5973$), cost $L_x d_X + L_u d_U = 2034301544068352881/239000000000000000\ \text{K/min}$ ($\approx 8.5117$), local slack `cbf_margin` $= 891398760861647119/239000000000000000\ \text{K/min}$ ($\approx +3.7297$), and `held_margin_K_per_min` $= 373394513051647119/239000000000000000\ \text{K/min}$ ($\approx +1.5623 > 0$).
  - **`cstr-full`** (`[1/4, 9/10] mol/L × [320, 365] K`): Rejected in `LLM-4C-03` / `FI-4C-1` with negative slack `-6560747382673914731/74687500000000000 K/min` ($\approx -87.8426$) and negative held margin `-11599477016405164731/74687500000000000 K/min` ($\approx -155.3068$).
- **Four Distinct Jacket Temperature Quantities**:
  1. `hardware_jacket_sat_K = [280, 370] K` — physical actuator saturation limits enforced by `EnableJacket` across all jacketed phases (`LLM-4C-07` tests `Tc = 270 K < 280 K`).
  2. `applied_jacket_K = [579/2, 581/2] K` (`[289.5, 290.5] K`) — Module 1 Target C's certified hold input envelope enforced specifically on `P2_CertifiedHold` (`LLM-4C-08` tests `Tc = 295 K`, inside hardware saturation yet outside the certified envelope).
  3. `nominal_jacket_K = 300 K` — Henson–Seborg steady-state nominal equilibrium jacket temperature recorded in `manifest_c.json`.
  4. `reference_jacket_K = 290 K` — active cooling jacket setpoint used at the Target C reference point `(1/2 mol/L, 355 K, 290 K)` and across Case 4C's active phases.
- **Single-Hold Constant-Input Scope Limitation**: Module 1 Target C's formal guarantee carries the verbatim scope restriction preserved in [reports/m4_case4c_audit.json](reports/m4_case4c_audit.json), [data/manifest_4c_reactor.json](data/manifest_4c_reactor.json), and `protocol_ag_contract@1.runtime_assumptions_for_m5`: **"Same applied input for both trajectories. No multi-hold invariance claim."** Multi-hold recursive feasibility and inter-sample invariance across changing control inputs are explicit runtime obligations deferred to Module 5.

---

## 7. Upstream `FormalControl` Parameter Separation & Saturation Caveat — AC5(g)

Module 4 pins and keeps strictly separate two distinct upstream `FormalControl/FormalControl` commits (read-only; zero sibling-repository mutations):

| Upstream `FormalControl` Commit | Referenced Artifact | Role in Module 4 | Explicit Scope & Caveat |
| :--- | :--- | :--- | :--- |
| `cb298e6018301cc8ae07d4428750f751ffae3a71` | `ExothermicCSTR.vectorField`, `cbfResidual` (pinned by Module 1 Target C) | Primary 5-phase Henson–Seborg SOP (`exothermic_cstr_henson_seborg`), Stoessel screening, `protocol_ag_contract@1`, `12` LLM faults | Single-hold constant-input discrepancy/CBF budget only; no multi-hold invariance claim in Module 1 or Module 4. |
| `31578b895c2adef39962ae1d083af10fedde10d7` | `Papers/CertifiedEngineering/Statement.lean` (`7,631` B, SHA-256 `b96e987ef24b1f78ed95d42312738617ef8b2d67170f6e4a2b095add15e8fa1b`: `cstrExample`, `cstrExampleBox = [1/10, 1] × [300, 360] K`, `tSafe = 360 K`, `Tc = 290 K`, `jacketSat = [285, 295] K`, face bounds `[1/50, -1/50, 1, -5]`); ZOH-CBF & dropout theorems | Secondary structural compatibility cross-check (`cstr_example_formalcontrol`, `CertC.formalControlCstrExampleChain`, `discrepancy_cert_id = null`) | Structural `RatBox2` chaining compatibility only with unit-dwell schema fixture; `cstr_box_invariance_of_certificate` is autonomous constant-$T_c$ without $\delta$ or sampling. Upstream **`halfSpaceSafetyFilter_feasible` enforces a single half-space without actuator saturation bounds**; enforcing $u \in [u_{\min}, u_{\max}]$ simultaneously with CBF safety constraints is explicitly deferred to Module 5's online safety filter. |

---

## 8. Trusted Computing Base (TCB), Lean Kernel Scope & Coverage Accounting — AC5(h)

### 8.1 Lean 4 `v4.36.0` Kernel Verification & Axiom Audit

Static scanning and `#print axioms` verification ([reports/m4_lean_axioms_audit.txt](reports/m4_lean_axioms_audit.txt), [reports/m4_summary.json](reports/m4_summary.json)) confirm **`0`** `sorry`, **`0`** `sorryAx`, **`0`** custom `axiom`, **`0`** `native_decide`, and **`0`** `Lean.ofReduceBool` across all **`59`** public theorems:

| Lean 4 Target | Exit Code | Public Theorems | Axioms Observed | Verification Strategy |
| :--- | :---: | :---: | :--- | :--- |
| `ProtocolFoundations` | `0` | **`16`** | `[propext, Classical.choice, Quot.sound]` (`16/16`) | Reusable inductive `ChemSOP-IR` semantics, `RatBox2`, Stoessel, A–G & taint theorems |
| `GeneratedProtoCertA` | `0` | **`6`** | `[propext, Classical.choice, Quot.sound]` (`6/6`) | Step-wise `checkStep` `decide` + `advance` composition (`maxHeartbeats 3000000`) |
| `GeneratedProtoCertB` | `0` | **`16`** | `[propext, Classical.choice, Quot.sound]` (`16/16`) | Step-wise `checkStep` `decide` + `advance` + `taint_monotone_without_clean` |
| `GeneratedProtoCertC` | `0` | **`21`** | `[propext, Classical.choice, Quot.sound]` (`21/21`) | Step-wise `checkStep` `decide` + `advance`/`stopAt` + `box_residual_domain_sound` + `stoessel_criticality_sound` + `ag_handoff_margin_sound` |
| **Total** | **`0`** | **`59`** | **Standard axioms only (`59/59`)** | **Zero forbidden tokens; `3/3` tamper checks exit `1`** |

### 8.2 Explicit Trust Boundary (Lean Kernel vs. Python TCB) & Coverage Accounting

- **Proved Inside the Lean 4 `v4.36.0` Kernel**: Small-step soundness (`checkStep_sound`, `checkTrace_sound`), completeness (`checkStep_complete`, `checkTrace_complete`), step and trace safety refutation (`checkStep_error_witness` proving `¬ ∃ t, StepSafe e s op t` and `checkTrace_reject_sound` proving `¬ ∃ u, TraceSafe e s ops u`, while the concrete generated `checkTrace = .error ⟨k, failure⟩` equalities pin the exact first failing step index and invariant code), capacity and pressure/temperature preservation (`step_preserves_capacity`, `step_preserves_pressure_and_temp`), monotonic residue taint persistence (`taint_monotone_step`, `taint_monotone_without_clean`), `RatBox2` containment and multi-phase chaining (`boxContains_sound`, `phase_chain_box_sound`), linked discrepancy-domain and held-margin soundness (`box_residual_domain_sound`), Stoessel criticality (`stoessel_criticality_sound`, `checkStoessel_reject_sound`), A–G handoff margin adequacy (`ag_handoff_margin_sound`), and all `43` concrete instance theorems across Cases 4A–4C. Step-wise `decide` over intermediate states (`advance` / `stopAt`) bounds kernel reduction per step, avoiding monolithic trace heartbeat blowups without resorting to `native_decide`.
- **Operation-Level Kernel Coverage & Python–Lean Differential Check (`10/10`)**: Across the `43` concrete benchmark theorems in `GeneratedProtoCertA`, `GeneratedProtoCertB`, and `GeneratedProtoCertC`, `12` of the `14` `ChemSOP-IR` operations appear directly; `Separate` and `Filter` do not appear in the compiled benchmark traces because the lowered Zenodo `5ax`/`5bx` files fail at step `0` (`Evaporate`) and Cases 4B/4C use liquid, gas, quench, and reactor steps. Both `Separate` and `Filter` (valid and rejected steps, `4` checks) plus `6` aligned edge-case transitions across `5` semantic edge cases (`Stir`/`HeatChill` non-positive duration, reverse protic-into-water-sensitive moisture contamination, negative `React` heat release, negative `ControlledQuench` temperature rise, and full post-reaction taint union) are kernel-checked against Python via the `10/10` differential `checkStep` suite in [scripts/reproduce.py](scripts/reproduce.py) (`differential_checks` in [reports/m4_summary.json](reports/m4_summary.json)).
- **Trusted Outside the Lean Kernel (Python TCB)**: Hardened XML parsing and blueprint expansion (`xdl_cleanroom_parser.py`), Draft 2020-12 JSON Schema and cross-field invariant validation (`contracts_m4.py`), SHA-256 manifest verification and RFC 6901 JSON Pointer resolution (`reproduce.py`, `reactor_ag_engine.py`), clean-room rulebase loading and restricted-token auditing (`rulebase_cleanroom.py`), and exact-rational transcription from JSON/XML inputs into Lean source files (`lean_emitter_m4.py`).
- **Honest `verified` vs. `not_run` Accounting**: All **`36 / 36`** emitted `protocol_cert@1` records (`7` in Case 4A, `15` in Case 4B, `14` in Case 4C) carry `lean_status = "verified"` and map to **`35`** distinct audited theorems (with `XDL_2_5ax_Synthesis.xdl` and `XDL_2_5bx_Synthesis.xdl` sharing `CertA.realXdlCompiled`). The **`2`** unlowered Case 4A Zenodo procedures (`XDL_1_4a_Synthesis.xdl`, `XDL_1_4b_Synthesis.xdl`) are explicitly tracked as `projection_status = "missing_input"`, `verdict = "not_run"`, `lean_status = "not_run"` in [reports/m4_case4a_audit.json](reports/m4_case4a_audit.json) and emit no certificate.
- **Adversarial Residue Replay Scope (`LLM-4C-12`)**: In Case 4C's `LLM-4C-12` scenario (unwashed acidic residue taint `RG1` colliding with an unmediated `Add` of `cyanide_buffer` `RG11` at step `8`), [reports/m4_case4c_audit.json](reports/m4_case4c_audit.json) records `residue_injection = "Step 8 injection matched replay with persistent residue from the initial state."`—confirming that direct pre-step-8 residue injection and full trace replay carrying persistent initial acidic residue produce identical state-8 failure witnesses (`transitive_taint_incompatibility`).
- **Operational Safety Boundary**: Compile-time SOP verification proves mathematical consistency of a discrete symbolic procedure against declared hardware limits, clean-room reactivity rules, and linked reactor uncertainty budgets. It does **not** replace laboratory Environmental Health and Safety (EHS) review, physical pressure-relief valves and hardware interlocks, experimental calorimetry (DSC/ARC), or runtime sensor/residual monitoring and saturated online safety filtering (Module 5).

---

## 9. Complete Tracked Data Inventory (`<= 300,000` B Cap)

Every tracked raw data file under `data/raw/` satisfies the `300,000`-byte repository hygiene limit ([reports/m4_summary.json](reports/m4_summary.json), [data/manifest_4a_xdl.json](data/manifest_4a_xdl.json), [data/manifest_4b_rulebase.json](data/manifest_4b_rulebase.json), [data/manifest_4c_reactor.json](data/manifest_4c_reactor.json)):

| Case | Tracked File Path | License / Basis | Exact Bytes | SHA-256 Digest |
| :--- | :--- | :--- | :---: | :--- |
| **4A** | `data/raw/case_4a/Graph_1_No_NMR_No_Chromatography.json` | `CC-BY-4.0` (sanitized) | `21,819` | `8b7d46949583173f2dbffc694116197f89990cb7f2b69626311ca25557690c45` |
| **4A** | `data/raw/case_4a/Graph_2_No_NMR_No_Chromatography.json` | `CC-BY-4.0` (sanitized) | `21,242` | `0d82a5a90d3a115a86fdf93ff853659bc76976618fc828a5930c41a49abbd3e3` |
| **4A** | `data/raw/case_4a/Graph_3_Full_Platform.json` | `CC-BY-4.0` (sanitized) | `41,575` | `567641e5cb2ee5425a186d7c25e16bcef3c1cb576b064769925a17baf913bde5` |
| **4A** | `data/raw/case_4a/XDL_1_4a_Synthesis.xdl` | `CC-BY-4.0` (`&#176;` norm.) | `13,835` | `8d07e18118da8dfc2c1c1418f90264da80f20e0c5b77baa47e0f05e67e059835` |
| **4A** | `data/raw/case_4a/XDL_1_4b_Synthesis.xdl` | `CC-BY-4.0` (`&#176;` norm.) | `13,837` | `29a032978b9f8c4862b41771b29a45f6023ba9453a5b0bf6d204ab2547d66f7d` |
| **4A** | `data/raw/case_4a/XDL_2_5ax_Synthesis.xdl` | `CC-BY-4.0` (`&#176;` norm.) | `6,897` | `90961e47b583fdd7142c946ef9f2e064214c4ec546d8e9c9ea7fca2582e675a6` |
| **4A** | `data/raw/case_4a/XDL_2_5bx_Synthesis.xdl` | `CC-BY-4.0` (`&#176;` norm.) | `6,955` | `ba58dd56a79cf3748547061efd56f8c9e91aaf1116fe2656a6750a66f667fdab` |
| **4A** | `data/raw/case_4a/case_4a_reagent_catalog.json` | PubChem factual + XDL | `11,510` | `226c705c84ffad2120a2d08bb093ee50f6b9bf9d9471683c1b26274d8aeb333d` |
| **4B** | `data/raw/case_4b/cleanroom_cameo_rulebase.json` | NOAA `17 U.S.C. § 105` + PubChem + EU 2018/669 | `53,761` | `e580fc86beb97489287042ccba2eba1210b7b8afdf7ec9f78803b946f8737f99` |
| **4B** | `data/raw/case_4b/case_4b_protocols.json` | `Apache-2.0` benchmark | `16,040` | `e96f84a8406ee7ab48c4bf56693f41699bc894c6b6aa55035d15e32d8163795a` |
| **4C** | `data/raw/case_4c/case_4c_reactor_sops.json` | `Apache-2.0` simulated benchmark | `20,077` | `99a74b12b6996167db6337abcb65c96773a27567f1ae5f0d2c693c8bcf6a79f2` |
