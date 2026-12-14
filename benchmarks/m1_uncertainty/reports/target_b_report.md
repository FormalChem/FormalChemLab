# Target B Audit Report: Water Electrolysis Polarization & BOT/EOT Drift Envelopes (PEM / AEM)

> **Scope & Epistemic Status**: This report records the audited computational and Lean 4 kernel verification results for Module 1 Target B (`modules/m1_uncertainty/src/target_b_electrolysis.py`). Every figure, rational bound, sweep count, and verification status matches [target_b_audit.json](target_b_audit.json), [target_b_axioms.txt](target_b_axioms.txt), [manifest_b.json](../data/manifest_b.json), and [GeneratedCertB.lean](../lean/GeneratedCertB.lean) verbatim, in compliance with [AI-POLICY.md](../../../AI-POLICY.md).

---

## 1. Primary Data Provenance & Uncertainty Audit

### 1.1 PEM Water Electrolysis Polarization & EIS/HFR Dataset — Chen (2026)

| Field | Audited Value |
| :--- | :--- |
| **Source DOI & License** | `10.5281/zenodo.23086317` (`CC-BY-4.0`, `https://creativecommons.org/licenses/by/4.0/`) |
| **Upstream Archive** | `Model.zip` (`391821645` bytes; SHA-256 `a85d97de6694c0c36a0b60b8a672330e85b9fcee16cc754a541a379dfd61725d`) |
| **Stack Configuration** | `LCWE_25_10` 10-cell series PEMWE stack; active area `25 cm^2`; pressure `1 bar_abs`; water flow `1 L/min` |
| **Polarization Table** | `data/raw/target_b/polarization.csv` (`57` rows = `19` setpoints $\times$ 3 temperatures: 40, 50, 60 °C; SHA-256 `7f72230a306074f642c0913673e7bd891ce9ce32e2d1c169b5c22364bf71ce8c`), extracted from `Model/experiment_data/Polarization_DataPoint_End10Mean.xlsx` (`LCWE_25_10_{40,50,60}C_1bara_1L`) |
| **EIS / HFR Table** | `data/raw/target_b/hfr.csv` (`15` rows = `5` setpoints $\times$ 3 temperatures; SHA-256 `2d588c1656d5b8c8e5d0a2f33d09641bc477c3fa7fd2e8e933cf8d62e38987e8`), extracted from `Model/experiment_data/EIS_Polarization_DataPoint_End10Mean.xlsx` |
| **Per-Point Std Column** | **Absent (`std_column: false`)** in both polarization and EIS/HFR spreadsheets |

**Honest Uncertainty Attribution**: Unpacking `Model.zip` confirms that neither spreadsheet contains per-point standard deviations or replicate spreads. Accordingly, mean cell voltage (`Voltage_V / 10`) is assigned an explicitly attributed assumed standard uncertainty of $\pm 1\ \text{mV}$ (`0.001 V`), encoded as `uncertainty_type = "assumed"`, `bound_interpretation = "standard_uncertainty"`, `coverage_factor = "1"`. Current density is defined at the nominal setpoint $j = \text{Currentset\_A} / 25\ \text{cm}^2$ (with `Current_A` retained separately in the raw slice).

### 1.2 AEM Pure-Water Electrolysis 20-h Durability Dataset — Hou et al. (2025)

| Field | Audited Value |
| :--- | :--- |
| **Publication & Data DOI** | Hou et al. (2025), *Science*, DOI `10.1126/science.adw7100` (Fig. 2C–D); Zenodo DOI `10.5281/zenodo.14868077` (`CC-BY-4.0`) |
| **Upstream Workbook** | `Fig. 2 IrOx-additives-ionomer.xlsx` (`1162670` bytes; SHA-256 `1868c088ddf176d16271d7758c49c74d93fc195e67b3967f6a26ea96c2e5c9c3`), sheet `20-h durability` |
| **Extracted Table** | `data/raw/target_b/durability.csv` (`3` replicate rows; SHA-256 `759b33773171f032582355281be6d877802662f4a5dc2b609ed6f03bb593db5e`) |
| **Operating Condition & Extraction** | 3 replicates at $j = 2.0\ \text{A/cm}^2$, $70\ ^\circ\text{C}$; BOT and EOT sample means computed over all samples within $< 1/12\ \text{h}$ (5 min, 61 samples each) of each trace endpoint (`EOT - BOT`). Encoded with `uncertainty_type = "bot_eot_drift"`, `bound_interpretation = "hard_bound"`, `coverage_factor = null` (exact sample differences only). |

