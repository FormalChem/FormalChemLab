# Case 2B Audit Report: Dual-Track Electrochemistry (PEMWE Polarization & NiFe LDH Multi-Observable OER)

> **Evidence Classification**: Primary wet-lab electrochemistry (`evidence = "wet_lab"`): Track 2B-1 uses `standard_uncertainty` (`±1 mV` assumed standard uncertainty, `k = 1`); Track 2B-2 uses `expanded_uncertainty` (`replicate_spread` on `n = 2` replicates, contrasted transparently with 95% Empirical Bernstein brackets).  
> **Governance**: Governed by [AI-POLICY.md](../../../AI-POLICY.md) and [docs/m2_falsification_oed_plan.md](../../../docs/m2_falsification_oed_plan.md).  
> **Primary Audit Artifacts**: [m2_case_b_audit.json](m2_case_b_audit.json) | [m2_case_b_axioms.txt](m2_case_b_axioms.txt) | [manifest_2b_electrochem.json](../data/manifest_2b_electrochem.json) | [GeneratedDiscCertB.lean](../lean/GeneratedDiscCertB.lean)

---

## 1. Dual-Track Data Provenance & Upstream Anomaly Ledger

Case 2B pairs a tracked PEM water electrolysis (PEMWE) polarization-curve benchmark (Track 2B-1, exercising parameter-box envelope separation) with a multi-observable alkaline OER dataset (Track 2B-2, exercising multi-observable non-identifiability breaking and family-wide mechanistic falsification).

### 1.1 Audited Input Files (`manifest_2b_electrochem.json`)

| Track | File | Primary Attribution & DOI | License | Scope & Provenance Notes | SHA-256 |
| :---: | :--- | :--- | :---: | :--- | :--- |
| **2B-1** | [polarization.csv](../../m1_uncertainty/data/raw/target_b/polarization.csv) | Chen (2026), `10.5281/zenodo.23086317` | `CC-BY-4.0` | 60 °C `LCWE_25_10_60C_1bara_1L` sheet (`Polarization_DataPoint_End10Mean.xlsx`, 19 points, `Currentset_A / 25 cm^2`, `Voltage_V / 10 cells`) | `7f72230a306074f642c0913673e7bd891ce9ce32e2d1c169b5c22364bf71ce8c` |
| **2B-1** | [hfr.csv](../../m1_uncertainty/data/raw/target_b/hfr.csv) | Chen (2026), `10.5281/zenodo.23086317` | `CC-BY-4.0` | 60 °C HFR (`EIS_Polarization_DataPoint_End10Mean.xlsx`, 5 ASR points in `ohm*cm^2`: `0.179980`, `0.180292`, `0.180029`, `0.179832`, `0.179888`) | `2d588c1656d5b8c8e5d0a2f33d09641bc477c3fa7fd2e8e933cf8d62e38987e8` |
| **2B-2** | [Material.csv](../data/raw/case_2b/Material.csv) | Berger et al. (2023), `10.5281/zenodo.8031660`, `10.1002/celc.202300235` | `CC-BY-4.0` | Preparation metadata for `NiFeC`, `NiFeP`, and `NiFeB` (`3,510` bytes) | `cde01aa330487a7c6b70ad49b585f93eb3650711d17f85575443ccf727407a68` |
| **2B-2** | [Figure_4.csv](../data/raw/case_2b/Figure_4.csv) | Berger et al. (2023), `10.5281/zenodo.8031660`, `10.1002/celc.202300235` | `CC-BY-4.0` | 9-step steady-state chronoamperometry (`0.500–0.700 V` vs. Ag/AgCl) with $R_s$; replicates `NiFeC: 2`, `NiFeP: 1`, `NiFeB: 2` (`265,510` bytes) | `ab4cb544b23b014d97e4440446ee19d96dd6cd7c520676e8ed730c5635f58757` |
| **2B-2** | [Figure_5.csv](../data/raw/case_2b/Figure_5.csv) | Berger et al. (2023), `10.5281/zenodo.8031660`, `10.1002/celc.202300235` | `CC-BY-4.0` | LSV sweeps across 5 KOH concentrations (`0.2, 0.4, 0.6, 0.8, 1.0 M`; measured pH `13.13, 13.37, 13.51, 13.59, 13.68`); replicates `NiFeC: 2`, `NiFeP: 1`, `NiFeB: 1` (`98,403` bytes) | `5f6319f5495c85487e990d25b7d39bae94121022fdd524d9104c05015e7eb62a` |

### 1.2 Explicitly Documented Upstream Anomalies (Preserved Verbatim)

