# Target A Audit Report: Gas-Phase Elementary Arrhenius Kinetics (`C2H5OH + OH -> PRODUCTS`)

> **Scope & Epistemic Status**: This report records the audited computational and Lean 4 kernel verification results for Module 1 Target A (`modules/m1_uncertainty/src/target_a_respecth.py`). All quantitative claims match [target_a_audit.json](target_a_audit.json), [target_a_axioms.txt](target_a_axioms.txt), [manifest_a.json](../data/manifest_a.json), and [GeneratedCertA.lean](../lean/GeneratedCertA.lean) verbatim, in compliance with [AI-POLICY.md](../../../AI-POLICY.md).

---

## 1. Primary Data Provenance & Uncertainty Audit

### 1.1 Primary Archive & Rate-Coefficient Dataset

| Field | Audited Value |
| :--- | :--- |
| **Archive Title** | ReSpecTh v2.1 `example_files` (`ReSpecTh_v2.1_example_files.zip`) |
| **Archive DOI & License** | `10.5281/zenodo.2632008` (`CC-BY-4.0`, `https://creativecommons.org/licenses/by/4.0/`) |
| **Archive Integrity** | `56111` bytes; SHA-256 `87a8bab3f12319f8011c274aee1ec2c64698285edf9053cb40142ad34e09243e`; `archive_modified: false` |
| **Rate Member** | `k10003002.xml` (`fileDOI: 10.24388/k10003002`) |
| **Reaction & Law** | `C2H5OH+OH=PRODUCTS`; $k(T) = A \exp(-B / T)$ with $B = E_a / R$ (`equation_sha256: 1f340fd5bb4fd1816c7c489c4d357fa2270cacf335371659dbebfe846bf05921`) |
| **Experimental Method** | Reflected shock wave, OH absorption (`Table S1, X_C2H5OH = 9.383e-5, X_tBH Sol`n = 2.536e-5`) |
| **Literature Reference** | Sivaramakrishnan et al. (2010), *J. Phys. Chem. A* 114, 9425–9439, DOI `10.1021/jp104759d` (Reaction D in the abstract, 857–1297 K) |
| **Row Count & Units** | 9 data points (`1022 K` to `1297 K`); normalized rate unit `cm3 mol-1 s-1`; temperature unit `K` |

### 1.2 Honest Reporting of Missing Native Uncertainty in `k10003002.xml`

Inspection of `k10003002.xml` confirms two critical metadata facts that prevent claiming native per-point error bars for this rate table:

1. **Zero native uncertainty columns**: `k10003002.xml` contains `native_uncertainty_columns = 0` (only `x1`: `temperature` in `K` with `sourcetype="reported"`, and `x2`: `rate constant` in `cm3 mol-1 s-1` with `sourcetype="estimated"`).
2. **Explicitly attributed sensitivity scenario**: Because no native rate-constant uncertainty column is present, Target A applies an explicitly declared sensitivity scenario (`uncertainty_type = "assumed"`, `bound_interpretation = "expanded_uncertainty"`, `coverage_factor = "2"`, coverage probability explicitly marked unknown):
   - Relative rate half-width: $\pm 0.10$ ($\pm 10\%$) around each reported $k$, yielding $Y_{\text{obs}} = [0.9 k,\; 1.1 k]$.
   - Temperature half-width: $\pm 10\ \text{K}$ around each reported $T$, yielding $U = [T - 10,\; T + 10]\ \text{K}$.

| Row ID | $T$ ($\text{K}$) | $T$ Bracket ($\text{K}$) | $k$ ($\text{cm}^3\text{ mol}^{-1}\text{ s}^{-1}$) | Assumed $Y_{\text{obs}}$ ($\text{cm}^3\text{ mol}^{-1}\text{ s}^{-1}$) |
| :--- | :---: | :---: | :---: | :---: |
| `10.24388/k10003002:1` | 1287 | `[1277, 1297]` | `9786000000000` | `[8807400000000, 10764600000000]` |
| `10.24388/k10003002:2` | 1297 | `[1287, 1307]` | `8190000000000` | `[7371000000000, 9009000000000]` |
| `10.24388/k10003002:3` | 1150 | `[1140, 1160]` | `6624000000000` | `[5961600000000, 7286400000000]` |
| `10.24388/k10003002:4` | 1148 | `[1138, 1158]` | `6474000000000` | `[5826600000000, 7121400000000]` |
| `10.24388/k10003002:5` | 1022 | `[1012, 1032]` | `6173000000000` | `[5555700000000, 6790300000000]` |
| `10.24388/k10003002:6` | 1108 | `[1098, 1118]` | `6444000000000` | `[5799600000000, 7088400000000]` |
| `10.24388/k10003002:7` | 1171 | `[1161, 1181]` | `6775000000000` | `[6097500000000, 7452500000000]` |
| `10.24388/k10003002:8` | 1109 | `[1099, 1119]` | `6474000000000` | `[5826600000000, 7121400000000]` |
| `10.24388/k10003002:9` | 1036 | `[1026, 1046]` | `5932000000000` | `[5338800000000, 6525200000000]` |

### 1.3 Native-Uncertainty XML Parser Audit (`x10003006.xml` and `x60010002.xml`)

To validate ReSpecTh native `<property name="uncertainty">` ingestion despite its absence in `k10003002.xml`, the parser was audited against two native-uncertainty fixture members from the same Zenodo archive:

| Fixture Member | File DOI | Rows | Uncertainty Tag Metadata | Parsed Rational Values | Unit/Reference Consistency |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `x10003006.xml` | `10.24388/x10003006` | 7 | `id="x4"`, `label="d_T"`, `sourcetype="reported"`, `units="K"`, `reference="ignition delay"`, `kind="absolute"`, `bound="plusminus"` | `1, 1, 2, 3, 5, 7, 9` | **Mismatch (`reference_unit_matches: false`)** — `d_T` carries `units="K"` while its declared `reference` (`ignition delay`) has `reference_unit="us"`. |
| `x60010002.xml` | `10.24388/x60010002` | 25 | `id="x3"`, `label="d_[NH2]"`, `sourcetype="reported"`, `units="mole fraction"`, `reference="composition"`, `kind="relative"`, `bound="plusminus"` | All 25 rows equal `"2/5"` (`0.4`) | **Matches (`reference_unit_matches: true`)** — `units="mole fraction"` matches `reference_unit="mole fraction"`. |

**Audit Finding on `x10003006.xml`**: The upstream ReSpecTh XML fixture contains a genuine metadata discrepancy: the uncertainty column labeled `d_T` (`units="K"`) sets `reference="ignition delay"` (whose unit is `us`) rather than `temperature`. Automated ingestion pipelines must therefore enforce unit-compatibility checks between uncertainty columns and their referenced properties rather than applying native XML uncertainty tags blindly.

---

## 2. Parameter Boxes & Avogadro Conversion Audit

From Sivaramakrishnan et al. (2010, `10.1021/jp104759d`, Reaction D, 857–1297 K):
- Published molecular pre-exponential factor: $A = (2.5 \pm 0.43) \times 10^{-11}\ \text{cm}^3\text{ molecule}^{-1}\text{ s}^{-1}$.
- Published activation temperature: $E_a / R = 911 \pm 191\ \text{K}$, i.e., $[720,\, 1102]\ \text{K}$.
- Exact SI molar conversion using $N_A = 6.02214076 \times 10^{23}\ \text{mol}^{-1}$ yields:
  - Nominal $A = 15055351900000\ \text{cm}^3\text{ mol}^{-1}\text{ s}^{-1}$.
  - Exact converted literature interval: $A \in [12465831373200,\, 17644872426800]\ \text{cm}^3\text{ mol}^{-1}\text{ s}^{-1}$.

Two parameter boxes are evaluated side by side:

| Box | $A$ Interval ($\text{cm}^3\text{ mol}^{-1}\text{ s}^{-1}$) | $E_a/R$ Interval ($\text{K}$) | Epistemic `basis` & Provenance Note |
| :--- | :--- | :--- | :--- |
| **Tight nominal box (`tight`)** | `[14754244862000, 15356458938000]` | `[901, 921]` | `assumed`: $\pm 0.02$ relative to converted nominal $A$; $\pm 10\ \text{K}$ around nominal $E_a/R$. |
| **Published literature box (`literature`)** | `[12466000000000, 17645000000000]` | `[720, 1102]` | `literature`: five-significant-digit molar endpoints rounded to nearest (`1.2466e13`, `1.7645e13`). **Audit note**: the rounded lower endpoint `12466000000000` exceeds the exact converted lower endpoint `12465831373200` by `168626800`. |

---

## 3. Log-Space Discrepancy ($\delta_{\ln}$) Sensitivity & Width Decomposition

Discrepancy is evaluated under `delta_semantics = "observable_residual"` and `delta_space = "log"`:
$$|\ln y_{\text{true}} - \ln k_{\text{model}}(T; A, B)| \le \delta_{\ln},$$
with independent closed-interval intersection checked per row ($Y_{\text{obs}} \cap [L, H] \neq \emptyset$). All widths below are in $\text{cm}^3\text{ mol}^{-1}\text{ s}^{-1}$, decomposed into baseline parametric-box + temperature-tolerance width ($\delta_{\ln} = 0$) and incremental width due to $\delta_{\ln}$.

### 3.1 Tight Nominal Box (`tight`)

- **Minimum common log discrepancy $\delta_{\ln}^*$**: enclosed in $[1387361447/10000000000,\; 173420181/1250000000] = [0.1387361447,\; 0.1387361448]$ (upper certified endpoint $\delta_{\ln}^* = 173420181/1250000000 \approx 0.138736$, corresponding to a multiplicative factor $e^{\pm \delta_{\ln}^*} \approx [0.8705, 1.1488]$).

| Grid Label | Exact $\delta_{\ln}$ | Decimal $\delta_{\ln}$ | Coverage | Missed $T$ ($\text{K}$) | Baseline Mean / Max Width | Incremental Mean / Max Width | Total Mean / Max Width |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `grid_0` | `0` | `0.000000` | `8/9` | `1287` | `4.845918e+11` / `4.941221e+11` | `0` / `0` | `4.845918e+11` / `4.941221e+11` |
| `grid_1` | `1/20` | `0.050000` | `8/9` | `1287` | `4.845918e+11` / `4.941221e+11` | `6.797426e+11` / `7.469551e+11` | `1.164334e+12` / `1.241077e+12` |
| `grid_2` | `1/10` | `0.100000` | `8/9` | `1287` | `4.845918e+11` / `4.941221e+11` | `1.362397e+12` / `1.497014e+12` | `1.846989e+12` / `1.991136e+12` |
| `delta_star` | `173420181/1250000000` | `0.138736` | `9/9` | none | `4.845918e+11` / `4.941221e+11` | `1.894351e+12` / `2.081426e+12` | `2.378943e+12` / `2.575549e+12` |
| `grid_3` | `3/20` | `0.150000` | `9/9` | none | `4.845918e+11` / `4.941221e+11` | `2.049669e+12` / `2.252051e+12` | `2.534261e+12` / `2.746173e+12` |
| `grid_4` | `1/5` | `0.200000` | `9/9` | none | `4.845918e+11` / `4.941221e+11` | `2.743279e+12` / `3.013955e+12` | `3.227871e+12` / `3.508077e+12` |
| `grid_5` | `1/4` | `0.250000` | `9/9` | none | `4.845918e+11` / `4.941221e+11` | `3.444960e+12` / `3.784631e+12` | `3.929551e+12` / `4.278753e+12` |
| `grid_6` | `3/10` | `0.300000` | `9/9` | none | `4.845918e+11` / `4.941221e+11` | `4.156466e+12` / `4.566006e+12` | `4.641058e+12` / `5.060129e+12` |

Exact rational baseline width (`tight`): mean `4361326558903/9`, max `494122116526`. At `delta_star`, incremental width is mean `17049158428345/9`, max `2081426484781`, and total width is mean `21410484987248/9`, max `2575548601307`.

### 3.2 Published Literature Box (`literature`)

- **Minimum common log discrepancy $\delta_{\ln}^*$**: exact `0` (`delta_star_lower = "0"`, `delta_star_upper = "0"`).

| Grid Label | Exact $\delta_{\ln}$ | Decimal $\delta_{\ln}$ | Coverage | Missed $T$ ($\text{K}$) | Baseline Mean / Max Width | Incremental Mean / Max Width | Total Mean / Max Width |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `grid_0` / `delta_star` | `0` | `0.000000` | `9/9` | none | `4.731824e+12` / `4.876394e+12` | `0` / `0` | `4.731824e+12` / `4.876394e+12` |
| `grid_1` | `1/20` | `0.050000` | `9/9` | none | `4.731824e+12` / `4.876394e+12` | `7.144851e+11` / `7.797319e+11` | `5.446310e+12` / `5.656126e+12` |
| `grid_2` | `1/10` | `0.100000` | `9/9` | none | `4.731824e+12` / `4.876394e+12` | `1.442589e+12` / `1.573607e+12` | `6.174413e+12` / `6.450001e+12` |
| `grid_3` | `3/20` | `0.150000` | `9/9` | none | `4.731824e+12` / `4.876394e+12` | `2.186132e+12` / `2.383611e+12` | `6.917956e+12` / `7.260005e+12` |
| `grid_4` | `1/5` | `0.200000` | `9/9` | none | `4.731824e+12` / `4.876394e+12` | `2.946973e+12` / `3.211768e+12` | `7.678798e+12` / `8.088162e+12` |
| `grid_5` | `1/4` | `0.250000` | `9/9` | none | `4.731824e+12` / `4.876394e+12` | `3.727016e+12` / `4.060150e+12` | `8.458840e+12` / `8.936544e+12` |
| `grid_6` | `3/10` | `0.300000` | `9/9` | none | `4.731824e+12` / `4.876394e+12` | `4.528210e+12` / `4.930878e+12` | `9.260034e+12` / `9.807272e+12` |

Exact rational baseline width (`literature`): mean `14195473161292/3`, max `4876394236000`. Comparing the two boxes at 9/9 coverage highlights the Arrhenius axis-aligned box trade-off: the published literature box achieves 9/9 coverage at $\delta_{\ln} = 0$, but its uncorrelated $(A, E_a/R)$ box baseline width (`4.73e+12` mean) is nearly twice the total width of the tight box inflated by $\delta_{\ln}^*$ (`2.38e+12` mean).

---

## 4. Fault-Injection Results

All three adversarial negative checks were executed against row 1 ($T = 1287\ \text{K}$, observed bracket `[8807400000000, 10764600000000] cm3 mol-1 s-1`):

| Fault Case | Perturbation Applied | Certified Envelope (`cm3 mol-1 s-1`) | Verdict / Rejection Mechanism |
| :--- | :--- | :--- | :--- |
| **1. `translatedFault`** | $E_a/R$ translated by $+2500\ \text{K}$ from `[901, 921]` to `[3401, 3421]` K at $\delta_{\ln} = 173420181/1250000000$ | `[881491146977, 1281546074277]` | Disjoint from observed bracket; `empirical_verdict = "inconsistent_at_coverage"`; refuted in Lean by `translatedFaultRefutation`. |
| **2. `tightenedFault`** | Tight box with halved discrepancy $\delta_{\ln} = 173420181/2500000000$ ($\approx 0.069368$) | `[6692189786117, 8217156338314]` | Disjoint from observed bracket; `empirical_verdict = "inconsistent_at_coverage"`; refuted in Lean by `tightenedFaultRefutation`. |
| **3. `tampered_endpoint`** | `tightStar` upper endpoint `envelope_H` lowered by `1` unit from `8807400001430` to `8807400001429` | Tampered bound `8807400001429` | Rejected by Python (`python_rejected: true`) and rejected by Lean 4 kernel (`lean_exit_code: 1`, unsolved goal `False`). |

---

## 5. Lean 4 `v4.36.0` Verification Scope & Axiom Audit

- **Command**: `lake env lean GeneratedCertA.lean` (in `modules/m1_uncertainty/lean/`)
- **Toolchain**: Lean `4.36.0` (`leanprover/lean4:v4.36.0`)
- **Exit code**: `0`
- **Verified temperature**: `1287 K` (`10.24388/k10003002:1`, domain `[1277, 1297] K`)
- **Contracts coverage**: `146` validated `model_discrepancy_cert@1` JSON bundles under `outputs/target_a`:
  - **4 Lean-verified certificates** (`checker_backend = "lean4_rat"`, `proof_status = "verified"`): `tightStar`, `publishedZero`, `translatedFault`, `tightenedFault`.
  - **142 Python-only certificates** (`checker_backend = "python_interval"`): all remaining grid/row combinations are Python-verified only and not checked by the Lean 4 kernel.

### Audited Theorems & `#print axioms` (`reports/target_a_axioms.txt`)

| Lean Theorem (`FormalChemLab.M1.TargetA.*`) | Proven Statement Summary (at $T \in [1277, 1297]\ \text{K}$) | Axioms Reported |
| :--- | :--- | :--- |
| `tightStar` | Tight box + $\delta_{\ln} = 173420181/1250000000 \implies y \in [6243700718629,\, 8807400001430]$ | `[propext, Classical.choice, Quot.sound]` |
| `publishedZero` | Literature box + $\delta_{\ln} = 0 \implies y \in [5259546864322,\, 10128216491045]$ | `[propext, Classical.choice, Quot.sound]` |
| `translatedFault` | Translated box ($B \in [3401, 3421]$) + $\delta_{\ln}^* \implies y \in [881491146977,\, 1281546074277]$ | `[propext, Classical.choice, Quot.sound]` |
| `tightenedFault` | Tight box + $\delta_{\ln}^*/2 \implies y \in [6692189786117,\, 8217156338314]$ | `[propext, Classical.choice, Quot.sound]` |
| `translatedFaultRefutation` | Contrapositive refutation of `translatedFault` against $y \in [8807400000000,\, 10764600000000]$ | `[propext, Classical.choice, Quot.sound]` |
| `tightenedFaultRefutation` | Contrapositive refutation of `tightenedFault` against $y \in [8807400000000,\, 10764600000000]$ | `[propext, Classical.choice, Quot.sound]` |

Zero custom axioms, zero `sorry`, and zero `native_decide` appear anywhere in `GeneratedCertA.lean` or `CertFoundations.lean`.
