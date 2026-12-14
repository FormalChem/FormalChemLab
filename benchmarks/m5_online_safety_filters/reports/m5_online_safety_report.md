# Module 5 Technical Evaluation Report: Online Safety Filters & Residual Monitoring for Automated Labs

> **Feasibility-Prototype Positioning & Scope**: FormalChemLab Module 5 (`Online Safety Filters & Residual Monitoring for Automated Labs`) is an **end-to-end formally verified feasibility prototype** evaluated under explicit operating windows, noise/calibration models, and assumption boundaries—spanning 5-step and 40-step closed-loop exothermic CSTR runs (Case 5A), 20-hour pure-water AEM electrolyzer durability trajectories (Case 5B), and a 63-step held-out continuous distillation mini-plant run alongside a 216-step anomalous run (Case 5C). It demonstrates machine-checked runtime safety filtering, exact-rational residual monitoring, and absorbing Simplex fallback handoff within these bounded regimes; it does **not** constitute all-regime industrial safety certification or autonomous plant qualification. Every number, exact rational, SHA-256 digest, theorem name, step index, trigger code, and citation in this report is read directly from [m5_summary.json](m5_summary.json), [m5_case5a_audit.json](m5_case5a_audit.json), [m5_case5b_audit.json](m5_case5b_audit.json), [m5_case5c_audit.json](m5_case5c_audit.json), [m5_fault_injection.json](m5_fault_injection.json), [m5_lean_axioms_audit.txt](m5_lean_axioms_audit.txt), [../data/manifest_5a_cstr.json](../data/manifest_5a_cstr.json), and [../data/bib_resolution.json](../data/bib_resolution.json).

---

## 1. Executive Summary, Feasibility-Prototype Positioning & Master Verification Matrix

Executing `uv run python scripts/reproduce.py` completes deterministically on CPU with `exit 0` and produces byte-identical audit artifacts across repeated runs. Across all three benchmark cases, the pipeline validates **`65`** contract records (**`60`** Module 5 sidecars [`23` `safety_filter_spec@1`, `23` `runtime_monitor_cert@1`, `14` `fallback_event@1`] plus **`5`** upstream reused contracts [`1` `mechanism_ref@1`, `1` `model_discrepancy_cert@1`, `1` `protocol_spec@1`, `1` `protocol_cert@1`, `1` `protocol_ag_contract@1`]), passes **`66`** positive schema and cross-field checks (the `65` pipeline records plus `1` `degraded-control` `runtime_monitor_cert@1` covering the `certified_degraded` verdict) and **`261`** deterministic negative rejections, builds and audits **`36`** public Lean 4 `v4.36.0` theorems (`[17, 10, 5, 4]` across `SafetyFilterFoundations`, `GeneratedFilterCertA`, `GeneratedFilterCertB`, and `GeneratedFilterCertC`, all using standard axioms `[propext, Classical.choice, Quot.sound]` with `0` forbidden tokens), passes **`16/16`** Python-vs-Lean differential kernel checks, passes **`9/9`** AC4 fault-injection and tamper checks (**`3/3`** tampered Lean builds exiting with code `1`), and resolves **`25/25`** cited primary literature, dataset, and software records.

### 1.1 Feasibility-Prototype Operating Boundaries

Module 5 enforces strict epistemic separation between formally discharged guarantees and empirical replay boundaries:

- **Case 5A (Exothermic CSTR)**: Closed-loop thermal safety (`h(T) = 365 - T >= 0`) is formally certified in Lean 4 only inside the specified Regime A transient hold box (`[12/25, 51/100] mol/L x [353, 357] K`, 5 steps) and Regime B stable equilibrium contraction sub-box (`[17/20, 91/100] mol/L x [322, 327] K`, 40-step synthetic accelerated ramp) under the continuous-time plant hypotheses of `HoldEvidence` and outward-rounded rational bounds. Real pilot-plant RTD data (`10.5281/zenodo.22753301`) is used strictly to ground temperature sensor noise scale (`sigma_Tr = 0.0311166 K`) and is never represented as exothermic calorimetry.
- **Case 5B (20-h AEM Electrolyzer)**: Monitoring over the 10 real chronopotentiometry traces (`10.5281/zenodo.14868077`) is a Tier-2 deterministic exact-rational empirical replay; no probabilistic i.i.d. or martingale Type-I error rate is claimed for autocorrelated physical cell voltages. Current-derating projection (`479/250 A/cm2`) is an explicitly labeled offline steady-state ohmic-slope proxy (`250 mV/(A/cm2)`) with no physical actuation.
- **Case 5C (Distillation Mini-Plant)**: Evaluation on `operating_point_001` (`10.5281/zenodo.17628963`) is a monitor-only, zero-downsampling Tier-2 empirical replay over a `63`-row chronological holdout and a `216`-row anomalous experiment without closed-loop actuation.

### 1.2 Master Verification Matrix

| Case / Target | `safety_filter_spec@1` | `runtime_monitor_cert@1` | `fallback_event@1` | `certified_nominal` | `certified_filtered` | `certified_fallback_latched` | `rejected_assumption_violation` | Lean `verified` / `not_run` | Audited Lean Theorems | AC4 Checks Passed |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Case 5A (`exothermic_cstr_closed_loop`)** | `9` | `9` | `6` | `1` | `2` | `4` | `2` | `9` / `0` | `10` (`CertA`) | `3 / 3` |
| **Case 5B (`aem_electrolyzer_voltage_derating`)** | `11` | `11` | `6` | `5` | `0` | `6` | `0` | `3` / `8` | `5` (`CertB`) | `3 / 3` |
| **Case 5C (`miniplant_multisensor_monitoring`)** | `3` | `3` | `2` | `1` | `0` | `1` | `1` | `3` / `0` | `4` (`CertC`) | `3 / 3` |
| **Foundations (`SafetyFilterFoundations`)** | — | — | — | — | — | — | — | — | `17` | — |
| **Upstream Reused (`M0` + `M4`)** | — | — | — | — | — | — | — | — | — | — |
| **Module 5 Total** | **`23`** | **`23`** (+ `1` control) | **`14`** | **`7`** | **`2`** | **`11`** | **`3`** | **`15` / `8`** | **`36`** (`15` distinct cert theorems) | **`9 / 9`** |

*(Total validated contracts = `60` Module 5 sidecars + `5` upstream reused [`1` `mechanism_ref@1`, `1` `model_discrepancy_cert@1`, `1` `protocol_spec@1`, `1` `protocol_cert@1`, `1` `protocol_ag_contract@1`] = **`65`**. Positive schema validation suite = `65` + `1` `degraded-control` `runtime_monitor_cert@1` = **`66`** records exercising all `5` verdicts.)*

---

## 2. Three-Pillar Runtime Architecture & Additive Contract Validation

Module 5 implements a deterministic exact-rational runtime assurance stack mirrored across Python (`fractions.Fraction` in [../src/safety_filter.py](../src/safety_filter.py), [../src/residual_monitor.py](../src/residual_monitor.py), [../src/rta_automaton.py](../src/rta_automaton.py)) and Lean 4 `v4.36.0` (`Rat` in [../lean/SafetyFilterFoundations.lean](../lean/SafetyFilterFoundations.lean)).

### 2.1 Pillar 1: Box-Saturated 1-D / 2-D Weighted KKT & Farkas CBF Safety Filter

For control-affine thermal and voltage barriers of the form $a^\top u \ge b_{\text{rob}}$ subject to certified actuator bounds $u \in [u_{\min}^{\text{cert}}, u_{\max}^{\text{cert}}]$:

