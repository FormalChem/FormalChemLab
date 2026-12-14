# Module 2 Cross-Case OED Master Comparison (AC4)

> **Scope & Epistemic Discipline (AC4)**: This report consolidates the quantitative comparison of the three normative deterministic OED criteria (`set_disjointness`, `max_interval_separation`, `cost_weighted_separation`) against three classical statistical comparators — Hunter–Reiner (1965), Box–Hill (1967), and Buzzi-Ferraris–Forzatti (1983) — across Cases 2A, 2B, and 2C. Per [docs/m2_falsification_oed_plan.md](../../../docs/m2_falsification_oed_plan.md) Acceptance Criterion 4 and [AI-POLICY.md](../../../AI-POLICY.md):
> - **`False-falsification count`** is reported **only** on Case 2C (`simulated_benchmark`), where the data-generating ground-truth mechanism (`M5`) is known.
> - On primary wet-lab Cases 2A and 2B (where no prior ground-truth mechanism exists), this report tabulates **pool-selected witness conditions**, **physical cost**, **certified separation gaps**, and **eliminated vs. surviving mechanism counts**.
>
> **Source Audits**: [m2_case_a_audit.json](m2_case_a_audit.json) | [m2_case_b_audit.json](m2_case_b_audit.json) | [m2_case_c_audit.json](m2_case_c_audit.json) | [case_2a_report.md](case_2a_report.md) | [case_2b_report.md](case_2b_report.md) | [case_2c_report.md](case_2c_report.md)

---

## 1. Wet-Lab Offline Pool Selection: Cases 2A and 2B (No Ground-Truth Metric)

### 1.1 Case 2A — ODHE Catalysis (15 Held-Out Low-Conversion Runs, `T_K >= 600 K`)

Under locked training priors ($\Theta_1, \Theta_2, \Theta_3$, $\delta_1 = 7.3491$, $\delta_2 = 8.3722$, $\delta_3 = 6.2642$) and pooled training replicate uncertainty ($2\epsilon_{\text{obs}} \approx 10.02155\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$, `expanded_uncertainty`, `k = 2`), all three mechanism envelopes overlap on every held-out run (`gap_ij = 0` for all 15 runs).

| Criterion | Category | Selected Witness Run & $(T\ [\text{K}],\; p_{\text{C}_2\text{H}_6}\ [\text{bar}],\; p_{\text{O}_2}\ [\text{bar}])$ | Criterion Score | Physical Cost $c(u)$ | Certified Max `gap_ij` | Eliminated / Surviving |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `set_disjointness` | Normative | `id = 5` `(606.65, 0.3443, 0.1271)` | `0` | `4.5572` | `0` | `0` / `3` (`M1, M2, M3`) |
| `max_interval_separation` | Normative | `id = 4` `(606.65, 0.3601, 0.3660)` | `-10.0215` | `4.5662` | `0` | `0` / `3` (`M1, M2, M3`) |
| `cost_weighted_separation` | Normative | `id = 4` `(606.65, 0.3601, 0.3660)` | `0` | `4.5662` | `0` | `0` / `3` (`M1, M2, M3`) |
| Hunter–Reiner (1965) | Statistical | `id = 4` `(606.65, 0.3601, 0.3660)` | `205.4859` | `4.5662` | `0` | `0` / `3` (`M1, M2, M3`) |
| Box–Hill (1967) | Statistical | `id = 99` `(610.7167, 0.1288, 0.0442)` | `1.2586` | `5.4604` | `0` | `0` / `3` (`M1, M2, M3`) |
| Buzzi-Ferraris–Forzatti (1983) | Statistical | `id = 99` `(610.7167, 0.1288, 0.0442)` | `3.7007` | `5.4604` | `0` | `0` / `3` (`M1, M2, M3`) |

**Key Takeaway (Case 2A)**: Classical statistical criteria produce positive discrimination scores (`205.49` for Hunter–Reiner, `1.26` for Box–Hill, `3.70` for BFF83) and pick different runs (`id = 4` vs. `id = 99`), whereas the three deterministic criteria honestly report zero certified separation (`0` guaranteed pairs, negative excess margin `-10.0215`) because structural discrepancy and replicate spread completely mask point-prediction differences.