1. **`Figure_4.csv` `pH 16.67` Header Anomaly**: The raw CSV header in `Figure_4.csv` reads `"1 M KOH (pH 16.67)"`, whereas `Figure_5.csv` records the physically consistent measured value `pH 13.68` at `1 M` KOH. Per [AI-POLICY.md](../../../AI-POLICY.md), the raw file and its SHA-256 digest are preserved verbatim without silent editing; a constant reference-potential offset leaves the Tafel slopes unchanged.
2. **`NiFeB` `M2` Duplicate Current Columns**: In `Figure_4.csv`, the `NiFeB M2` current columns at `0.500 V` and `0.525 V` contain **300 identical samples**. The pipeline retains the raw data verbatim and explicitly audits the impact of omitting either column (Section 3.3).

---

## 2. Track 2B-1: PEMWE Polarization Model Discrimination (60 °C)

### 2.1 Competing Models, Calibration, and Locked Priors

Three polarization models are evaluated over the 19 current-density setpoints ($j \in [0.02, 2.00]\ \text{A/cm}^2$, cost model $c(j) = 1 + (j / 1\ \text{A/cm}^2)^2$ in relative stress units):

- **$M_1$ (Single-Tafel + Ohmic)**: $E(j) = E_{\text{rev}} + b \ln(j / j_0) + j R_{\text{ohm}}$
- **$M_2$ (Tafel + Ohmic + Mass-Transport)**: $E(j) = E_{\text{rev}} + b \ln(j / j_0) + j R_{\text{ohm}} - c_{\text{mt}} \ln(1 - j / j_{\lim})$
- **$M_3$ (Dual-Regime Coverage-Transition Tafel + Ohmic)**: $E(j) = E_{\text{rev}} + b_1 \ln(j / j_0) + j R_{\text{ohm}} + (b_2 - b_1) \ln(1 + j / j_{\text{tr}})$

Calibration uses OLS with intercept on the **10 low-current setpoints** ($j \le 0.5\ \text{A/cm}^2$, `pem60-1` through `pem60-10`, $j \in [0.02, 0.48]\ \text{A/cm}^2$), holding out the **9 higher setpoints** (`pem60-11` through `pem60-19`, $j \in [0.60, 2.00]\ \text{A/cm}^2$). Shared priors apply to all three models: $E_{\text{rev}} \in [239/200, 241/200]\ \text{V}$ (`[1.195, 1.205] V`), $R_{\text{ohm}} \in [1793/10000, 113/625]\ \Omega\cdot\text{cm}^2$ (`[0.1793, 0.1808]`), locked model discrepancy $\delta = 1/200\ \text{V}$ (`5 mV`), and assumed observation standard uncertainty $\epsilon_{\text{obs}} = 1/1000\ \text{V}$ (`1 mV`). Fitted kinetic parameters carry rounding widths only:
- **$M_1$**: $b \in [0.024471, 0.024472]\ \text{V}$, $j_0 \in [1.377036638 \times 10^{-6}, 1.377036640 \times 10^{-6}]\ \text{A/cm}^2$.
- **$M_2$**: $b \in [0.023901, 0.023902]\ \text{V}$, $j_0 \in [1.083159552 \times 10^{-6}, 1.083159553 \times 10^{-6}]\ \text{A/cm}^2$, $c_{\text{mt}} \in [1/100, 3/100]\ \text{V}$ (`[10, 30] mV`), scenario limiting current $j_{\lim} \in [4, 6]\ \text{A/cm}^2$.
- **$M_3$**: $b_1 \in [0.011387, 0.011388]\ \text{V}$, $b_2 \in [0.058375, 0.058376]\ \text{V}$, $j_0 \in [1.7079 \times 10^{-11}, 1.7080 \times 10^{-11}]\ \text{A/cm}^2$, $j_{\text{tr}} = 3/10\ \text{A/cm}^2$.

### 2.2 Verified Butler–Volmer vs. Forward-Tafel Exclusion

Using the $M_1$ fit at the lowest measured current density ($j = 1/50 = 0.02\ \text{A/cm}^2$, where the difference $1000\, b \ln\!\bigl((1 + \sqrt{1 + 4(j_0/j)^2})/2\bigr)$ is maximal and decreasing in $j$), the exact certified rational bracket on symmetric Butler–Volmer minus forward Tafel is:
$$\bigl[\text{5800329/50000000000000},\; \text{725071/6250000000000}\bigr]\ \text{mV} \approx \bigl[1.1600658 \times 10^{-7},\; 1.1601136 \times 10^{-7}\bigr]\ \text{mV}.$$
The upper bound (`725071/6250000000000 mV` $\approx 1.1601 \times 10^{-7}\ \text{mV} < 1.161 \times 10^{-7}\ \text{mV} < 10^{-6}\ \text{mV}$) is more than seven orders of magnitude below the `1 mV` assumed observation radius, rigorously justifying exclusion of symmetric Butler–Volmer vs. forward Tafel from this dataset.