- **1-D Closed-Form Projection (`satHalfSpace1D_sound`)**: Computes the exact Euclidean projection onto the box-constrained half-space and returns either a primal feasible input $u^*$ or a machine-checkable Farkas infeasibility certificate whenever $\phi_{\max} = \max_{u \in [u_{\min}^{\text{cert}}, u_{\max}^{\text{cert}}]} a^\top u < b_{\text{rob}}$ (`satHalfSpace_infeasible_iff`), recording the positive rational deficit $b_{\text{rob}} - \phi_{\max} > 0$.
- **Multi-Dimensional Weighted QP KKT Certification (`boxQP_kkt_optimality_sound`)**: Certifies 2-D weighted projections $\min_{u \in [u_{\min}^{\text{cert}}, u_{\max}^{\text{cert}}]} \frac{1}{2}(u - u_{\text{nom}})^\top W (u - u_{\text{nom}})$ subject to $a^\top u \ge b_{\text{rob}}$ via exact rational stationarity, primal/dual feasibility, and complementary slackness witnesses `(u_star, lambda_star, mu_lo, mu_hi)`.
- **Sampled-Data Delay & ISSf Margin Tightening**: Integrates zero-order-hold (ZOH) actuation delay (`tau_eff_max_min = tau_min + delay_max_min`), state estimation tubes (`d_x_eff`), Lipschitz bounds (`L_x`, `L_u`), and input-to-state safety inflation (`issf_delta_excess_max`, `degraded_margin_eta`) through `issf_inflated_set_invariance`, `zoh_delay_mr_cbf_step_sound`, `zoh_delay_mr_cbf_multi_step_sound`, and `single_step_tube_and_barrier_sound`.

### 2.2 Pillar 2: Dual-Layer Residual Monitor & Telemetry Watchdogs

The residual monitor pairs deterministic assumption refutation with sequential drift accumulation:

- **Layer 1 (Deterministic Discrepancy Bound, `layer1_discrepancy_breach_refutes_model`)**: Compares the observed residual $|r_k|$ against a mode-specific tolerance $\Delta_1$: `time_indexed_gronwall` (Case 5A Regime A, bound to M1 hard discrepancy certificates), `time_uniform_iss` (Case 5A Regime B, derived from a quadratic Sylvester ISS Lyapunov certificate), or `empirical_burnin_constant` (Cases 5B and 5C). Any breach $|r_k| \ge \Delta_1$ deterministically refutes the active nominal model assumption and forces immediate fallback with verdict `rejected_assumption_violation`.
- **Layer 2 (Exact-Rational Floor-Rounded Betting E-Process & Comparative CUSUM)**: Maintains a mixture of exact-rational betting components on a fixed rounding grid (`betting_rounding_grid_den = 1000000`), applying downward floor rounding at each update (`floored_supermartingale_step`, `ville_maximal_ineq_v436`, `ratBettingWealth_supermartingale_and_typeI`) so wealth never exceeds its unrounded mathematical value. Crossing $1/\alpha_{\text{warn}} = 20$ raises `layer2_drift_warning` (transitioning to `Degraded` with inflated barrier reserve); crossing $1/\alpha_{\text{alarm}} = 100$ raises `layer2_betting_alarm` (hard fallback). A parallel Page–Lorden CUSUM statistic (`ratBetting_and_cusum_trace_replay_sound`) is tracked purely for comparative lead-time benchmarking (`cusum_triggers_hard_fallback = false`).
- **Sensor Integrity Watchdogs**: Enforces maximum consecutive dropouts/staleness (`dropout_or_staleness_exceeded`) and active-channel freeze detection over `stuck_sensor_window_k` identical samples (`stuck_sensor_fault`).

### 2.3 Pillar 3: 4-Mode RTA Simplex Automaton & 10-Level Canonical Trigger Precedence

[../src/rta_automaton.py](../src/rta_automaton.py) and [../lean/SafetyFilterFoundations.lean](../lean/SafetyFilterFoundations.lean) implement a 4-mode Simplex supervisor (`Nominal`, `Filtered`, `Degraded`, `Fallback`) with strict canonical trigger precedence (`PRECEDENCE[0..9]`):

| Priority | Trigger Code | Class | Automaton Effect |
| :---: | :--- | :--- | :--- |
| `1` | `safety_envelope_breach` | Hard (Rejection) | Immediate absorbing `Fallback`; verdict `rejected_assumption_violation` |
| `2` | `domain_box_exit` | Hard | Immediate absorbing `Fallback` |
| `3` | `layer1_discrepancy_breach` | Hard (Rejection) | Immediate absorbing `Fallback`; verdict `rejected_assumption_violation` |
| `4` | `filter_box_infeasible` | Hard | Immediate absorbing `Fallback` with exact Farkas deficit witness |
| `5` | `dropout_or_staleness_exceeded` | Hard | Immediate absorbing `Fallback` |
| `6` | `stuck_sensor_fault` | Hard | Immediate absorbing `Fallback` |
| `7` | `layer2_betting_alarm` | Hard | Immediate absorbing `Fallback` (`wealth >= 1 / alpha_alarm`) |
| `8` | `layer2_cusum_alarm` | Soft (Configurable) | Comparative warning only (`cusum_triggers_hard_fallback = false`) |
| `9` | `layer2_drift_warning` | Soft | Enters `Degraded` mode with tightened barrier reserve (`+degraded_margin_eta`) |
| `10` | `cbf_filter_intervention` | Soft | Enters `Filtered` mode; returns to `Nominal` only after `dwell_steps_k` clean steps above `hysteresis_margin_eta` |

Formally verified invariants: `infeasibility_or_breach_implies_fallback`, `fallback_is_absorbing_latch` (once `Fallback` is entered, all subsequent steps remain latched in `Fallback` until offline recalibration), `filtered_to_nominal_respects_hysteresis_and_dwell`, and `rta_closed_loop_step_invariant`.

### 2.4 Additive Schemas & Validation Suite (`66` Positive / `261` Negative)

Module 5 adds three Draft 2020-12 JSON schemas—[../schemas/safety_filter_spec.v1.schema.json](../schemas/safety_filter_spec.v1.schema.json) (`safety_filter_spec@1`), [../schemas/runtime_monitor_cert.v1.schema.json](../schemas/runtime_monitor_cert.v1.schema.json) (`runtime_monitor_cert@1`), and [../schemas/fallback_event.v1.schema.json](../schemas/fallback_event.v1.schema.json) (`fallback_event@1`)—leaving all immutable Module 0 `@1` schemas ([../../../docs/m0_baseline.md](../../../docs/m0_baseline.md)) and Module 4 `@1` schemas ([../../m4_protocol_as_proof/README.md](../../m4_protocol_as_proof/README.md)) untouched.

- **Positive Validation (`66 / 66` accepted)**: `23` `safety_filter_spec@1`, `24` `runtime_monitor_cert@1` (`23` case certificates + `1` `degraded-control` exercising `certified_degraded`), `14` `fallback_event@1`, `1` `mechanism_ref@1`, `1` `model_discrepancy_cert@1`, `1` `protocol_spec@1`, `1` `protocol_cert@1`, and `1` `protocol_ag_contract@1`. All five verdicts (`certified_nominal`, `certified_filtered`, `certified_degraded`, `certified_fallback_latched`, `rejected_assumption_violation`) are positively validated.
- **Negative Rejection Suite (`261 / 261` deterministically rejected)**: Implemented in [../src/contracts_m5.py](../src/contracts_m5.py) and logged verbatim in [m5_summary.json](m5_summary.json), covering upstream M0/M4 regression checks (`6` checks), strict `additionalProperties: false`, zero binary floating-point literals, canonical reduced `{"num", "den"}` rationals with `den >= 1`, M1/M4 SHA-256 and foreign-key bindings, per-case unit/timing/CBF/monitor parameter invariants, betting grid weight sums and $\lambda$ bounds, KKT stationarity/primal/dual/complementarity checks, Farkas deficit/$\phi_{\max}$ consistency, fallback event parent/mode/latch/trigger bindings, and run-scoped uniqueness/reference resolution (`duplicate.*`, `unresolved.*`).

