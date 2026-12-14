# Case 2A Audit Report: Oxidative Dehydrogenation of Ethane (ODHE) over MoVTeNb Mixed Metal Oxides

> **Evidence Classification**: Primary wet-lab catalysis (`evidence = "wet_lab"`, `uncertainty_type = "replicate_spread"`, `bound_interpretation = "expanded_uncertainty"`, `coverage_factor = 2`, confidence `unknown`).  
> **Governance**: Governed by [AI-POLICY.md](../../../AI-POLICY.md) and [docs/m2_falsification_oed_plan.md](../../../docs/m2_falsification_oed_plan.md).  
> **Primary Audit Artifacts**: [m2_case_a_audit.json](m2_case_a_audit.json) | [m2_case_a_axioms.txt](m2_case_a_axioms.txt) | [manifest_2a_odhe.json](../data/manifest_2a_odhe.json) | [GeneratedDiscCertA.lean](../lean/GeneratedDiscCertA.lean)

---

## 1. Data Provenance, Replicate Structure, and Train/Holdout Split

Case 2A evaluates competing kinetic mechanisms for the oxidative dehydrogenation of ethane (ODHE) over MoVTeNb mixed metal oxide catalysts using the primary wet-lab dataset of Hinrichsen (2020; Mendeley Data DOI `10.17632/dtvyn28tzx.1`, *Chem. Eng. J.* DOI `10.1016/j.cej.2019.123195`, license `CC-BY-4.0`), extracted from the reproducibility archive `10.5281/zenodo.24381513` (`CC-BY-4.0` data slices, `MIT` processing scripts; mixed-rights archive with only ODHE slices used).

### 1.1 Audited Input Files (`manifest_2a_odhe.json`)

| File | Rows | Nominal Bins | Approximate Replicate Groups | Exact Replicate Groups | Operating & Observable Ranges | SHA-256 |
| :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| `ethane_low_conversion_15pct_master.csv` | 52 | 40 | 10 (`n = 2` or `3`) | 1 (`[87, 96]`) | $T \in [566.5833, 632.4667]\ \text{K}$, $p_{\text{C}_2\text{H}_6} \in [0.0452, 0.3650]\ \text{bar}$, $p_{\text{O}_2} \in [0.0442, 0.3727]\ \text{bar}$, $X_{\text{C}_2\text{H}_6} \in [0.0256, 0.1413]$, carbon balance $[0.9881, 1.0194]$, $r_{\text{C}_2\text{H}_6} \in [4.7657, 44.5706]\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$ | `3867660a30789283b05b4d8956e8fc8415f93129d919d15bbad78c41dc29b58f` |
| `ethane_feed_all_103.csv` | 103 | 80 | 19 (`n = 2` or `3`) | 1 (`[87, 96]`) | $T \in [566.5833, 653.5167]\ \text{K}$, $p_{\text{C}_2\text{H}_6} \in [0.0452, 0.3650]\ \text{bar}$, $p_{\text{O}_2} \in [0.0442, 0.3727]\ \text{bar}$, $X_{\text{C}_2\text{H}_6} \in [0.0256, 0.5342]$, carbon balance $[0.9881, 1.0194]$, $r_{\text{C}_2\text{H}_6} \in [4.7657, 109.4377]\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$ | `d82cdbdffc00d6a232f7ddd501c74651e0e954671933ffe062759274c76f21fb` |
| `LICENSE_DATA_AND_RIGHTS.md` | — | — | — | — | Archive rights notice (`Trustworthy_Heterogeneous_Kinetics_Zenodo_v2.zip`, archive SHA-256 `e62527df0db3f7f83574a32bb3448e0d633078a4f4e01b5b5d66af50088c8f68`) | `7b4c962977e7f68b2d0da4529cf1bcd463c6091e3c0fcaed71516d3dd2c90e97` |

- **Observable**: `rC2H6_cons_mmol_h_gcat` in $\text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$ over axes `(T_K, pC2H6_in_bar, pO2_in_bar)`.
- **Replicate Grouping Caveat**: Approximate replicate groups are binned to the nearest `1 K` and `0.01 bar` (ties to even). Across both the 52-run low-conversion slice ($X_{\text{C}_2\text{H}_6} < 3/20$) and the 103-run full dataset, only **1 exact replicate group** exists (`ids = [87, 96]` at nominal `(591 K, 0.24 bar, 0.25 bar)`). Nominal groups can differ slightly in catalyst mass, feed rate, and actual measured conditions; exact input values (including carbon imbalance) are retained without filtering.
- **Deterministic 600 K Train / Holdout Split**:
  - **Training set (`T_K < 600 K`)**: **37** low-conversion runs grouped into **25** nominal training bins (containing all 10 low-conversion replicate groups, including the exact pair `[87, 96]`).
  - **Held-out offline discrimination pool (`T_K >= 600 K`)**: **15** low-conversion runs (`ids`: `4, 5, 33, 34, 64, 71, 72, 77, 78, 81, 90, 91, 98, 99, 100`), spanning $T \in [606.6167, 632.4667]\ \text{K}$, $p_{\text{C}_2\text{H}_6} \in [0.0453, 0.3601]\ \text{bar}$, and $p_{\text{O}_2} \in [0.0442, 0.3727]\ \text{bar}$.