### 2.3 Offline 6-Method OED Selection, Certified Gap, and Pool-Wide Disjoint Counts

All **6** OED criteria unanimously select the highest-current-density point **`pem60-19` ($j = 2.00\ \text{A/cm}^2$, cost $c = 5$ relative stress units)**, where the certified $M_1 / M_3$ envelope gap reaches **`313851/20000000 V` = `15.69255 mV` (`≈ 15.693 mV`)**, exceeding $2\epsilon_{\text{obs}} = 2\ \text{mV}$ by an excess margin of **`273851/20000000 V` = `13.69255 mV`**:

| Method | Selected $j$ ($\text{A/cm}^2$) | Criterion Score | Cost $c(j)$ | Guaranteed Pair | Eliminated (`inconsistent_at_coverage`) | Surviving |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `set_disjointness` | `2.00` (`pem60-19`) | `1` | `5` | `M1-M3` | `M1`, `M2` | `M3` |
| `max_interval_separation` | `2.00` (`pem60-19`) | `273851/20000000` (`13.6926 mV`) | `5` | `M1-M3` | `M1`, `M2` | `M3` |
| `cost_weighted_separation` | `2.00` (`pem60-19`) | `273851/100000000` (`2.7385 mV/unit`) | `5` | `M1-M3` | `M1`, `M2` | `M3` |
| Hunter–Reiner (1965) | `2.00` (`pem60-19`) | `0.002512` | `5` | `M1-M3` | `M1`, `M2` | `M3` |
| Box–Hill (1967) | `2.00` (`pem60-19`) | `15.8256` | `5` | `M1-M3` | `M1`, `M2` | `M3` |
| Buzzi-Ferraris–Forzatti (1983) | `2.00` (`pem60-19`) | `49.5269` | `5` | `M1-M3` | `M1`, `M2` | `M3` |

At `pem60-19` ($j = 2.00\ \text{A/cm}^2$):
- Observed bracket: `[9722419354838707/5000000000000000, 9732419354838707/5000000000000000]` (`[1.944484, 1.946484] V`)
- $M_1$ envelope: `[94790613/50000000, 95941323/50000000]` (`[1.895812, 1.918826] V`) — **disjoint** (`inconsistent_at_coverage`)
- $M_2$ envelope ($j_{\lim} \in [4, 6]\ \text{A/cm}^2$): `[189751681/100000000, 193727101/100000000]` (`[1.897517, 1.937271] V`) — **disjoint** (`inconsistent_at_coverage`)
- $M_3$ envelope: `[193451901/100000000, 7830197/4000000]` (`[1.934519, 1.957549] V`) — **consistent**

Across all **19** polarization points (`pem60-1` to `pem60-19`):
- **$M_1$** is disjoint from the observation bracket at **`8` / 19** points (`pem60-12` through `pem60-19`, $j \in [0.72, 2.00]\ \text{A/cm}^2$), with positive `M1-M3` certified gap emerging from $j = 1.04\ \text{A/cm}^2$ (`0.305 mV`) up to $j = 2.00\ \text{A/cm}^2$ (`15.693 mV`).
- **$M_2$** (under scenario prior $j_{\lim} \in [4, 6]\ \text{A/cm}^2$) is disjoint at **`7` / 19** points (`pem60-13` through `pem60-19`, $j \in [0.88, 2.00]\ \text{A/cm}^2$).
- **$M_3$** is disjoint at **`0` / 19** points (**19/19 consistent**).

### 2.4 Honest Prior-Sensitivity Boundary (`M2` $j_{\lim}$)

Because $j_{\lim}$ is not directly identified by the 60 °C dataset ($j_{\max} = 2.00\ \text{A/cm}^2$), $j_{\lim} \in [4, 6]\ \text{A/cm}^2$ is a scenario prior. Widening $M_2$'s limiting current density box to **$j_{\lim} \in [2.01, 6]\ \text{A/cm}^2$** (at fixed kinetics) causes **`wider_j_lim_M2_disjoint = false` across all 19 points — dropping $M_2$ eliminations from `7` to `0`**. The elimination of $M_2$ is therefore strictly conditional on the scenario lower bound $j_{\lim} \ge 4\ \text{A/cm}^2$.