### 1.2 Case 2B (Track 2B-1) — 60 °C PEMWE Polarization (19 Current-Density Setpoints)

Under shared $E_{\text{rev}} \in [1.195, 1.205]\ \text{V}$, $R_{\text{ohm}} \in [0.1793, 0.1808]\ \Omega\cdot\text{cm}^2$, locked $\delta = 5\ \text{mV}$, scenario $M_2$ $j_{\lim} \in [4, 6]\ \text{A/cm}^2$, assumed $\epsilon_{\text{obs}} = 1\ \text{mV}$ (`standard_uncertainty`, `k = 1`), and cost $c(j) = 1 + (j / 1\ \text{A/cm}^2)^2$:

| Criterion | Category | Selected Witness Condition | Criterion Score | Physical Cost $c(j)$ | Certified `M1/M3` Gap | Eliminated (`inconsistent_at_coverage`) / Surviving |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `set_disjointness` | Normative | `pem60-19` ($j = 2.00\ \text{A/cm}^2$) | `1` | `5.0000` | `15.693 mV` | `2` (`M1, M2`) / `1` (`M3`) |
| `max_interval_separation` | Normative | `pem60-19` ($j = 2.00\ \text{A/cm}^2$) | `13.6926 mV` | `5.0000` | `15.693 mV` | `2` (`M1, M2`) / `1` (`M3`) |
| `cost_weighted_separation` | Normative | `pem60-19` ($j = 2.00\ \text{A/cm}^2$) | `2.7385 mV/unit` | `5.0000` | `15.693 mV` | `2` (`M1, M2`) / `1` (`M3`) |
| Hunter–Reiner (1965) | Statistical | `pem60-19` ($j = 2.00\ \text{A/cm}^2$) | `0.002512` | `5.0000` | `15.693 mV` | `2` (`M1, M2`) / `1` (`M3`) |
| Box–Hill (1967) | Statistical | `pem60-19` ($j = 2.00\ \text{A/cm}^2$) | `15.8256` | `5.0000` | `15.693 mV` | `2` (`M1, M2`) / `1` (`M3`) |
| Buzzi-Ferraris–Forzatti (1983) | Statistical | `pem60-19` ($j = 2.00\ \text{A/cm}^2$) | `49.5269` | `5.0000` | `15.693 mV` | `2` (`M1, M2`) / `1` (`M3`) |

*(Sensitivity note: Under widened scenario prior $j_{\lim} \in [2.01, 6]\ \text{A/cm}^2$, `M2` is no longer eliminated at `pem60-19` or any other setpoint, yielding `1` eliminated (`M1`) / `2` surviving (`M2, M3`); `M1/M3` separation at `pem60-19` remains unaffected.)*

### 1.3 Case 2B (Track 2B-2) — Multi-Observable Channel Expansion (`NiFeC` Alkaline OER)

Because `temkinVTIntermediate` ($\alpha_{\text{app}} = 1, \rho_{\text{OH}^-} = 1$) and `temkinVHIntermediate` ($\alpha_{\text{app}} = 1, \rho_{\text{OH}^-} = 3/2$) collide structurally on the Tafel channel, deterministic set-disjointness operates over observable channels $o \in \{\alpha_{\text{app}}, \rho_{\text{OH}^-}\}$:

| Observable Channel | Replicate Diameter (`n = 2`) | `VT` vs. `VH` Gap | Guaranteed Separating Pairs | `NiFeC` Eliminated (`inconsistent_at_coverage`) / Surviving |
| :--- | :---: | :---: | :---: | :--- |
| `alpha_app` (`0.500–0.600 V`) | `0.0514` (`51446957/1000000000`) | `0` | `0` (`[]`) | `2` (`temkinVTIntermediate`, `temkinVHIntermediate`) / `1` (`ecIrrev2`) |
| `reactionOrder` (`0.650 V`, `pH 13.13–13.68`) | `0.2099` (`209929139/1000000000`) | **`0.5`** (`1/2`) | **`2`** (`VH-VT`, `EC-VH`) | `2` (`temkinVTIntermediate`, `temkinVHIntermediate`) / `1` (`ecIrrev2`) |

*(Under 95% Empirical Bernstein brackets at `n = 2`, both channels yield `0` guaranteed pairs and `0` eliminations because the brackets clip to the full physical supports `[0, 2]` and `[-1, 3]`.)*