---

## 2. Polarization Model & Parameter Intervals

The steady-state single-cell Tafel-plus-ohmic voltage model is:
$$E_{\text{cell}}(j) = E_{\text{rev}} + b \ln\!\left(\frac{j}{j_0}\right) + j R_{\text{ohm}}$$
(`mechanism_ref_id = "pem-polarization"`, `equation_sha256 = "2260910dd370b03c51f3afb64b4ea74de8cce1500df5eb2fbef5de7172742ead"`).

For each temperature $T_C \in \{40, 50, 60\}\ ^\circ\text{C}$:
- $E_{\text{rev}}$ (`basis = "assumed"`): $1.2 + (60 - T_C) \cdot 0.00085 \pm 0.005\ \text{V}$.
- $R_{\text{ohm}}$ (`basis = "assumed"`): minimum and maximum of measured `ASRelec_cell_Ohm_m2 * 10000` (in $\Omega\cdot\text{cm}^2$) across the 5 EIS setpoints, outward-rounded to `0.0001` plus an assumed $\pm 0.0005\ \Omega\cdot\text{cm}^2$ contact-resistance tolerance.
- $b$ and $j_0$ (`basis = "fitted"`): ordinary least-squares (OLS) fit of $E_{\text{cell}} - j R_{\text{ohm,mid}}$ against $\ln(j)$ over the lowest 10 low-current setpoints (`0.02` to `0.48 A/cm^2`, i.e., `1/50` to `12/25 A/cm^2`) at midpoint $E_{\text{rev}}$. Fitted rational intervals enclose numerical rounding only (`1e-6 V` grid for $b$, `1e-10 A/cm^2` grid for $j_0$) and are **not** statistical confidence regions. The remaining 9 higher-current setpoints (`0.60` to `2.00 A/cm^2`) serve as out-of-fit polarization points where unmodeled high-current losses manifest as structural discrepancy $\delta$.

| $T$ (°C) | Measured EIS ASR Range ($\Omega\cdot\text{cm}^2$) | $E_{\text{rev}}$ ($\text{V}$, assumed) | $b$ ($\text{V}$, fitted) | $j_0$ ($\text{A/cm}^2$, fitted) | $R_{\text{ohm}}$ ($\Omega\cdot\text{cm}^2$, assumed) |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **40** | `[0.213496, 0.216137]` | `[303/250, 611/500]` (`[1.212, 1.222]`) | `[26663/1000000, 3333/125000]` (`[0.026663, 0.026664]`) | `[18569/10000000000, 1857/1000000000]` (`[1.8569e-6, 1.8570e-6]`) | `[2129/10000, 2167/10000]` (`[0.2129, 0.2167]`) |
| **50** | `[0.194168, 0.196174]` | `[2407/2000, 2427/2000]` (`[1.2035, 1.2135]`) | `[5109/200000, 12773/500000]` (`[0.025545, 0.025546]`) | `[13107/10000000000, 3277/2500000000]` (`[1.3107e-6, 1.3108e-6]`) | `[121/625, 1967/10000]` (`[0.1936, 0.1967]`) |
| **60** | `[0.179832, 0.180292]` | `[239/200, 241/200]` (`[1.195, 1.205]`) | `[24471/1000000, 3059/125000]` (`[0.024471, 0.024472]`) | `[1377/1000000000, 13771/10000000000]` (`[1.3770e-6, 1.3771e-6]`) | `[1793/10000, 113/625]` (`[0.1793, 0.1808]`) |

---

## 3. Linear Discrepancy ($\delta$) Sensitivity & Width Decomposition

