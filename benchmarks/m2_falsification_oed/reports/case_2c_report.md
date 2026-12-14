# Case 2C Audit Report: Buzzi-Ferraris & Forzatti (1983) Sequential OED Comparator

> **Evidence Classification**: **Explicitly isolated `simulated_benchmark`** (`uncertainty_type = "simulated_benchmark"`, `bound_interpretation = "hard_bound"`, `coverage_factor = null`, `dataset_license = "MIT"`, `dataset_doi = "10.1016/0009-2509(83)85004-0"`). Case 2C contains **no wet-lab measurements** and is strictly segregated from primary wet-lab Cases 2A and 2B.  
> **Governance**: Governed by [AI-POLICY.md](../../../AI-POLICY.md) and [docs/m2_falsification_oed_plan.md](../../../docs/m2_falsification_oed_plan.md).  
> **Primary Audit Artifacts**: [m2_case_c_audit.json](m2_case_c_audit.json) | [m2_case_c_axioms.txt](m2_case_c_axioms.txt) | [manifest_2c_bff83.json](../data/manifest_2c_bff83.json) | [GeneratedDiscCertC.lean](../lean/GeneratedDiscCertC.lean)

---

## 1. Benchmark Attribution, Ground-Truth Setup, and Calibration

Case 2C implements a controlled closed-loop sequential experimental design comparator based on the five competing rational catalytic rate laws of Buzzi-Ferraris & Forzatti (*Chem. Eng. Sci.* 38(2), 225–232, 1983; DOI `10.1016/0009-2509(83)85004-0`), cross-checked against the `MIT`-licensed reference implementation in `cog-imperial/GPdoemd` (`bff1983.py`, commit `485265a66585a8ebe88d1ba3da957199159dbcbf`).

### 1.1 Competing Rational Rate Laws & Ground Truth (`M5`)

All five models share the known common equilibrium constant $K_{\text{eq}} = 17/1000000$ (fixed with zero radius) and four kinetic parameters $(K_1, K_2, K_3, K_4)$ over the 54-point candidate design grid $x_1 \in \{15, 20, 25\} \times x_2 \in \{200, 210, 220, 230, 240, 250\} \times x_3 \in \{5, 7, 10\}$ (normalized benchmark coordinates):

- **$M_1$**: $(x_1 x_2^2 - x_3 / K_{\text{eq}}) / (K_1 + K_2 x_1 + K_3 x_2 + K_4 x_3)^2$
- **$M_2$**: $(x_1 x_2^2 - x_3 / K_{\text{eq}}) / (K_1 + K_2 x_1 + K_3 x_2 + K_4 x_1 x_2)$
- **$M_3$**: $(x_1 x_2^2 - x_3 / K_{\text{eq}}) / (x_2^2 (K_1 + K_2 x_3 + K_3 x_2) + K_4 x_2 x_3)$
- **$M_4$**: $(x_1 x_2^2 - x_3 / K_{\text{eq}}) / (x_2 (K_1 + K_2 x_1 + K_3 x_3 / x_2 + K_4 x_3)^2)$
- **$M_5$ (Ground Truth)**: $(x_1 x_2^2 - x_3 / K_{\text{eq}}) / (K_1 + K_2 x_2 + K_3 x_1 x_2 + K_4 x_3)^2$ with true parameters $K_1 = 1704$, $K_2 = 17/4$, $K_3 = 241/1000$, $K_4 = 2223/5$, $K_{\text{eq}} = 17/1000000$.

### 1.2 Shared Initial Calibration, Cost Model, and Bounded Noise Regimes

- **Shared Initial Calibration**: **6 noise-free** simulated `M5` reference points — `(23, 218, 6)`, `(21, 234, 9)`, `(20, 206, 7)`, `(23, 227, 6)`, `(22, 206, 6)`, `(23, 218, 9)` (common initial cost `2781/125 = 22.248`, excluded from sequential cost comparisons). Bounded NLS fits $(K_1, K_2, K_3, K_4)$ within GPdoemd limits; parameter boxes use `±center/1000` clipped to limits, `subboxes_per_prediction = 2`, and locked discrepancy $\delta_i$ equals the maximum absolute center calibration residual rounded up to $10^{-8}$:
  - $M_1$: $\delta_1 = 14773/25000000$ (`0.00059092`)
  - $M_2$: $\delta_2 = 13994457/100000000$ (`0.13994457`)
  - $M_3$: $\delta_3 = 137383/50000000$ (`0.00274766`)
  - $M_4$: $\delta_4 = 24697/100000000$ (`0.00024697`)
  - $M_5$: $\delta_5 = 0$