---

## 2. Competing Kinetic Models, Locked Parameter Boxes, and Subdivision Tightness

Using normalized thermal factor $f(T) = \exp\!\bigl(B(1/590 - 1/T)\bigr)$ ($B = E_a / R$ in $\text{K}$, $k_{590} = A \exp(-B/590)$), three competing ODHE rate laws are calibrated on the 37 training runs (`T_K < 600 K`):

- **$M_1$ (Power-Law)**: $r_1 = k_{590}\, f(T)\, p_{\text{C}_2\text{H}_6} \sqrt{p_{\text{O}_2}}$
- **$M_2$ (Ethane-Saturation LHHW / Eley–Rideal)**: $r_2 = \dfrac{k_{590}\, f(T)\, p_{\text{C}_2\text{H}_6} \sqrt{p_{\text{O}_2}}}{1 + K_E\, p_{\text{C}_2\text{H}_6}}$
- **$M_3$ (Mars–van Krevelen Redox, $\nu = 1$, shared $B$)**: $r_3 = \dfrac{f(T)\, x\, y}{x + y}$, where $x = k_{\text{red},590}\, p_{\text{C}_2\text{H}_6}$ and $y = k_{\text{ox},590}\sqrt{p_{\text{O}_2}}$

Parameter boxes $\Theta_i$ are formed as the coordinate hull over the full training fit plus 25 delete-one-training-bin refits (`26` fits per model; sensitivity range without statistical confidence claim). Structural discrepancy $\delta_i$ is locked to the maximum absolute full-fit training residual upper bound rounded up to $10^{-6}$ (linear additive transfer assumed):

| Model | Locked Parameter Box $\Theta_i$ (Exact Rational / Decimal) | Locked Discrepancy $\delta_i$ ($\text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$) |
| :--- | :--- | :--- |
| **$M_1$** | $B \in [9000, 12500]\ \text{K}$; $k_{590} \in [16120773/125000,\; 4420211/31250] \approx [128.9662, 141.4468]$ | `293963/40000` (`7.349075`) |
| **$M_2$** | $B \in [8500, 10500]\ \text{K}$; $k_{590} \in [18337729/62500,\; 94994589/250000] \approx [293.4037, 379.9784]$; $K_E \in [4, 6]\ \text{bar}^{-1}$ | `1046527/125000` (`8.372216`) |
| **$M_3$** | $B \in [8500, 10000]\ \text{K}$; $k_{\text{red},590} \in [147296491/1000000,\; 153079641/1000000] \approx [147.2965, 153.0796]$; $k_{\text{ox},590} \in [147296491/2000000,\; 153079641/2000000] \approx [73.6482, 76.5398]$ | `1566039/250000` (`6.264156`) |

### 2.1 Branch-and-Bound Subdivision Tightness Improvement

Verified rational parameter-box subdivision (`max_boxes = 8`, outward rounding $10^{-12}$ on thermal/oxygen factors and $10^{-8}$ on rates) eliminates dependency wrapping in the Mars–van Krevelen redox quotient $fxy / (x + y)$ while preserving exact interval soundness:

| Model | Mean Single-Box Width Before $\delta_i$ | Mean Subdivided Hull Width Before $\delta_i$ | Width Reduction |
| :--- | :---: | :---: | :---: |
| **$M_1$** (monotonic in $B, k_{590}$) | `20907301/3125000` (`6.6903`) | `20907301/3125000` (`6.6903`) | `0.00%` |
| **$M_2$** (monotonic in $B, k_{590}, K_E$) | `6867724083/500000000` (`13.7354`) | `6867724083/500000000` (`13.7354`) | `0.00%` |
| **$M_3$** (coupled $x, y$ in $fxy/(x+y)$) | `2614315401/500000000` (`5.2286`) | `406293433/93750000` (`4.3338`) | **`17.11%`** (`17.1%`) |

---

## 3. Uncertainty Quantification: Pooled Replicate Spread vs. 95% Empirical Bernstein