---

## 2. Closed-Loop Sequential Benchmark with Known Ground Truth: Case 2C (`simulated_benchmark`)

Case 2C evaluates all 6 methods across **10 paired random seeds × 2 bounded zero-mean noise regimes** (`120` sequential runs total; $\epsilon_{\text{obs}} = 1/1000$, $\sigma^2 = 1/2500000$, ground truth `M5`, `hard_bound` evaluation, common 6-point calibration cost `22.248` excluded from sequential cost). *(Elimination-rule note: the three statistical comparators use their textbook design-selection scores paired with a cumulative $\chi^2$ RSS adequacy proxy rather than the original 1983 BFF discriminant test, as documented in [manifest_2c_bff83.json](../data/manifest_2c_bff83.json) and [FIDELITY_REVIEW.md](../FIDELITY_REVIEW.md).)*

| Method | Category | Symmetric: Mean Rounds | Symmetric: Mean Cost | Symmetric: False Falsifications (`M5`) | Skewed: Mean Rounds | Skewed: Mean Cost | Skewed: False Falsifications (`M5`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `set_disjointness` | Normative | `1.8` | `13.000` | **`0`** (`0/10`) | `1.7` | `12.500` | **`0`** (`0/10`) |
| `max_interval_separation` | Normative | `1.8` | `13.000` | **`0`** (`0/10`) | `1.7` | `12.500` | **`0`** (`0/10`) |
| `cost_weighted_separation` | Normative | **`1.6`** | **`11.000`** | **`0`** (`0/10`) | `2.0` | `15.000` | **`0`** (`0/10`) |
| Hunter–Reiner (1965) | Statistical | `1.8` | `13.000` | `0` (`0/10`) | `1.7` | `12.500` | `0` (`0/10`) |
| Box–Hill (1967) | Statistical | `2.1` | `14.356` | `0` (`0/10`) | `2.0` | `14.000` | `0` (`0/10`) |
| Buzzi-Ferraris–Forzatti (1983) | Statistical | `1.8` | `13.000` | `0` (`0/10`) | `1.7` | `12.500` | `0` (`0/10`) |

---

## 3. Cross-Case Synthesis

1. **Honest Non-Separability Detection vs. Point-Estimate Optimism (Case 2A)**: When structural discrepancy $\delta_i$ and experimental scatter $2\epsilon_{\text{obs}}$ exceed model-to-model differences, statistical point criteria still rank and select runs with non-zero scores, whereas deterministic set-separation certifies `gap_ij = 0` and refuses to claim guaranteed discrimination.
2. **Unanimous Agreement Under Strong Physical Separation (Case 2B-1)**: When a genuine structural separation emerges above $\delta_i$ and $2\epsilon_{\text{obs}}$ (`15.693 mV > 2 mV` at $j = 2.00\ \text{A/cm}^2$), all three deterministic criteria and all three classical statistical criteria converge on the identical witness condition (`pem60-19`), with deterministic set-separation additionally providing a Lean 4 kernel proof of guaranteed single-experiment splitting.
3. **Structural Collision Resolution via Multi-Observable Expansion (Case 2B-2)**: When two mechanisms share an identical first-channel signature ($\operatorname{gap}_{ij}(u, o_1) = 0$ identically), augmenting the design space with a second observable channel ($\rho_{\text{OH}^-}$) lifts the gap to `0.5 > 0.2099` and restores guaranteed single-experiment separation.
4. **Regime-Dependent Cost Efficiency (Case 2C)**: `set_disjointness` and `max_interval_separation` match the fastest statistical baselines (`1.8` rounds / `13.0` cost symmetric; `1.7` rounds / `12.5` cost skewed) while outperforming Box–Hill (`2.1` / `14.356` symmetric; `2.0` / `14.0` skewed) and providing algebraic `hard_bound` soundness. `cost_weighted_separation` reduces symmetric cost by `15.4%` (`11.0` vs. `13.0`) via cheaper Round-1 point `(20, 250, 5)`, but incurs an extra round under skewed noise (`2.0` rounds / `15.0` cost), demonstrating that cost-weighted designs trade lower single-round expense against noise-direction sensitivity. Statistical zero false-falsification in Case 2C is strictly scoped to this bounded low-variance benchmark regime.