- **Physical Cost Model (Sequential Rounds Only)**: $c(u) = 1 + ((x_1 - 15)/5)^2 + ((x_2 - 200)/25)^2$ (assumed relative time for setup and increasing feed compression loads).
- **Two Bounded Zero-Mean Noise Regimes ($\epsilon_{\text{obs}} = 1/1000$, matched variance $\sigma^2 = 1/2500000$, 10 seeds `0..9` each = 120 runs across 6 methods)**:
  - **Symmetric bounded**: equiprobable multipliers of $\epsilon_{\text{obs}}$ from `[-1, -1/2, -1/2, -1/2, -1/2, 1/2, 1/2, 1/2, 1/2, 1]`.
  - **Skewed bounded**: equiprobable multipliers of $\epsilon_{\text{obs}}$ from `[-2/5, -2/5, -2/5, -2/5, -2/5, 1, 1]`.
  - Sampling uses `random.Random(seed).choice` per round, paired across methods within each regime. Stopping rule: halt at fewer than two survivors or 12 distinct sequential designs.
- **Statistical Baseline Adequacy Rules**: Box–Hill uses equal priors and discards models with posterior `< 0.01`; Hunter–Reiner and Buzzi-Ferraris–Forzatti discard models whose cumulative squared standardized residual exceeds $\chi^2(0.95, t)$ (pointwise adequacy thresholds without sequential error control).

---

## 2. Quantitative 6-Method × 2-Noise-Regime Comparison (`120` Runs)

Every method eliminated all 4 false mechanisms (`M1`–`M4`) in `10 / 10` seeds across both noise regimes:

| Noise Regime | Method | Runs | Eliminated All 4 (`M1–M4`) | Mean Rounds to Eliminate 4 (Min / Max) | Mean Sequential Cost (Min / Max) | False Falsifications on `M5` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Symmetric** | `set_disjointness` | 10 | 10 / 10 | **1.8** (`1` / `2`) | **13.000** (`9.000` / `14.000`) | **0** |
| **Symmetric** | `max_interval_separation` | 10 | 10 / 10 | **1.8** (`1` / `2`) | **13.000** (`9.000` / `14.000`) | **0** |
| **Symmetric** | `cost_weighted_separation` | 10 | 10 / 10 | **1.6** (`1` / `2`) | **11.000** (`6.000` / `15.000`) | **0** |
| **Symmetric** | Hunter–Reiner (1965) | 10 | 10 / 10 | **1.8** (`1` / `2`) | **13.000** (`9.000` / `14.000`) | **0** |
| **Symmetric** | Box–Hill (1967) | 10 | 10 / 10 | **2.1** (`2` / `3`) | **14.356** (`14.000` / `17.560`) | **0** |
| **Symmetric** | Buzzi-Ferraris–Forzatti (1983) | 10 | 10 / 10 | **1.8** (`1` / `2`) | **13.000** (`9.000` / `14.000`) | **0** |
| **Skewed** | `set_disjointness` | 10 | 10 / 10 | **1.7** (`1` / `2`) | **12.500** (`9.000` / `14.000`) | **0** |
| **Skewed** | `max_interval_separation` | 10 | 10 / 10 | **1.7** (`1` / `2`) | **12.500** (`9.000` / `14.000`) | **0** |
| **Skewed** | `cost_weighted_separation` | 10 | 10 / 10 | **2.0** (`2` / `2`) | **15.000** (`15.000` / `15.000`) | **0** |
| **Skewed** | Hunter–Reiner (1965) | 10 | 10 / 10 | **1.7** (`1` / `2`) | **12.500** (`9.000` / `14.000`) | **0** |
| **Skewed** | Box–Hill (1967) | 10 | 10 / 10 | **2.0** (`2` / `2`) | **14.000** (`14.000` / `14.000`) | **0** |
| **Skewed** | Buzzi-Ferraris–Forzatti (1983) | 10 | 10 / 10 | **1.7** (`1` / `2`) | **12.500** (`9.000` / `14.000`) | **0** |

### 2.1 Interpretation & Epistemic Scope of Zero False Falsification

1. **Cost-Weighted Trade-Off Across Noise Regimes**: Under symmetric bounded noise, `cost_weighted_separation` achieves the lowest mean rounds (`1.6`) and lowest mean sequential cost (`11.0`, saving `15.4%` vs. `13.0` for `set_disjointness`/`max_interval_separation` and `23.4%` vs. `14.356` for Box–Hill) by selecting the lower-cost point `(20, 250, 5)` (`cost = 6`) in Round 1. Under skewed bounded noise, however, the asymmetric draws at `(20, 250, 5)` always leave `M1` surviving into Round 2 (`(25, 250, 5)`, `cost = 9`), giving mean rounds `2.0` and mean cost `15.0` compared with `1.7` rounds / `12.5` cost for `set_disjointness` and `max_interval_separation`.
2. **Strict Scope of Zero False Falsification on Statistical Baselines**: While deterministic set-separation guarantees `0` false falsifications on `M5` algebraically whenever the bounded noise ceiling $|\text{noise}| \le \epsilon_{\text{obs}} = 10^{-3}$ holds (`hard_bound`), the observed `0` false-falsification count for Hunter–Reiner, Box–Hill, and Buzzi-Ferraris–Forzatti is **strictly scoped to this benchmark's bounded low-variance noise regime** ($\sigma^2 = 1/2500000$, bounded within $\pm 10^{-3}$). It does **not** establish a general zero false-elimination guarantee for statistical comparators under unbounded, heavy-tailed, or misspecified noise.