Discrepancy is evaluated under `delta_semantics = "observable_residual"` and `delta_space = "linear"`:
$$|y_{\text{true}}(j) - E_{\text{cell}}(j; \theta)| \le \delta,$$
so inflating the model bracket $[L_{\text{model}}(j), H_{\text{model}}(j)]$ by $\pm \delta$ adds an exact incremental width of $2\delta$ at every setpoint. Coverage is evaluated independently per setpoint by closed interval intersection; $\delta^*$ is the maximum zero-discrepancy gap over all 19 points at each temperature (no joint parameter fit or out-of-sample predictive guarantee).

### 3.1 Cross-Temperature Summary

| $T$ (°C) | Coverage at $\delta = 0$ | Exact $\delta^*$ ($\text{V}$) | $\delta^*$ ($\text{mV}$) | Max-Gap Setpoint $j$ ($\text{A/cm}^2$) | Baseline Width Mean / Max ($\text{mV}$) | Incremental Width $2\delta^*$ ($\text{mV}$) | Total Width at $\delta^*$ Mean / Max ($\text{mV}$) | Lean 4 Proof Status |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **40** | `8/19` | `168090112661/8000000000000` | `21.0113` | `9/5` (`1.80`) | `12.6658` / `17.6154` | `42.0225` | `54.6883` / `59.6379` | `not_run` |
| **50** | `8/19` | `12908821506373/500000000000000` | `25.8176` | `2` (`2.00`) | `12.1879` / `16.2163` | `51.6353` | `63.8232` / `67.8515` | `not_run` |
| **60** | `8/19` | `153283660118707/5000000000000000` | `30.6567` | `2` (`2.00`) | `11.0612` / `13.0160` | `61.3135` | `72.3747` / `74.3295` | `verified` (19/19 pts) |

At all three temperatures, the baseline parametric box ($\delta = 0$, mean width `11.06–12.67 mV`, dominated by the $\pm 5\ \text{mV}$ $E_{\text{rev}}$ interval) covers `8/19` points (all inside the `0.02–0.48 A/cm^2` fit window, missing the lowest and highest fit boundary points plus all 9 extrapolated points `0.60–2.00 A/cm^2`). Structural discrepancy $\delta^*$ increases monotonically with temperature (`21.01 mV` $\to$ `25.82 mV` $\to$ `30.66 mV`), and at $\delta^*$ the $2\delta^*$ discrepancy contribution (`42.02–61.31 mV`) accounts for roughly `77%–85%` of total mean envelope width.

### 3.2 Exact $\delta$ Sensitivity Sweep — 40 °C (`proof_status: "not_run"`)

| Exact $\delta$ ($\text{V}$) | $\delta$ ($\text{mV}$) | Coverage | Missed $j$ ($\text{A/cm}^2$) | Baseline Mean ($\text{mV}$) | Incremental $2\delta$ ($\text{mV}$) | Total Mean / Max ($\text{mV}$) |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| `0` | `0.0000` | `8/19` | `1/50, 12/25, 3/5, 18/25, 22/25, 26/25, 6/5, 7/5, 8/5, 9/5, 2` | `12.6658` | `0.0000` | `12.6658` / `17.6154` |
| `1/200` | `5.0000` | `11/19` | `18/25, 22/25, 26/25, 6/5, 7/5, 8/5, 9/5, 2` | `12.6658` | `10.0000` | `22.6658` / `27.6154` |
| `1/100` | `10.0000` | `12/19` | `22/25, 26/25, 6/5, 7/5, 8/5, 9/5, 2` | `12.6658` | `20.0000` | `32.6658` / `37.6154` |
| `1/50` | `20.0000` | `17/19` | `7/5, 9/5` | `12.6658` | `40.0000` | `52.6658` / `57.6154` |
| `168090112661/8000000000000` ($\delta^*$) | `21.0113` | `19/19` | none | `12.6658` | `42.0225` | `54.6883` / `59.6379` |
| `3/100` | `30.0000` | `19/19` | none | `12.6658` | `60.0000` | `72.6658` / `77.6154` |
| `1/20` | `50.0000` | `19/19` | none | `12.6658` | `100.0000` | `112.6658` / `117.6154` |

### 3.3 Exact $\delta$ Sensitivity Sweep — 50 °C (`proof_status: "not_run"`)