---

## 3. Case 5A Empirical & Formal Results (Closed-Loop Exothermic CSTR)

Case 5A anchors on the Henson–Seborg (1997) `ExothermicCSTR` model (`D = 1 min-1`, `c_in = 1 mol/L`, `T_in = 350 K`, `A0 = 7.2e10 min-1`, `Ea/R = 8750 K`, `H = 50000/239 K*L/mol`, `U_cool = 500/239 min-1`, `V = 100 L`, safety barrier `h(T) = 365 - T >= 0`), linked to Module 1's `cstr-single_hold` ([../../m1_uncertainty/reports/target_c_audit.json](../../m1_uncertainty/reports/target_c_audit.json), SHA-256 `4e65a6c6f6fb16fd36c95f779b5e609f5dcb5d397226a153ce3ffe57efb3b163`) and Module 4's `ag-4C-cert-canonical` (`m4_case4c_audit.json`, SHA-256 `93bc9a2687b8db6ba6b5208dc7612064936a749e55fa8120bb20f96f426c8a64`), with source manifest [../data/manifest_5a_cstr.json](../data/manifest_5a_cstr.json) (SHA-256 `6d5474bc31ae12bb734fdfff2946ed1e5e5bea749047fdbda53cdc40f471b896`).

### 3.1 Real Pilot-Plant RTD Noise Cross-Validation (`10.5281/zenodo.22753301`)

To ground the temperature sensor noise bound without fabricating synthetic scales, Case 5A extracts `manipal_cstr_rtd_noise.csv` (`101,890` B, SHA-256 `7033dc1050f5699c39aba535695ebd93810220208e8da11a2043870ecb812602`) from `CSTR_24aug_PRBS_dataset.xlsx` (`CC-BY-4.0`, `297,991` B, SHA-256 `0e42ce8af6e05cdcd3c8a39eb1e0d54c9478a9623475d1bc64408e3c23d3d3bd`):

- **Data Hygiene**: `3,131` valid rows at sampling period `1/2 s` over `[0, 1565] s`, with `222` trailing missing rows filtered and missing engineering units on hot-oil actuator columns (`Hot oil circulation`, `Hot Oil bath(for Feed A and Feed  B )`) explicitly disclosed.
- **Measured Noise Scale**: First-difference RMS over $\sqrt{2}$ yields $\sigma_{T_r} = 0.0311166\ \text{K}$ (exact rational `31117/1000000 K`; sample standard deviation over $\sqrt{2}$ is `0.0307749 K`, `1231/40000 K`).
- **Grounded Sensor Bound**: `sensor_bound = 3/10 K` (`0.3 K`), providing a **`9.641σ`** (`300000/31117`) margin above measured pilot-plant RTD noise. Scope disclosure: this non-exothermic thermal mixing dataset is used strictly to ground RTD measurement noise scale and is never represented as exothermic reaction calorimetry.

### 3.2 Complete 9-Scenario Evaluation Table (`5A-01` .. `5A-07`)

All nine Case 5A scenarios (`7` Regime A transient-hold runs + `2` Regime B stable-equilibrium runs) are Lean-verified (`9/9` contracts `verified`, `10` theorems in `GeneratedFilterCertA`; [m5_case5a_audit.json](m5_case5a_audit.json)):

| Scenario | Regime | Fault / Test Condition | Steps | Verdict | Mode Counts (`N/F/D/FB`) | First Fallback Step & Trigger | Key Rational Evidence (`|r|_max`, Wealth, or Witness) | Lean Theorem (`CertA`) |
| :--- | :---: | :--- | :---: | :--- | :---: | :--- | :--- | :--- |
| **`5A-01`** | A | Nominal hold (`Tc = 290 K`, RTD noise seed `354`) | `5` | `certified_nominal` | `5 / 0 / 0 / 0` | `null` | `|r|_max = 435305923/10000000000 K` (`0.0435 K`), `min_cbf = 202475156801647119/239000000000000000` (`0.847 K/min`), `W_max = 73/100` | `nominalHoldSafe` |
| **`5A-02`** | A | Adversarial nominal `Tc = 370 K` (`k = 0..2`), recovery (`k = 3..4`) | `5` | `certified_filtered` | `1 / 4 / 0 / 0` | `null` | `3` interventions (`u* = 581/2 K` at `k = 0, 1`; `145194962538351647119/500000000000000000 K` at `k = 2`), 2-step dwell recovery at `k = 4` | `adversarialFilterClipSafe` |
| **`5A-03`** | B | Synthetic accelerated `8%` linear $U_{\text{cool}}$ fouling ramp (`0.8 min`, seed `354`) | `40` | `certified_fallback_latched` | `27 / 0 / 2 / 11` | Step `29` (`layer2_betting_alarm`) | `|r|_max = 18123/25000 K` (`0.7249 K < Δ_1^ISS`), warn `k = 27` (`W = 24513141/1000000`), alarm `k = 29` (`W = 843667251/2500000`), `CUSUM` warn `27` / alarm `null` | `regimeBFoulingRampFallback` |
| **`5A-04`** (`FI-5A-1`) | A | `+30%` pre-exponential kinetics shift (`13/10 * A0`) at `k = 1` | `5` | `rejected_assumption_violation` | `2 / 0 / 0 / 3` | Step `2` (`layer1_discrepancy_breach`) | `|r_2| = 2443610989/2500000000 K` (`0.9774 K`) `>= Δ_1(2) = 72779111/100000000 K` (`0.7278 K`); `emergency_shutdown` | `kineticsShiftLayer1Fallback` |
| **`5A-05a`** | A | Telemetry dropout at `k = 2` (`max_consecutive_dropouts = 0`) | `5` | `certified_fallback_latched` | `2 / 0 / 0 / 3` | Step `2` (`dropout_or_staleness_exceeded`) | `max_consecutive_dropouts_observed = 1`; `emergency_shutdown` | `dropoutFaultFallback` |
| **`5A-05b`** | A | Stuck RTD sensor (`3` identical readings at `k = 0..2`) | `5` | `certified_fallback_latched` | `2 / 0 / 0 / 3` | Step `2` (`stuck_sensor_fault`) | `stuck_sensor_faults_count = 1`, `|r|_max = 3046114077/10000000000 K`; `emergency_shutdown` | `stuckSensorFaultFallback` |
| **`5A-05c`** | A | `+1 K` RTD bias step injected at `k = 2` | `5` | `rejected_assumption_violation` | `2 / 0 / 0 / 3` | Step `2` (`layer1_discrepancy_breach`) | `|r_2| = 1 K >= Δ_1(2) = 72779111/100000000 K`; `emergency_shutdown` | `biasFaultFallback` |
| **`5A-06`** (`FI-5A-2`) | A | Actuation delay `delay_max = 1/50 min` (`tau_eff_max = 1/25 min`) | `5` | `certified_fallback_latched` | `0 / 1 / 0 / 4` | Step `1` (`filter_box_infeasible`) | Step `0` feasible; Step `1` Farkas `phi_max = -144750/239`, `b_rob = -723651123904785404779/1195000000000000000`, deficit `413707511358139/5000000000000000` (`0.0827415 K/min`) | `delayFarkasInfeasibleFallback` |
| **`5A-07`** | B | 2-D `(Tc, F_feed)` projection at box corner `(19/20 mol/L, 336 K)` | `1` | `certified_filtered` | `0 / 1 / 0 / 0` | `null` | `u_nom = (340, 120)`, `W = diag(1, 1/25)`, `u* = (1579377253166087611183/5000000000000000000, 80)` (`(315.87545 K, 80 L/min)`) | `twoInputWeightedKktCertified` |