### 2.2 Lean-Verified Reference Trajectory (`symmetric`, `seed = 0`, `max_interval_separation`)

- **Round 1** at `u = (25, 250, 5)` (`cost = 9`): `9 / 10` pairs exceed $2\epsilon_{\text{obs}} = 0.002$ (`max_margin = 3.6157e-2`). Rejects **`M1`, `M2`, `M3`** (`falsified_hard_bound`); `M4` and `M5` survive.
- **Round 2** at `u = (15, 250, 5)` (`cost = 5`, cumulative cost `14`): `M4-M5` gap `2.3305e-3 > 0.002` (`margin = 3.3053e-4`). Rejects **`M4`** (`falsified_hard_bound`); **`M5`** is the sole consistent survivor.

---

## 3. Contracts (`857`), Reproducibility, Fault Injection (3/3), and Lean 4 `v4.36.0` Summary

### 3.1 Normative JSON Contracts (`857` Validated) & Deterministic Reproducibility

All **857** emitted contracts pass Draft 2020-12 and cross-field validation:
- `mechanism_ref@1`: **5**
- `parameter_interval@1`: **25**
- `observable_observation@1`: **223**
- `model_discrepancy_cert@1`: **392**
- `discrimination_task@1`: **106**
- `discrimination_result@1`: **106**

Deterministic seeding (`random.Random(seed)` per round paired across methods within each regime) and exact `fractions.Fraction` arithmetic produce deterministic outputs across all emitted artifacts (`outputs/case_2c/calibration.json`, 120 `{regime}_{seed}_{method}.json` contract bundles, `data/manifest_2c_bff83.json`, `reports/m2_case_c_audit.json`, `reports/m2_case_c_axioms.txt`, and `lean/GeneratedDiscCertC.lean`).

### 3.2 Deterministic Fault-Injection Negative Checks (`3 / 3` Rejected)

| Fault Scenario | Injected Perturbation | Checker Result | Diagnostic |
| :--- | :--- | :---: | :--- |
| 1. Overlapping witness | Claiming `u = (15, 200, 10)` (`M1-M5`, `gap = 0`, diameter `1/500`) separates | **Rejected** (`rejected = true`) | Verified by Lean theorem `rejectOverlap` (`¬ 2 * eps < intervalGap overlapA overlapB`) |
| 2. Swapped observation | Supplying `symmetric_0_max_interval_separation_2` for certificate `symmetric_0_max_interval_separation_1_M1` | **Rejected** (`rejected = true`) | `observation IDs must identify exactly the supplied observations` |
| 3. Tampered Lean certificate | Replacing `round1M1Env.lo` (`132421813588621321911342560657419/3966376855375817519558382425000000`) with `0` | **Rejected** (`exit_code = 1`) | `GeneratedDiscCertC.lean:110:71: error: unsolved goals` |

### 3.3 Lean 4 `v4.36.0` Verification Summary

- **File**: [GeneratedDiscCertC.lean](../lean/GeneratedDiscCertC.lean) (`command = "lake env lean GeneratedDiscCertC.lean"`, `exit_code = 0`).
- **Audited Theorem Axiom Lines (`13`)**: Recorded verbatim in [m2_case_c_axioms.txt](m2_case_c_axioms.txt) — covering **Seed 0, symmetric noise, `max_interval_separation`** (`6` verified certificate IDs across two rounds):
  - Round 1: `round1M5Enclosure`, `round1M5Consistent`, `round1M1Separation`, `round1M1FalsifiedHardBound`, `round1M2Separation`, `round1M2FalsifiedHardBound`, `round1M3Separation`, `round1M3FalsifiedHardBound`
  - Round 2: `round2M5Enclosure`, `round2M5Consistent`, `round2M4Separation`, `round2M4FalsifiedHardBound`
  - Negative check: `rejectOverlap`
- **Axioms**: Strictly `[propext, Classical.choice, Quot.sound]` across all 13 theorems; zero `sorry`, zero `native_decide`, zero physical axioms.
- **Explicit Scope Boundary**: Lean 4 verifies the two-subbox rational rate-law enclosures, separation gaps, consistency of `M5`, and hard-bound contrapositive refutations of `M1`–`M4` for **Seed 0 (`symmetric`, `max_interval_separation`)** only; the remaining 119 simulation runs are verified in Python (`contracts_m2.py` + `subdivision.py`).