1. **Pooled Replicate Spread (Used for Offline Pool Evaluation)**:
   - Pooling within-bin training sums of squares over $\sum(n - 1)$ gives exact pooled variance `225970748793917280286562065925269/36000000000000000000000000000000` ($\approx 6.276965$).
   - Transferring twice the rational upper standard deviation (`coverage_factor = 2`, homoscedasticity assumed, confidence `unknown`) yields:
     - Half-width $\epsilon_{\text{obs}} = \text{46216237302516601781/9223372036854775808} \approx 5.010774\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$
     - Full observation diameter $2\epsilon_{\text{obs}} = \text{46216237302516601781/4611686018427387904} \approx 10.021549\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$
2. **Maurer–Pontil 95% Two-Sided Empirical Bernstein Comparison**:
   - Population support $[0, 324]\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$ ($R = 324$, capping nonnegative consumption above recorded `max_feed_per_mass` $= 323.743094$), two-sided confidence `19/20` ($\alpha_{\text{eff}} = 1/40$, $\ln(2/\alpha_{\text{eff}}) = \ln 80 \le \text{log\_upper} \approx 4.382027$).
   - Because every replicate group has only $n = 2$ or $n = 3$, the linear range penalty $7 R \ln(80) / (3(n - 1))$ dominates completely:

| Dataset Slice | Groups (`n`) | Empirical Half-Range Spread ($\text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$) | 95% Empirical Bernstein Half-Width ($\text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$) | Exact Replicate Pair `[87, 96]` (`n = 2`) |
| :--- | :---: | :---: | :---: | :--- |
| Low conversion (52 runs) | 10 (`n = 2, 3`) | `0.2431` to `4.2253` | `1658.8439` (`n = 3`) to `3325.3207` (`n = 2`) | Mean `16.0312`, half-range `0.5213`, empirical bracket `[15.5099, 16.5525]`, EB half-width `61139066820067468203981/18446744073709551616` (`3314.3555`) |
| Full feed (103 runs) | 19 (`n = 2, 3`) | `0.2431` to `15.4627` | `1658.8439` (`n = 3`) to `3358.5880` (`n = 2`) | Identical exact replicate pair `[87, 96]` (`n = 2`) |

At $n = 2\text{–}3$ with $R = 324$, Empirical Bernstein half-widths exceed the entire observable range by an order of magnitude (`> 1658` vs. `max r = 44.57` low-conversion / `109.44` full), confirming that fixed-$n$ Empirical Bernstein brackets cannot provide non-vacuous discrimination on small-replicate catalysis runs. Moreover, independence and identical distribution across nominal bins are unverified.

---

## 4. Honest Negative Separation Finding & Offline 6-Method OED Comparison

**Central Negative Finding (Strict Adherence to [AI-POLICY.md](../../../AI-POLICY.md) Rule 1)**: Under the locked training parameter boxes $\Theta_1, \Theta_2, \Theta_3$, locked training discrepancy bounds $\delta_1 = 7.3491$, $\delta_2 = 8.3722$, $\delta_3 = 6.2642$, and real pooled measurement uncertainty ($2\epsilon_{\text{obs}} \approx 10.02155\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$):
- **Every one of the 15 held-out conditions (`T_K >= 600 K`) yields `gap_ij = 0` for all three mechanism pairs (`M1-M2`, `M1-M3`, `M2-M3`)**.
- **Zero models are eliminated (`0 / 3` eliminated; `M1`, `M2`, `M3` all remain `"consistent"` across all 15 runs)** even after the `17.11%` subdivision width reduction on $M_3$.
- No parameter box $\Theta_i$ or discrepancy bound $\delta_i$ was silently tightened to force artificial separation.

### 4.1 Offline Single-Run OED Comparison Across the 15 Held-Out Runs

Relative experimental cost model: $c(u) = 1 + |T - 590|/5 + |p_{\text{C}_2\text{H}_6} - 0.24| + |p_{\text{O}_2} - 0.25|$ (penalizing thermal ramps over isothermal feed switches).