### 3.3 Key Technical Certificates & Disclosures in Case 5A

- **Rational Farkas Infeasibility Certificate (`5A-06` / `FI-5A-2`)**: Under one-step actuation delay (`tau_min = 1/50 min`, `delay_max_min = 1/50 min`, `tau_eff_max_min = 1/25 min`, `d_x_eff = 72759111/100000000 K`, `nominal_residual_loss_tau_eff_max = 44778843/25000000 K/min`), Step `0` remains feasible under the pre-hold input `u_prev = 290 K`, while Step `1` becomes provably infeasible over `[579/2, 581/2] K` with `a = [-500/239]`, `phi_max = -144750/239 K/min`, `b_rob = -723651123904785404779/1195000000000000000 K/min`, and exact positive deficit **`413707511358139/5000000000000000 K/min`** ($\approx 0.0827415\ \text{K/min}$). Tamper test `FI-5A-3` replaces this deficit with `0` in `GeneratedFilterCertA.lean` and is rejected by Lean (`exit 1`).
- **Regime B Quadratic ISS Lyapunov Sylvester Certificate (`CertA.regimeBLyapunovSylvesterCertified`)**: Around equilibrium `(c_a_eq, T_eq) = (877253/1000000 mol/L, 324475443/1000000 K)` at `u_eq = 300 K`, the scaled quadratic form $V(z) = z^\top P z$ with $P = \begin{bmatrix} 1 & 2 \\ 2 & 20 \end{bmatrix}$ (`P_00 = 1 > 0`, `det(P) = 16 > 0`) satisfies strict Sylvester positivity of $Q = -(J^\top P + P J + 2 \lambda P)$ at decay rate $\lambda = 3/5\ \text{min}^{-1}$ across all four Jacobian interval corners `(k ∈ [113723/1000000, 172307/1000000], r ∈ [1706629/1000000, 2684287/1000000])` inside the contraction sub-box `[17/20, 91/100] mol/L x [322, 327] K`. With disturbance gain $\beta = 5$ and total equilibrium offset $\delta_{\text{eq}} = 56003499/100000000\ \text{K/min}$, this yields ellipsoid radius $R = 18667833/4000000$, temperature ultimate bound $d_{\text{iss},T} = 18667833/16000000\ \text{K}$ ($\approx 1.1667\ \text{K}$), concentration bound $d_{\text{iss},c} = 40154508783/1600000000000\ \text{mol/L}$, and time-uniform Layer-1 bound $\Delta_1^{\text{ISS}} = 23467833/16000000\ \text{K}$ ($\approx 1.4667\ \text{K}$).
- **Synthetic Accelerated Ramp & Simulation Disclosures (`5A-03`)**: As documented in `m5_case5a_audit.json["simulation_assumptions"]`, `5A-03` uses a synthetic 40-step (`0.8 min`) accelerated linear `8%` (`2/25`) decay in $U_{\text{cool}}$ with noise seed `354` specifically chosen to exercise the step-27 warning and step-29 alarm transitions; no statistical false-alarm rate is inferred from this trace. The last 10 steps (`k = 30..39`) after latched shutdown are counterfactual continuations excluded from live monitor summaries.
- **2-D Weighted KKT Solution (`5A-07`)**: At the Regime B corner `(19/20 mol/L, 336 K)` (`T < T_in = 350 K`), the two-input Lie derivative is `a = (-500/239, -7/50)` over certified box `[290, 340] K x [80, 120] L/min` with weights `W = diag(1, 1/25)`. Given adversarial `u_nom = (340 K, 120 L/min)` and `b_rob = -1606145253166087611183/2390000000000000000`, the exact weighted KKT optimizer saturates feed flow at its lower certified bound and filters jacket temperature to **`u* = (1579377253166087611183/5000000000000000000 K, 80 L/min)`** ($\approx (315.87545\ \text{K}, 80\ \text{L/min})$), certified with `lambda* = 28828836493305060927263/2500000000000000000000`, `mu_lo = (0, 1801855453135426490841/125000000000000000000000)`, and `mu_hi = (0, 0)`.

---

## 4. Case 5B Empirical & Formal Results (Real 20-h AEM Electrolyzer Drift)

Case 5B replays real 20-hour pure-water-fed anion-exchange-membrane (AEM) electrolyzer chronopotentiometry at `2 A/cm2` and `70 C` from Hou et al. (*Science* 2025, `10.1126/science.adw7100`; Zenodo `10.5281/zenodo.14868077`, `CC-BY-4.0`, tracked slice [../data/raw/case_5b/aem_durability_1min.csv](../data/raw/case_5b/aem_durability_1min.csv), `101,113` B, `1,200` 1-minute rows, SHA-256 `9dfe9346cdb9e61c766f2428029b8c77c1ae0bf0593508f515a87fe74d0409ca`, manifest [../data/manifest_5b_aem.json](../data/manifest_5b_aem.json) SHA-256 `c20b2e99d5bfa0edd13db32ea39ef9faf7dad63ca38cb72e251f1a94e7fb25aa`).

### 4.1 Calibration, Monitor Configuration & Cross-System Reference Caveat

- **Chronological Split**: Baseline voltage `12906977/6000 mV` ($\approx 2151.1628\ \text{mV}$) is calibrated solely on minutes `0..119` of `irox_add_rep1_Ewe_mV`. Evaluation runs over minutes `120..1199` (`1,080` steps per trace, zero-based from minute `120`) across `5` stabilized control traces (`5,400` total steps), `5` degrading traces, and `1` synthetic stuck-sensor fault trace (`FI-5B-2`).
- **Monitor Thresholds**: Layer-1 empirical burn-in bound `220 mV` (`layer1_delta_cert = 180 mV`, `layer1_noise_margin = 40 mV`), betting deadband `115 mV`, $\mu_0 = 1/200$, $\alpha_{\text{warn}} = 1/20$, $\alpha_{\text{alarm}} = 1/100$, grid $\lambda \in \{1/4, 1/2, 1, 2\}$ (uniform weights `1/4`, rounding denominator `1000000`), comparative CUSUM ($\kappa = 115\ \text{mV}$, $h_{\text{warn}} = 2000$, $h_{\text{alarm}} = 8000$, `cusum_triggers_hard_fallback = false`), stuck-sensor window `k = 5` (observed maximum identical run across all 10 real traces is `3`), and fallback action `emergency_current_shutdown`.
- **Cross-System Reference Caveat**: Module 1's `target_b_audit.json` (`10.5281/zenodo.23086317`, 60 C PEM polarization/EIS $\delta^* = 153283660118707/5000000000000\ \text{mV} \approx 30.6567\ \text{mV}$) is logged purely as a cross-system empirical reference scale and is **not** an upstream hard-bound M1 certificate for this 70 C AEM chronopotentiometry dataset.

### 4.2 Complete 11-Trace Evaluation Table (10 Real Traces + `FI-5B-2`)