---

## 3. Track 2B-2: NiFe LDH Multi-Observable OER Discrimination (Tafel + Reaction Order)

Track 2B-2 connects to `FormalChem/FormalChem@93e34e5a926e40d3750dcba853da72cecb1233c1` (`ChemPaperLib/Electrochemistry/TafelIdentifiability`), where intermediate-coverage Temkin Volmer–Tafel (`temkinVTIntermediate`: $\alpha_{\text{app}} = 1$, $\rho_{\text{OH}^-} = 1$) and Temkin Volmer–Heyrovsky (`temkinVHIntermediate`: $\alpha_{\text{app}} = 1$, $\rho_{\text{OH}^-} = 3/2$) collide identically on the Tafel channel (`gap = 0`), alongside irreversible two-step EC outer bounds (`ecIrrev2`: $\alpha_{\text{app}} \in [0, 1]$, $\rho_{\text{OH}^-} \in [0, 1]$).

### 3.1 `NiFeC` Multi-Observable Separation (`n = 2` Replicates)

| Observable Channel | `NiFeC` Replicate Spread Bracket (`n = 2`) | Half-Range Radius | `VT` vs. `VH` Theoretical Gap | Guaranteed Separating Pairs (at Replicate Diameter) | Eliminated / Surviving (`NiFeC`) |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **`alpha_app`** (`low_five`, `0.500–0.600 V`, `298.15 K`) | `[793348057/1000000000, 422397507/500000000]` (**`[0.7933, 0.8448]`**) | `0.0257` (diameter `51446957/1000000000` $\approx 0.0514$) | **`0`** (structural collision) | None (`[]`) | `temkinVTIntermediate`, `temkinVHIntermediate` eliminated (`inconsistent_at_coverage`); `ecIrrev2` consistent |
| **`reactionOrder`** ($\rho_{\text{OH}^-}$ at `0.650 V`, `pH 13.13–13.68`) | `[338928739/500000000, 887786617/1000000000]` (**`[0.6779, 0.8878]`**) | `0.1050` (diameter `209929139/1000000000` $\approx 0.2099$) | **`1/2` (`0.5`)** (`1` vs. `3/2`, strictly `> 0.2099`) | `(temkinVHIntermediate, temkinVTIntermediate)` and `(ecIrrev2, temkinVHIntermediate)` | `temkinVTIntermediate`, `temkinVHIntermediate` eliminated (`inconsistent_at_coverage`); `ecIrrev2` consistent |

Adding the $\text{OH}^-$ reaction-order channel breaks the single-Tafel collision between Temkin VT and Temkin VH with a certified theoretical separation of **`0.5`** (`1/2 > 209929139/1000000000`), yielding guaranteed single-experiment discrimination (`orderGap`, `orderSeparation`, `orderECSeparation` in Lean 4). Note that on the actual `NiFeC` measurements, $\alpha_{\text{app}} \in [0.7933, 0.8448]$ independently excludes both exact point signatures ($\alpha = 1$), while `ecIrrev2` remains consistent on both channels; no specific OER pathway is claimed to be uniquely identified.

### 3.2 Honest Disclosure: `n = 2` Empirical Bernstein Conservatism

Computing 95% two-sided Maurer–Pontil Empirical Bernstein brackets on `n = 2` replicates (assumed support `[0, 2]` for $\alpha_{\text{app}}$ and `[-1, 3]` for $\rho_{\text{OH}^-}$) produces:
- **`NiFeC` $\alpha_{\text{app}}$ (`low_five`, `n = 2`)**: unclipped EB half-width `20.5256`, unclipped interval `[-19.7065, 21.3447]`, clipped to full support **`[0, 2]`**.
- **`NiFeC` $\rho_{\text{OH}^-}$ (`0.650 V`, `n = 2`)**: unclipped EB half-width `41.2097`, unclipped interval `[-40.4268, 41.9925]`, clipped to full support **`[-1, 3]`**.
- Consequence: **`eb_guaranteed_pairs = []`** and **`eb_disjoint = []`** on both channels. At `n = 2`, Empirical Bernstein brackets cover the entire assumed physical support and are far too wide for refutation; all Track 2B-2 eliminations rely strictly on the descriptive two-replicate spread (`bound_interpretation = "expanded_uncertainty"`).

### 3.3 Honest Disclosure: `NiFeB` Family-Wide $\alpha \ge 1$ Refutation & `0.525 V` Sensitivity