| Exact $\delta$ ($\text{V}$) | $\delta$ ($\text{mV}$) | Coverage | Missed $j$ ($\text{A/cm}^2$) | Baseline Mean ($\text{mV}$) | Incremental $2\delta$ ($\text{mV}$) | Total Mean / Max ($\text{mV}$) |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| `0` | `0.0000` | `8/19` | `1/50, 12/25, 3/5, 18/25, 22/25, 1, 6/5, 3/2, 8/5, 9/5, 2` | `12.1879` | `0.0000` | `12.1879` / `16.2163` |
| `1/200` | `5.0000` | `11/19` | `18/25, 22/25, 1, 6/5, 3/2, 8/5, 9/5, 2` | `12.1879` | `10.0000` | `22.1879` / `26.2163` |
| `1/100` | `10.0000` | `12/19` | `22/25, 1, 6/5, 3/2, 8/5, 9/5, 2` | `12.1879` | `20.0000` | `32.1879` / `36.2163` |
| `1/50` | `20.0000` | `15/19` | `3/2, 8/5, 9/5, 2` | `12.1879` | `40.0000` | `52.1879` / `56.2163` |
| `12908821506373/500000000000000` ($\delta^*$) | `25.8176` | `19/19` | none | `12.1879` | `51.6353` | `63.8232` / `67.8515` |
| `3/100` | `30.0000` | `19/19` | none | `12.1879` | `60.0000` | `72.1879` / `76.2163` |
| `1/20` | `50.0000` | `19/19` | none | `12.1879` | `100.0000` | `112.1879` / `116.2163` |

### 3.4 Exact $\delta$ Sensitivity Sweep — 60 °C (Primary; Lean-Verified at $\delta^*$)

| Exact $\delta$ ($\text{V}$) | $\delta$ ($\text{mV}$) | Coverage | Missed $j$ ($\text{A/cm}^2$) | Baseline Mean ($\text{mV}$) | Incremental $2\delta$ ($\text{mV}$) | Total Mean / Max ($\text{mV}$) |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| `0` | `0.0000` | `8/19` | `1/50, 12/25, 3/5, 18/25, 22/25, 26/25, 6/5, 7/5, 8/5, 9/5, 2` | `11.0612` | `0.0000` | `11.0612` / `13.0160` |
| `1/200` | `5.0000` | `11/19` | `18/25, 22/25, 26/25, 6/5, 7/5, 8/5, 9/5, 2` | `11.0612` | `10.0000` | `21.0612` / `23.0160` |
| `1/100` | `10.0000` | `12/19` | `22/25, 26/25, 6/5, 7/5, 8/5, 9/5, 2` | `11.0612` | `20.0000` | `31.0612` / `33.0160` |
| `1/50` | `20.0000` | `14/19` | `6/5, 7/5, 8/5, 9/5, 2` | `11.0612` | `40.0000` | `51.0612` / `53.0160` |
| `3/100` | `30.0000` | `18/19` | `2` | `11.0612` | `60.0000` | `71.0612` / `73.0160` |
| `153283660118707/5000000000000000` ($\delta^*$) | `30.6567` | `19/19` | none | `11.0612` | `61.3135` | `72.3747` / `74.3295` |
| `1/20` | `50.0000` | `19/19` | none | `11.0612` | `100.0000` | `111.0612` / `113.0160` |

### 3.5 Order-of-Magnitude Comparison Against AEM 20-h Durability `bot_eot_drift`

| Replicate | Time Window ($\text{h}$) | Total Samples (BOT / EOT $n$) | BOT Mean ($\text{V}$) | EOT Mean ($\text{V}$) | Exact `EOT - BOT` Drift ($\text{V}$) | Drift ($\text{mV}$) |
| :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| `aem-1` | `0.6446` to `20.6432` | `14401` (`61` / `61`) | `2.160552` | `2.263154` | `625873160362241/6100000000000000` | `102.6022` |
| `aem-2` | `0.6223` to `20.6223` | `14402` (`61` / `61`) | `2.190956` | `2.223876` | `164601998250991/5000000000000000` | `32.9204` |
| `aem-3` | `1.4912` to `21.4995` | `14408` (`61` / `61`) | `2.133654` | `2.209129` | `23019856214523401/305000000000000000` | `75.4749` |
| **Summary** | 20 h at `2.0 A/cm^2`, `70 °C` | 3 replicates | — | — | Mean `32177118062972951/457500000000000000` | Mean `70.3325` (`32.9204–102.6022`) |