| Method | Selected Run ID | Operating Point $(T\ [\text{K}],\; p_{\text{C}_2\text{H}_6}\ [\text{bar}],\; p_{\text{O}_2}\ [\text{bar}])$ | Criterion Score | Cost $c(u)$ | Certified `gap_ij` (All Pairs) | Eliminated / Surviving |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `set_disjointness` | `5` (`odhe-5`) | `(606.65, 0.3443, 0.1271)` | `0` | `4.5572` | `0` | `0` / `3` (`M1, M2, M3`) |
| `max_interval_separation` | `4` (`odhe-4`) | `(606.65, 0.3601, 0.3660)` | `-10.0215` (`-2 * eps_obs`) | `4.5662` | `0` | `0` / `3` (`M1, M2, M3`) |
| `cost_weighted_separation` | `4` (`odhe-4`) | `(606.65, 0.3601, 0.3660)` | `0` | `4.5662` | `0` | `0` / `3` (`M1, M2, M3`) |
| Hunter–Reiner (1965) | `4` (`odhe-4`) | `(606.65, 0.3601, 0.3660)` | `205.4859` | `4.5662` | `0` | `0` / `3` (`M1, M2, M3`) |
| Box–Hill (1967) | `99` (`odhe-99`) | `(610.7167, 0.1288, 0.0442)` | `1.2586` | `5.4604` | `0` | `0` / `3` (`M1, M2, M3`) |
| Buzzi-Ferraris–Forzatti (1983) | `99` (`odhe-99`) | `(610.7167, 0.1288, 0.0442)` | `3.7007` | `5.4604` | `0` | `0` / `3` (`M1, M2, M3`) |

*(Tie-break rule: `set_disjointness` breaks ties by maximum excess margin then minimum cost, selecting `id = 5` at cost `4.5572`; `max_interval_separation` and `cost_weighted_separation` tie across all 15 runs and fall back to CSV order, selecting `id = 4` at cost `4.5662`. Classical comparators use full-fit point predictions, delete-bin jackknife variances, pooled observation variance, and uniform priors, evaluated against the same interval consistency verdicts.)*

---

## 5. Contract Validation, Fault Injection (3/3), and Lean 4 `v4.36.0` Summary

### 5.1 Normative JSON Contracts (`77` Validated)

All 77 emitted Draft 2020-12 JSON contracts pass schema and cross-field validation (`src/contracts_m2.py`):
- `mechanism_ref@1`: **3**
- `parameter_interval@1`: **8**
- `observable_observation@1`: **15**
- `model_discrepancy_cert@1`: **45**
- `discrimination_task@1`: **3**
- `discrimination_result@1`: **3**

### 5.2 Deterministic Fault-Injection Negative Checks (`3 / 3` Rejected)

| Fault Scenario | Injected Perturbation | Checker Result | Diagnostic |
| :--- | :--- | :---: | :--- |
| 1. Overlapping witness | Claiming `id = 4` (`M1-M2`, `gap = 0`, `2*eps_obs ≈ 10.02155`) satisfies strict separation | **Rejected** (`python_rejected = true`, Lean `exit_code = 1`) | Line `17`: `unsolved goals` |
| 2. Swapped observation | Swapping observation IDs `4` and `5` against certified input digest | **Rejected** (`rejected = true`) | `certificate input digest mismatch` |
| 3. Tampered Lean endpoint | Perturbing `rate.hi` from `4084587053/100000000` to `4084487053/100000000` | **Rejected** (`exit_code = 1`) | Line `78`: `Tactic \`decide\` failed to reduce` |

### 5.3 Lean 4 `v4.36.0` Verification Summary

- **File**: [GeneratedDiscCertA.lean](../lean/GeneratedDiscCertA.lean) (`toolchain = "leanprover/lean4:v4.36.0"`, `exit_code = 0`).
- **Audited Theorem Axiom Lines (`19`)**: Recorded verbatim in [m2_case_a_axioms.txt](m2_case_a_axioms.txt) — `bernstein` (exact replicate pair `[87, 96]`), `redoxCover` (8-leaf branch-and-bound cover on Run 4), `run4M3Refutation`, `redoxContrapositive` (conditional contrapositive premise for a future disjoint observation, explicitly **not** asserting refutation on Run 4), and all 15 pool audit theorems (`run4Audit`, `run5Audit`, `run33Audit`, `run34Audit`, `run64Audit`, `run71Audit`, `run72Audit`, `run77Audit`, `run78Audit`, `run81Audit`, `run90Audit`, `run91Audit`, `run98Audit`, `run99Audit`, `run100Audit`), each certifying `obs.hi - obs.lo = 2 * eps`, non-disjointness of all three envelopes from `obs`, and `intervalGap = 0 <= 2 * eps`.
- **Axioms**: Strictly `[propext, Classical.choice, Quot.sound]` across all 19 theorems; zero `sorry`, zero `native_decide`, zero physical axioms.
- **Explicit Kernel Boundary**: Fits, CSV parsing, and transcendental (`exp`, `ln`) upper/lower rational inputs are computed in Python; Lean verifies the rational Empirical Bernstein arithmetic given the Module 1 `ln` ceiling, the 8-leaf redox cover given factor brackets, and all 15 pool gap and consistency inequalities.