On the `low_five` potential window (`0.500–0.600 V`) as supplied in `Figure_4.csv`:
- `NiFeB M1`: Tafel slope `57.0330 mV/dec`, $\alpha_{\text{app}} = 1.0373$ (`1037283213/1000000000`).
- `NiFeB M2`: Tafel slope `49.9266 mV/dec`, $\alpha_{\text{app}} = 1.1849$ (`59246327/50000000`).
- Combined `NiFeB` replicate bracket `borateAlpha` $= [1037283213/1000000000,\; 59246327/50000000] \approx [1.0373, 1.1849]$, strictly $\ge 1$, which formally refutes every single-step forward Butler–Volmer (`singleStepBVForward`) and irreversible two-step EC (`irreversibleEC`) parameterization with $\beta < 1$.
- **Critical Sensitivity Audit on the Duplicate Current Columns (`0.500 V` / `0.525 V` in `NiFeB M2`)**:
  - Omitting `0.500 V` yields `NiFeB M2` slope `41.2301 mV/dec`, $\alpha_{\text{app}} = 1.4349$ (`> 1`).
  - **Omitting `0.525 V` drops `NiFeB M2` to slope `61.3430 mV/dec`, $\alpha_{\text{app}} = 482201381/500000000 \approx 0.9644 < 1$**, which **invalidates the family-wide $\alpha \ge 1$ refutation**. This sensitivity is explicitly recorded in `m2_case_b_audit.json`, `GeneratedDiscCertB.lean`, and [FIDELITY_REVIEW.md](../FIDELITY_REVIEW.md).

*(Additional single-replicate diagnostics: `NiFeP` has `n = 1` in both figures — `low_five` $\alpha_{\text{app}} = 0.8633$, `0.650 V` $\rho_{\text{OH}^-} = 1.1156$; `NiFeB` has `n = 1` in Figure 5 — `0.650 V` $\rho_{\text{OH}^-} = 1.0001$; no spread estimate is possible for `n = 1`.)*

---

## 4. Contract Validation, Fault Injection (3/3), and Lean 4 `v4.36.0` Summary

### 4.1 Normative JSON Contracts (`116` Validated)

All 116 emitted contracts pass Draft 2020-12 and cross-field validation:
- `mechanism_ref@1`: **6**
- `parameter_interval@1`: **16**
- `observable_observation@1`: **21**
- `model_discrepancy_cert@1`: **63**
- `discrimination_task@1`: **5**
- `discrimination_result@1`: **5**

### 4.2 Deterministic Fault-Injection Negative Checks (`3 / 3` Rejected)

| Fault Scenario | Injected Perturbation | Checker Result | Diagnostic |
| :--- | :--- | :---: | :--- |
| 1. Overlapping witness | Claiming `temkinVTIntermediate` vs. `temkinVHIntermediate` on $\alpha_{\text{app}}$ (`gap = 0`) splits | **Rejected** (`python_rejected = true`, Lean `exit_code = 1`) | Theorem `invalidSplit` rejected by Lean kernel |
| 2. Swapped observation | Supplying `pem60-1` where `pem60-19` is expected | **Rejected** (`rejected = true`) | `observation IDs must identify exactly the supplied observations` |
| 3. Tampered Lean endpoint | Perturbing `M1.hi` from `95941323/50000000` to `193451901/100000000` | **Rejected** (`exit_code = 1`) | Theorem `pemGap` rejected by Lean kernel |

### 4.3 Lean 4 `v4.36.0` Verification Summary

- **File**: [GeneratedDiscCertB.lean](../lean/GeneratedDiscCertB.lean) (`version = "4.36.0"`, `command = "lake env lean GeneratedDiscCertB.lean"`, `exit_code = 0`).
- **Audited Theorem Axiom Lines (`18`)**: Recorded verbatim in [m2_case_b_axioms.txt](m2_case_b_axioms.txt) — Track 2B-1 (`pemGap`, `pemSeparation`, `pemBracket`, `refuteM1`, `refuteM2`, `consistentM3`) and Track 2B-2 (`tafelCollision`, `noTafelWitness`, `orderGap`, `orderSeparation`, `orderECSeparation`, `borateFamily`, `singleStepBVForward`, `irreversibleEC`, `exclude_alphaVT`, `exclude_alphaVH`, `exclude_orderVT`, `exclude_orderVH`).
- **Axioms**: Strictly `[propext, Classical.choice, Quot.sound]` across all 18 theorems; zero `sorry`, zero `native_decide`, zero physical axioms.
- **Explicit Kernel Boundary**: Lean verifies rational endpoint implications, gap inequalities, and universal family-wide algebraic exclusions; CSV data reduction, OLS regression, and logarithm evaluation are performed in Python.