Recorded constant-load monitoring continues after simulated shutdown to quantify comparative lead times (`null` indicates the threshold was not reached by minute `1199`; [m5_case5b_audit.json](m5_case5b_audit.json)):

| Trace / Scenario | Class | Verdict | Betting Warn / Alarm Step (Min) | Exact Rational Alarm Wealth | CUSUM Alarm Step (Lead) | Layer-1 Breach Step (Lead) | Lean Status & Theorem (`CertB`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `irox_add_rep1` | Stabilized | `certified_nominal` | `null` / `null` | `null` | `null` | `null` | **`verified`** (`stabilizedControlNoAlarm`) |
| `irox_add_rep2` | Stabilized | `certified_nominal` | `null` / `null` | `null` | `null` | `null` | `not_run` |
| `irox_add_rep3` | Stabilized | `certified_nominal` | `null` / `null` | `null` | `null` | `null` | `not_run` |
| `ecooh_add_rep1` | Stabilized | `certified_nominal` | `null` / `null` | `null` | `null` | `null` | `not_run` |
| `ecooh_add_rep2` | Stabilized | `certified_nominal` | `null` / `null` | `null` | `null` | `null` | `not_run` |
| **`irox_deg_rep1`** (`FI-5B-1`) | Degrading | `certified_fallback_latched` | `6` / **`8`** (`128 min`) | **`401219397/4000000`** (`100.305`) | `115` (**`107 min`**) | `223` (**`215 min`**) | **`verified`** (`degradingIroxFallbackLatched`, `degradingIroxBettingAlarmCertified`) |
| `irox_deg_rep2` | Degrading | `certified_fallback_latched` | `442` / **`454`** (`574 min`) | **`418171969/4000000`** (`104.543`) | `860` (**`406 min`**) | `null` | `not_run` |
| `irox_deg_rep3` | Degrading | `certified_fallback_latched` | `95` / **`101`** (`221 min`) | **`225972193/2000000`** (`112.986`) | `248` (**`147 min`**) | `364` (**`263 min`**) | `not_run` |
| `ecooh_deg_rep1` | Degrading | `certified_fallback_latched` | `174` / **`182`** (`302 min`) | **`102962511/1000000`** (`102.963`) | `426` (**`244 min`**) | `null` | `not_run` |
| `ecooh_deg_rep2` | Degrading | `certified_fallback_latched` | `392` / **`401`** (`521 min`) | **`28882151/250000`** (`115.529`) | `681` (**`280 min`**) | `null` | `not_run` |
| **`irox_add_rep2_frozen`** (`FI-5B-2`) | Synthetic freeze | `certified_fallback_latched` | `null` / `null` (Step **`4`**, `124 min`, `stuck_sensor_fault`) | `3907561/4000000` (`0.977`) | `null` | `null` | **`verified`** (`stuckSensorFaultCertified`) |

- **Zero False Alarms on Stabilized Cells**: Across all `5` held-out stabilized traces (**`5,400`** steps), the monitor records **`0`** false warnings, **`0`** false alarms, and **`0`** fallback events.
- **5/5 Degrading Cells Caught First by Layer-2 Betting**: All `5` degrading cells trigger `layer2_betting_alarm` ahead of comparative CUSUM by **`107` to `406 min`** (`irox_deg_rep1`: `107 min` lead over CUSUM and `215 min` lead over Layer-1; `irox_deg_rep3`: `147 min` over CUSUM and `263 min` over Layer-1; the remaining three degrading cells never cross Layer-1 `220 mV` by minute `1199`).
- **Offline Ohmic-Slope Derating Projection (`CertB.deratingFilterProjectionCertified`)**: Because `10.5281/zenodo.14868077` logs only `(time/h, Ewe/V)` at constant `2 A/cm2` without per-step $T(t)$ or in-situ $R_{\text{ohm}}(t)$, current-derating projection is evaluated strictly as an offline steady-state ohmic-slope proxy (`R_ohm = 250 mV/(A/cm2)`, certified current box `[1/2, 2] A/cm2`, ceiling `2650 mV`) on `irox_deg_rep1` at minute `812` (`E_we = 2479 mV`, `margin = 192 mV`, `b_rob = -479`, `u_nom = 2 A/cm2`), projecting **`u* = 479/250 A/cm2`** (`1.916 A/cm2`).
- **Lean Proof Accounting (`3` `verified` / `8` `not_run`)**: `GeneratedFilterCertB.lean` discharges **`5`** public theorems covering the `3` representative contracts (`irox_add_rep1`, `irox_deg_rep1`, `irox_add_rep2_frozen`) plus the standalone betting-alarm (`degradingIroxBettingAlarmCertified`) and offline derating (`deratingFilterProjectionCertified`) witnesses; the remaining `8` empirical replay traces are explicitly marked `lean_status = "not_run"` rather than overstated as kernel-checked. Tamper test `FI-5B-3` increments the step-8 wealth numerator by `1` at denominator `4000000` and is rejected by Lean (`exit 1`).

---

## 5. Case 5C Empirical & Formal Results (Real Distillation Mini-Plant Monitor)

Case 5C evaluates monitor-only multi-channel residual detection on real continuous distillation mini-plant experiments (`operating_point_001`) from RPTU Kaiserslautern-Landau (`10.5281/zenodo.17628963`, `CC-BY-4.0`, companion preprint `10.31224/5631`; manifest [../data/manifest_5c_miniplant.json](../data/manifest_5c_miniplant.json), SHA-256 `c34f9451c5a1af47c0f5b9e57dae83a1eb3711178568b1bab94c5dbb46fd01ab`). All four source files are extracted verbatim with **zero downsampling** at `30 s` sampling:

| Tracked File | Bytes | SHA-256 | Structure / Metadata |
| :--- | :---: | :--- | :--- |
| [../data/raw/case_5c/train_normal_experiment_001.csv](../data/raw/case_5c/train_normal_experiment_001.csv) | `81,068` | `64874c7fe478a390bb98c18c7079231a1a5718195157c72750dbb2a94db85428` | `158` rows × `85` cols (`0` anomalous rows; duplicate `A103/M103` at cols `72/73`) |
| [../data/raw/case_5c/test_anormal_experiment_001.csv](../data/raw/case_5c/test_anormal_experiment_001.csv) | `112,143` | `ca3564176319f2096aa40377709bb913524460dfad57deb35013ec83fbc1a37a` | `216` rows × `87` cols (`89` anomalous rows in `[68, 148]` and `[205, 212]`; extra `A203`, `M203`) |
| [../data/raw/case_5c/train_normal_experiment_001.yaml](../data/raw/case_5c/train_normal_experiment_001.yaml) | `225` | `b8f34472d9167d5c354048cf42afc364d3393e5c78eda0f61f55e0d136509a6e` | Nominal `960 mbar` C1/C2 head pressure, `21/5 kg/h` (`4.2 kg/h`) C1 feed |
| [../data/raw/case_5c/test_anormal_experiment_001.yaml](../data/raw/case_5c/test_anormal_experiment_001.yaml) | `3,762` | `95fdce1d09afb1030db7031cb739bd86e3889e662b67b80b11c480497102e583` | Anomaly windows `[16:05:00, 16:46:00]`, `[17:14:00, 17:18:00]`; recovery: `Reduce feed flow rate` |

### 5.1 60/40 Chronological Holdout, 4-Bank Residual Architecture & Measured Results

Using a strict chronological 60/40 split of `train_normal_experiment_001.csv`, rows `0..94` (`95` rows) calibrate four dimensionless normalized residual banks (`|raw| / sigma_cal`): `heater_tracking` (`sigma_cal = 4/5 C`), `column_thermal_parity` (`|(T212 - T210) - 781/100|`, `sigma_cal = 5 C`), `mass_balance_parity` (`|120 * (A103[k] - A103[k-1]) - M103[k]|`, `sigma_cal = 250 kg/h`), and `pressure_margin` (`|PIC101 - 960|`, `sigma_cal = 1/2 mbar`, hard ceiling `1050 mbar`). The monitor uses dimensionless Layer-1 bound `6` (`layer1_delta_cert = 5`, `layer1_noise_margin = 1`), betting deadband `4`, $\mu_0 = 1/100$, $\alpha_{\text{warn}} = 1/20$, $\alpha_{\text{alarm}} = 1/100$, grid $\lambda \in \{1/2, 1, 2, 4\}$, comparative CUSUM ($\kappa = 4$, $h_{\text{warn}} = 150$, $h_{\text{alarm}} = 250$), and stuck-sensor window `k = 4` with temperature peer-motion gating (`2/25 C`) and active flow gating (`M203` present and nonzero).

| Scenario | Provenance | Steps | Verdict | Mode Counts (`N/F/D/FB`) | First Fallback Step / Time / Trigger | `heater_tracking` max | `column_thermal_parity` max | `mass_balance_parity` max | `pressure_margin` max | Lean Theorem (`CertC`) |
| :--- | :--- | :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **`5C-heldout`** | Real normal (`rows 95..157`) | `63` | `certified_nominal` | `63 / 0 / 0 / 0` | `null` (**`0` false fallbacks**) | `50003/400000` (`0.125`) | `1/50` (`0.020`) | `11883/3125` (`3.803`) | `1659851/500000` (`3.320`) | `heldoutNormalNoFallback` |
| **`FI-5C-1`** | Real anomalous (`rows 0..215`) | `216` | `rejected_assumption_violation` | `103 / 0 / 0 / 113` | Row **`103`** (`16:23:30`, `layer1_discrepancy_breach`) | `1949997/400000` (`4.875`) | `587/125` (`4.696`) | **`35964810871/250000000`** (`143.859`) | `174469/50000` (`3.489`) | `anormalRunLayer1BreachCertified`, `anormalRunFallbackLatched` |
| **`FI-5C-2`** | Synthetic dropout (`rows 105..106`) | `63` | `certified_fallback_latched` | `10 / 0 / 0 / 53` | Step **`10`** (`18:13:00`, `dropout_or_staleness_exceeded`) | `50003/400000` (`0.125`) | `1/50` (`0.020`) | `11883/3125` (`3.803`) | `1659851/500000` (`3.320`) | `syntheticMultiSensorFaultCertified` |

- **Real Anomaly Detection (`FI-5C-1`)**: At CSV row `103` (`16:23:30`, `103/2 min`), `mass_balance_parity` reaches `17982153339/125000000` ($\approx 143.857 > 6$), triggering immediate `layer1_discrepancy_breach` and latching `emergency_feed_reduction_shutdown` (`4` Layer-1 breaches total; comparative CUSUM alarms at step `104`; Layer-2 betting warns at step `139` and alarms at step `162`; `1` stuck-sensor event observed later in the run). Detection occurs **`1,050 s` (`17.5 min`)** after the first CSV anomaly label (row `68`) and **`1,110 s` (`18.5 min`)** after the YAML anomaly window start (`16:05:00`).
- **Synthetic Dropout Fault (`FI-5C-2`)**: Injecting `2` consecutive missing telemetry frames at CSV rows `105..106` (step `10` of the 63-row held-out replay, `18:13:00`, `max_age_observed_min = 1 min`) triggers `dropout_or_staleness_exceeded` and latches `emergency_feed_reduction_shutdown`.
- **Lean Proofs (`4` `CertC` Theorems, `3/3` Verified)**: `GeneratedFilterCertC.lean` proves all `4` theorems (`heldoutNormalNoFallback`, `anormalRunLayer1BreachCertified`, `anormalRunFallbackLatched`, `syntheticMultiSensorFaultCertified`). Tamper test `FI-5C-3` raises the Layer-1 threshold to `144` in `GeneratedFilterCertC.lean` and is rejected by Lean (`exit 1`).

---

## 6. Observability & Fault Non-Identifiability Analysis

A central engineering finding of this prototype is that **detection does not imply fault isolation**: under the telemetry available in each benchmark, distinct physical failure modes produce indistinguishable single-channel or aggregate residual signatures. The table below synthesizes the physical non-identifiability boundaries across Cases 5A–5C and the minimal additional instrumentation required to restore identifiability:

| Case | Current Monitored Telemetry | Physically Indistinguishable Fault Classes | Practical Consequence Under Module 5 | Minimal Additional Instrumentation to Restore Identifiability |
| :--- | :--- | :--- | :--- | :--- |
| **Case 5A (Exothermic CSTR)** | Single reactor RTD temperature $T_r(t)$ | Positive RTD bias step (`5A-05c`), unmodeled exothermic kinetics shift (`5A-04`), and gradual jacket heat-transfer fouling $U_{\text{cool}}(t)$ (`5A-03`) all manifest solely as positive temperature residuals $T_r - \hat{T}_r > 0$. | Safe fallback (`emergency_shutdown`) is still guaranteed by Layer-1/Layer-2, but the supervisor cannot distinguish sensor bias from thermal runaway or jacket fouling online. | **Jacket heat-duty calorimetry** (jacket inlet/outlet $\Delta T_j$ and coolant flow meter) to separate $U_{\text{cool}}$ loss from reaction heat, plus an **inline $c_A$ concentration sensor** (e.g., FTIR/Raman) to separate kinetics shift from RTD bias. |
| **Case 5B (AEM Electrolyzer)** | Constant-current (`2 A/cm2`) cell voltage $E_{\text{we}}(t)$ only | Ohmic resistance growth $R_{\text{ohm}}(t)$, catalyst/kinetic overpotential degradation, membrane thinning or gas crossover, and unmeasured cell temperature drift $T(t)$ all project onto scalar voltage rise $\Delta E_{\text{we}}(t)$. | Early drift detection (`107–406 min` ahead of CUSUM) latches `emergency_current_shutdown`, but online current derating cannot be closed-loop certified without knowing $R_{\text{ohm}}(t)$ and $T(t)$. | **Online EIS / high-frequency resistance (HFR)** for $R_{\text{ohm}}(t)$, **in-situ cell temperature $T(t)$**, and an **anode-exhaust $\text{H}_2$-in-$\text{O}_2$ crossover sensor** to detect membrane breach before safety limits. |
| **Case 5C (Distillation Mini-Plant)** | 4 C1-anchored parity banks (`TH101/201`, `T210/T212`, `A103/M103`, `PIC101`); `A203`/`M203` absent in `train_normal` | Early column-C2 / side-stream disturbances and incipient separation drift prior to C1 mass-balance excursion are unobservable in `train_normal`-calibrated banks, producing a `17.5 min` (CSV) / `18.5 min` (YAML) detection lag in `FI-5C-1`. | Zero false fallbacks on the `63`-row holdout and deterministic `layer1_discrepancy_breach` once C1 mass balance diverges at row `103`, but no early warning during rows `68..102`. | **Continuous `A203` / `M203` holdup and flow sensors** logged consistently across both normal calibration and operating runs, enabling a dedicated C2 mass-balance parity bank alongside C1. |

---

## 7. Lean 4.36.0 Proof, Axiom Audit, Differential Check & AC4 Summary

### 7.1 Lean 4 `v4.36.0` Module & Axiom Audit (`36 / 36` Standard Axioms Only)

All four Lean targets build cleanly (`exit 0`; [../lean/lakefile.toml](../lean/lakefile.toml)) with `0` forbidden tokens (`sorry`, `sorryAx`, `axiom`, `native_decide`, `Lean.ofReduceBool`) and exact axiom dependence `[propext, Classical.choice, Quot.sound]` across all **`36`** public theorems ([m5_lean_axioms_audit.txt](m5_lean_axioms_audit.txt)):

| Lean Module | Source File | Public Theorems | Axioms (`#print axioms`) | Forbidden Tokens |
| :--- | :--- | :---: | :--- | :---: |
| `SafetyFilterFoundations` | [../lean/SafetyFilterFoundations.lean](../lean/SafetyFilterFoundations.lean) | `17` | `[propext, Classical.choice, Quot.sound]` (`17/17`) | `0` |
| `GeneratedFilterCertA` | [../lean/GeneratedFilterCertA.lean](../lean/GeneratedFilterCertA.lean) | `10` | `[propext, Classical.choice, Quot.sound]` (`10/10`) | `0` |
| `GeneratedFilterCertB` | [../lean/GeneratedFilterCertB.lean](../lean/GeneratedFilterCertB.lean) | `5` | `[propext, Classical.choice, Quot.sound]` (`5/5`) | `0` |
| `GeneratedFilterCertC` | [../lean/GeneratedFilterCertC.lean](../lean/GeneratedFilterCertC.lean) | `4` | `[propext, Classical.choice, Quot.sound]` (`4/4`) | `0` |
| **Total** | [m5_lean_axioms_audit.txt](m5_lean_axioms_audit.txt) | **`36`** (`15` distinct cert theorems) | **`36/36` standard axioms only** | **`0`** |

The `17` foundation theorems in `SafetyFilterFoundations` cover box-saturated filtering (`satHalfSpace1D_sound`, `satHalfSpace_infeasible_iff`, `boxQP_kkt_optimality_sound`), ISSf and sampled-data delay invariance (`issf_inflated_set_invariance`, `zoh_delay_mr_cbf_step_sound`, `zoh_delay_mr_cbf_multi_step_sound`, `single_step_tube_and_barrier_sound`, `iss_lyapunov_ultimate_bound_sound`), dual-layer residual monitoring (`layer1_discrepancy_breach_refutes_model`, `ville_maximal_ineq_v436`, `floored_supermartingale_step`, `ratBettingWealth_supermartingale_and_typeI`, `ratBetting_and_cusum_trace_replay_sound`), and RTA Simplex invariants (`infeasibility_or_breach_implies_fallback`, `fallback_is_absorbing_latch`, `filtered_to_nominal_respects_hysteresis_and_dwell`, `rta_closed_loop_step_invariant`).

### 7.2 Python-vs-Lean Differential Kernel Verification (`16 / 16` Matched)

[../scripts/reproduce.py](../scripts/reproduce.py) executes `16` differential test cases comparing Python's exact-rational implementation against Lean 4's executable definitions in `SafetyFilterFoundations` ([m5_summary.json](m5_summary.json)):

| # | Differential Case | Subsystem | Exact Matched Python ↔ Lean Output |
| :---: | :--- | :--- | :--- |
| `1` | `feasible` | 1-D Box CBF | `u* = 2` |
| `2` | `clamped` | 1-D Box CBF | `u* = 3` |
| `3` | `negative_face` | 1-D Box CBF | `u* = 3/2` |
| `4` | `farkas` | 1-D Box CBF | `filter_box_infeasible` |
| `5` | `weighted_optimal` | 2-D Weighted KKT | `true` |
| `6` | `weighted_nonoptimal` | 2-D Weighted KKT | `false` |
| `7` | `quiet` | Betting + CUSUM | `wealth = [3/5, 1/2]`, `cusum = [0, 0]`, `alarm_steps = [null, null]` |
| `8` | `betting_floor` | Betting + CUSUM | `wealth = [8/5, 13/5]`, `cusum = [3, 6]`, `alarm_steps = [1, 1]` |
| `9` | `cusum` | Betting + CUSUM | `wealth = [27/20, 37/20]`, `cusum = [2, 4]`, `alarm_steps = [null, 1]` |
| `10` | `intervention` | RTA Automaton | `mode = Filtered`, `dwell = 0`, `primary = cbf_filter_intervention` |
| `11` | `below_hysteresis` | RTA Automaton | `mode = Filtered`, `dwell = 0`, `primary = null` |
| `12` | `dwell_pending` | RTA Automaton | `mode = Filtered`, `dwell = 1`, `primary = null` |
| `13` | `dwell_recovery` | RTA Automaton | `mode = Nominal`, `dwell = 2`, `primary = null` |
| `14` | `degraded_warning` | RTA Automaton | `mode = Degraded`, `dwell = 0`, `primary = layer2_drift_warning` |
| `15` | `degraded_infeasible` | RTA Automaton | `mode = Fallback`, `dwell = 0`, `primary = filter_box_infeasible` |
| `16` | `absorbing_latch` | RTA Automaton | `mode = Fallback`, `dwell = 0`, `primary = null` |

### 7.3 Authoritative AC4 Fault-Injection & Lean Tamper Summary (`9 / 9` Passed)

Grounded verbatim in [m5_fault_injection.json](m5_fault_injection.json) (`4` synthetic fault injections, `2` real-data detections, `3` Lean kernel tamper checks):

| Fault ID | Case | Category | Scenario / Tamper Mutation | Step | Verdict & Primary Trigger / Exit Code | Status |
| :--- | :---: | :--- | :--- | :---: | :--- | :---: |
| **`FI-5A-1`** | 5A | `synthetic_fault_injection` | `5A-04`: `+30%` kinetics shift (`13/10 * A0`) at `k = 1` | `2` | `rejected_assumption_violation` / `layer1_discrepancy_breach` | **Passed** |
| **`FI-5A-2`** | 5A | `synthetic_fault_injection` | `5A-06`: `1/50 min` actuation delay (`deficit = 413707511358139/5000000000000000`) | `1` | `certified_fallback_latched` / `filter_box_infeasible` | **Passed** |
| **`FI-5A-3`** | 5A | `lean_kernel_tamper` | Replace positive `5A-06` Farkas deficit with `0` in `GeneratedFilterCertA.lean` | — | `lean_kernel_rejection` (`exit 1`) | **Passed** |
| **`FI-5B-1`** | 5B | `real_data_detection` | `irox_deg_rep1`: real AEM degradation (`W = 401219397/4000000`, `107 min` lead to CUSUM, `215 min` to Layer-1) | `8` (`128 min`) | `certified_fallback_latched` / `layer2_betting_alarm` | **Passed** |
| **`FI-5B-2`** | 5B | `synthetic_fault_injection` | `irox_add_rep2_frozen`: `5` identical samples (`120..124 min`, `54628/25 mV`) | `4` (`124 min`) | `certified_fallback_latched` / `stuck_sensor_fault` | **Passed** |
| **`FI-5B-3`** | 5B | `lean_kernel_tamper` | Increment step-8 wealth numerator by `1` at denominator `4000000` in `GeneratedFilterCertB.lean` | — | `lean_kernel_rejection` (`exit 1`) | **Passed** |
| **`FI-5C-1`** | 5C | `real_data_detection` | `test_anormal_experiment_001.csv` row `103` (`16:23:30`, `mass_balance_parity = 17982153339/125000000 > 6`) | `103` | `rejected_assumption_violation` / `layer1_discrepancy_breach` | **Passed** |
| **`FI-5C-2`** | 5C | `synthetic_fault_injection` | `2` consecutive telemetry dropouts on held-out normal rows `105..106` (`18:13:00`) | `10` | `certified_fallback_latched` / `dropout_or_staleness_exceeded` | **Passed** |
| **`FI-5C-3`** | 5C | `lean_kernel_tamper` | Raise Layer-1 threshold to `144` in `GeneratedFilterCertC.lean` | — | `lean_kernel_rejection` (`exit 1`) | **Passed** |

---

## 8. Repository Hygiene, Determinism & Complete Verified Bibliography

### 8.1 Repository Hygiene & Determinism Audit ([m5_summary.json](m5_summary.json))

- **Hygiene Counters**: `cjk = 0`, `local_paths = 0`, `logs = 0`, `outputs = 0`, `tests = 0` across `39` scanned module files.
- **Tracked Data Slice Cap (`<= 300,000` B)**: All `6` tracked raw data files remain strictly below the cap, with `max_slice_bytes = 112,143` B (`test_anormal_experiment_001.csv`; followed by `manipal_cstr_rtd_noise.csv` `101,890` B, `aem_durability_1min.csv` `101,113` B, `train_normal_experiment_001.csv` `81,068` B, `test_anormal_experiment_001.yaml` `3,762` B, `train_normal_experiment_001.yaml` `225` B).
- **Lake Lockfile & Determinism**: [../lean/lake-manifest.json](../lean/lake-manifest.json) pins `9` upstream git packages and `3` relative local path packages with zero local absolute paths. Repeated executions of `uv run python scripts/reproduce.py` produce byte-identical audit JSON, Lean certificate, and axiom report outputs.

### 8.2 Complete Verified Bibliography (`25 / 25` Resolved Entries)

All **`25 / 25`** literature, dataset, repository, and textbook identifiers recorded in [../data/bib_resolution.json](../data/bib_resolution.json) resolved with `HTTP 200` (`16` Crossref DOIs, `2` arXiv IDs, `4` Zenodo records, `2` GitHub repositories, `1` ISBN; `0` unresolved):

#### Crossref DOIs (`16 / 16`)

| # | DOI | First Author | Year | Venue / Type | Resolved Title |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 1 | `10.1109/TAC.2016.2638961` | Ames | 2017 | *IEEE Transactions on Automatic Control* | Control Barrier Function Based Quadratic Programs for Safety Critical Systems |
| 2 | `10.23919/ECC.2019.8796030` | Ames | 2019 | *2019 18th European Control Conference (ECC)* | Control Barrier Functions: Theory and Applications |
| 3 | `10.1109/LCSYS.2018.2853698` | Kolathaya | 2019 | *IEEE Control Systems Letters* | Input-to-State Safety With Control Barrier Functions |
| 4 | `10.1109/TAC.2021.3105491` | Xiao | 2022 | *IEEE Transactions on Automatic Control* | High-Order Control Barrier Functions |
| 5 | `10.1109/LCSYS.2021.3076127` | Breeden | 2022 | *IEEE Control Systems Letters* | Control Barrier Functions in Sampled-Data Systems |
| 6 | `10.1016/j.automatica.2023.111109` | Breeden | 2023 | *Automatica* | Robust Control Barrier Functions under high relative degree and input constraints for satellite trajectories |
| 7 | `10.1109/MS.2001.936213` | Lui Sha | 2001 | *IEEE Software* | Using simplicity to control complexity |
| 8 | `10.1007/s10703-016-0241-z` | Mitsch | 2016 | *Formal Methods in System Design* | ModelPlex: verified runtime validation of verified cyber-physical system models |
| 9 | `10.1109/MCS.2023.3234380` | Hobbs | 2023 | *IEEE Control Systems* | Runtime Assurance for Safety-Critical Systems: An Introduction to Safety Filtering Approaches for Complex Control Systems |
| 10 | `10.1093/biomet/41.1-2.100` | Page | 1954 | *Biometrika* | CONTINUOUS INSPECTION SCHEMES |
| 11 | `10.1214/aoms/1177693055` | Lorden | 1971 | *The Annals of Mathematical Statistics* | Procedures for Reacting to a Change in Distribution |
| 12 | `10.1214/20-AOS1991` | Howard | 2021 | *The Annals of Statistics* | Time-uniform, nonparametric, nonasymptotic confidence sequences |
| 13 | `10.1093/jrsssb/qkad009` | Waudby-Smith | 2024 | *JRSS Series B: Statistical Methodology* | Estimating means of bounded random variables by betting |
| 14 | `10.1016/0009-2509(74)80089-8` | Uppal | 1974 | *Chemical Engineering Science* | On the dynamic behavior of continuous stirred tank reactors |
| 15 | `10.1126/science.adw7100` | Hou | 2025 | *Science* | Durable, pure water-fed, anion-exchange membrane electrolyzers through interphase engineering |
| 16 | `10.31224/5631` | Muraleedharan | 2025 | posted-content | Experimental time series data with and without anomalies from a continuous distillation mini-plant for development of machine learning anomaly detection methods |

#### arXiv Identifiers (`2 / 2`)

| # | arXiv ID | Authors | Published | Resolved Title |
| :---: | :--- | :--- | :---: | :--- |
| 17 | `2103.03677` | Joseph Breeden, Kunal Garg, Dimitra Panagou | 2021-03-05 | Control Barrier Functions in Sampled-Data Systems |
| 18 | `2107.04094` | Joseph Breeden, Dimitra Panagou | 2021-07-08 | Robust Control Barrier Functions under High Relative Degree and Input Constraints for Satellite Trajectories |

#### Zenodo Dataset Records (`4 / 4`)

| # | Zenodo DOI | Creators | Published | License | Resolved Title |
| :---: | :--- | :--- | :---: | :---: | :--- |
| 19 | `10.5281/zenodo.22753301` | Indiran, Thirunavukkarasu | 2026-09-14 | `cc-by-4.0` | CSTR Open Loop Dataset for a Multilevel PRBS |
| 20 | `10.5281/zenodo.14868077` | Hou, Shujin et al. | 2025-07 | `cc-by-4.0` | Dataset of "Durable, pure-water-fed, anion-exchange-membrane electrolyzers through interphase engineering" |
| 21 | `10.5281/zenodo.23086317` | Chen, Zhiwen | 2026-10-01 | `cc-by-4.0` | 1D PEM Water Electrolyzer Model with Joint Voltage and Area-Specific Resistance Calibration |
| 22 | `10.5281/zenodo.17628963` | Muraleedharan, Aparna et al. | 2025-11-17 | `cc-by-4.0` | Time series data from a continuous distillation plant with and without anomalies for developing machine learning anomaly detection methods |

#### GitHub Repositories & ISBN (`3 / 3`)

| # | Identifier | Type | License / Publisher | Resolved Title / Description |
| :---: | :--- | :--- | :--- | :--- |
| 23 | `Robby955/FormalSLT` | GitHub | `MIT` | Machine-checked statistical learning theory in Lean 4: empirical-Bernstein and time-uniform PAC-Bayes, Markov risk, Rademacher/VC, and Dudley chaining. |
| 24 | `FormalControl/FormalControl` | GitHub | `Apache-2.0` | FormalControl & ControlPaperLib: Machine-checked formalization of control theory, compositional stability, and cyber-physical safety in Lean 4. |
| 25 | `978-0-13-625179-8` | ISBN | Prentice Hall PTR (1997) | Nonlinear process control |