- **Ratio**: $\text{mean AEM drift} / \delta^*_{60\,^\circ\text{C}} = 64354236125945902 / 28050909801723381 \approx 2.2942$ (the smallest replicate drift, `32.92 mV`, is comparable in scale to the `30.66 mV` PEM polarization discrepancy at `2.0 A/cm^2`).
- **Explicit Cross-System Caveat**: As recorded in `target_b_audit.json` (`"Exact sample differences only. No hard population or PEM transfer bound."`), these two datasets belong to different electrochemical architectures (pure-water AEM single-cell durability at `70 °C` vs. 10-cell PEMWE stack static polarization at `60 °C`) and measure different physical phenomena (20-h degradation drift vs. steady-state high-current deviation from a low-current Tafel+ohmic fit). The ratio is strictly an order-of-magnitude physical context check and is never used as a transfer bound or formal premise for PEM certification.

---

## 4. Fault-Injection Results

All three negative checks target point 19 at `60 °C`, $j = 2\ \text{A/cm}^2$ (`pem-60-19`, observed voltage bracket `[9722419354838707/5000000000000000, 9732419354838707/5000000000000000]` $\approx [1.944484, 1.946484]\ \text{V}$):

| Fault Case | Perturbation Applied | Resulting Envelope ($\text{V}$) | Verdict & Checker Status |
| :--- | :--- | :--- | :--- |
| **1. `translation`** | $E_{\text{rev}}$ shifted by `+0.2 V` to `[279/200, 281/200]` (`[1.395, 1.405] V`) at locked $\delta^*_{60\,^\circ\text{C}}$ (`pem-60-19-translated`) | `[10350771791861293/5000000000000000, 10722419354838707/5000000000000000]` (`[2.070154, 2.144484]`) | Disjoint from observed bracket; `empirical_verdict = "inconsistent_at_coverage"`; Lean contrapositive `FormalChemLab.M1.TargetB.refuteTranslation` verified (`refutation_status: "verified"`). |
| **2. `tightened_delta`** | Discrepancy halved to $\delta = 153283660118707/10000000000000000$ ($\approx 15.3284\ \text{mV}$) (`pem-60-19-tightened`) | `[18854827243841293/10000000000000000, 19291555049558707/10000000000000000]` (`[1.885483, 1.929156]`) | Disjoint from observed bracket; `empirical_verdict = "inconsistent_at_coverage"` (Python interval check; `proof_status: "not_run"`). |
| **3. `tampered_endpoint`** | `envelope_H19` reduced by `-1/1000 V` (`-1 mV`) in `GeneratedCertB.lean` | Tampered `envelope_H19` | Rejected by Lean 4 kernel at line `1146` with `exit_code: 1`. |

---

## 5. Lean 4 `v4.36.0` Verification Scope & Axiom Audit

- **Certificate file**: `modules/m1_uncertainty/lean/GeneratedCertB.lean`
- **Toolchain**: Lean `4.36.0` (`leanprover/lean4:v4.36.0`)
- **Exit code**: `0`
- **Scope**:
  - **60 °C (`primary_temperature_C: 60`)**: All `19` point envelope theorems (`FormalChemLab.M1.TargetB.envelope1` through `envelope19`, each proving conditional membership in `[envelope_L<i>, envelope_H<i>]` under the 60 °C parameter box and locked $\delta^*_{60\,^\circ\text{C}} = 153283660118707/5000000000000000\ \text{V}$) plus the contrapositive falsification theorem `FormalChemLab.M1.TargetB.refuteTranslation` are kernel-verified (`checker_backend = "lean4_rat"`, `proof_status = "verified"`).
  - **40 °C and 50 °C**: Explicitly labeled `proof_status = "not_run"` (`checker_backend = "python_interval"`, `lean_certificate_path = null`) across all 38 certificates.
- **Axiom audit (`reports/target_b_axioms.txt`)**: All `20` audited theorems (`envelope1`–`envelope19`, `refuteTranslation`) depend exclusively on `[propext, Classical.choice, Quot.sound]`, with zero custom axioms, zero `sorry`, and zero `native_decide`.
