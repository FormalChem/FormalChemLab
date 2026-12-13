# Module 5 Research Plan: Online Safety Filters & Residual Monitoring for Automated Labs

> **Status**: Planned research and prototype design (grounded in [docs/m0_baseline.md](m0_baseline.md), [docs/m1_uncertainty_plan.md](m1_uncertainty_plan.md), [docs/m2_falsification_oed_plan.md](m2_falsification_oed_plan.md), [docs/m3_physics_guardrails_plan.md](m3_physics_guardrails_plan.md), [docs/m4_protocol_as_proof_plan.md](m4_protocol_as_proof_plan.md), and the verified Module 1–4 implementations under [modules/m1_uncertainty/README.md](../modules/m1_uncertainty/README.md), [modules/m2_falsification_oed/README.md](../modules/m2_falsification_oed/README.md), [modules/m3_physics_guardrails/README.md](../modules/m3_physics_guardrails/README.md), and [modules/m4_protocol_as_proof/README.md](../modules/m4_protocol_as_proof/README.md)).  
> **Governance**: Governed by [AI-POLICY.md](../AI-POLICY.md), [ROADMAP.md](../ROADMAP.md), and the [Apache-2.0 License](../LICENSE).  
> **Scope Boundary**: This plan defines the literature positioning, upstream `FormalControl` interface audit and five closed gaps, three-pillar mathematical architecture (verified box-saturated delay- and Measurement-Robust Control Barrier Function (MR-CBF) zero-order-hold safety filter, dual-layer online residual monitor with exact-rational betting supermartingale and CUSUM detectors, and 4-mode RTA Simplex/ModelPlex fallback automaton), three additive Draft 2020-12 JSON schemas, Lean 4 `v4.36.0` kernel verification architecture, three-case benchmark prototype suite (Cases 5A–5C), directory layout, six measurable acceptance criteria (AC1–AC6), open unknowns ledger, and verified bibliography for Module 5 (`modules/m5_online_safety_filters/`). Module 5 does **not** modify any sibling repository (`FormalControl/FormalControl`; note that `FormalChem/FormalChem` is not mounted locally in this workspace, so Module 5 pins only verified local contracts from Modules 1–4 and `FormalControl@31578b89` while preserving clean optional `mechanism_ref@1` hooks for future `FormalChem` bridges), does **not** alter the six immutable Module 0 `@1` schemas in [docs/m0_baseline.md](m0_baseline.md) Section 4.2, does **not** alter Module 3's two `@1` schemas (`guardrail_spec@1`, `guardrail_cert@1`), and does **not** alter Module 4's three `@1` schemas (`protocol_spec@1`, `protocol_cert@1`, `protocol_ag_contract@1`).

---

## Status Ledger: Verified Foundations vs. Planned Module 5 Components

In accordance with [AI-POLICY.md](../AI-POLICY.md), the ledger below strictly separates verified upstream and Module 1–4 artifacts from audited upstream gaps and planned Module 5 deliverables.

| Component | Repository / Path | Current Status |
| :--- | :--- | :--- |
| Six immutable Draft 2020-12 `@1` JSON Schemas (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) | `FormalChemLab`: [docs/m0_baseline.md](m0_baseline.md) Section 4.2 | **Existing / Immutable** (never mutated by Module 5) |
| Exact rational interval arithmetic, Gronwall trajectory tubes, robust-CBF budget lemmas (`RatInterval`, `gronwall_budget_pos_upper`, `robust_cbf_budget_nonneg`, `linear_discrepancy_falsification`), Target B 60 °C PEM discrepancy scale ($\delta^* = 153283660118707/5000000000000000\ \text{V} \approx 30.6567\ \text{mV}$ across `10.5281/zenodo.23086317` + AEM 20-h `bot_eot_drift` in `10.5281/zenodo.14868077`), and Target C Henson–Seborg `ExothermicCSTR` local certified hold (`cstr-single_hold`, `target_c_audit.json` SHA-256 `4e65a6c6f6fb16fd36c95f779b5e609f5dcb5d397226a153ce3ffe57efb3b163`: $\delta = 127180493/100000000 \approx 1.2718\ \text{K/min}$, $d_X = 11946171/20000000 \approx 0.5973\ \text{K}$, slack $891398760861647119/239000000000000000 \approx +3.7297\ \text{K/min}$, held margin $373394513051647119/239000000000000000 \approx +1.5623\ \text{K/min}$; global `"cstr-full"` rejected with slack $-6560747382673914731/74687500000000000 \approx -87.8426\ \text{K/min}$) | `FormalChemLab`: `modules/m1_uncertainty/lean/CertFoundations.lean`, `modules/m1_uncertainty/reports/target_b_audit.json`, `modules/m1_uncertainty/reports/target_c_audit.json`, `modules/m1_uncertainty/data/manifest_{b,c}.json` | **Existing / Verified** (Module 1; zero `sorry`, zero `native_decide`, standard axioms only) |
| Verified rational branch-and-bound falsification and Class I stoichiometry guardrails (`guardrail_spec@1`, `guardrail_cert@1`) | `FormalChemLab`: `modules/m2_falsification_oed/`, `modules/m3_physics_guardrails/` | **Existing / Verified / Immutable** (never mutated by Module 5) |
| Compile-time chemical SOP compiler (`ProtocolFoundations.lean`: `RatBox2`, `boxContains_sound`, `ag_handoff_margin_sound`), three immutable schemas (`protocol_spec@1`, `protocol_cert@1`, `protocol_ag_contract@1`), and Case 4C canonical A–G handoff (`ag-4C-cert-canonical`, `4C-cert-canonical`, `59` audited Lean theorems, `9/9` AC4 fault injections, `12/12` adversarial LLM rejections) | `FormalChemLab`: `modules/m4_protocol_as_proof/lean/ProtocolFoundations.lean`, `modules/m4_protocol_as_proof/schemas/protocol_ag_contract.v1.schema.json`, `modules/m4_protocol_as_proof/reports/m4_case4c_audit.json` | **Existing / Verified / Immutable** (Module 4; hands off runtime sensor, actuator, delay, dropout, multi-hold saturation, and residual monitoring obligations to Module 5) |
| `FormalControl` safety, digital-implementation, stochastic barrier, and CSTR benchmark theorems (8 audited Lean files at `HEAD = 31578b895c2adef39962ae1d083af10fedde10d7`, `Apache-2.0`, Lean `v4.36.0`, `0` `sorry`, `0` custom `axiom`; full SHA-256 table in Section 1.2) | `FormalControl/FormalControl` (read-only sibling anchor) | **Existing / Verified** (upstream, read-only; five audited interface gaps closed by Module 5) |
| `FormalChem/FormalChem` formal chemical kinetics/electrochemistry library | Not mounted locally in this workspace | **Unmounted Upstream** (Module 5 pins only local M1–M4 contracts and `FormalControl@31578b89`, retaining optional `mechanism_ref@1` foreign-key hooks) |
| Single-face 1-D (`satHalfSpace1D_sound`) & weighted $m$-D KKT/Farkas ZOH MR-CBF safety filter with single-step tube/barrier certification (`single_step_tube_and_barrier_sound`) and multi-step delay chaining across Case 5A Regime A (M1/M4 transient hold) and Regime B (stable equilibrium), ISSf inflated-set invariance bound to `Degraded` transient clearance ($0 \le \delta_{\text{excess},\max} \le \eta_{\text{deg}}$), dual-layer online residual monitor (pure open-loop time-indexed Gronwall / time-uniform ISS / empirical-baseline Layer-1 breach + Layer-2 step-wise floored exact-rational betting supermartingale & CUSUM + dropout/stuck-sensor watchdogs), 4-mode RTA Simplex/ModelPlex automaton with tightened `Degraded` mode, absorbing latch & hysteresis/dwell, three additive schemas (`safety_filter_spec@1`, `runtime_monitor_cert@1`, `fallback_event@1`), `SafetyFilterFoundations.lean` (17 core theorems) + `GeneratedFilterCert{A,B,C}.lean`, Cases 5A–5C, tracked audits (`reports/`), `NOTICE`, and `FIDELITY_REVIEW.md` | `FormalChemLab`: `modules/m5_online_safety_filters/` | **Planned** (Module 5 deliverable) |

---

## 1. Literature Context, Upstream `FormalControl` Audit & Core Contribution

### 1.1 Control Barrier Functions, ISSf, Runtime Assurance & Sequential Monitoring Context

Module 4 (`Protocol-as-Proof`) guarantees that a chemical SOP obeys macroscopic conservation, compatibility, headspace pressure, Stoessel thermal criticality, and static single-hold CBF handoff budgets *before actuation*. Once a chemical reactor, electrolyzer, or automated distillation mini-plant enters closed-loop execution, however, physical reality can diverge from compile-time assumptions through adversarial or errant nominal policies (e.g., LLM/RL controllers), actuator saturation and time delays, packet dropouts, sensor drift or freeze faults, jacket fouling, catalyst deactivation, or unmodeled exothermic kinetics. Module 5 closes this runtime verification gap by unifying four lines of formally grounded control and statistical monitoring research:

1. **Control Barrier Functions (CBFs), Sampled-Data & Input-Constrained Filtering**: Ames et al. (*IEEE TAC* 2017, `10.1109/TAC.2016.2638961`; ECC 2019, `10.23919/ECC.2019.8796030`) established CBF-QP minimal-norm safety filtering for control-affine systems, extended to high-relative-degree constraints via High-Order CBFs (Xiao & Belta, *IEEE TAC* 2022, `10.1109/TAC.2021.3105491`) and to sampled-data zero-order-hold (ZOH) and input-constrained regimes via explicit inter-sample margin tightening (Breeden, Garg & Panagou, *IEEE L-CSS* 2022, `10.1109/LCSYS.2021.3076127`; Breeden & Panagou, *Automatica* 2023, `10.1016/j.automatica.2023.111109`). Crucially, unconstrained half-space projection ignores actuator box saturation $[u_{\min}, u_{\max}]$, which can render the safe control set empty unless feasibility is monitored with a certified Farkas infeasibility witness.
2. **Input-to-State Safety (ISSf) under Model Discrepancy**: Kolathaya & Ames (*IEEE L-CSS* 2019, `10.1109/LCSYS.2018.2853698`) characterized ISSf forward invariance of an inflated safe set $\{x \mid h(x) \ge -\delta_{\text{excess}}/\gamma\}$ when bounded additive disturbances or model mismatch perturb the barrier derivative. Coupling ISSf with Module 1's explicit vector-field discrepancy $\delta$ (`model_discrepancy_cert@1`) yields quantitative degradation bounds rather than silent failure.
3. **Runtime Assurance (RTA), Simplex & ModelPlex Supervisory Fallback**: The Simplex architecture (Sha, *IEEE Software* 2001, `10.1109/MS.2001.936213`), ModelPlex runtime model-assumption validation (Mitsch & Platzer, *FMSD* 2016, `10.1007/s10703-016-0241-z`), and modern RTA safety-filtering taxonomies (Hobbs et al., *IEEE Control Systems Magazine* 2023, `10.1109/MCS.2023.3234380`) establish the principle that an untrusted high-performance controller must be wrapped by a verified safety filter plus a supervisory fallback switch that latches a verified safe mode whenever runtime observations refute the plant model assumptions or render the safety filter infeasible.
4. **Anytime-Valid Sequential Drift Detection & Classical Change-Point Monitoring**: Instantaneous threshold checks catch abrupt $\delta$-breaches in one step but miss subtle, persistent sub-$\delta$ drift (such as gradual cooling-jacket fouling or electrochemical membrane/catalyst degradation). Classical CUSUM (Page, *Biometrika* 1954, `10.1093/biomet/41.1-2.100`; Lorden, *Ann. Math. Stat.* 1971, `10.1214/aoms/1177693055`) provides minimax-optimal sequential change detection, while modern game-theoretic betting supermartingales / e-processes and time-uniform confidence sequences (Howard, Ramdas, McAuliffe & Sekhon, *Ann. Stat.* 2021, `10.1214/20-AOS1991`; Waudby-Smith & Ramdas, *JRSS-B* 2024, `10.1093/jrsssb/qkad009`) provide nonasymptotic, distribution-free, anytime-valid Type-I false-alarm guarantees via Ville's maximal inequality—using **pure rational multiplication and addition** with zero transcendental `exp`/`log` evaluation during exact-rational Lean 4 replay.

### 1.2 Live Static Audit of Upstream `FormalControl` (`HEAD = 31578b89`) & Five Closed Gaps

The table below is pinned to a recorded read-only interface audit of the sibling repository `FormalControl/FormalControl` (`Apache-2.0`, Lean 4 `v4.36.0`, `HEAD = 31578b895c2adef39962ae1d083af10fedde10d7`, `0` `sorry`, `0` custom `axiom`), recording eight exact upstream source files and their verified declarations. `FormalControl` is **not** required as a local checkout or Lake dependency to build or reproduce Module 5:

| Upstream `FormalControl` File (`HEAD = 31578b895c2adef39962ae1d083af10fedde10d7`) | Audited SHA-256 Digest | Verified Declarations Referenced by Module 5 |
| :--- | :--- | :--- |
| `ControlPaperLib/Safety/ControlBarrierFunctions.lean` | `a4a91c0d43b9ff449d329e2524d8c5d4c520a8327b1c6f03e2b7e9de7121c46b` | `halfSpaceSafetyFilter`, `halfSpaceSafetyFilter_feasible`, `halfSpaceSafetyFilter_minimal_norm`, `halfSpaceSafetyFilter_unique_minimizer`, `zoh_cbf_segment_invariance`, `periodic_cbf_invariance`, `robust_cbf_residual_nonneg_of_lipschitz`, `robust_piecewise_cbf_invariance` |
| `ControlPaperLib/Safety/HighOrderCBF.lean` | `b50bb239ca07aa741a02f8ec901c02bc05161f3898898630587cb787cf0c59b1` | `hocbfOrder2SafetyFilter`, `hocbf_order2_safety_filter_feasible` |
| `ControlPaperLib/DigitalImplementation/Assumptions.lean` | `aee89e4e124cb48ac3f8d66a276779e89f6869c8f1f8b7351b70d8b6d06fbcf3` | `SamplingSpec`, `InputSaturationSpec`, `clampSat`, `ActuationDelaySpec`, `MeasurementErrorSpec`, `DigitalImplementationAssumptions`, `SingleStepDelay`, `zohDelayedSaturatedControl` |
| `ControlPaperLib/DigitalImplementation/EventAndQuantization.lean` | `3a6280f0fb994b11266ca5f1ce3ddc6ec3a63fcc8f1662dc9a263acc5df8fa1b` | `EventTriggerSchedule`, `PacketDropoutSpec`, `HasBoundedDropouts`, `UniformQuantizerSpec` |
| `ControlPaperLib/Safety/StochasticBarrierCertificates.lean` | `34ebd98700f3a59d3ceea9300f13c0f7fb2d8f4d38c61a5e42aa0ff569861814` | `ville_inequality_finite`, `stochastic_barrier_finite` |
| `Papers/SampledDataCBF/Statement.lean` | `5d2cbe1fadd7c90752fe5863a1bb4ff3fdd86101ada70a0d209bfd79d4a2b9eb` | `sampledDataCBF_zoh_interSample_invariance_proved`, `sampledDataCBF_digital_assumptions_invariance_proved`, `sampledDataCBF_critical_period_violation_proved` |
| `Papers/ObserverSafetySeparation/Statement.lean` | `ca0c1b6e93ea8d2d223af913f481a993d6158b1e7abfe63bed0fe159dcd0215d` | `observer_iss_error_bound_with_quantization_proved`, `observer_based_cbf_safety_separation_with_dropouts_proved` |
| `Papers/CertifiedEngineering/Statement.lean` | `b96e987ef24b1f78ed95d42312738617ef8b2d67170f6e4a2b095add15e8fa1b` | `CSTRParams`, `cstrField`, `cstrFaceCheck`, `cstrBoxSafety`, `cstrExample`, `cstr_thermal_runaway_certified_safety_proved` |

#### Explicit Five Interface Gaps Closed by Module 5

This static audit identifies **five concrete mathematical and architectural gaps** between `FormalControl` and an automated chemical laboratory runtime monitor, all five of which Module 5 formalizes locally in Lean 4 `v4.36.0` without mutating `FormalControl`:

1. **Unconstrained Half-Space Filter Without Box Saturation, Multi-Input KKT, or Farkas Escalation**: `FormalControl`'s `halfSpaceSafetyFilter` projects onto a single half-space $a^\top u + b \ge 0$ over unconstrained $u \in \mathbb{R}^m$. It does **not** enforce actuator box limits $u \in [u_{\min}, u_{\max}]$ simultaneously with the barrier half-space, does **not** solve or certify multi-input box-constrained QPs via KKT optimality, and does **not** emit a Farkas infeasibility witness when $[u_{\min}, u_{\max}] \cap \{u : a^\top u \ge b\} = \emptyset$.
2. **Exact-Plant Dynamics & Scalar Pre-Assumed Feedback**: `sampledDataCBF_digital_assumptions_invariance_proved` and `observer_based_cbf_safety_separation_with_dropouts_proved` assume exact plant dynamics $f$ (zero additive model discrepancy $\delta$) and scalar $u : \mathbb{R}$ with pre-assumed feasible nominal feedback, whereas real laboratory reactors and electrolyzers operate under explicit discrepancy certificates $\delta > 0$ (`model_discrepancy_cert@1`) and untrusted nominal commands.
3. **Absence of ISSf Inflated-Set Invariance**: `FormalControl` provides no Input-to-State Safety (ISSf) theorem certifying forward invariance of $\{x \mid h(x) \ge -\delta_{\text{excess}}/\gamma\}$ when bounded model discrepancy temporarily exceeds the zero-slack barrier margin.
4. **Absence of Online Residual Monitoring & Sequential Anytime-Valid Drift Detection**: `FormalControl` has no online residual monitor, no deterministic Layer-1 contrapositive $\delta$-refutation against `ModelAssumptions`, no CUSUM accumulator, and no anytime-valid betting supermartingale / e-process drift detector (`ville_inequality_finite` is specialized to finite stochastic barrier certificates rather than exact-rational sequential betting wealth processes).
5. **Absence of RTA / Simplex / ModelPlex Fallback Automaton & Electrochemistry Models**: `FormalControl` contains no 4-mode supervisory fallback automaton (absorbing `Fallback` latch, ordered trigger precedence, hysteresis + dwell anti-chattering) and zero electrochemical cell or multi-sensor distillation monitoring models.

> **Upstream `FormalChem` Scope Note**: `FormalChem/FormalChem` is not mounted locally in this workspace. Accordingly, Module 5 pins only verified local FormalChemLab contracts (`M1`–`M4`) and `FormalControl@31578b89` (`Apache-2.0`), while preserving optional `mechanism_ref_id` / `graph_sha256` foreign keys in `safety_filter_spec@1` so future `FormalChem` mechanism bridges attach with zero schema breakage.

### 1.3 Module 5 Core Contribution

Module 5 delivers a **proof-carrying runtime safety filter, dual-layer residual monitor, and supervisory fallback automaton** across three coupled contributions:

1. **Exact-Rational Certified-Box ZOH MR-CBF Safety Filter with Weighted KKT & Farkas Certificates**: Solves single-face 1-D closed-form box+barrier projection (`satHalfSpace1D_sound`, paired with Level-2 runtime domain-box validity monitoring and `single_step_tube_and_barrier_sound`) and $m$-D positive-weighted box-constrained CBF-QPs exactly over $\mathbb{Q}$ ($O(m \log m)$ rational breakpoint sorting), emitting Lean-verified primal-dual KKT optimality witnesses or named-barrier Farkas infeasibility witnesses under sampling period $\tau$, actuation delay $d \le \tau$, consecutive dropouts $m \le m_{\max}$ via the worst-case pre-committed hold horizon $\tau_{\text{eff}}^{\max} = (m_{\max} + 1)\tau + d_{\max}$ (inductively chained across effective actuation intervals $[t_k+d, t_k+\tau_{\text{eff}}^{\max}]$), measurement error $\epsilon_y$, per-channel actuator error $d_{u,i}$, and model discrepancy $\delta$.
2. **Dual-Layer Online Residual Monitor with Two-Tier Epistemic Separation & Self-Contained Lean 4 Ville Inequality**: Combines deterministic Layer-1 breach checking (using a pure open-loop nominal predictor in Case 5A—time-indexed Gronwall bounds on Regime A and time-uniform quadratic ISS Lyapunov bounds on Regime B—strictly eliminating MA(1) noise correlation and reset conflicts) with Layer-2 exact-rational betting supermartingale e-processes using step-wise conservative floor rounding (finite rational mixture over predictable bets, zero `exp`/`log`, bounded denominators, time-uniform Type-I bound proved directly in Lean 4 `v4.36.0` via self-contained `ville_maximal_ineq_v436` strictly under Tier-1 $H_0$, cleanly separated from Tier-2 deterministic exact-rational replay on autocorrelated real lab traces), comparative exact-rational CUSUM tracking, and dropout/staleness/stuck-sensor watchdogs.
3. **Verified 4-Mode RTA Fallback Automaton Grounded on Three Distinct Domains**: Formalizes `Nominal -> Filtered -> Degraded -> Fallback` with explicit per-mode control laws (including tightened-margin `Degraded` filtering and ISSf transient excursion clearance), a closed 10-level trigger precedence enum, an absorbing `Fallback` latch, and hysteresis + dwell anti-chattering, validated end-to-end across closed-loop exothermic CSTR control (consuming M4 `ag-4C-cert-canonical` + Manipal pilot-plant RTD noise), real 20-h AEM water electrolyzer degradation (`10.5281/zenodo.14868077`, out-of-sample burn-in calibration), and real multi-sensor distillation mini-plant anomalies (`10.5281/zenodo.17628963`, chronological 60%/40% holdout calibration).

---

## 2. Three-Pillar Mathematical Architecture

### 2.1 End-to-End Runtime Assurance & Two-Tier Verification Architecture

Following FormalChemLab's strict two-tier trust boundary, untrusted nominal controllers (e.g., LLM/RL policies or setpoint schedules) and noisy laboratory telemetry pass through an exact-rational Python runtime filter, residual monitor, and RTA automaton (`fractions.Fraction`), which emit validated JSON sidecar contracts and standalone Lean 4 `v4.36.0` certificate modules checked independently by the Lean kernel.

```mermaid
flowchart LR
    M4["Module 4 protocol_ag_contract@1 (ag-4C-cert-canonical)"] --> SPEC["safety_filter_spec@1 (Certified Box, Timing, Budgets, Grid)"]
    M1["Module 1 model_discrepancy_cert@1 & target_c_audit.json"] --> SPEC
    CTRL["Untrusted Nominal Controller u_nom (LLM / RL / Schedule)"] --> P1["Pillar 1: Box-Saturated ZOH MR-CBF Filter (Single-Face 1-D / Weighted m-D KKT / Farkas)"]
    PLANT["Plant / Real Experimental Telemetry (y_k, age, dropouts)"] --> P2["Pillar 2: Dual-Layer Residual Monitor (Layer-1 Open-Loop Tube/ISS/Empirical Breach + Layer-2 Floored Betting E-Process & CUSUM + Watchdogs)"]
    SPEC --> P1
    SPEC --> P2
    P1 -->|"Feasible u* + KKT Witness / Farkas Infeasible"| P3["Pillar 3: 4-Mode RTA Automaton (Nominal / Filtered / Tightened Degraded / Absorbing Fallback + Hysteresis & Dwell)"]
    P2 -->|"Layer-1 Refutation / Layer-2 Warn & Alarm / Sensor Faults"| P3
    P3 -->|"u_applied or Emergency Fallback Action"| ACT["Actuator / Safe Shutdown Latch"]
    P3 --> LEAN["Tier 2: Lean 4 v4.36.0 Kernel Checker (SafetyFilterFoundations.lean + GeneratedFilterCert{A,B,C}.lean)"]
    LEAN --> OUT["runtime_monitor_cert@1 + fallback_event@1 + reports/"]
```

### 2.2 Pillar 1: Verified Box-Saturated, Delay- & Measurement-Robust ZOH-CBF Safety Filter (`safety_filter.py` & `SafetyFilterFoundations.lean`)

Consider a control-affine process model with additive model discrepancy and digital implementation imperfections:
$$\dot{x}(t) = f(x(t)) + g(x(t)) u(t) + w(t), \qquad \|w(t)\| \le \delta, \qquad x \in \mathbb{R}^n,\; u \in \mathcal{U}_{\text{cert}} = \prod_{i=1}^m [\ell_i, \bar{u}_i] \subseteq \prod_{i=1}^m [u_{\min,i}, u_{\max,i}] \subset \mathbb{R}^m,$$
observed at discrete sampling instants $t_k = k\tau$ ($\tau > 0$) with measurement error $\|\hat{x}_k - x(t_k)\| \le \epsilon_y$, per-channel actuator execution error $|u_{\text{act},i}(t) - u_{k,i}| \le d_{u,i}$, single-step actuation delay $0 \le d \le d_{\max} \le \tau$, and at most $m_{\text{drop}} \le m_{\max}$ consecutive dropped telemetry packets. Because the realized dropout count $m_k \le m_{\max}$ following sample instant $t_k$ is unknown when $u_k^*$ is computed, the safety filter **always pre-commits the worst-case hold horizon**:
$$\tau_{\text{eff}}^{\max} = (m_{\max} + 1)\tau + d_{\max} \;\ge\; (m_k + 1)\tau + d = \tau_{\text{eff},k}.$$
Module 4's `protocol_ag_contract@1.cbf_budget.max_age_min` records the packet-dropout age $(m_{\max} + 1)\tau$; Module 5 explicitly tracks **both** `max_age_min` $= (m_{\max} + 1)\tau$ (matching M4 verbatim) and `tau_eff_max_min` $= \tau_{\text{eff}}^{\max} = \text{max\_age\_min} + d_{\max}$ (the total worst-case inter-sample hold plus delay age). Likewise, Module 5 tracks `d_x_m1` (verbatim Module 1 `target_c_audit.json` single-hold $d_X = 11946171/20000000\ \text{K}$ over $\tau = 1/50\ \text{min}$) alongside `d_x_eff` (the exact rational Gronwall upper enclosure over $\tau_{\text{eff}}^{\max}$ via Module 1's `gronwall_budget_pos_upper`), and tracks `nominal_residual_loss_m1` ($44778843/50000000\ \text{K/min}$, verbatim M1 over $\tau$) alongside `nominal_residual_loss_tau_eff_max` (the exact rational interval bound over $\tau_{\text{eff}}^{\max}$). Enforcing `d_x_m1 <= d_x_eff` and `nominal_residual_loss_m1 <= nominal_residual_loss_tau_eff_max` (with exact equality when $\tau_{\text{eff}}^{\max} = \tau$, and fresh interval recomputation over $\tau_{\text{eff}}^{\max}$ whenever $\tau_{\text{eff}}^{\max} > \tau$) guarantees that every filter step uses $d_{X,\text{eff}}$ and $\nu_{\text{nom}}(\tau_{\text{eff}}^{\max})$ evaluated over the full worst-case pre-committed horizon $\tau_{\text{eff}}^{\max}$.

#### 1. Regime A / Regime B Split, Certified-Box Binding & Explicit Triangle-Inequality MR-CBF Margin
A Measurement-Robust Control Barrier Function (MR-CBF) $h : \mathbb{R}^n \to \mathbb{R}$ with safe set $\mathcal{C} = \{x \mid h(x) \ge 0\}$ and decay rate $\gamma > 0$ ($\gamma \tau_{\text{eff}}^{\max} \le 1$) requires $L_f h(x) + L_g h(x) u + \gamma h(x) \ge 0$ along every perturbed trajectory. For Case 5A (Henson–Seborg exothermic CSTR), Module 5 defines two explicitly separated operating regimes with distinct, explicitly declared scopes of validity for $\nu_{\text{nom}}$ and $(L_x, L_u, \delta)$:
- **Regime A — M1/M4 Verbatim Transient-Hold Domain (`5A-01`, `5A-02`, `5A-04`, `5A-05`, `5A-06`)**: Operates over the verbatim Module 1 / Module 4 transient-hold box $[12/25, 51/100]\ \text{mol/L} \times [353, 357]\ \text{K}$, active certified input envelope $[u_{\text{cert},\min}, u_{\text{cert},\max}] = [579/2, 581/2]\ \text{K} \subset [280, 370]\ \text{K}$, sampling period $\tau = 1/50\ \text{min}$, and M1's exact **single-face upper thermal-runaway safety barrier $h(T) = T_{\text{safe}} - T = 365 - T$**. Here `nominal_residual_loss_m1 = 44778843/50000000 K/min` is interval-certified strictly over $[12/25, 51/100] \times [353, 357]\ \text{K}$ and $[579/2, 581/2]\ \text{K}$ for $\tau = 1/50\ \text{min}$; applying an uncertified wider input box would invalidate $\nu_{\text{nom}}$. When $\tau_{\text{eff}}^{\max} > \tau$ (as in `5A-06` with $d = \tau = 1/50\ \text{min}$, $m_{\max} = 0$, $\tau_{\text{eff}}^{\max} = 1/25\ \text{min}$), `d_x_eff` ($\approx 0.7276\ \text{K}$) and `nominal_residual_loss_tau_eff_max` ($\nu_{\text{nom}}(2\tau) \approx 1.7912\ \text{K/min}$) are freshly recomputed over $\tau_{\text{eff}}^{\max}$ via interval arithmetic.
- **Regime B — Long-Horizon Stable Operating Equilibrium (`5A-03`, `5A-07`)**: At $u_{\text{eq}} = 300\ \text{K}$, the Henson–Seborg CSTR possesses a locally exponentially stable equilibrium at $(c_A^*, T^*) \approx (0.87725\ \text{mol/L},\; 324.4754\ \text{K})$ ($\text{rhs} = (0, 0)$, $\text{cbf}(365 - T^*) = 81.0491\ \text{K/min}$, Jacobian eigenvalues $-1.049 \pm 0.539i$, strictly Hurwitz). Scenarios `5A-03` (40-step, `0.8 min` process time synthetic accelerated $UA$ heat-transfer degradation ramp) and `5A-07` (2-D multi-input `(Tc, F_feed)` weighted KKT) operate inside a freshly interval-certified equilibrium domain box $[4/5, 19/20]\ \text{mol/L} \times [318, 336]\ \text{K}$ with freshly computed $(\delta_{\text{eq}}, L_{x,\text{eq}}, L_{u,\text{eq}}, \nu_{\text{nom,eq}}(\tau_{\text{eff}}^{\max}))$ whose validity scope is explicitly declared on that box (distinct from Regime A's `cstr-single_hold`).

On either regime, comparing the true barrier derivative $\dot{h}_{\text{true}}(x(t), u_{\text{act}}(t))$ against the nominal reference derivative $\dot{h}_{\text{nom}}(x_{\text{ref}}(t), u_{\text{ref}})$ by the triangle inequality decomposes cleanly into two distinct terms with zero double-counting:
$$\begin{aligned}
\bigl|\dot{h}_{\text{true}}(x(t), u_{\text{act}}(t)) - \dot{h}_{\text{nom}}(x_{\text{ref}}(t), u_{\text{ref}})\bigr|
&\le \bigl|\dot{h}_{\text{true}}(x(t), u_{\text{act}}(t)) - \dot{h}_{\text{nom}}(x(t), u_{\text{act}}(t))\bigr| + \bigl|\dot{h}_{\text{nom}}(x(t), u_{\text{act}}(t)) - \dot{h}_{\text{nom}}(x_{\text{ref}}(t), u_{\text{ref}})\bigr| \\
&\le \delta + L_x \, d_{X,\text{eff}}(\delta) + \sum_{i=1}^m L_{u,i} \, d_{u,i},
\end{aligned}$$
where the additive vector-field discrepancy $\delta$ enters **once** through Gronwall integration inside $d_{X,\text{eff}}(\delta)$ (bounding state-trajectory divergence $\|x(t) - x_{\text{ref}}(t)\|$) and **once** directly via the pointwise vector-field difference between $\dot{h}_{\text{true}}$ and $\dot{h}_{\text{nom}}$ at $(x, u_{\text{act}})$. Adding the certified inter-sample nominal residual loss $\nu_{\text{nom}}(\tau_{\text{eff}}^{\max})$ gives the exact rational tightening margin:
$$M_{\text{total}} = L_x \, d_{X,\text{eff}} + \sum_{i=1}^m L_{u,i} \, d_{u,i} + \nu_{\text{nom}}(\tau_{\text{eff}}^{\max}) + \delta \in \mathbb{Q}_{\ge 0}.$$
On Regime A at $(c_A, T, u) = (0.5, 355, 290)$ with $\tau_{\text{eff}}^{\max} = \tau = 1/50\ \text{min}$, this matches Module 1's `single_hold` margin verbatim: $\text{cbf}(365 - T) = 1224142387/100000000 \approx 12.241424\ \text{K/min}$, $M_{\text{total}} \approx 10.6791\ \text{K/min}$, and `held_margin` $= 373394513051647119/239000000000000000 \approx +1.562320\ \text{K/min} > 0$.

At sample step $k$, with exact rational barrier Lie-derivative coefficients $a_k = L_g h(\hat{x}_k) \in \mathbb{Q}^m$ and tightened right-hand side
$$b_{\text{rob},k} = -L_f h(\hat{x}_k) - \gamma h(\hat{x}_k) + M_{\text{total}} \in \mathbb{Q},$$
the certified box-constrained safe control set is:
$$\mathcal{U}_{\text{safe},k} = \bigl\{ u \in \mathbb{Q}^m \;\big|\; \ell_i \le u_i \le \bar{u}_i\ (\forall i) \;\land\; a_k^\top u \ge b_{\text{rob},k} \bigr\}.$$
To keep minimum-intervention projection unit-invariant across heterogeneous actuators (e.g., jacket temperature in `K` and feed flow in `L/min`), each channel $i$ carries a locked strictly positive rational weight $w_i \in \mathbb{Q}_{>0}$ (`qp_weight`), and the safety filter solves the strictly convex weighted box-constrained quadratic program:
$$u_k^* = \arg\min_{u \in \mathcal{U}_{\text{safe},k}} \frac{1}{2} \sum_{i=1}^m w_i (u_i - u_{\text{nom},k,i})^2.$$

#### 2. Single-Face 1-D Closed-Form Filter & Single-Step Tube/Barrier Soundness (`satHalfSpace1D_sound`, `single_step_tube_and_barrier_sound`)
For 1-D Case 5A filtering (`5A-01`..`5A-06`), Module 5 enforces M1's exact **single-face upper thermal-runaway safety barrier**
$$h(T) = T_{\text{safe}} - T = 365 - T \ge 0$$
intersected with the certified input box $[\ell, \bar{u}] = [u_{\text{cert},\min}, u_{\text{cert},\max}]$ (`[579/2, 581/2] K` on Regime A; equilibrium input box on Regime B). Crucially, the certified domain box $[12/25, 51/100]\ \text{mol/L} \times [353, 357]\ \text{K}$ on Regime A (and $[4/5, 19/20]\ \text{mol/L} \times [318, 336]\ \text{K}$ on Regime B) is explicitly designated as the **Level-2 runtime domain-box validity guard (`domain_box_exit`)**, **not** a forward-invariant set. Specifically, on Regime A at $(c_A, T, u) = (0.5, 355, 290)$, the Henson–Seborg ODE evaluates to $\dot{T} = +7.7586\ \text{K/min}$ and $\dot{c}_A = -0.2110\ \text{min}^{-1} < 0$ across $[0.48, 0.51] \times [353, 357]\ \text{K}$; therefore, the nominal hold from $(0.5, 355)$ stays strictly inside the certified domain box for the 5-step transient horizon $k = 0\dots 4$ ($t \in [0, 0.08\ \text{min}]$, with $c_A : 0.50000 \to 0.48355\ \text{mol/L}$, $T : 355.0000 \to 355.5958\ \text{K}$, and $\text{cbf}(365 - T) \ge 11.7215 > 10.6791\ \text{K/min}$), exiting $c_A = 0.48$ at step 5 ($c_A = 0.47957$), matching Module 1 Target C's single-hold/finite-horizon scope.

Intersecting the single half-space $\{u \in \mathbb{Q} : a_k u \ge b_{\text{rob},k}\}$ with $[\ell, \bar{u}]$ restricts the admissible interval $[u_{\text{lb}}, u_{\text{ub}}] \subseteq [\ell, \bar{u}]$ in closed form:
- If $a_k > 0$: $u_{\text{lb}} = \max(\ell,\; b_{\text{rob},k} / a_k)$ and $u_{\text{ub}} = \bar{u}$;
- If $a_k < 0$: $u_{\text{lb}} = \ell$ and $u_{\text{ub}} = \min(\bar{u},\; b_{\text{rob},k} / a_k)$;
- If $a_k = 0$: feasible iff $b_{\text{rob},k} \le 0$ (in which case $[u_{\text{lb}}, u_{\text{ub}}] = [\ell, \bar{u}]$; infeasible if $b_{\text{rob},k} > 0$).

Feasibility holds iff $u_{\text{lb}} \le u_{\text{ub}}$ (and not $a_k = 0 \land b_{\text{rob},k} > 0$), which is algebraically identical to the Farkas support-function condition $\Phi_{\max}(a_k, \ell, \bar{u}) \ge b_{\text{rob},k}$. Whenever feasible, the unique exact-rational minimizer for any $w_1 > 0$ is:
$$u^* = \operatorname{clip}(u_{\text{nom}}, u_{\text{lb}}, u_{\text{ub}}) = \min\bigl(u_{\text{ub}}, \max(u_{\text{lb}}, u_{\text{nom}})\bigr) \in \mathbb{Q}.$$
Lean theorem `satHalfSpace1D_sound` certifies box membership, single-face barrier feasibility, and global optimality; companion theorem `single_step_tube_and_barrier_sound` certifies that whenever the current state and single-step Gronwall tube remain inside the certified domain box (monitored at runtime by Level-2 `domain_box_exit`), the saturated 1-D filter guarantees $h(x(t)) = 365 - T(t) \ge 0$ across $[t_k + d,\; t_k + \tau_{\text{eff}}^{\max}]$. If the trajectory exits the certified domain box, Level-2 `domain_box_exit` immediately latches absorbing `Mode.Fallback` (or hands off to a newly certified phase/box); if $\Phi_{\max}(a_k, \ell, \bar{u}) < b_{\text{rob},k}$, the solver emits an exact named-barrier Farkas infeasibility witness and latches absorbing `Mode.Fallback` (`filter_box_infeasible`).

#### 3. Multi-Input ($m$-D) Weighted Exact-Rational Box+Half-Space KKT Solver (`boxQP_kkt_optimality_sound`)
For multi-input actuation ($m \ge 1$, e.g., Scenario `5A-07` jointly filtering jacket temperature $T_c$ and feed flow $F_{\text{feed}}$), strong duality holds on the compact box $\prod_i [\ell_i, \bar{u}_i]$ whenever $\mathcal{U}_{\text{safe},k} \neq \emptyset$. Introducing Lagrange multiplier $\lambda \ge 0$ for the half-space constraint $b_{\text{rob}} - a^\top u \le 0$ under positive rational weights $w_i \in \mathbb{Q}_{>0}$, the dual-parametrized primal minimizer is coordinatewise separable:
$$u_i(\lambda) = \operatorname{clip}\!\left(u_{\text{nom},i} + \frac{\lambda a_i}{w_i},\; \ell_i,\; \bar{u}_i\right), \qquad i = 1, \dots, m.$$
Define $\psi(\lambda) = a^\top u(\lambda) = \sum_{i=1}^m a_i \, u_i(\lambda)$. Each term is continuous, piecewise linear, and non-decreasing in $\lambda \ge 0$ (with positive slope $a_i^2 / w_i > 0$ on the unsaturated interval), giving at most $2m$ exact rational breakpoints:
$$\lambda_i^{\text{lo}} = \frac{w_i (\ell_i - u_{\text{nom},i})}{a_i}, \qquad \lambda_i^{\text{hi}} = \frac{w_i (\bar{u}_i - u_{\text{nom},i})}{a_i} \qquad (a_i \neq 0).$$
Sorting the nonnegative breakpoints $0 = \beta_0 < \beta_1 < \dots < \beta_r$ in $O(m \log m)$ time:
1. If $\psi(0) \ge b_{\text{rob}}$, then $\lambda^* = 0$ and $u^* = \operatorname{clip}(u_{\text{nom}}, \ell, \bar{u})$.
2. Otherwise, if $\psi(\beta_r) = \Phi_{\max}(a, \ell, \bar{u}) < b_{\text{rob}}$, the problem is certified infeasible (Farkas witness below).
3. Otherwise, there is a unique active interval $[\beta_s, \beta_{s+1}]$ with $\psi(\beta_s) < b_{\text{rob}} \le \psi(\beta_{s+1})$ and strictly positive rational slope $S_s = \sum_{i \in \mathcal{A}_s} a_i^2 / w_i > 0$, yielding the **exact rational** optimal multiplier and primal-dual KKT witness:
   $$\lambda^* = \beta_s + \frac{b_{\text{rob}} - \psi(\beta_s)}{S_s} \in \mathbb{Q}_{>0}, \qquad u^* = u(\lambda^*) \in \mathbb{Q}^m,$$
   $$\mu_{\text{lo},i}^* = \max\bigl(0,\; w_i (u_i^* - u_{\text{nom},i}) - \lambda^* a_i\bigr) \in \mathbb{Q}_{\ge 0}, \qquad \mu_{\text{hi},i}^* = \max\bigl(0,\; \lambda^* a_i - w_i (u_i^* - u_{\text{nom},i})\bigr) \in \mathbb{Q}_{\ge 0}.$$
The tuple $(u^*, \lambda^*, \mu_{\text{lo}}^*, \mu_{\text{hi}}^*)$ satisfies exact weighted stationarity $w_i (u_i^* - u_{\text{nom},i}) - \lambda^* a_i - \mu_{\text{lo},i}^* + \mu_{\text{hi},i}^* = 0$ ($\forall i$), primal feasibility ($\ell \le u^* \le \bar{u}$, $a^\top u^* \ge b_{\text{rob}}$), dual non-negativity ($\lambda^* \ge 0$, $\mu_{\text{lo}}^* \ge 0$, $\mu_{\text{hi}}^* \ge 0$), and exact complementary slackness ($\lambda^*(a^\top u^* - b_{\text{rob}}) = 0$, $\mu_{\text{lo},i}^* (u_i^* - \ell_i) = 0$, $\mu_{\text{hi},i}^* (\bar{u}_i - u_i^*) = 0$) in exact $\mathbb{Q}$, checked directly inside Lean 4 (`boxQP_kkt_optimality_sound`).

For Scenario `5A-07`'s 2-D exothermic CSTR control-affine dynamics on **Regime B** (equilibrium domain box $[4/5, 19/20]\ \text{mol/L} \times [318, 336]\ \text{K}$ around $(c_A^*, T^*) \approx (0.87725\ \text{mol/L},\; 324.4754\ \text{K})$ at $u_{\text{eq}} = 300\ \text{K}$) with $u = [T_c, F_{\text{feed}}]^\top$, reactor volume $V = 100\ \text{L}$, dilution rate $D = F_{\text{feed}} / V$, feed concentration $c_{\text{in}} = 1\ \text{mol/L}$, and feed temperature $T_{\text{in}} = 350\ \text{K}$:
$$\dot{c}_A = -k(T) c_A + \frac{c_{\text{in}} - c_A}{V} F_{\text{feed}}, \qquad \dot{T} = H_{\text{coeff}} k(T) c_A - U_{\text{cool}} T + U_{\text{cool}} T_c + \frac{T_{\text{in}} - T}{V} F_{\text{feed}},$$
so for the single-face safety barrier $h(T) = T_{\text{safe}} - T = 365 - T$, the exact actuator Lie-derivative vector is:
$$L_g h(x) = \begin{bmatrix} -U_{\text{cool}}, & -\dfrac{T_{\text{in}} - T}{V} \end{bmatrix} = \begin{bmatrix} -U_{\text{cool}}, & \dfrac{T - T_{\text{in}}}{V} \end{bmatrix}.$$
Because $T \in [318, 336]\ \text{K} < T_{\text{in}} = 350\ \text{K}$ throughout Regime B's equilibrium box, the second component $(T - T_{\text{in}})/V < 0$ is strictly negative: **reducing warm feed flow $F_{\text{feed}}$ cools the reactor** and increases $\dot{h} = -\dot{T}$, while decreasing jacket temperature $T_c$ also increases $\dot{h}$. Scenario `5A-07` computes a fresh interval-certified rational tuple $(\delta_{2D}, L_{x,2D}, L_{u,2D}, \nu_{\text{nom},2D}(\tau_{\text{eff}}^{\max}))$ over Regime B's equilibrium box and an explicit bounded feed-rate interval $[F_{\min}, F_{\max}]$ (strictly distinct from fixed-$D$ 1-D Regime A `cstr-single_hold`).

#### 4. Delay-Window Inductive Composition (`zoh_delay_mr_cbf_step_sound`, `zoh_delay_mr_cbf_multi_step_sound`)
Under single-step actuation delay $0 \le d \le d_{\max} \le \tau$, the command $u_k^*$ computed at sample instant $t_k$ takes physical effect at $t_k + d$ and remains held until the next command takes effect at $t_{k+1+m_k} + d = t_k + (m_k + 1)\tau + d \le t_k + \tau_{\text{eff}}^{\max}$; over the preceding delay window $[t_k, t_k + d]$, the previous command $u_{k-1}^*$ is still active. Because the filter always pre-commits the worst-case horizon $\tau_{\text{eff}}^{\max} = (m_{\max} + 1)\tau + d_{\max}$ (never unknown future $m_k$):
- **`zoh_delay_mr_cbf_step_sound`** proves nonnegativity of the true inter-sample CBF residual across the full worst-case **effective actuation interval $[t_k + d,\; t_k + \tau_{\text{eff}}^{\max}]$** (hence across the realized hold $[t_k + d,\; t_k + (m_k + 1)\tau + d]$ for every $m_k \le m_{\max}$).
- **`zoh_delay_mr_cbf_multi_step_sound`** composes consecutive steps by induction: given (i) the initial safety hypothesis **$h(x(0)) \ge 0$** together with a certified pre-hold input $u_{-1}$ establishing $h(x(t)) \ge 0$ on the initial delay window $[0, d]$ at $t_0 = 0$, and (ii) single-step delay $0 \le d \le d_{\max} \le \tau$ so that every prior step's certified worst-case actuation interval $[t_{k-1} + d,\; t_{k-1} + \tau_{\text{eff}}^{\max}] \supseteq [t_{k-1} + d,\; t_k + d]$ strictly covers $[t_k, t_k + d]$, concatenating adjacent intervals proves continuous forward invariance $\forall t \ge 0,\; h(x(t)) \ge 0$ (up to the first latched `Fallback` step) with zero delay-window gap.

#### 5. Farkas Infeasibility Witness (`satHalfSpace_infeasible_iff`)
Because both 1-D (`satHalfSpace1D_sound`) and $m$-D (`boxQP_kkt_optimality_sound`) filters enforce a single barrier half-space over the compact actuator box $[\ell, \bar{u}]$, $\max_{u \in [\ell, \bar{u}]} a^\top u$ is attained uniformly at the sign-aligned box corner. Define the exact rational support function:
$$\Phi_{\max}(a, \ell, \bar{u}) = \sum_{i=1}^m \max(a_i \ell_i,\; a_i \bar{u}_i) \in \mathbb{Q}.$$
Then:
$$\mathcal{U}_{\text{safe}} = \emptyset \iff \Phi_{\max}(a, \ell, \bar{u}) < b_{\text{rob}}.$$
Whenever $\Phi_{\max}(a, \ell, \bar{u}) < b_{\text{rob}}$, the solver emits the exact Farkas infeasibility witness `(step_index, barrier_id, a_vec, b_rob, phi_max, deficit = b_rob - phi_max > 0)` naming the exact infeasible barrier (`barrier_id`, e.g., `"thermal_runaway_365K"` in Case 5A or `"voltage_ceiling"` in Case 5B) and immediately escalates the RTA automaton to absorbing `Mode.Fallback` (`filter_box_infeasible`).

#### 6. ISSf Inflated Safe Set Bound to `Degraded` Transient Excursion Clearance (`issf_inflated_set_invariance`)
When an unmodeled disturbance excess $\delta_{\text{excess}} \in [0, \delta_{\text{excess},\max}]$ relaxes the barrier derivative bound during a finite detection window prior to `Fallback` latching:
$$Dh(x)(f(x) + g(x)u + w) + \gamma h(x) \ge -\delta_{\text{excess}},$$
defining the shifted barrier $\tilde{h}(x) = h(x) + \delta_{\text{excess}} / \gamma$ yields $D\tilde{h} \cdot \dot{x} + \gamma \tilde{h}(x) \ge 0$, guaranteeing forward invariance of the inflated Input-to-State Safety (ISSf) set:
$$\mathcal{C}_{\text{ISSf}}(\delta_{\text{excess}}) = \Bigl\{ x \in \mathbb{R}^n \;\Big|\; h(x) \ge -\frac{\delta_{\text{excess}}}{\gamma} \Bigr\}.$$
Module 5 binds this theorem directly to `Degraded`-mode extra reserve $\eta_{\text{deg}} = \texttt{degraded\_margin\_eta}$ and transient excursion clearance via two coupled cross-field invariants:
$$0 \le \delta_{\text{excess},\max} \le \eta_{\text{deg}} \qquad \text{and} \qquad T_{\text{box,hi}} + \frac{\delta_{\text{excess},\max}}{\gamma} \le T_{\text{safe}}$$
(`0 <= issf_delta_excess_max <= degraded_margin_eta` and `certified_box_ceiling + issf_delta_excess_max / gamma <= safety_envelope_ceiling`, where $T_{\text{box,hi}} = 357\ \text{K}$ in Regime A and $336\ \text{K}$ in Regime B, with $T_{\text{safe}} = 365\ \text{K}$). The first inequality ensures that once `Degraded` engages with tightened right-hand side $b_{\text{deg},k} = b_{\text{rob},k} + \eta_{\text{deg}}$, the extra reserve $\eta_{\text{deg}}$ directly absorbs bounded disturbance excesses up to $\delta_{\text{excess},\max}$; the second ensures that any transient excursion during warning accumulation prior to `Fallback` latching cannot drive $T$ past $T_{\text{safe}} = 365\ \text{K}$.

### 2.3 Pillar 2: Dual-Layer Online Residual Monitor (`residual_monitor.py` & `SafetyFilterFoundations.lean`)

#### 1. Pure Open-Loop Predictor, Per-Case Layer-1 Bounds & Schema-Level Epistemic Typing (`layer1_discrepancy_breach_refutes_model`)
At every sampling step $k \ge 0$, the monitor computes an exact-rational residual $e_k \in \mathbb{Q}$ with explicit physical units and checks Layer-1 consistency $|e_k| \le \Delta_{1,k}$. Observing $|e_k| > \Delta_{1,k}$ triggers `layer1_discrepancy_breach` and latches absorbing `Mode.Fallback`.

In Case 5A, Module 5 commits to a **single unambiguous predictor architecture**: a **pure open-loop nominal predictor**
$$\tilde{x}_0 = x_{\text{ref}}(0), \qquad \tilde{x}_k = \Phi_\tau(\tilde{x}_{k-1}, u_{k-1}) \quad (k \ge 1),$$
**never reset by noisy measurements $\hat{T}_{k-1}$**. This eliminates both lag-1 MA(1) noise autocorrelation and any predictor-reset conflict, while splitting cleanly by regime via explicit schema fields `layer1_bound_mode` (`"time_indexed_gronwall"` | `"time_uniform_iss"` | `"empirical_burnin_constant"`) and `layer1_bound_basis` (`"m1_hard_bound"` | `"iss_lyapunov_hard_bound"` | `"empirical_burnin_baseline"`):

| Case / Regime | Residual Formula $e_k$ | Locked Unit & Schema Typing (`layer1_unit`, `layer1_bound_mode`, `layer1_bound_basis`) | Layer-1 Bound $\Delta_{1,k}$ & `residual_monitor_config` Fields | Minimum Detectable Deviation & Epistemic Scope |
| :--- | :--- | :--- | :--- | :--- |
| **5A — Regime A (Transient Hold, `5A-01`, `5A-02`, `5A-04`, `5A-05`, `5A-06`, $k = 0\dots 4$)** | **Pure open-loop nominal prediction error**: $e_k = \hat{T}_k - \tilde{T}_k$, with $\tilde{x}_k = \Phi_\tau(\tilde{x}_{k-1}, u_{k-1})$ initialized at $\tilde{x}_0 = (0.5, 355)$ (never reset by noisy $\hat{T}_{k-1}$) | `K`, `"time_indexed_gronwall"`, `"m1_hard_bound"` | Time-indexed Gronwall tube + sensor + discretization bound: $\Delta_{1,k} := d_{X,\text{ode}}(k\tau, d_0, \delta_{\text{cert}}) + \varepsilon_y + \varepsilon_{\text{disc}}(k)$. Config stores worst-case horizon ODE bound `layer1_delta_cert` $= d_{X,\text{ode}}(k_{\max}\tau, d_0, \delta_{\text{cert}})$ and `layer1_noise_margin` $= \varepsilon_y + \varepsilon_{\text{disc}}(k_{\max})$ (with $\varepsilon_y = 3/10\ \text{K}$, $d_0 = 1/5\ \text{K}$) | Grows cleanly across $k = 0\dots 4$ from $0.50\ \text{K}$ ($k = 0$) to $\approx 1.14\ \text{K}$ ($k = 4$), guaranteeing **strictly zero false alarms** for any trajectory respecting M1's $(d_0, \delta_{\text{cert}}, \varepsilon_y)$ and immediate 1-step **hard-bound deductive refutation** of linked M1 `ModelAssumptions` on abrupt kinetics shift `5A-04` (`layer1_discrepancy_breach_refutes_model`). |
| **5A — Regime B (Stable Equilibrium, `5A-03` 40-step synthetic accelerated $UA$ degradation ramp & `5A-07`)** | **Stationary open-loop equilibrium residual**: $e_k = \hat{T}_k - T^*$, where $\tilde{x}_k \equiv x_{\text{eq}} \approx (0.87725, 324.4754)$ at $u_{\text{eq}} = 300\ \text{K}$ remains stationary indefinitely | `K`, `"time_uniform_iss"`, `"iss_lyapunov_hard_bound"` | Time-uniform quadratic ISS Lyapunov ultimate bound certified locally by `SafetyFilterFoundations.lean`'s self-contained `iss_lyapunov_ultimate_bound_sound` (verifying a `2 × 2` rational symmetric positive-definite matrix $P \in \mathbb{Q}^{2 \times 2}$ via exact Sylvester minors $P_{00} > 0, \det P > 0$, decay rate $\lambda > 0$, and disturbance gain $\beta \ge 0$ over `[4/5, 19/20] × [318, 336] K` using only `FormalChemLabM4` / Mathlib `v4.36.0`, citing `FormalControl`'s `ControlPaperLib/Stability/LyapunovAndISS.lean` [`fb49fd07080291504283044733f3108daa7e666b3b97e911c4a3ab5f442892c9`] strictly as conceptual reference): $\Delta_1^{\text{ISS}} := d_{\text{ISS}}(\delta_{\text{eq}}) + \varepsilon_y$ (constant for all $k \ge 0$, zero Gronwall blowup). Config stores `layer1_delta_cert` $= d_{\text{ISS}}(\delta_{\text{eq}})$ and `layer1_noise_margin` $= \varepsilon_y$ | Constant time-uniform bound over 40–60+ steps. **Hard-bound deductive refutation** via self-contained ISS Lyapunov certificate; under $H_0$ ($T_{\text{true}}(t_k) = T^*$), $e_k = \epsilon_k$ is **strictly conditionally independent** across steps $k$, so Tier-1 conditional martingale $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$ holds **exactly** without approximation. |
| **5B (AEM)** | **Voltage baseline residual**: $e_k = E_{\text{meas}}(t_k) - E_{\text{base}}$ relative to the initial 2-h burn-in baseline | `mV`, `"empirical_burnin_constant"`, `"empirical_burnin_baseline"` | Constant empirical tolerance $\Delta_1 = \texttt{layer1\_delta\_cert} + \texttt{layer1\_noise\_margin}$, with `layer1_delta_cert` $= \delta_V$ (cross-referenced to M1 Target B's $30.66\ \text{mV}$ PEM scale as a labeled cross-system reference) and `layer1_noise_margin` $= \varepsilon_{\text{noise}}$ calibrated strictly on the 2-h burn-in of `IrOx-additives-ionomer` rep 1 | $\Delta_1 = \delta_V + \varepsilon_{\text{noise}}\ \text{mV}$. **Empirical-baseline breach detection** (distinguished at the schema level via `layer1_bound_basis = "empirical_burnin_baseline"`; no upstream M1 hard-bound certificate). |
| **5C (Mini-Plant)** | **Normalized max bank parity residual**: $e_k = \max_{c \in \{1..4\}} |r_{k,c}| / \sigma_{\text{cal},c}$ across 4 banks (`TH*` heater tracking in `C`, `T210/T212` thermal parity in `C`, $\Delta A/\Delta t$ vs. `M*` mass balance in `kg/h`, `PIC101` pressure margin in `mbar`), preserving per-bank maxima in `per_channel_max_abs_residuals` | `dimensionless`, `"empirical_burnin_constant"`, `"empirical_burnin_baseline"` | Constant empirical tolerance $\Delta_1 = \texttt{layer1\_delta\_cert} + \texttt{layer1\_noise\_margin}$ (`delta_norm + eps_noise`) calibrated strictly on the chronological first 60% (rows `0..94`) of `train_normal_experiment_001.csv` | $\Delta_1 = \delta_{\text{norm}} + \varepsilon_{\text{noise}}$ (physical bank deviation $\sigma_{\text{cal},c} \Delta_1$ in each bank's `.yaml` unit). **Empirical-baseline breach detection** (`layer1_bound_basis = "empirical_burnin_baseline"`; no upstream M1 hard-bound certificate). |

Under Case 5A's linked `ModelAssumptions` ($\|w(t)\| \le \delta_{\text{cert}}$, $|\epsilon_k| \le \varepsilon_y$, truncation error $\le \varepsilon_{\text{disc}}(k)$ on Regime A; or ISS Lyapunov disturbance bound $\delta_{\text{eq}}$ and $|\epsilon_k| \le \varepsilon_y$ on Regime B), every consistent trajectory satisfies $|e_k| \le \Delta_{1,k}$. Observing $|e_k| > \Delta_{1,k}$ yields a **1-step deterministic contrapositive refutation** (`layer1_discrepancy_breach_refutes_model`, generalizing Module 1's `linear_discrepancy_falsification`) and emits verdict `rejected_assumption_violation`. Note also that RTA Level 1 (`safety_envelope_breach`: $T \ge 365\ \text{K}$ in Case 5A, $V \ge V_{\max}$ in Case 5B, or $P \ge P_{\max}$ in Case 5C) remains the independent **hard physical safety ceiling** (reachable in Case 5A under a single-step excursion crossing both the domain-box ceiling `357 K`/`336 K` and `365 K`, or directly in Cases 5B and 5C where no inner certified box precedes the ceiling).

#### 2. Layer 2 Primary: Exact-Rational Betting Supermartingale E-Process with Step-Wise Conservative Floor Rounding & Two-Tier Epistemic Separation
To detect persistent sub-$\Delta_{1,k}$ drift (such as gradual cooling-jacket fouling in `5A-03` or electrolyzer voltage degradation in Case 5B) with zero transcendental `exp`/`log` evaluation inside Lean, map each residual exceedance onto a normalized rational score $Z_k \in [0, 1] \cap \mathbb{Q}$ using a locked deadband $\varepsilon_{\text{deadband}} = \texttt{betting\_deadband}$ satisfying $0 \le \varepsilon_{\text{deadband}} < \Delta_{1,\min}$ (where $\Delta_{1,\min} = \Delta_{1,0} = d_0 + \varepsilon_y$ under `time_indexed_gronwall`, $\Delta_1^{\text{ISS}}$ under `time_uniform_iss`, and $\Delta_1$ under `empirical_burnin_constant`):
$$Z_k = \min\!\left(1,\; \frac{\max(0,\; |e_k| - \varepsilon_{\text{deadband}})}{\Delta_{1,k} - \varepsilon_{\text{deadband}}}\right) \in [0, 1] \cap \mathbb{Q}.$$
Fix a locked rational null mean bound $\mu_0 \in (0, 1) \cap \mathbb{Q}$, a finite deterministic grid of $K$ predictable rational betting fractions $\lambda_j \in [0, 1/\mu_0) \cap \mathbb{Q}$, strictly positive rational mixture weights $w_j \in \mathbb{Q}_{>0}$ with $\sum_{j=1}^K w_j = 1$ (Waudby-Smith & Ramdas, *JRSS-B* 2024, `10.1093/jrsssb/qkad009`), and a locked positive integer rounding grid denominator $G = \texttt{betting\_rounding\_grid\_den} \in \mathbb{N}_{>0}$ (e.g., $G = 10^6$).

To prevent exponential rational denominator bit-growth over multi-hundred-step traces while preserving the supermartingale property **with zero soundness loss**, each sub-process applies **step-wise conservative floor rounding** $\lfloor x \rfloor_G := \lfloor G x \rfloor / G \le x$:
$$W_0'^{(j)} = 1, \qquad W_k'^{(j)} = \left\lfloor W_{k-1}'^{(j)} \bigl(1 + \lambda_j (Z_k - \mu_0)\bigr) \right\rfloor_{G} \in \mathbb{Q}_{\ge 0}, \qquad W'_k = \sum_{j=1}^K w_j W_k'^{(j)} \in \mathbb{Q}_{\ge 0}.$$
Because $Z_k \ge 0$ and $\lambda_j < 1/\mu_0$, every multiplicative factor satisfies $1 + \lambda_j(Z_k - \mu_0) \ge 1 - \lambda_j \mu_0 > 0$, so $W_k'^{(j)} \ge 0$ automatically and its denominator never exceeds $G$. Moreover, because $\lfloor x \rfloor_G \le x$ pointwise, Lean lemma `floored_supermartingale_step` proves that whenever $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$,
$$\mathbb{E}_{H_0}\!\left[W_k'^{(j)} \;\middle|\; \mathcal{F}_{k-1}\right] \le W_{k-1}'^{(j)} \bigl(1 + \lambda_j(\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] - \mu_0)\bigr) \le W_{k-1}'^{(j)},$$
preserving the nonnegative supermartingale property and Ville's maximal inequality (`ville_maximal_ineq_v436` + `ratBettingWealth_supermartingale_and_typeI`):
$$\forall n \in \mathbb{N},\; \forall \alpha \in (0, 1),\qquad \mathbb{P}_{H_0}\!\left(\exists k \le n,\; W'_k \ge \frac{1}{\alpha}\right) \le \alpha.$$
Module 5 locks rational warning and hard-alarm significance levels $\alpha_{\text{warn}} > \alpha_{\text{alarm}} > 0$ (canonical defaults $\alpha_{\text{warn}} = 1/20 \implies W'_k \ge 20$ for `Mode.Degraded`, and $\alpha_{\text{alarm}} = 1/100 \implies W'_k \ge 100$ for `Mode.Fallback`).

> **Two-Tier Epistemic Boundary (Mandatory Distinction)**:
> - **Tier 1 — Kernel-Proved Martingale Type-I Guarantee (Case 5A)**: `ville_maximal_ineq_v436`, `floored_supermartingale_step`, and `ratBettingWealth_supermartingale_and_typeI` prove $\mathbb{P}_{H_0}(\exists k \le n,\; W'_k \ge 1/\alpha) \le \alpha$ **strictly conditional on the null-hypothesis supermartingale assumption** $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$. Under Case 5A Regime B's stationary open-loop equilibrium predictor ($\tilde{x}_k \equiv x_{\text{eq}}$ at $u_{\text{eq}} = 300\ \text{K}$), under $H_0$ ($T_{\text{true}}(t_k) = T^*$) the residual $e_k = \hat{T}_k - T^* = \epsilon_k$ is **strictly conditionally independent** across steps $k$, so $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$ holds **exactly** without approximation (and likewise on Regime A under $H_0$ with nominal $T_{\text{true}} = \tilde{T}_k$ and independent sensor noise $\epsilon_k$).
> - **Tier 2 — Deterministic Exact-Rational Empirical Replay (Cases 5B & 5C)**: Real AEM durability traces (`10.5281/zenodo.14868077`) and real distillation mini-plant time series (`10.5281/zenodo.17628963`) exhibit physical serial autocorrelation across adjacent samples and therefore do **not** satisfy an i.i.d. or martingale null-expectation proof on physical hardware. On Cases 5B and 5C, Lean 4 certifies **deterministic exact-rational wealth/CUSUM replay and exact minimal first-alarm indices** (`ratBetting_and_cusum_trace_replay_sound`), evaluated empirically on held-out normal data—never claiming a kernel-proved probabilistic Type-I bound on real experimental traces.

#### 3. Layer 2 Secondary Comparative Detector: Exact-Rational CUSUM (`ratBetting_and_cusum_trace_replay_sound`)
Alongside the betting e-process, Module 5 runs a deterministic exact-rational two-threshold CUSUM accumulator (Page 1954; Lorden 1971):
$$S_0 = 0, \qquad S_k = \max\bigl(0,\; S_{k-1} + |e_k| - \kappa\bigr) \in \mathbb{Q}_{\ge 0},$$
with locked rational slack $\kappa \ge 0$ and thresholds $0 < h_{\text{warn}} < h_{\text{alarm}}$. By default, **`cusum_triggers_hard_fallback = false`** across all three cases: CUSUM serves strictly as a comparative detector and `Degraded` warning signal without uncalibrated hard-latching. If any scenario overrides `cusum_triggers_hard_fallback = true`, `FIDELITY_REVIEW.md` MUST include an explicit empirical false-alarm calibration note. Both $W'_k$ and $S_k$ are replayed in exact $\mathbb{Q}$ inside Lean 4 (`ratBetting_and_cusum_trace_replay_sound`).

#### 4. Sensor-Health & Timing Watchdogs
Every step additionally enforces three deterministic hardware-health checks:
- **Consecutive Packet-Dropout Watchdog**: $m_k > m_{\max}$ (`dropout_or_staleness_exceeded`).
- **Telemetry Staleness Watchdog**: $\text{age}_k = t_k - t_{\text{last\_valid}} > \text{max\_age\_min}$ (`dropout_or_staleness_exceeded`).
- **Stuck-Sensor Freeze Watchdog**: over any configured active monitored channel with locked window $K_{\text{stuck}} \ge 2$, observing exact zero variation ($y_k = y_{k-1} = \dots = y_{k - K_{\text{stuck}} + 1}$) while the process is active triggers `stuck_sensor_fault`. Module 5 locks exact per-case watchdog parameters across all three benchmark domains:
  - **Case 5A**: `stuck_sensor_window_k = 3`, `stuck_sensor_active_channels = ["T_reactor_K"]`;
  - **Case 5B**: `stuck_sensor_window_k = 5`, `stuck_sensor_active_channels = ["Ewe_mV"]`;
  - **Case 5C**: `stuck_sensor_window_k = 4`, `stuck_sensor_active_channels = ["T210_C", "T212_C", "PIC101_mbar", "M203_kg_per_h"]`.

### 2.4 Pillar 3: 4-Mode RTA Simplex / ModelPlex Fallback Automaton (`rta_automaton.py` & `SafetyFilterFoundations.lean`)

The supervisory automaton maintains state `(mode, clean_dwell_count, latched)` over four modes:
$$\mathcal{M} = \{\texttt{Nominal},\; \texttt{Filtered},\; \texttt{Degraded},\; \texttt{Fallback}\}.$$

#### Per-Mode Control Law, Active Barrier & Escalation Specification

| RTA Mode | Applied Control Law | Active Barrier / Tightening Budget | Permitted Transitions |
| :--- | :--- | :--- | :--- |
| **`Nominal`** | Applies $u_{\text{nom},k}$ unmodified (certified inside $\mathcal{U}_{\text{safe},k}$). | Single-face barrier $h(T) = 365 - T \ge 0$ (5A) or voltage barrier (5B) with standard margin $M_{\text{total}}$ evaluated over worst-case $\tau_{\text{eff}}^{\max}$ ($b_{\text{rob},k}$). | `Nominal -> Nominal`, `-> Filtered` (Level 10), `-> Degraded` (Level 9, or Level 8 when `cusum_triggers_hard_fallback == false`), `-> Fallback` (Levels 1–7, or Level 8 when hard-fallback enabled). |
| **`Filtered`** | Applies weighted box-saturated MR-CBF minimizer $u_k^* \in \mathcal{U}_{\text{safe},k}$ (single-face 1-D `satHalfSpace1D_sound` or $m$-D KKT `boxQP_kkt_optimality_sound`). | Single-face barrier $h \ge 0$ with standard margin $M_{\text{total}}$ over $\tau_{\text{eff}}^{\max}$ ($b_{\text{rob},k}$), paired with Level-2 runtime domain-box guard (`domain_box_exit`). | `Filtered -> Filtered` (Level 10 or clean dwell $< K_{\text{dwell}}$), `-> Nominal` (after $K_{\text{dwell}}$ consecutive hysteresis-clean steps with interior slack $\ge \eta_{\text{hyst}}$), `-> Degraded` (Level 9), `-> Fallback` (Levels 1–7, or Level 8 hard). |
| **`Degraded`** | Applies **tightened-margin** box-saturated MR-CBF minimizer under $b_{\text{deg},k} = b_{\text{rob},k} + \eta_{\text{deg}}$ ($\eta_{\text{deg}} = \texttt{degraded\_margin\_eta} > 0$; conservative current derating in Case 5B; warning monitoring in Case 5C). | Tightened barrier margin $M_{\text{total}} + \eta_{\text{deg}}$ with $0 \le \delta_{\text{excess},\max} \le \eta_{\text{deg}}$ and ISSf transient excursion clearance $T_{\text{box,hi}} + \delta_{\text{excess},\max}/\gamma \le T_{\text{safe}}$. | `Degraded -> Degraded` (self-loop while Layer-2 warning persists below hard alarm and tightened box filter remains feasible), `-> Filtered` (warning clears below $1/\alpha_{\text{warn}}$ and $h_{\text{warn}}$ while CBF intervention remains active; resets `clean_dwell_count := 0`), `-> Nominal` (after $K_{\text{dwell}}$ consecutive hysteresis-clean steps), `-> Fallback` (immediately via Level 4 `filter_box_infeasible` if $a_k^\top u \ge b_{\text{deg},k}$ is Farkas-infeasible on the certified box, or upon any Level 1–7 / hard Level 8 trigger). |
| **`Fallback`** | Commands `rta_policy.fallback_action` (`emergency_shutdown`, `emergency_current_shutdown`, `emergency_feed_reduction_shutdown`, or `emergency_vent_and_quench`) permanently. | Safe shutdown latch; untrusted $u_{\text{nom},k}$ permanently disconnected. | `Fallback -> Fallback` only (absorbing latch; requires offline recalibration and newly verified M1/M4/M5 certificates). |

```mermaid
stateDiagram-v2
    [*] --> Nominal
    Nominal --> Filtered : Level 10 (CBF intervention, feasible)
    Filtered --> Filtered : Level 10 or dwell < K_dwell
    Filtered --> Nominal : >= K_dwell hysteresis-clean steps (margin >= eta_hyst)
    Nominal --> Degraded : Level 9 (Layer-2 drift warning)
    Filtered --> Degraded : Level 9 (Layer-2 drift warning)
    Degraded --> Degraded : Warning persists & tightened filter feasible
    Degraded --> Filtered : Warning clears while CBF intervention active
    Degraded --> Nominal : >= K_dwell hysteresis-clean steps (margin >= eta_hyst)
    Nominal --> Fallback : Levels 1-7 (or Level 8 hard)
    Filtered --> Fallback : Levels 1-7 (or Level 8 hard)
    Degraded --> Fallback : Levels 1-7 (incl. tightened Level 4 Farkas) or Level 8 hard
    Fallback --> Fallback : Absorbing Latch (offline recalibration + new cert required)
```

#### Closed Ordered Trigger Precedence Enum (Levels 1 to 10, Highest Severity First)

When multiple fault or intervention conditions fire at the same step $k$, the automaton deterministically selects `primary_trigger` as the lowest-index (highest-severity) active trigger in this closed 10-element ordered enum:

| Precedence | Trigger Code | Mathematical / Telemetry Condition | Resulting Mode Transition |
| :---: | :--- | :--- | :--- |
| **1** | `safety_envelope_breach` | Hard physical safety ceiling $h_{\text{env}}(\hat{x}_k) \le 0$ ($T \ge 365\ \text{K}$, $V \ge V_{\max}$, or $P \ge P_{\max}$; reachable in Case 5A under a single-step excursion crossing both the domain-box ceiling `357 K`/`336 K` and `365 K`, or directly in Cases 5B/5C where no inner certified box precedes the ceiling) | Immediate absorbing `Fallback` (`rejected_assumption_violation`) |
| **2** | `domain_box_exit` | State $\hat{x}_k$ or its single-step Gronwall tube exits the certified operating domain box (validity guard `[12/25, 51/100] × [353, 357] K` in Regime A or `[4/5, 19/20] × [318, 336] K` in Regime B; **not** a forward-invariant set) | Immediate absorbing `Fallback` (`certified_fallback_latched`; or offline handoff to a newly certified phase/box) |
| **3** | `layer1_discrepancy_breach` | $|e_k| > \Delta_{1,k}$ (time-indexed Gronwall bound $\Delta_{1,k}$ in 5A Regime A, time-uniform ISS bound $\Delta_1^{\text{ISS}}$ in 5A Regime B, or constant empirical baseline $\Delta_1$ in 5B/5C) | Immediate absorbing `Fallback` (`rejected_assumption_violation`) |
| **4** | `filter_box_infeasible` | Single-face Farkas witness $\Phi_{\max}(a_k, \ell, \bar{u}) < b_{\text{active},k}$ ($b_{\text{rob},k}$ in `Nominal`/`Filtered`, or $b_{\text{deg},k}$ in `Degraded`) naming `barrier_id` | Immediate absorbing `Fallback` (`certified_fallback_latched`) |
| **5** | `dropout_or_staleness_exceeded` | Consecutive dropouts $m_k > m_{\max}$ or data age $> \text{max\_age\_min}$ | Immediate absorbing `Fallback` (`certified_fallback_latched`) |
| **6** | `stuck_sensor_fault` | Exact zero-variation stuck-sensor window over locked $K_{\text{stuck}}$ active samples (`5A`: `3`, `5B`: `5`, `5C`: `4`) | Immediate absorbing `Fallback` (`certified_fallback_latched`) |
| **7** | `layer2_betting_alarm` | Floored betting wealth $W'_k \ge 1/\alpha_{\text{alarm}}$ | Immediate absorbing `Fallback` (`certified_fallback_latched`) |
| **8** | `layer2_cusum_alarm` | CUSUM statistic $S_k \ge h_{\text{alarm}}$ | `Degraded` by default (`cusum_triggers_hard_fallback == false`); absorbing `Fallback` only if explicitly enabled |
| **9** | `layer2_drift_warning` | $W'_k \ge 1/\alpha_{\text{warn}}$ or $S_k \ge h_{\text{warn}}$ (below hard alarm) | `Degraded` (resets `clean_dwell_count := 0`) |
| **10** | `cbf_filter_intervention` | $u_{\text{nom},k} \notin \mathcal{U}_{\text{safe},k}$ while $\mathcal{U}_{\text{safe},k} \neq \emptyset$ ($u_k^* \neq u_{\text{nom},k}$) | `Filtered` (or remains `Degraded` if Level 9 active; resets `clean_dwell_count := 0`) |

#### Formal Supervisory Transition Invariants
1. **Absorbing Fallback Latch (`fallback_is_absorbing_latch`)**: Once `mode == Fallback`, every subsequent runtime step MUST remain in `Fallback` (`mode' == Fallback`) and command the configured safe fallback action (`emergency_shutdown` for Case 5A matching M4 `ag-4C-cert-canonical`, `emergency_current_shutdown` for Case 5B, `emergency_feed_reduction_shutdown` for Case 5C, or `emergency_vent_and_quench` where configured). Returning to `Nominal`, `Filtered`, or `Degraded` is **impossible** within runtime execution and requires offline recalibration plus newly verified Module 1/4/5 certificates.
2. **Anti-Chattering Hysteresis & Dwell (`filtered_to_nominal_respects_hysteresis_and_dwell`)**: A step $k$ counts as *hysteresis-clean* iff no trigger `1..10` is active AND the nominal command satisfies the active tightened barrier with strict interior hysteresis slack $a_k^\top u_{\text{nom},k} - b_{\text{rob},k} \ge \eta_{\text{hyst}} > 0$ (when CBF filtering is active) AND Layer-2 statistics are strictly below warning levels ($W'_k < 1/\alpha_{\text{warn}}$, $S_k < h_{\text{warn}}$). Returning from `Filtered` or `Degraded` to `Nominal` requires `clean_dwell_count >= K_dwell` consecutive hysteresis-clean steps; any non-clean step resets `clean_dwell_count := 0`. If Layer-2 warnings clear while CBF intervention persists, `Degraded` transitions cleanly to `Filtered` with `clean_dwell_count := 0`.

---

## 3. Normative Sidecar Schemas & Lean 4 `v4.36.0` Verification Design

### 3.1 Immutable Upstream Schemas & Zero-Mutation Boundary

Module 5 preserves verbatim and untouched:
- all six immutable Module 0 `@1` schemas (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) from [docs/m0_baseline.md](m0_baseline.md) Section 4.2;
- both Module 3 `@1` schemas (`guardrail_spec@1`, `guardrail_cert@1`);
- all three Module 4 `@1` schemas (`protocol_spec@1`, `protocol_cert@1`, `protocol_ag_contract@1`);
- upstream `FormalControl/FormalControl` (`HEAD = 31578b895c2adef39962ae1d083af10fedde10d7`).

### 3.2 Three Additive Draft 2020-12 Sidecar Schemas (`modules/m5_online_safety_filters/schemas/`)

All three additive schemas use FormalChemLab's canonical reduced integer-pair exact rational encoding `{"num": <int>, "den": <int >= 1>}` ($\gcd(|\text{num}|, \text{den}) = 1$, exact zero as `{"num": 0, "den": 1}`, zero binary floats) and enforce `"additionalProperties": false` on every fixed-key object, with value-typed schemas constraining the three open evidence/residual maps (`per_channel_max_abs_residuals`, `rational_evidence`, and `symbolic_evidence`). `contracts_m5.py` validates all three new schemas plus any consumed M0 `@1` / M4 `@1` records.

#### Cross-Field Invariant Matrix (Enforced by `contracts_m5.py`)

| Schema / Field Dimension | Allowed Values / Bindings | Mandatory Cross-Field Invariant |
| :--- | :--- | :--- |
| `safety_filter_spec@1`: `benchmark_case` × `filter_domain` | `5A` $\leftrightarrow$ `exothermic_cstr_closed_loop`; `5B` $\leftrightarrow$ `aem_electrolyzer_voltage_derating`; `5C` $\leftrightarrow$ `miniplant_multisensor_monitoring` | 1-to-1 bijection enforced; `spec_id` MUST be unique across a run. |
| `safety_filter_spec@1`: `source_format` × `provenance_tier` | `m4_ag_contract_handoff` $\leftrightarrow$ `simulated_benchmark`; `real_electrolyzer_csv` / `real_miniplant_csv` $\leftrightarrow$ `real_experimental_time_series`; `synthetic_fault_injection` $\to$ `synthetic_fault_over_simulated_benchmark` (`5A`) or `synthetic_fault_over_real_data` (`5B`/`5C`) | Exact domain-scoped binding between `spec.source_format` and `cert.provenance_tier` / `event.provenance_tier`. |
| `safety_filter_spec@1`: Foreign-key & M4/M1 provenance binding | `ag_contract_id`, `linked_m4_contract_ref`, `discrepancy_cert_id`, `linked_m1_audit_ref`, `mechanism_ref_id`, `graph_sha256` | Bidirectional nullity & identity: `ag_contract_id == null` iff `linked_m4_contract_ref == null` (when non-null, `ag_contract_id == linked_m4_contract_ref.ag_contract_id`); `discrepancy_cert_id == null` iff `linked_m1_audit_ref == null` (when non-null, `discrepancy_cert_id == linked_m1_audit_ref.discrepancy_cert_id`); `mechanism_ref_id == null` iff `graph_sha256 == null` (and when non-null, `graph_sha256` MUST match any linked mechanism digest). For `benchmark_case == "5A"`, ALL FOUR M4/M1 references MUST be non-null (`ag_contract_id == "ag-4C-cert-canonical"`, `discrepancy_cert_id == "cstr-single_hold"` — the M1 audit budget key matching M4's convention, anchored by `linked_m1_audit_ref.audit_sha256 == "4e65a6c6f6fb16fd36c95f779b5e609f5dcb5d397226a153ce3ffe57efb3b163"`). |
| `safety_filter_spec@1`: Exact Case 5A M4/M1 `cbf_budget`, Regime A/B & `fallback_action` bindings | `cbf_parameters`, `input_channels`, `sampling_and_timing`, `rta_policy` | Whenever `linked_m4_contract_ref != null`, `rta_policy.fallback_action` MUST equal `linked_m4_contract.emergency_fallback_trigger.action` (`"emergency_shutdown"`). For **Regime A** Case 5A (`5A-01`, `5A-02`, `5A-04`, `5A-05`, `5A-06`; identified by `layer1_bound_mode == "time_indexed_gronwall"`), all nullable M4/M1 fields in `cbf_parameters` (`tc_ref`, `d_x_m1`, `field_lipschitz_Lf`, `nominal_residual_loss_m1`, `cbf_residual_ref`, `cbf_margin`, `held_margin`, `certified_box_floor`, `certified_box_ceiling`) MUST be non-null and bind verbatim: `input_channels[0].{u_min, u_max, certified_u_min, certified_u_max, lipschitz_Lu, actuator_bound} == {280, 370, 579/2, 581/2, 500/239, 1/2}`, `sampling_and_timing.tau_min == 1/50`, `cbf_parameters.{gamma, tc_ref, d0, d_x_m1, sensor_bound, field_lipschitz_Lf, lipschitz_Lx, nominal_residual_loss_m1, delta_cert, cbf_residual_ref, cbf_margin, held_margin, safety_envelope_ceiling, certified_box_floor, certified_box_ceiling} == {2, 290, 1/5, 11946171/20000000, 3/10, 1459094519/100000000, 624944749/50000000, 44778843/50000000, 127180493/100000000, 1224142387/100000000, 891398760861647119/239000000000000000, 373394513051647119/239000000000000000, 365, 353, 357}` (where `353/357` is the Level-2 domain-box validity guard and `365` is the single-face CBF barrier $h(T) = 365 - T$), with `d_x_m1 <= d_x_eff` and `nominal_residual_loss_m1 <= nominal_residual_loss_tau_eff_max` (both exact equalities iff `tau_eff_max_min == tau_min`; whenever `tau_eff_max_min > tau_min`, e.g., `5A-06` with $d = 1/50\ \text{min}$, both `d_x_eff` and `nominal_residual_loss_tau_eff_max` are freshly interval-computed over `tau_eff_max_min`, and `assumed_runtime_parameters` explicitly pins the pre-hold actuator input `u_{-1} = 290 K` applied over $[t_0, t_0 + d]$). For **Regime B** Case 5A (`5A-03` 1-D 40-step synthetic accelerated $UA$ degradation ramp and `5A-07` 2-D `(Tc, F_feed)` weighted KKT; identified by `layer1_bound_mode == "time_uniform_iss"`), `cbf_parameters` binds freshly interval-certified equilibrium constants over `[4/5, 19/20] mol/L × [318, 336] K` around `(0.87725 mol/L, 324.4754 K)` at `u_eq = 300 K` (`tc_ref == 300`, `certified_box_floor == 318`, `certified_box_ceiling == 336`, `safety_envelope_ceiling == 365`, `d_x_m1 == null`, `nominal_residual_loss_m1 == null`), declared explicitly in `assumed_runtime_parameters`; in `5A-07`, `input_dimension == 2`, `input_channels[0]` binds jacket temperature in `K`, and `input_channels[1]` binds `[F_min, F_max]` in `L/min`. |
| `safety_filter_spec@1`: Input channels, `tau_eff_max` pre-commitment, `cbf_parameters`, units & ISSf | `input_dimension`, `input_channels`, `cbf_parameters`, `sampling_and_timing` | `len(input_channels) == input_dimension`; all `channel_id` unique. For Cases `5A` and `5B`, `input_dimension >= 1` and `cbf_parameters != null`; for monitor-only Case `5C` (`filter_domain == "miniplant_multisensor_monitoring"`), `input_dimension == 0`, `input_channels == []`, and `cbf_parameters == null`. Every channel satisfies `u_min <= certified_u_min <= certified_u_max <= u_max`, `lipschitz_Lu >= 0`, `actuator_bound >= 0`, `qp_weight > 0`. Timing satisfies `tau_min > 0`, `0 <= delay_max_min <= tau_min`, `max_consecutive_dropouts >= 0`, `max_age_min == (max_consecutive_dropouts + 1) * tau_min`, and `tau_eff_max_min == max_age_min + delay_max_min`. The safety filter MUST ALWAYS evaluate $M_{\text{total}} = L_x d_{X,\text{eff}} + \sum_i L_{u,i} d_{u,i} + \nu_{\text{nom}}(\tau_{\text{eff}}^{\max}) + \delta$ using `d_x_eff` and `nominal_residual_loss_tau_eff_max` computed over the worst-case pre-committed horizon `tau_eff_max_min` (never unknown future $m_k$). When `cbf_parameters != null`: `gamma > 0`, `nominal_residual_loss_tau_eff_max >= 0`, `degraded_margin_eta > 0`, `0 <= issf_delta_excess_max <= degraded_margin_eta`, and if `certified_box_ceiling != null`, ISSf clearance `certified_box_ceiling + issf_delta_excess_max / gamma <= safety_envelope_ceiling` MUST hold; units satisfy Case `5A` $\to$ `delta_unit == "K/min"`, `state_unit == "K"`, `ceiling_unit == "K"`, `layer1_unit == "K"`; Case `5B` $\to$ `delta_unit == "mV"`, `state_unit == "mV"`, `ceiling_unit == "mV"`, `layer1_unit == "mV"`; Case `5C` $\to$ `layer1_unit == "dimensionless"`. |
| `safety_filter_spec@1`: Layer-1 mode/basis, betting deadband/rounding, CUSUM, stuck-sensor lock & RTA policy | `residual_monitor_config`, `rta_policy` | Exact `layer1_bound_mode` × `layer1_bound_basis` × case pairing: Case `5A` Regime A $\to$ `("time_indexed_gronwall", "m1_hard_bound")` with `layer1_delta_cert >= cbf_parameters.d0` (worst-case horizon ODE tube $d_{X,\text{ode}}(k_{\max}\tau)$ in `K`), `layer1_noise_margin >= cbf_parameters.sensor_bound`, and `0 <= betting_deadband < cbf_parameters.d0 + cbf_parameters.sensor_bound`; Case `5A` Regime B $\to$ `("time_uniform_iss", "iss_lyapunov_hard_bound")` with `layer1_delta_cert > 0` ($d_{\text{ISS}}(\delta_{\text{eq}})$ in `K`), `layer1_noise_margin >= cbf_parameters.sensor_bound`, and `0 <= betting_deadband < layer1_delta_cert + layer1_noise_margin`; Case `5B` $\to$ `("empirical_burnin_constant", "empirical_burnin_baseline")` with `layer1_delta_cert == cbf_parameters.delta_cert` (`mV`); Case `5C` $\to$ `("empirical_burnin_constant", "empirical_burnin_baseline")` (`dimensionless`). Locked per-case stuck-sensor watchdogs: Case `5A` $\to$ `stuck_sensor_window_k == 3`, `stuck_sensor_active_channels == ["T_reactor_K"]`; Case `5B` $\to$ `stuck_sensor_window_k == 5`, `stuck_sensor_active_channels == ["Ewe_mV"]`; Case `5C` $\to$ `stuck_sensor_window_k == 4`, `stuck_sensor_active_channels == ["T210_C", "T212_C", "PIC101_mbar", "M203_kg_per_h"]`. Across all cases: `layer1_delta_cert >= 0`, `layer1_noise_margin >= 0`, `0 <= betting_deadband < layer1_delta_cert + layer1_noise_margin`, `0 < betting_mu0 < 1`, `0 < betting_alpha_alarm < betting_alpha_warn < 1`, `betting_rounding_grid_den >= 1`; every `betting_grid` entry satisfies `0 <= lambda_rat < 1 / betting_mu0` and `weight_rat > 0`, with $\sum_j w_j = 1$; `cusum_slack_kappa >= 0`, `0 < cusum_h_warn < cusum_h_alarm`; `cusum_triggers_hard_fallback == false` by default; `dwell_steps_k >= 1`, `hysteresis_margin_eta > 0`, `fallback_is_absorbing == true`. Every `exact_rational` across all three schemas MUST satisfy $\gcd(|\text{num}|, \text{den}) = 1$. |
| `runtime_monitor_cert@1`: Complete 5-verdict, mode-count & latch consistency | `verdict`, `steps_evaluated`, `final_mode`, `fallback_latched`, `mode_counts`, `fallback_event_id`, `fallback_event_ids`, `first_fallback_step`, `first_fallback_trigger`, `absorbing_latch_preserved`, `hysteresis_dwell_preserved` | `cert.spec_id` MUST resolve to a validated `safety_filter_spec@1`; `cert.filter_domain == spec.filter_domain`; `mode_counts.Nominal + mode_counts.Filtered + mode_counts.Degraded + mode_counts.Fallback == steps_evaluated`. Exact invariants for all 5 verdicts: (1) `certified_nominal`: `final_mode == "Nominal"`, `fallback_latched == false`, `mode_counts.{Filtered, Degraded, Fallback} == {0, 0, 0}`, `fallback_event_id == null`, `fallback_event_ids == []` (`0` emitted `fallback_event@1` records), `first_fallback_step == null`, `first_fallback_trigger == null`; (2) `certified_filtered`: `final_mode ∈ {"Filtered", "Nominal"}`, `fallback_latched == false`, `mode_counts.Filtered >= 1`, `mode_counts.Degraded == 0`, `mode_counts.Fallback == 0`, `fallback_event_id == null`, `fallback_event_ids == []` (`0` emitted `fallback_event@1` records), `first_fallback_step == null`, `first_fallback_trigger == null`; (3) `certified_degraded`: `final_mode ∈ {"Degraded", "Filtered", "Nominal"}`, `fallback_latched == false`, `mode_counts.Degraded >= 1`, `mode_counts.Fallback == 0`, `fallback_event_id == null`, `fallback_event_ids == []` (`0` emitted `fallback_event@1` records; `Degraded` transitions are tracked in `mode_counts.Degraded` and `monitor_summary.{betting_warn_step, cusum_warn_step}`), `first_fallback_step == null`, `first_fallback_trigger == null`; (4) `certified_fallback_latched`: `final_mode == "Fallback"`, `fallback_latched == true`, `mode_counts.Fallback >= 1`, `fallback_event_id != null` (contained in non-empty `fallback_event_ids`), `0 <= first_fallback_step < steps_evaluated`, `first_fallback_trigger ∈ {domain_box_exit, filter_box_infeasible, dropout_or_staleness_exceeded, stuck_sensor_fault, layer2_betting_alarm, layer2_cusum_alarm}`; (5) `rejected_assumption_violation`: `final_mode == "Fallback"`, `fallback_latched == true`, `mode_counts.Fallback >= 1`, `fallback_event_id != null` (contained in non-empty `fallback_event_ids`), `0 <= first_fallback_step < steps_evaluated`, `first_fallback_trigger ∈ {safety_envelope_breach, layer1_discrepancy_breach}`. On all 5 verdicts emitted by verified runs, `absorbing_latch_preserved == true` and `hysteresis_dwell_preserved == true`. |
| `runtime_monitor_cert@1`: Weighted KKT, named-barrier `first_farkas_witness`, per-channel residuals & Lean status | `filter_summary`, `monitor_summary`, `lean_theorem_name`, `lean_status` | If `kkt_witness_sample != null`, all vector fields (`u_nom`, `u_star`, `qp_weights`, `mu_lo`, `mu_hi`, `a_vec`) MUST have length `spec.input_dimension`, `qp_weights[i] == spec.input_channels[i].qp_weight > 0`, `lambda_star >= 0`, `mu_lo[i] >= 0`, `mu_hi[i] >= 0`, and exact weighted KKT stationarity $w_i(u_i^* - u_{\text{nom},i}) - \lambda^* a_i - \mu_{\text{lo},i}^* + \mu_{\text{hi},i}^* = 0$, primal box/half-space feasibility, and exact complementary slackness MUST hold. If `first_farkas_witness != null`, `barrier_id` MUST be a non-empty string naming the exact infeasible barrier (e.g., `"thermal_runaway_365K"` in Case 5A, `"voltage_ceiling"` in Case 5B), `len(a_vec) == spec.input_dimension`, `phi_max < b_rob`, `deficit == b_rob - phi_max > 0`, and when `first_fallback_trigger == "filter_box_infeasible"`, `first_farkas_witness.step_index == first_fallback_step`. For Case `5C`, `monitor_summary.per_channel_max_abs_residuals` MUST contain all 4 sensor banks (`heater_tracking`, `column_thermal_parity`, `mass_balance_parity`, `pressure_margin`) and `max_abs_residual == max(per_channel_max_abs_residuals.values())`. `lean_status == "verified"` iff `lean_theorem_name != null` AND actual `lake build` + `#print axioms` audit succeeded with zero `sorry`, zero custom `axiom`, and zero `native_decide`. |
| `fallback_event@1`: Trigger precedence, latch & foreign keys | `event_id`, `spec_id`, `cert_id`, `previous_mode`, `new_mode`, `active_triggers`, `primary_trigger`, `latch_engaged`, `fallback_action_commanded`, `recalibration_required` | Emitted strictly upon latching `new_mode == "Fallback"` (never for `Nominal`, `Filtered`, or `Degraded`). `event_id` MUST be unique and referenced by its parent `cert.fallback_event_ids`; `spec_id` and `cert_id` MUST match; `primary_trigger` MUST equal the highest-severity trigger in `active_triggers` under exact precedence order `1..10` and belong to levels `1..7` (or level `8` with `spec.residual_monitor_config.cusum_triggers_hard_fallback == true`). Requires `new_mode == "Fallback"`, `latch_engaged == true`, `recalibration_required == true`, and `fallback_action_commanded == spec.rta_policy.fallback_action`. |

#### 1. `safety_filter_spec@1` (`schemas/safety_filter_spec.v1.schema.json`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "safety_filter_spec@1",
  "type": "object",
  "additionalProperties": false,
  "$defs": {
    "exact_rational": {
      "type": "object",
      "additionalProperties": false,
      "required": ["num", "den"],
      "properties": {
        "num": { "type": "integer" },
        "den": { "type": "integer", "minimum": 1 }
      }
    },
    "monitor_unit": {
      "type": "string",
      "enum": ["K", "K/min", "mV", "V", "C", "mbar", "kg/h", "dimensionless"]
    },
    "actuator_unit": {
      "type": "string",
      "enum": ["K", "A/cm2", "L/min", "kg/h", "mbar", "V", "dimensionless"]
    },
    "input_box_channel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "channel_id",
        "u_min",
        "u_max",
        "certified_u_min",
        "certified_u_max",
        "lipschitz_Lu",
        "actuator_bound",
        "qp_weight",
        "unit"
      ],
      "properties": {
        "channel_id": { "type": "string", "minLength": 1 },
        "u_min": { "$ref": "#/$defs/exact_rational" },
        "u_max": { "$ref": "#/$defs/exact_rational" },
        "certified_u_min": { "$ref": "#/$defs/exact_rational" },
        "certified_u_max": { "$ref": "#/$defs/exact_rational" },
        "lipschitz_Lu": { "$ref": "#/$defs/exact_rational" },
        "actuator_bound": { "$ref": "#/$defs/exact_rational" },
        "qp_weight": { "$ref": "#/$defs/exact_rational" },
        "unit": { "$ref": "#/$defs/actuator_unit" }
      }
    },
    "betting_grid_entry": {
      "type": "object",
      "additionalProperties": false,
      "required": ["lambda_rat", "weight_rat"],
      "properties": {
        "lambda_rat": { "$ref": "#/$defs/exact_rational" },
        "weight_rat": { "$ref": "#/$defs/exact_rational" }
      }
    },
    "linked_m4_contract_ref": {
      "type": "object",
      "additionalProperties": false,
      "required": ["ag_contract_id", "contract_path", "contract_sha256"],
      "properties": {
        "ag_contract_id": { "type": "string", "minLength": 1 },
        "contract_path": { "type": "string", "minLength": 1 },
        "contract_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" }
      }
    },
    "linked_m1_audit_ref": {
      "type": "object",
      "additionalProperties": false,
      "required": ["audit_path", "audit_sha256", "discrepancy_cert_id"],
      "properties": {
        "audit_path": { "type": "string", "minLength": 1 },
        "audit_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
        "discrepancy_cert_id": { "type": "string", "minLength": 1 }
      }
    }
  },
  "required": [
    "schema",
    "spec_id",
    "benchmark_case",
    "filter_domain",
    "source_format",
    "source_manifest_sha256",
    "ag_contract_id",
    "linked_m4_contract_ref",
    "discrepancy_cert_id",
    "linked_m1_audit_ref",
    "mechanism_ref_id",
    "graph_sha256",
    "input_dimension",
    "input_channels",
    "sampling_and_timing",
    "cbf_parameters",
    "residual_monitor_config",
    "rta_policy",
    "assumed_runtime_parameters"
  ],
  "properties": {
    "schema": { "const": "safety_filter_spec@1" },
    "spec_id": { "type": "string", "minLength": 1 },
    "benchmark_case": { "type": "string", "enum": ["5A", "5B", "5C"] },
    "filter_domain": {
      "type": "string",
      "enum": [
        "exothermic_cstr_closed_loop",
        "aem_electrolyzer_voltage_derating",
        "miniplant_multisensor_monitoring"
      ]
    },
    "source_format": {
      "type": "string",
      "enum": [
        "m4_ag_contract_handoff",
        "real_electrolyzer_csv",
        "real_miniplant_csv",
        "synthetic_fault_injection"
      ]
    },
    "source_manifest_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
    "ag_contract_id": { "type": ["string", "null"], "minLength": 1 },
    "linked_m4_contract_ref": {
      "oneOf": [
        { "type": "null" },
        { "$ref": "#/$defs/linked_m4_contract_ref" }
      ]
    },
    "discrepancy_cert_id": { "type": ["string", "null"], "minLength": 1 },
    "linked_m1_audit_ref": {
      "oneOf": [
        { "type": "null" },
        { "$ref": "#/$defs/linked_m1_audit_ref" }
      ]
    },
    "mechanism_ref_id": { "type": ["string", "null"], "minLength": 1 },
    "graph_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}$" },
    "input_dimension": { "type": "integer", "minimum": 0 },
    "input_channels": {
      "type": "array",
      "minItems": 0,
      "items": { "$ref": "#/$defs/input_box_channel" }
    },
    "sampling_and_timing": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "tau_min",
        "delay_max_min",
        "max_consecutive_dropouts",
        "max_age_min",
        "tau_eff_max_min",
        "time_unit"
      ],
      "properties": {
        "tau_min": { "$ref": "#/$defs/exact_rational" },
        "delay_max_min": { "$ref": "#/$defs/exact_rational" },
        "max_consecutive_dropouts": { "type": "integer", "minimum": 0 },
        "max_age_min": { "$ref": "#/$defs/exact_rational" },
        "tau_eff_max_min": { "$ref": "#/$defs/exact_rational" },
        "time_unit": { "type": "string", "minLength": 1 }
      }
    },
    "cbf_parameters": {
      "oneOf": [
        { "type": "null" },
        {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "gamma",
            "tc_ref",
            "d0",
            "d_x_m1",
            "d_x_eff",
            "sensor_bound",
            "field_lipschitz_Lf",
            "lipschitz_Lx",
            "nominal_residual_loss_m1",
            "nominal_residual_loss_tau_eff_max",
            "delta_cert",
            "delta_unit",
            "state_unit",
            "cbf_residual_ref",
            "cbf_margin",
            "held_margin",
            "issf_delta_excess_max",
            "degraded_margin_eta",
            "safety_envelope_ceiling",
            "certified_box_floor",
            "certified_box_ceiling",
            "ceiling_unit"
          ],
          "properties": {
            "gamma": { "$ref": "#/$defs/exact_rational" },
            "tc_ref": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "d0": { "$ref": "#/$defs/exact_rational" },
            "d_x_m1": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "d_x_eff": { "$ref": "#/$defs/exact_rational" },
            "sensor_bound": { "$ref": "#/$defs/exact_rational" },
            "field_lipschitz_Lf": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "lipschitz_Lx": { "$ref": "#/$defs/exact_rational" },
            "nominal_residual_loss_m1": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "nominal_residual_loss_tau_eff_max": { "$ref": "#/$defs/exact_rational" },
            "delta_cert": { "$ref": "#/$defs/exact_rational" },
            "delta_unit": { "$ref": "#/$defs/monitor_unit" },
            "state_unit": { "$ref": "#/$defs/monitor_unit" },
            "cbf_residual_ref": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "cbf_margin": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "held_margin": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "issf_delta_excess_max": { "$ref": "#/$defs/exact_rational" },
            "degraded_margin_eta": { "$ref": "#/$defs/exact_rational" },
            "safety_envelope_ceiling": { "$ref": "#/$defs/exact_rational" },
            "certified_box_floor": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "certified_box_ceiling": {
              "oneOf": [
                { "type": "null" },
                { "$ref": "#/$defs/exact_rational" }
              ]
            },
            "ceiling_unit": { "$ref": "#/$defs/monitor_unit" }
          }
        }
      ]
    },
    "residual_monitor_config": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "layer1_bound_mode",
        "layer1_bound_basis",
        "layer1_delta_cert",
        "layer1_noise_margin",
        "layer1_unit",
        "betting_deadband",
        "betting_mu0",
        "betting_alpha_warn",
        "betting_alpha_alarm",
        "betting_rounding_grid_den",
        "betting_grid",
        "cusum_slack_kappa",
        "cusum_h_warn",
        "cusum_h_alarm",
        "cusum_triggers_hard_fallback",
        "stuck_sensor_window_k",
        "stuck_sensor_active_channels"
      ],
      "properties": {
        "layer1_bound_mode": {
          "type": "string",
          "enum": [
            "time_indexed_gronwall",
            "time_uniform_iss",
            "empirical_burnin_constant"
          ]
        },
        "layer1_bound_basis": {
          "type": "string",
          "enum": [
            "m1_hard_bound",
            "iss_lyapunov_hard_bound",
            "empirical_burnin_baseline"
          ]
        },
        "layer1_delta_cert": { "$ref": "#/$defs/exact_rational" },
        "layer1_noise_margin": { "$ref": "#/$defs/exact_rational" },
        "layer1_unit": { "$ref": "#/$defs/monitor_unit" },
        "betting_deadband": { "$ref": "#/$defs/exact_rational" },
        "betting_mu0": { "$ref": "#/$defs/exact_rational" },
        "betting_alpha_warn": { "$ref": "#/$defs/exact_rational" },
        "betting_alpha_alarm": { "$ref": "#/$defs/exact_rational" },
        "betting_rounding_grid_den": { "type": "integer", "minimum": 1 },
        "betting_grid": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/betting_grid_entry" }
        },
        "cusum_slack_kappa": { "$ref": "#/$defs/exact_rational" },
        "cusum_h_warn": { "$ref": "#/$defs/exact_rational" },
        "cusum_h_alarm": { "$ref": "#/$defs/exact_rational" },
        "cusum_triggers_hard_fallback": { "type": "boolean" },
        "stuck_sensor_window_k": { "type": "integer", "minimum": 2 },
        "stuck_sensor_active_channels": {
          "type": "array",
          "items": { "type": "string", "minLength": 1 }
        }
      }
    },
    "rta_policy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "dwell_steps_k",
        "hysteresis_margin_eta",
        "fallback_is_absorbing",
        "fallback_action"
      ],
      "properties": {
        "dwell_steps_k": { "type": "integer", "minimum": 1 },
        "hysteresis_margin_eta": { "$ref": "#/$defs/exact_rational" },
        "fallback_is_absorbing": { "const": true },
        "fallback_action": {
          "type": "string",
          "enum": [
            "emergency_shutdown",
            "emergency_vent_and_quench",
            "emergency_current_shutdown",
            "emergency_feed_reduction_shutdown"
          ]
        }
      }
    },
    "assumed_runtime_parameters": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["parameter", "value", "unit", "basis"],
        "properties": {
          "parameter": { "type": "string", "minLength": 1 },
          "value": {
            "oneOf": [
              { "$ref": "#/$defs/exact_rational" },
              { "type": "string", "minLength": 1 },
              { "type": "boolean" }
            ]
          },
          "unit": { "type": "string", "minLength": 1 },
          "basis": { "type": "string", "minLength": 1 }
        }
      }
    }
  }
}
```

#### 2. `runtime_monitor_cert@1` (`schemas/runtime_monitor_cert.v1.schema.json`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "runtime_monitor_cert@1",
  "type": "object",
  "additionalProperties": false,
  "$defs": {
    "exact_rational": {
      "type": "object",
      "additionalProperties": false,
      "required": ["num", "den"],
      "properties": {
        "num": { "type": "integer" },
        "den": { "type": "integer", "minimum": 1 }
      }
    },
    "rta_mode": {
      "type": "string",
      "enum": ["Nominal", "Filtered", "Degraded", "Fallback"]
    },
    "trigger_code": {
      "type": "string",
      "enum": [
        "safety_envelope_breach",
        "domain_box_exit",
        "layer1_discrepancy_breach",
        "filter_box_infeasible",
        "dropout_or_staleness_exceeded",
        "stuck_sensor_fault",
        "layer2_betting_alarm",
        "layer2_cusum_alarm",
        "layer2_drift_warning",
        "cbf_filter_intervention"
      ]
    },
    "kkt_witness": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "step_index",
        "u_nom",
        "u_star",
        "qp_weights",
        "lambda_star",
        "mu_lo",
        "mu_hi",
        "a_vec",
        "b_rob"
      ],
      "properties": {
        "step_index": { "type": "integer", "minimum": 0 },
        "u_nom": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/exact_rational" }
        },
        "u_star": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/exact_rational" }
        },
        "qp_weights": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/exact_rational" }
        },
        "lambda_star": { "$ref": "#/$defs/exact_rational" },
        "mu_lo": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/exact_rational" }
        },
        "mu_hi": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/exact_rational" }
        },
        "a_vec": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/exact_rational" }
        },
        "b_rob": { "$ref": "#/$defs/exact_rational" }
      }
    },
    "farkas_witness": {
      "type": "object",
      "additionalProperties": false,
      "required": ["step_index", "barrier_id", "a_vec", "b_rob", "phi_max", "deficit"],
      "properties": {
        "step_index": { "type": "integer", "minimum": 0 },
        "barrier_id": { "type": "string", "minLength": 1 },
        "a_vec": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/$defs/exact_rational" }
        },
        "b_rob": { "$ref": "#/$defs/exact_rational" },
        "phi_max": { "$ref": "#/$defs/exact_rational" },
        "deficit": { "$ref": "#/$defs/exact_rational" }
      }
    }
  },
  "required": [
    "schema",
    "cert_id",
    "spec_id",
    "scenario_id",
    "filter_domain",
    "provenance_tier",
    "verdict",
    "steps_evaluated",
    "final_mode",
    "fallback_latched",
    "mode_counts",
    "filter_summary",
    "monitor_summary",
    "fallback_event_id",
    "fallback_event_ids",
    "first_fallback_step",
    "first_fallback_trigger",
    "absorbing_latch_preserved",
    "hysteresis_dwell_preserved",
    "lean_theorem_name",
    "lean_status"
  ],
  "properties": {
    "schema": { "const": "runtime_monitor_cert@1" },
    "cert_id": { "type": "string", "minLength": 1 },
    "spec_id": { "type": "string", "minLength": 1 },
    "scenario_id": { "type": "string", "minLength": 1 },
    "filter_domain": {
      "type": "string",
      "enum": [
        "exothermic_cstr_closed_loop",
        "aem_electrolyzer_voltage_derating",
        "miniplant_multisensor_monitoring"
      ]
    },
    "provenance_tier": {
      "type": "string",
      "enum": [
        "simulated_benchmark",
        "real_experimental_time_series",
        "synthetic_fault_over_real_data",
        "synthetic_fault_over_simulated_benchmark"
      ]
    },
    "verdict": {
      "type": "string",
      "enum": [
        "certified_nominal",
        "certified_filtered",
        "certified_degraded",
        "certified_fallback_latched",
        "rejected_assumption_violation"
      ]
    },
    "steps_evaluated": { "type": "integer", "minimum": 1 },
    "final_mode": { "$ref": "#/$defs/rta_mode" },
    "fallback_latched": { "type": "boolean" },
    "mode_counts": {
      "type": "object",
      "additionalProperties": false,
      "required": ["Nominal", "Filtered", "Degraded", "Fallback"],
      "properties": {
        "Nominal": { "type": "integer", "minimum": 0 },
        "Filtered": { "type": "integer", "minimum": 0 },
        "Degraded": { "type": "integer", "minimum": 0 },
        "Fallback": { "type": "integer", "minimum": 0 }
      }
    },
    "filter_summary": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "interventions_count",
        "infeasible_count",
        "box_violation_count",
        "min_cbf_margin_observed",
        "kkt_witness_sample",
        "first_farkas_witness"
      ],
      "properties": {
        "interventions_count": { "type": "integer", "minimum": 0 },
        "infeasible_count": { "type": "integer", "minimum": 0 },
        "box_violation_count": { "type": "integer", "minimum": 0 },
        "min_cbf_margin_observed": {
          "oneOf": [
            { "type": "null" },
            { "$ref": "#/$defs/exact_rational" }
          ]
        },
        "kkt_witness_sample": {
          "oneOf": [
            { "type": "null" },
            { "$ref": "#/$defs/kkt_witness" }
          ]
        },
        "first_farkas_witness": {
          "oneOf": [
            { "type": "null" },
            { "$ref": "#/$defs/farkas_witness" }
          ]
        }
      }
    },
    "monitor_summary": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "max_abs_residual",
        "per_channel_max_abs_residuals",
        "layer1_breach_count",
        "max_betting_wealth",
        "betting_warn_step",
        "betting_alarm_step",
        "max_cusum_stat",
        "cusum_warn_step",
        "cusum_alarm_step",
        "max_consecutive_dropouts_observed",
        "stuck_sensor_faults_count"
      ],
      "properties": {
        "max_abs_residual": { "$ref": "#/$defs/exact_rational" },
        "per_channel_max_abs_residuals": {
          "type": "object",
          "additionalProperties": { "$ref": "#/$defs/exact_rational" }
        },
        "layer1_breach_count": { "type": "integer", "minimum": 0 },
        "max_betting_wealth": { "$ref": "#/$defs/exact_rational" },
        "betting_warn_step": { "type": ["integer", "null"], "minimum": 0 },
        "betting_alarm_step": { "type": ["integer", "null"], "minimum": 0 },
        "max_cusum_stat": { "$ref": "#/$defs/exact_rational" },
        "cusum_warn_step": { "type": ["integer", "null"], "minimum": 0 },
        "cusum_alarm_step": { "type": ["integer", "null"], "minimum": 0 },
        "max_consecutive_dropouts_observed": { "type": "integer", "minimum": 0 },
        "stuck_sensor_faults_count": { "type": "integer", "minimum": 0 }
      }
    },
    "fallback_event_id": { "type": ["string", "null"], "minLength": 1 },
    "fallback_event_ids": {
      "type": "array",
      "uniqueItems": true,
      "items": { "type": "string", "minLength": 1 }
    },
    "first_fallback_step": { "type": ["integer", "null"], "minimum": 0 },
    "first_fallback_trigger": {
      "oneOf": [
        { "type": "null" },
        { "$ref": "#/$defs/trigger_code" }
      ]
    },
    "absorbing_latch_preserved": { "type": "boolean" },
    "hysteresis_dwell_preserved": { "type": "boolean" },
    "lean_theorem_name": { "type": ["string", "null"], "minLength": 1 },
    "lean_status": { "type": "string", "enum": ["verified", "not_run", "failed"] }
  }
}
```

#### 3. `fallback_event@1` (`schemas/fallback_event.v1.schema.json`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "fallback_event@1",
  "type": "object",
  "additionalProperties": false,
  "$defs": {
    "exact_rational": {
      "type": "object",
      "additionalProperties": false,
      "required": ["num", "den"],
      "properties": {
        "num": { "type": "integer" },
        "den": { "type": "integer", "minimum": 1 }
      }
    },
    "rta_mode": {
      "type": "string",
      "enum": ["Nominal", "Filtered", "Degraded", "Fallback"]
    },
    "trigger_code": {
      "type": "string",
      "enum": [
        "safety_envelope_breach",
        "domain_box_exit",
        "layer1_discrepancy_breach",
        "filter_box_infeasible",
        "dropout_or_staleness_exceeded",
        "stuck_sensor_fault",
        "layer2_betting_alarm",
        "layer2_cusum_alarm",
        "layer2_drift_warning",
        "cbf_filter_intervention"
      ]
    }
  },
  "required": [
    "schema",
    "event_id",
    "spec_id",
    "cert_id",
    "ag_contract_id",
    "discrepancy_cert_id",
    "provenance_tier",
    "step_index",
    "timestamp",
    "time_unit",
    "previous_mode",
    "new_mode",
    "active_triggers",
    "primary_trigger",
    "latch_engaged",
    "fallback_action_commanded",
    "rational_evidence",
    "symbolic_evidence",
    "recalibration_required",
    "summary"
  ],
  "properties": {
    "schema": { "const": "fallback_event@1" },
    "event_id": { "type": "string", "minLength": 1 },
    "spec_id": { "type": "string", "minLength": 1 },
    "cert_id": { "type": "string", "minLength": 1 },
    "ag_contract_id": { "type": ["string", "null"], "minLength": 1 },
    "discrepancy_cert_id": { "type": ["string", "null"], "minLength": 1 },
    "provenance_tier": {
      "type": "string",
      "enum": [
        "simulated_benchmark",
        "real_experimental_time_series",
        "synthetic_fault_over_real_data",
        "synthetic_fault_over_simulated_benchmark"
      ]
    },
    "step_index": { "type": "integer", "minimum": 0 },
    "timestamp": { "$ref": "#/$defs/exact_rational" },
    "time_unit": { "type": "string", "minLength": 1 },
    "previous_mode": { "$ref": "#/$defs/rta_mode" },
    "new_mode": { "const": "Fallback" },
    "active_triggers": {
      "type": "array",
      "minItems": 1,
      "uniqueItems": true,
      "items": { "$ref": "#/$defs/trigger_code" }
    },
    "primary_trigger": { "$ref": "#/$defs/trigger_code" },
    "latch_engaged": { "const": true },
    "fallback_action_commanded": {
      "type": "string",
      "enum": [
        "emergency_shutdown",
        "emergency_vent_and_quench",
        "emergency_current_shutdown",
        "emergency_feed_reduction_shutdown"
      ]
    },
    "rational_evidence": {
      "type": "object",
      "additionalProperties": { "$ref": "#/$defs/exact_rational" }
    },
    "symbolic_evidence": {
      "type": "object",
      "additionalProperties": {
        "oneOf": [
          { "type": "string", "minLength": 1 },
          { "type": "array", "items": { "type": "string", "minLength": 1 } }
        ]
      }
    },
    "recalibration_required": { "const": true },
    "summary": { "type": "string", "minLength": 1 }
  }
}
```

### 3.3 Lean 4 `v4.36.0` Verification Architecture (`modules/m5_online_safety_filters/lean/`)

All Lean files target `leanprover/lean4:v4.36.0` + Mathlib `v4.36.0` using a **single clean acyclic path dependency** in `modules/m5_online_safety_filters/lean/lakefile.toml` with `autoImplicit = false`: requiring **only** `FormalChemLabM4` at `path = "../../m4_protocol_as_proof/lean"`. Because `FormalChemLabM4` transitively depends on `FormalChemLabM3`, `FormalChemLabM1`, and Mathlib `v4.36.0`, all prior foundations (`CertFoundations`, `GuardrailFoundations`, `ProtocolFoundations`, and Mathlib) arrive with zero duplicate downloads and zero diamond ambiguity.

Every Lean file enforces Lean 4 `v4.36.0` `module` syntax (`module`, `public import`, `public section`, and `import all SafetyFilterFoundations` in generated certificates), explicit `set_option maxHeartbeats` budgets, **zero `sorry`**, **zero custom `axiom`**, **zero `native_decide`**, and standard axioms only (`[propext, Classical.choice, Quot.sound]`). Rational decision procedures follow `FormalControl`'s verified pattern (`attribute [local semireducible] Rat.add Rat.mul Rat.inv` + step-wise `decide` / `norm_num` / `linarith` so kernel reduction stays bounded and fast on CPU).

#### 1. Reusable Foundations (`SafetyFilterFoundations.lean`, namespace `FormalChemLab.M5`)

The foundation module proves **17 core public theorems** spanning all three pillars:

| Pillar | Theorem Name | Mathematical Statement & Proof Strategy |
| :--- | :--- | :--- |
| **Pillar 1** | `satHalfSpace1D_sound` | For `l <= u` and single-face barrier half-space constraint `(a, b)` (e.g., M1's exact upper thermal-runaway barrier `h(T) = 365 - T` intersected with the certified input box `[u_cert_min, u_cert_max]`), if `satHalfSpace1D a b l u uNom = .ok uStar`, then `l <= uStar ∧ uStar <= u ∧ a * uStar >= b`, and for every `v` satisfying those same inequalities, `(uStar - uNom)^2 <= (v - uNom)^2`. Proved by closed-form interval projection case splits and convexity (`nlinarith`). |
| **Pillar 1** | `single_step_tube_and_barrier_sound` | Whenever the current state and single-step Gronwall tube remain inside the certified domain box (monitored at runtime by Level-2 `domain_box_exit`, explicitly **not** assumed forward-invariant on Regime A because $\dot{c}_A < 0$), any 1-D filtered input `u* ∈ [u_lb, u_ub] ⊆ [u_cert_min, u_cert_max]` certified by `satHalfSpace1D_sound` guarantees `h(x(t)) = 365 - T(t) >= 0` across `[t_k + d, t_k + τ_eff_max]`; if the trajectory exits the certified domain box, Level-2 `domain_box_exit` latches `Fallback` (or hands off to a newly certified phase/box). |
| **Pillar 1** | `satHalfSpace_infeasible_iff` | For `lo i <= hi i` across $i \in \{1,\dots,m\}$, `phiMax a lo hi < b ↔ ¬ ∃ u, (∀ i, lo i <= u i ∧ u i <= hi i) ∧ dot a u >= b`. Forward direction sums coordinatewise upper bounds $a_i u_i \le \max(a_i \ell_i, a_i \bar{u}_i)$; reverse direction constructs the sign-aligned corner witness $u_i^* = \text{if } a_i \ge 0 \text{ then } \bar{u}_i \text{ else } \ell_i$. |
| **Pillar 1** | `boxQP_kkt_optimality_sound` | Given positive rational weights `w_i > 0` and an exact rational primal-dual KKT witness `(u*, λ*, μ_lo*, μ_hi*)` satisfying `checkWeightedBoxQPKKT = true` (primal box + half-space feasibility, dual non-negativity, exact weighted stationarity `w_i * (u*_i - uNom_i) - λ* * a_i - μ_lo*_i + μ_hi*_i = 0`, and exact complementary slackness), proves that for every feasible `v ∈ [l, u]` with `dot a v >= b`, `∑ w_i (u*_i - uNom_i)^2 <= ∑ w_i (v_i - uNom_i)^2` (and strictly `<` when `v ≠ u*`). Proved via the weighted quadratic expansion `∑ w_i (v_i - uNom_i)^2 - ∑ w_i (u*_i - uNom_i)^2 = ∑ w_i (v_i - u*_i)^2 + 2 ∑ w_i (u*_i - uNom_i)(v_i - u*_i)` and KKT substitution (`linarith`/`nlinarith`). |
| **Pillar 1** | `zoh_delay_mr_cbf_step_sound` | Given `d_x_m1 <= d_x_eff`, `nominal_residual_loss_m1 <= nominal_residual_loss_tau_eff_max`, and exact rational worst-case tightening margin `M_total = Lx * d_x_eff + ∑ Lu_i * dU_i + nomLoss_tau_eff_max + delta` evaluated over pre-committed `τ_eff_max = (m_max + 1)τ + d_max` (with `a·u* >= -Lf_h - γ·h + M_total`), proves via the explicit triangle inequality that under bounded state/measurement/delay tube deviation `dx <= d_x_eff`, per-channel actuator error `du_i <= dU_i`, inter-sample nominal loss `<= nomLoss_tau_eff_max`, and plant discrepancy `|w| <= delta`, the true inter-sample CBF residual remains nonnegative (`>= 0`) across the full worst-case **effective actuation interval `[t_k + d, t_k + τ_eff_max]`** (hence across `[t_k + d, t_k + (m_k + 1)τ + d]` for all `m_k <= m_max`), composing with `FormalChemLab.M1.robust_cbf_budget_nonneg`. |
| **Pillar 1** | `zoh_delay_mr_cbf_multi_step_sound` | Multi-step inductive delay-window composition: given (i) the initial safety hypothesis **`h(x(0)) >= 0`** together with a certified pre-hold input `u_{-1}` maintaining `h(x(t)) >= 0` on the initial delay window `[0, d]` at `t_0 = 0`, and (ii) single-step delay `0 <= d <= d_max <= τ` so each prior step's worst-case effective actuation interval `[t_{k-1} + d, t_{k-1} + τ_eff_max]` strictly covers `[t_k, t_k + d]` for every `m_{k-1} <= m_max`, concatenating adjacent intervals proves continuous forward invariance `∀ t >= 0, h(x(t)) >= 0` (up to the first latched `Fallback` step) with zero delay-window gap. |
| **Pillar 1** | `issf_inflated_set_invariance` | If `h` is differentiable on `[t0, t1]` with `h(t0) >= -δ_excess / γ` (`γ > 0`, `0 <= δ_excess <= δ_excess_max <= η_deg`) and `deriv h t + γ * h t >= -δ_excess` on `[t0, t1]`, then `h(t) >= -δ_excess / γ` for all `t ∈ [t0, t1]`; combined with `0 <= δ_excess_max <= η_deg` and the clearance invariant `T_box_hi + δ_excess_max / γ <= T_safe`, certifies that `Degraded`'s extra reserve `η_deg` absorbs bounded excesses up to `δ_excess_max` and transient excursions prior to `Fallback` latching cannot breach `T_safe = 365 K`. Proved via the integrating factor `e^{γ t} (h t + δ_excess / γ)` (`MonotoneOn`). |
| **Pillar 2** | `iss_lyapunov_ultimate_bound_sound` | Self-contained local quadratic ISS Lyapunov ultimate bound (using only `FormalChemLabM4` / Mathlib `v4.36.0`; citing `FormalControl`'s `ControlPaperLib/Stability/LyapunovAndISS.lean` [`fb49fd07080291504283044733f3108daa7e666b3b97e911c4a3ab5f442892c9`] strictly as conceptual reference): verifies a `2 × 2` rational symmetric positive-definite Lyapunov matrix $P \in \mathbb{Q}^{2 \times 2}$ via exact Sylvester minors $P_{00} > 0, \det P > 0$, decay rate $\lambda > 0$, and disturbance gain $\beta \ge 0$ over the entire Regime B box `[4/5, 19/20] × [318, 336] K` to derive $\|e(t)\|_2 \le d_{\text{ISS}}(\delta_{\text{eq}})$ for all $t \ge 0$, supplying Regime B's time-uniform Layer-1 bound $\Delta_1^{\text{ISS}} = d_{\text{ISS}}(\delta_{\text{eq}}) + \varepsilon_y$. |
| **Pillar 2** | `layer1_discrepancy_breach_refutes_model` | Contrapositive refutation: if `ModelAssumptions` implies `|e_k| <= Δ_{1,k}` under the pure open-loop nominal predictor (time-indexed Gronwall bound `Δ_{1,k} = d_{X,ode}(kτ, d_0, δ_cert) + ε_y + ε_disc(k)` on Regime A, or time-uniform quadratic ISS Lyapunov bound `Δ_1^{ISS} = d_ISS(δ_eq) + ε_y` certified by `iss_lyapunov_ultimate_bound_sound` on Regime B) and exact rational replay observes `|e_k| > Δ_{1,k}`, then `¬ ModelAssumptions`. Generalizes `FormalChemLab.M1.linear_discrepancy_falsification` to closed-loop runtime trajectories. |
| **Pillar 2** | `ville_maximal_ineq_v436` | Self-contained finite-horizon discrete-time Ville maximal inequality in Lean 4 `v4.36.0` (inspired by Howard et al. 2021, Waudby-Smith & Ramdas 2024, `FormalControl`'s `ville_inequality_finite`, and `Robby955/FormalSLT` without adding external Lake dependencies): for a nonnegative supermartingale $(W_k)_{0 \le k \le n}$ with $W_0 = 1$ on a probability space with stopped process at $\tau = \inf\{k \le n : W_k \ge c\} \wedge n$, proves $\mathbb{P}(\exists k \le n, W_k \ge c) \le \mathbb{E}[W_0] / c = 1/c$ for every $c > 0$ via optional stopping $\mathbb{E}[W_\tau] \le \mathbb{E}[W_0]$ and Markov's inequality. |
| **Pillar 2** | `floored_supermartingale_step` | Proves that step-wise conservative floor rounding $W_k'^{(j)} = \lfloor W_{k-1}'^{(j)} (1 + \lambda_j(Z_k - \mu_0)) \rfloor_G$ on any positive integer grid denominator $G \ge 1$ preserves nonnegativity ($W_k'^{(j)} \ge 0$), bounds every step denominator to $\le G$, and satisfies $\mathbb{E}_{H_0}[W_k'^{(j)} \mid \mathcal{F}_{k-1}] \le W_{k-1}'^{(j)}$ whenever $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$ (since $\lfloor x \rfloor_G \le x$ pointwise). |
| **Pillar 2** | `ratBettingWealth_supermartingale_and_typeI` | Tier-1 probabilistic guarantee: composes `floored_supermartingale_step` and `ville_maximal_ineq_v436` for the exact-rational floored finite-grid betting mixture $W'_k = \sum_{j=1}^K w_j W_k'^{(j)}$ with $Z_i \in [0, 1]$, $0 \le \lambda_j < 1/\mu_0$, $w_j > 0$, $\sum w_j = 1$: proves (a) $W'_k \ge 0$ deterministically with bounded denominators, and (b) **strictly conditional on $\mathbb{E}_{H_0}[Z_i \mid \mathcal{F}_{i-1}] \le \mu_0$**, $(W'_k)$ is a nonnegative supermartingale with $W'_0 = 1$ satisfying $\mathbb{P}_{H_0}(\exists k \le n, W'_k \ge 1/\alpha) \le \alpha$. |
| **Pillar 2** | `ratBetting_and_cusum_trace_replay_sound` | Tier-2 deterministic replay guarantee (used for Cases 5A, 5B, and 5C): proves that the computable exact-rational evaluator `replayMonitorTrace` computes the exact floored wealth sequence $W'_k \in \mathbb{Q}_{\ge 0}$ and CUSUM sequence $S_k = \max(0, S_{k-1} + |e_k| - \kappa) \in \mathbb{Q}_{\ge 0}$, and that every returned warning/alarm index is the exact minimal step where $W'_k \ge 1/\alpha_{\text{warn/alarm}}$ or $S_k \ge h_{\text{warn/alarm}}$. |
| **Pillar 3** | `infeasibility_or_breach_implies_fallback` | Proves that for any RTA step receiving a Level 1–7 trigger (explicitly covering `safety_envelope_breach`, `domain_box_exit`, `layer1_discrepancy_breach`, `filter_box_infeasible` with Farkas witness, `dropout_or_staleness_exceeded`, `stuck_sensor_fault`, and `layer2_betting_alarm`), `rtaStep` transitions immediately to `Mode.Fallback` with `latched = true` and selects the canonical highest-precedence `primary_trigger`. |
| **Pillar 3** | `fallback_is_absorbing_latch` | Proves by induction on trace length that once `(rtaState_k).mode = Mode.Fallback`, for every future step $j \ge k$ and arbitrary inputs/telemetry, `(rtaState_j).mode = Mode.Fallback` and `latched = true`. |
| **Pillar 3** | `filtered_to_nominal_respects_hysteresis_and_dwell` | Proves that any transition from `Mode.Filtered` or `Mode.Degraded` back to `Mode.Nominal` at step $k$ implies that the immediately preceding `K_dwell` consecutive steps had zero active triggers `1..10`, interior CBF margin $\ge \eta_{\text{hyst}} > 0$, and Layer-2 statistics strictly below warning thresholds (`Degraded` transitions to `Filtered` if warning clears while CBF intervention persists, resetting `clean_dwell_count := 0`). |
| **Pillar 3** | `rta_closed_loop_step_invariant` | Top-level Case 5A closed-loop composition tying together `single_step_tube_and_barrier_sound`, `zoh_delay_mr_cbf_multi_step_sound`, `satHalfSpace1D_sound` (or `boxQP_kkt_optimality_sound`), and `infeasibility_or_breach_implies_fallback`: at every step $k$, either (i) `mode_k ∈ {Nominal, Filtered, Degraded}` and, while the state and single-step Gronwall tube remain inside the certified domain box, the applied input $u_k^*$ certifies the tightened single-face barrier $h(x(t)) = 365 - T(t) \ge 0$ over $[t_k+d, t_k+\tau_{\text{eff}}^{\max}]$ with Layer-1 open-loop consistency and bounded dropouts/staleness, OR (ii) `mode_k = Fallback` and the absorbing fallback action is latched. Monitor-only Case 5C invokes the monitor + watchdog + absorbing-latch fragment (`ratBetting_and_cusum_trace_replay_sound`, `infeasibility_or_breach_implies_fallback`, `fallback_is_absorbing_latch`) directly without a CBF actuation loop. |

#### 2. Generated Concrete Certificates (`GeneratedFilterCertA.lean`, `GeneratedFilterCertB.lean`, `GeneratedFilterCertC.lean`)
- **`GeneratedFilterCertA.lean`** (Case 5A — Closed-Loop Exothermic CSTR): Certifies all 7 closed-loop scenarios across Regime A and Regime B: Regime A (`5A-01` 5-step nominal transient hold `k = 0..4` inside `[12/25, 51/100] × [353, 357] K` with `[579/2, 581/2] K` and single-face barrier $h(T) = 365 - T$; `5A-02` 5-step single-face 1-D saturated filter intervention + `single_step_tube_and_barrier_sound` + `K_dwell = 2` return; `5A-04` abrupt kinetics Layer-1 time-indexed Gronwall refutation + 1-step `rejected_assumption_violation` latch; `5A-05` three sensor-health sub-faults including explicit `stuck_sensor_fault` proof with `K_stuck = 3`; `5A-06` delay $d = 1/50\ \text{min}$, $\tau_{\text{eff}}^{\max} = 1/25\ \text{min}$, pinned pre-hold `u_{-1} = 290 K` hitting genuine step-1 Farkas infeasibility with named `barrier_id = "thermal_runaway_365K"` + multi-step delay coverage + `emergency_shutdown` latch) and Regime B (`5A-03` 40-step synthetic accelerated $UA$ heat-transfer degradation ramp at stable equilibrium `(0.87725, 324.4754)`, `u_eq = 300 K` with self-contained `iss_lyapunov_ultimate_bound_sound` time-uniform ISS Layer-1 bound, exact Tier-1 floored betting alarm `W'_k >= 100`, `Degraded` reserve & ISSf clearance + `emergency_shutdown` latch; `5A-07` 2-D `(Tc, F_feed)` weighted exact-rational KKT optimality proof over `[4/5, 19/20] × [318, 336] K` via `boxQP_kkt_optimality_sound`).
- **`GeneratedFilterCertB.lean`** (Case 5B — Real 20-h AEM Water Electrolyzer): Certifies exact-rational Tier-2 replay (`ratBetting_and_cusum_trace_replay_sound`) yielding zero false alarms on the held-out stabilized traces (remaining 18 h of `IrOx-additives-ionomer` rep 1 + held-out reps 2–3 + stabilized `e-CoOH`), certifies deterministic early betting-wealth alarm (`W'_k >= 100`) and comparative CUSUM replay + current-derating / `emergency_current_shutdown` latch on real degrading `IrOx-ionomer` and degrading `e-CoOH` traces, and certifies the synthetic stuck-sensor fault injection (`FI-5B-2`).
- **`GeneratedFilterCertC.lean`** (Case 5C — Real Distillation Mini-Plant): Certifies exact-rational Tier-2 replay yielding zero false fallbacks on the chronological 40% held-out validation split (`rows 95..157`) of `train_normal_experiment_001.csv`, certifies exact 4-bank residual breach detection and absorbing `emergency_feed_reduction_shutdown` fallback on `test_anormal_experiment_001.csv`, and certifies the synthetic packet-dropout burst fault injection (`FI-5C-2`).

---

## 4. Three-Case Reproducible Benchmark Suite (Cases 5A, 5B, 5C)

Every tracked raw data file under `modules/m5_online_safety_filters/data/raw/` is strictly `<= 300 KB` and `Apache-2.0` compatible (`CC-BY-4.0` primary deposits or local `Apache-2.0` benchmarks), with larger downloaded source archives cached exclusively in gitignored `outputs/cache/`.

### 4.1 Case 5A — Closed-Loop Exothermic CSTR Online Safety Filter & Residual Monitor (`src/case_5a_cstr_closed_loop.py`)

- **Upstream Contract & Benchmark Anchors**:
  - Consumes Module 4's verified `protocol_ag_contract@1` (`ag-4C-cert-canonical`, `4C-cert-canonical`, `m4_case4c_audit.json`, `emergency_fallback_trigger.action = "emergency_shutdown"`) and Module 1 Target C's `model_discrepancy_cert@1` (audit budget key `discrepancy_cert_id = "cstr-single_hold"`, matching M4's convention, vs. rejected global `cstr-full`, anchored by `target_c_audit.json` SHA-256 `4e65a6c6f6fb16fd36c95f779b5e609f5dcb5d397226a153ce3ffe57efb3b163`), grounded in Henson & Seborg (1997, ISBN `978-0-13-625179-8`) and `FormalControl@31578b895c2adef39962ae1d083af10fedde10d7` (strictly separating Henson–Seborg `ExothermicCSTR` parameters from `FormalControl` `cstrExample`).
  - **Regime A — M1/M4 Verbatim Transient-Hold Domain (`5A-01`, `5A-02`, `5A-04`, `5A-05`, `5A-06`)**: Domain-box validity guard (`domain_box_exit`, **not** forward-invariant because $\dot{c}_A < 0$ across the box) $[12/25, 51/100]\ \text{mol/L} \times [353, 357]\ \text{K}$, single-face safety barrier $h(T) = T_{\text{safe}} - T = 365 - T$, hardware jacket saturation $[280, 370]\ \text{K}$, **active certified hold input envelope $[579/2, 581/2]\ \text{K}$**, $T_{c,\text{ref}} = 290\ \text{K}$, $\tau = 1/50\ \text{min}$, $\gamma = 2\ \text{min}^{-1}$, $d_0 = 1/5\ \text{K}$, $\epsilon_{\text{sensor}} = 3/10\ \text{K}$, $d_U = 1/2\ \text{K}$, $\delta = 127180493/100000000 \approx 1.2718\ \text{K/min}$, $L_f = 1459094519/100000000$, $d_{X,\text{M1}} = 11946171/20000000 \approx 0.5973\ \text{K}$, $L_x = 624944749/50000000$, $L_u = 500/239$, `cbf_residual_ref` $= 1224142387/100000000 \approx 12.241424\ \text{K/min}$, `nominal_residual_loss_m1` $= 44778843/50000000$, `cbf_margin` $= 891398760861647119/239000000000000000$, $M_{\text{total}} \approx 10.6791\ \text{K/min}$, `held_margin` $= 373394513051647119/239000000000000000 \approx +1.562320\ \text{K/min}$. At `(0.5, 355, 290)`, $\dot{T} = +7.7586\ \text{K/min}$ and $\dot{c}_A = -0.2110\ \text{min}^{-1}$; across $k = 0\dots 4$ ($t \in [0, 0.08\ \text{min}]$, 5 steps), the nominal trajectory stays strictly inside $[0.48, 0.51] \times [353, 357]\ \text{K}$ ($c_A : 0.50000 \to 0.48355\ \text{mol/L}$, $T : 355.0000 \to 355.5958\ \text{K}$, $\text{cbf}(365 - T) \ge 11.7215 > 10.6791\ \text{K/min}$), exiting $c_A = 0.48$ at step 5 ($c_A = 0.47957$). Uses pure open-loop nominal prediction with time-indexed Gronwall Layer-1 bound $\Delta_{1,k}$ (`0.50 K` at $k = 0$ to $\approx 1.14\ \text{K}$ at $k = 4$, `layer1_bound_mode = "time_indexed_gronwall"`, `layer1_bound_basis = "m1_hard_bound"`).
  - **Regime B — Long-Horizon Stable Operating Equilibrium (`5A-03`, `5A-07`)**: At $u_{\text{eq}} = 300\ \text{K}$, Henson–Seborg CSTR has a locally exponentially stable equilibrium at $(c_A^*, T^*) \approx (0.87725\ \text{mol/L},\; 324.4754\ \text{K})$ ($\text{rhs} = (0, 0)$, $\text{cbf}(365 - T^*) = 81.0491\ \text{K/min}$, Jacobian eigenvalues $-1.049 \pm 0.539i$, strictly Hurwitz), inside freshly interval-certified box $[4/5, 19/20]\ \text{mol/L} \times [318, 336]\ \text{K}$. Uses stationary open-loop predictor $\tilde{x}_k \equiv x_{\text{eq}}$ and time-uniform quadratic ISS Lyapunov Layer-1 bound $\Delta_1^{\text{ISS}} = d_{\text{ISS}}(\delta_{\text{eq}}) + \varepsilon_y$ (`layer1_bound_mode = "time_uniform_iss"`, `layer1_bound_basis = "iss_lyapunov_hard_bound"`, zero Gronwall blowup, zero MA(1) autocorrelation), so under $H_0$ ($T_{\text{true}}(t_k) = T^*$), $e_k = \epsilon_k$ is strictly conditionally independent and Tier-1 conditional martingale $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$ holds **exactly**. Locked stuck-sensor watchdog across all Case 5A scenarios: `stuck_sensor_window_k = 3`, `stuck_sensor_active_channels = ["T_reactor_K"]`.
- **Real-Plant RTD Sensor Noise Cross-Validation (`10.5281/zenodo.22753301`, `CC-BY-4.0`)**:
  - Pairs the simulated exothermic CSTR closed-loop suite with a deterministic tracked CSV slice (`<= 120 KB`) extracted from the **Manipal Pilot-Plant CSTR** deposit (`10.5281/zenodo.22753301`, `CSTR_24aug_PRBS_dataset.xlsx`, `0.5 s` sampling, `3,131` valid rows spanning `0..1565 s`).
  - Empirical first-difference RTD temperature noise measured on the valid pilot-plant slice is $\sigma_{T_r} = 0.0311\ \text{K}$, directly grounding Module 1/4/5's `sensor_bound_K = 3/10 K = 0.30 K` ($\approx 9.5\sigma$).
  - **Honest Scope Disclosure**: The Manipal dataset measures **non-exothermic thermal mixing** (not exothermic Arrhenius reaction kinetics), contains **222 trailing missing rows** that are explicitly filtered out and logged in `data/manifest_5a_cstr.json`, and omits physical engineering units on the hot-oil actuator column. It is used strictly for empirical RTD noise grounding and never misrepresented as exothermic reaction calorimetry.
- **Seven Deterministic Closed-Loop Scenarios (`5A-01` through `5A-07`)**:

| Scenario ID | Regime & Provenance Tier | Closed-Loop Plant / Controller Stimulus | Expected Mode Trajectory & Verified Outcome |
| :--- | :--- | :--- | :--- |
| `5A-01` | **Regime A** / `simulated_benchmark` | 5-step transient hold ($k = 0\dots 4$, $t \in [0, 0.08\ \text{min}]$) from $(0.5, 355)$ inside `[12/25, 51/100] × [353, 357] K` with $u_{\text{nom}} = 290\ \text{K} \in [579/2, 581/2]\ \text{K}$ and bounded independent RTD noise | `Nominal` throughout (`certified_nominal`); $u_{\text{nom}}$ passes through unmodified; `min cbf(365 - T) = 11.7215 > 10.6791 K/min`; zero interventions, zero alarms, zero fallbacks (`0` `fallback_event@1` records). |
| `5A-02` | **Regime A** / `synthetic_fault_over_simulated_benchmark` | 5-step transient hold ($k = 0\dots 4$): adversarial LLM/RL controller commands unsafe heating $u_{\text{nom}} = 370\ \text{K}$ at $k = 0\dots 2$, then recovers to $u_{\text{nom}} = 290\ \text{K}$ at $k = 3\dots 4$ (`K_dwell = 2`) | `Nominal -> Filtered -> Nominal` (`certified_filtered`); single-face 1-D saturated filter (`satHalfSpace1D_sound`, $h(T) = 365 - T$) clamps the adversarial `370 K` command by the upper input box bound (`581/2 = 290.5 K`) at `k = 0, 1` and by the active CBF half-space barrier (`≈ 290.39 K`, strictly inside `[579/2, 581/2] K`) at `k = 2`, certifies $h(T) \ge 0$ (`single_step_tube_and_barrier_sound`) while Level-2 domain-box guard stays satisfied, and returns to `Nominal` via hysteresis after `K_dwell = 2` clean steps (`0` `fallback_event@1` records). |
| `5A-03` | **Regime B** / `synthetic_fault_over_simulated_benchmark` | 40-step (`0.8 min` process time at $\tau = 1/50\ \text{min}$) *synthetic accelerated heat-transfer degradation ramp* ($UA$ decay, rather than physical multi-hour fouling kinetics) at stable equilibrium $(0.87725\ \text{mol/L}, 324.4754\ \text{K})$, $u_{\text{eq}} = 300\ \text{K}$, box `[4/5, 19/20] × [318, 336] K`, inducing persistent sub-$\Delta_1^{\text{ISS}}$ drift | `Nominal -> Degraded -> Fallback` (`certified_fallback_latched`); stationary open-loop predictor $\tilde{x}_k \equiv x_{\text{eq}}$ with self-contained `iss_lyapunov_ultimate_bound_sound` time-uniform ISS Layer-1 bound $\Delta_1^{\text{ISS}}$; `Degraded` applies tightened margin $b_{\text{deg}} = b_{\text{rob}} + \eta_{\text{deg}}$ with $0 \le \delta_{\text{excess},\max} \le \eta_{\text{deg}}$ and ISSf clearance $336 + \delta_{\text{excess},\max}/\gamma \le 365\ \text{K}$; exact Tier-1 floored betting e-process (`W'_k >= 100`) latches absorbing `emergency_shutdown` (`layer2_betting_alarm`) alongside comparative CUSUM replay. |
| `5A-04` | **Regime A** / `synthetic_fault_over_simulated_benchmark` | Abrupt catalyst/kinetics shift at a pinned interior step inside $k = 0\dots 4$ ($c_A \in [12/25, 51/100]$, $T \in [353, 357]\ \text{K}$) breaking locked time-indexed Layer-1 Gronwall bound $|e_k| > \Delta_{1,k}$ (`0.50 K`..`~1.14 K`) | `Nominal -> Fallback` (`rejected_assumption_violation`); 1-step hard-bound deductive refutation (`layer1_discrepancy_breach`, `FI-5A-1`) refuting `ModelAssumptions` and latching absorbing `emergency_shutdown`. |
| `5A-05` | **Regime A** / `synthetic_fault_over_simulated_benchmark` | Three sensor-health sub-faults inside `[12/25, 51/100] × [353, 357] K`: (`5A-05a`) thermocouple bias breaking $\Delta_{1,k}$, (`5A-05b`) stuck-sensor freeze (`K_stuck = 3` identical active `T_reactor_K` samples, explicitly Lean-certified via `infeasibility_or_breach_implies_fallback`), and (`5A-05c`) packet dropout exceeding `max_consecutive_dropouts = 0` | `Nominal -> Fallback` latching `emergency_shutdown`: `5A-05a` emits `rejected_assumption_violation` (`layer1_discrepancy_breach`); `5A-05b` (`stuck_sensor_fault`) and `5A-05c` (`dropout_or_staleness_exceeded`) emit `certified_fallback_latched`. |
| `5A-06` | **Regime A** / `synthetic_fault_over_simulated_benchmark` | Single-step actuation delay $d = \tau = 1/50\ \text{min}$, $m_{\max} = 0$, pre-committed $\tau_{\text{eff}}^{\max} = 2\tau = 1/25\ \text{min}$, and pinned pre-hold actuator input `u_{-1} = 290 K` (applied over $[t_0, t_0 + d]$, declared in `assumed_runtime_parameters` and `data/manifest_5a_cstr.json`), yielding freshly recomputed Gronwall `d_x_eff = 0.7276 K`, $\nu_{\text{nom}}(2\tau) \approx 1.7912\ \text{K/min}$, $M_{\text{total}}(2\tau) \approx 13.20318\ \text{K/min}$ over `[579/2, 581/2] K`: pre-hold certification on $[0, d]$ guarantees $h(x(t)) \ge 0$ over $[0, d]$ (noting `cbf(290) = 12.2414 < M_total(2τ) = 13.2032`, which is why the filter rejects at step 1 once the delayed state is evaluated against `M_total(2τ)`); feasible at step 0 (`(0.5, 355)`, max attainable `12.2414 + (500/239)*0.5 = 13.2874 >= 13.20318`), hitting **genuine Farkas infeasibility at step 1** (`(0.49581, 355.1538)`, `cbf(290) = 12.0743`, max attainable `13.12030 < 13.20318`, deficit `13.20318 - 13.12030 ≈ 0.0829 K/min`, requiring `u <= 289.460 K < 289.5 K`) while Layer-1 residual remains within $\Delta_{1,1}$ | `Nominal -> Filtered/Nominal -> Fallback` at step 1 (`certified_fallback_latched`); pre-hold `u_{-1} = 290 K` certifies $h(x(t)) \ge 0$ on $[0, d]$ and step 0's effective hold covers $[t_1, t_1 + d]$ (`zoh_delay_mr_cbf_multi_step_sound`), solver emits exact-rational `first_farkas_witness` (`barrier_id = "thermal_runaway_365K"`, `filter_box_infeasible`, `FI-5A-2`) and immediately latches `emergency_shutdown`. |
| `5A-07` | **Regime B** / `simulated_benchmark` | 2-D multi-input `(Tc, F_feed)` weighted box-constrained CBF-QP on Regime B equilibrium box `[4/5, 19/20] mol/L × [318, 336] K` ($V = 100\ \text{L}$, $T < T_{\text{in}} = 350\ \text{K}$, so $L_g h = [-U_{\text{cool}}, (T - T_{\text{in}})/V]$ has a negative second component: reducing warm feed cools the reactor) with fresh interval-certified $(\delta_{2D}, L_{x,2D}, L_{u,2D}, \nu_{\text{nom},2D}(\tau_{\text{eff}}^{\max}))$ over bounded $[F_{\min}, F_{\max}]$ | `Nominal -> Filtered` (`certified_filtered`, `0` `fallback_event@1` records); solved exactly in $\mathbb{Q}$ via $O(m \log m)$ weighted breakpoint sorting and certified by `boxQP_kkt_optimality_sound` in Lean 4. |

### 4.2 Case 5B — Real Experimental AEM Water Electrolyzer Online Voltage-Drift & Current-Derating Safety Monitor (`src/case_5b_aem_electrolyzer.py`)

- **Primary Real Experimental Dataset (`10.5281/zenodo.14868077`, `CC-BY-4.0`)**:
  - Uses full time-resolved 20-h chronopotentiometry durability $V(t)$ traces from Hou, Sekar, Jaramillo, Boettcher et al. (2025, *Science*, `10.1126/science.adw7100`; Zenodo `10.5281/zenodo.14868077`, `CC-BY-4.0`, already audited for BOT/EOT endpoints in Module 1 Target B).
  - Deterministically downsampled to 1-minute stride/mean (`<= 220 KB` tracked CSV under `data/raw/case_5b/` with raw `.xlsx` checksums in `data/manifest_5b_electrolyzer.json`) spanning **8 real experimental traces**:
    - `3` stabilized `IrOx-additives-ionomer` control traces (`+1.45` to `+4.31 mV/h` drift);
    - `3` degrading `IrOx-ionomer` traces (`+10.53` to `+19.86 mV/h` drift, reaching up to `+396 mV` over 20 h);
    - `2` `e-CoOH` stabilized vs. degrading pairs (`-2.00..+1.73 mV/h` stabilized vs. `+7.11..+7.78 mV/h` degrading).
- **Out-of-Sample Burn-In Calibration & Tier-2 Evaluation Protocol (Zero In-Sample Circularity)**:
  - **Strict Calibration / Holdout Split**: Baseline voltage $E_{\text{base}}$, empirical noise margin $\varepsilon_{\text{noise}}$ (`mV`), deadband, and null mean $\mu_0$ are calibrated **strictly on the initial 2-h burn-in (`t ∈ [0, 2] h`) of `IrOx-additives-ionomer` replicate 1**. Zero false alarms are evaluated **strictly out-of-sample** on the **held-out remaining 18 h of replicate 1 (`t ∈ (2, 20] h`) plus completely held-out replicates 2 and 3** (and stabilized `e-CoOH`).
  - References Module 1 Target B's 60 °C PEM steady-state discrepancy scale ($\delta^* = 153283660118707/5000000000000000\ \text{V} \approx 30.66\ \text{mV}$, explicitly labeled as a cross-system empirical reference scale, not an upstream hard-bound certificate for this 70 °C AEM cell).
  - Evaluates empirical-baseline Layer-1 voltage breach ($e_k = E_{\text{meas}}(t_k) - E_{\text{base}}$ in `mV`, `layer1_bound_mode = "empirical_burnin_constant"`, `layer1_bound_basis = "empirical_burnin_baseline"`), Tier-2 exact-rational floored betting-wealth replay (`W'_k >= 20` warning $\to$ `Degraded`, `W'_k >= 100` alarm $\to$ `Fallback`) and comparative CUSUM (`cusum_triggers_hard_fallback = false`), locked stuck-sensor watchdog (`stuck_sensor_window_k = 5`, `stuck_sensor_active_channels = ["Ewe_mV"]`), plus a 1-D current-derating safety filter (`j ∈ [j_min, j_max]` in `A/cm2`, `cbf_parameters != null`, `delta_unit = state_unit = ceiling_unit = "mV"`).
  - Demonstrates **zero false alarms** on all held-out stabilized control segments and **early deterministic exact-rational betting-wealth drift detection** (`FI-5B-1`, real-data degradation check) on real degrading traces well before hard voltage ceiling breach, plus deterministic rejection of a synthetic frozen-potentiostat stuck-sensor fault (`FI-5B-2`) injected over a held-out stabilized trace. Because real electrolyzer traces exhibit physical serial autocorrelation, Lean 4 certifies **deterministic exact-rational wealth/CUSUM replay and exact minimal alarm indices** (`ratBetting_and_cusum_trace_replay_sound`), not a probabilistic martingale Type-I bound on real hardware.
- **Honest Scope & Proxy Disclosure**:
  - The Zenodo `14868077` chronopotentiometry sheets log `(time/h, Ewe/V)` at constant current density `2 A/cm^2` and `70 °C` without per-step logged temperature $T(t)$ or in-situ high-frequency resistance $R_{\text{ohm}}(t)$. Consequently, the 1-D current-derating safety filter step uses an **explicitly labeled steady-state ohmic-slope proxy** declared in `safety_filter_spec@1.assumed_runtime_parameters`, `data/manifest_5b_electrolyzer.json`, and `FIDELITY_REVIEW.md`.

### 4.3 Case 5C — Real Experimental Multi-Sensor Chemical Mini-Plant Anomaly & Residual Monitor (`src/case_5c_miniplant_monitor.py`)

- **Primary Real Experimental Dataset (`10.5281/zenodo.17628963`, `CC-BY-4.0`)**:
  - Uses Muraleedharan et al. (2025, RPTU / Fraunhofer ITWM, `CC-BY-4.0`, `10.5281/zenodo.17628963`, `ContinuousDistillationData.zip` `3.56 MB`; companion preprint `10.31224/5631`), taking exact same-operating-point matched raw CSVs from `ScenarioB_BinaryComponent_n-butanolwater/operating_point_001` with **zero downsampling**:
    - `train_normal_experiment_001.csv` (`81.1 KB`, `158` rows `0..157`, `87` columns, `0` anomalies), split chronologically into **first 60% (`rows 0..94`, 95 rows) calibration** and **last 40% (`rows 95..157`, 63 rows) held-out normal validation**;
    - `test_anormal_experiment_001.csv` (`112.1 KB`, `216` rows, `87` columns, `89` ground-truth anomalous rows capturing real `T210/T212` column temperature drop, `PDIC201` reboiler differential-pressure instability, and `M203/A203` bottoms mass-flow drop; documented plant recovery action: *reduce feed flow rate*);
    - Paired `.yaml` ground-truth fault logs (`~4 KB`); total tracked raw slice `~197 KB <= 300 KB` (individual files all strictly `<= 115 KB`).
- **Monitor-Only Multi-Sensor Residual Banks & Out-of-Sample RTA Benchmark**:
  - Configured as a monitor-only domain (`input_dimension = 0`, `input_channels = []`, `cbf_parameters = null`) computing four physically grounded exact-rational residual banks calibrated **strictly on rows `0..94`** of `train_normal_experiment_001.csv`, normalized into dimensionless bank ratios (`layer1_unit = "dimensionless"`) while preserving every bank's maximum absolute residual individually in `monitor_summary.per_channel_max_abs_residuals`:
    1. `heater_tracking`: Heater / controller tracking parity (`TH*` process value vs. setpoint, physical unit `C`);
    2. `column_thermal_parity`: Distillation column temperature-profile parity (`T210/T212` vs. calibrated normal operating band, physical unit `C`);
    3. `mass_balance_parity`: Dynamic mass-balance parity ($\Delta A/\Delta t$ holdup rate vs. measured mass flows `M*`, including `M203/A203`, physical unit `kg/h`);
    4. `pressure_margin`: Column pressure safety envelope margin (`PIC101`, physical unit `mbar`).
  - Evaluates empirical-baseline Layer-1 breach (`rejected_assumption_violation`, `layer1_bound_mode = "empirical_burnin_constant"`, `layer1_bound_basis = "empirical_burnin_baseline"`), Tier-2 deterministic exact-rational betting-wealth & CUSUM replay (`cusum_triggers_hard_fallback = false`), locked stuck-sensor watchdog (`stuck_sensor_window_k = 4`, `stuck_sensor_active_channels = ["T210_C", "T212_C", "PIC101_mbar", "M203_kg_per_h"]`), and absorbing `emergency_feed_reduction_shutdown` fallback (aligned directly with the dataset's documented recovery action). Reports **`0` false fallbacks strictly out-of-sample on held-out rows `95..157`** of `train_normal_experiment_001.csv`, exact detection latency on `test_anormal_experiment_001.csv` (`FI-5C-1`, real-data anomaly detection check), and deterministic rejection of a synthetic packet-dropout burst fault (`FI-5C-2`) injected over the held-out normal validation slice.
- **Honest Unit & Excluded-Dataset Disclosures**:
  - **Missing CSV Header Units**: The raw CSV headers in `10.5281/zenodo.17628963` omit physical units; exact engineering units (`C`, `mbar`, `kg/h`, `kg`, `%`) are sourced from the companion `.yaml` metadata and preprint `10.31224/5631` and recorded explicitly with provenance in `data/manifest_5c_miniplant.json` and `FIDELITY_REVIEW.md`.
  - **Explicitly Excluded Datasets**:
    - **Tennessee Eastman Process (`10.7910/DVN/6C3JR1`)**: Excluded due to missing SPDX `CC0` license tag, mutable Dataverse `TermsOfUse`, `1.40 GB` binary `.RData` format violating lightweight transparent traceability, and an opaque 50-state Fortran 77 DAE simulator.
    - **UCI Gas Sensor Drift Dataset**: Excluded due to `null` API license metadata (unverifiable `Apache-2.0` redistribution compatibility).

---

## 5. Directory Layout, Execution Sequence & Six Measurable Acceptance Criteria

### 5.1 Planned Directory Layout (`modules/m5_online_safety_filters/`)

Module 5 mirrors `modules/m4_protocol_as_proof/`, contains **no `tests/` directory** (verification relies on `scripts/reproduce.py`, `lake build`, `#print axioms` audit, positive/negative schema checks, and the 9/9 AC4 verification suite including 3 tampered Lean builds), respects [.gitignore](../.gitignore) (zero tracked `*.log` or `outputs/`), and keeps every tracked file under `data/raw/` strictly `<= 300 KB`:

```text
modules/m5_online_safety_filters/
├── README.md                              # Case summaries, provenance, reproduction & Lean build commands
├── NOTICE                                 # Attribution for CC-BY-4.0 Zenodo datasets (22753301, 14868077, 23086317, 17628963) & MIT FormalSLT methodology inspiration
├── FIDELITY_REVIEW.md                     # AC5(a)-(h) legal, physical, statistical, proxy & Kernel-Verified vs. Empirical matrix
├── pyproject.toml                         # Lightweight uv/Python config (permissive dependencies only)
├── schemas/                               # Three additive Draft 2020-12 Module 5 JSON Schemas
│   ├── safety_filter_spec.v1.schema.json
│   ├── runtime_monitor_cert.v1.schema.json
│   └── fallback_event.v1.schema.json
├── data/
│   ├── manifest_5a_cstr.json              # M4 ag-4C-cert-canonical, M1 target_c_audit.json, FormalControl@31578b89, Manipal 22753301 & 5A-06 pinned u_{-1} = 290 K provenance
│   ├── manifest_5b_electrolyzer.json      # Zenodo 10.5281/zenodo.14868077 (CC-BY-4.0), 2-h burn-in split, 1-min downsample & ohmic-slope proxy ledger
│   ├── manifest_5c_miniplant.json         # Zenodo 10.5281/zenodo.17628963 (CC-BY-4.0), 60%/40% chronological split, YAML unit map & excluded-dataset log
│   ├── bib_resolution.json                # Live primary-metadata DOI/arXiv/ISBN/license verification ledger
│   └── raw/                               # Every tracked file strictly <= 300 KB (large archives only in outputs/cache/)
│       ├── case_5a/                       # Manipal CSTR valid RTD noise slice (<= 120 KB CSV) + 7 scenario fixtures
│       ├── case_5b/                       # 1-min downsampled 20-h AEM durability traces from 14868077 (<= 220 KB CSV)
│       └── case_5c/                       # Exact raw operating_point_001 train (81.1 KB), test (112.1 KB) & .yaml (~4 KB)
├── src/
│   ├── __init__.py
│   ├── contracts_m5.py                    # Draft 2020-12 & full cross-field validators for M5 (3 schemas) + M0/M4 compatibility
│   ├── safety_filter.py                   # Exact-rational single-face 1-D & weighted m-D breakpoint KKT/Farkas ZOH MR-CBF filter + ISSf
│   ├── residual_monitor.py                # Pure open-loop Gronwall/ISS & empirical Layer-1 breach, Layer-2 floored betting e-process & CUSUM, dropout/stuck watchdogs
│   ├── rta_automaton.py                   # 4-mode RTA Simplex/ModelPlex automaton (tightened Degraded, 10-level precedence, absorbing latch, hysteresis/dwell)
│   ├── lean_emitter_m5.py                 # Emits Lean 4 v4.36.0 module certificates, runs lake build & #print axioms audit
│   ├── case_5a_cstr_closed_loop.py        # Case 5A 7-scenario closed-loop CSTR pipeline + Manipal RTD check + 3 AC4 checks
│   ├── case_5b_aem_electrolyzer.py        # Case 5B 8-trace AEM durability monitor (out-of-sample split) + derating proxy + 3 AC4 checks
│   └── case_5c_miniplant_monitor.py       # Case 5C distillation mini-plant monitor (60%/40% holdout split) + 3 AC4 checks
├── lean/
│   ├── lean-toolchain                     # leanprover/lean4:v4.36.0
│   ├── lakefile.toml                      # Requires ONLY FormalChemLabM4 (path = "../../m4_protocol_as_proof/lean"; autoImplicit = false)
│   ├── lake-manifest.json                 # Auto-generated Lake lockfile pinning Mathlib v4.36.0 & relative M4/M3/M1 paths (zero local paths)
│   ├── SafetyFilterFoundations.lean       # 17 core theorems: single-face 1-D, single-step tube/barrier, weighted KKT, Farkas, multi-step delay MR-CBF, ISSf, ISS Lyapunov, Layer-1, Ville, floored supermartingale, replay, RTA latch/dwell
│   ├── GeneratedFilterCertA.lean          # Case 5A 7 closed-loop CSTR certificates (incl. 2-D weighted KKT, Farkas & stuck-sensor proof)
│   ├── GeneratedFilterCertB.lean          # Case 5B 8 AEM durability (Tier-2 exact-rational replay) + stuck-sensor fault certificates
│   └── GeneratedFilterCertC.lean          # Case 5C distillation held-out normal/anomalous (Tier-2 replay) + dropout fault certificates
├── scripts/
│   └── reproduce.py                       # Single-command CPU reproduction, schema validation, 9/9 AC4 verification, Lean build & hygiene check
├── reports/                               # Git-tracked acceptance evidence (.md/.json/.txt only; never *.log)
│   ├── m5_case5a_audit.json
│   ├── m5_case5b_audit.json
│   ├── m5_case5c_audit.json
│   ├── m5_fault_injection.json
│   ├── m5_summary.json
│   ├── m5_safety_filter_report.md
│   └── m5_lean_axioms_audit.txt
└── outputs/                               # Git-ignored (.gitignore): outputs/cache/ downloads + full JSON contract dumps
```

### 5.2 Staged Implementation & Verification Execution Plan

1. **Step 1 — Dataset Extraction, Checksum Locking & Open Unknown Resolution**: Cache `10.5281/zenodo.22753301`, `10.5281/zenodo.14868077`, and `10.5281/zenodo.17628963` in gitignored `outputs/cache/`; extract the deterministic tracked slices (`<= 300 KB` per file) under `data/raw/case_5{a,b,c}/`; resolve all items in Section 6 (including out-of-sample calibration splits and 2-D `5A-07` interval bounds); archive `data/manifest_5{a,b,c}_*.json`, `data/bib_resolution.json`, and `NOTICE`.
2. **Step 2 — Additive Schemas & Three-Pillar Exact-Rational Python Core**: Write `schemas/{safety_filter_spec,runtime_monitor_cert,fallback_event}.v1.schema.json`, `contracts_m5.py` (with full positive + negative cross-field validators for all 5 verdicts and M4/M1 bindings), `safety_filter.py` (single-face 1-D certified-box filter, weighted $m$-D rational KKT breakpoint solver, named-barrier Farkas witness, ISSf clearance), `residual_monitor.py` (pure open-loop Gronwall/ISS & empirical-baseline Layer-1, step-wise floored rational betting e-process & CUSUM, locked watchdogs), and `rta_automaton.py` (4-mode control laws including tightened `Degraded`, 10-level precedence, absorbing latch, hysteresis + dwell).
3. **Step 3 — Lean 4 `v4.36.0` Foundations**: Author and compile `lean/SafetyFilterFoundations.lean` (requiring only `FormalChemLabM4` in `lakefile.toml`) discharging all 17 public theorems—including `satHalfSpace1D_sound`, `single_step_tube_and_barrier_sound`, `zoh_delay_mr_cbf_multi_step_sound` (with initial `h(x(0)) >= 0`), self-contained `iss_lyapunov_ultimate_bound_sound`, `floored_supermartingale_step`, self-contained `ville_maximal_ineq_v436`, and weighted `boxQP_kkt_optimality_sound`—with zero `sorry`, zero custom `axiom`, and zero `native_decide`, benchmarking floored trace replay heartbeats.
4. **Step 4 — Three Case Pipelines, Certificate Emission & 9/9 AC4 Suite**: Implement Cases 5A (`5A-01..07`), 5B (8 real AEM traces with 2-h burn-in holdout split + derating + stuck fault), 5C (`train_normal` 60%/40% holdout + `test_anormal` + dropout burst), `lean_emitter_m5.py`, and `scripts/reproduce.py`, passing all 9/9 AC4 checks (including 3/3 Lean tamper checks returning non-zero exit code).
5. **Step 5 — Fidelity Review, Hygiene Audit & Cross-Model Code Review**: Complete `FIDELITY_REVIEW.md` (with Kernel-Verified vs. Empirical matrix), `NOTICE`, `README.md`, and `reports/m5_safety_filter_report.md`; verify all six acceptance criteria (AC1–AC6) before merge review.

### 5.3 Six Concrete, Measurable Acceptance Criteria (AC1–AC6)

Module 5 is complete only when **all six** criteria below pass verbatim:

1. **AC1 — Single-Command Deterministic CPU Reproduction**:
   - From `modules/m5_online_safety_filters/`, executing
     ```bash
     uv run python scripts/reproduce.py
     ```
     exits with code `0` on CPU, deterministically regenerating all emitted JSON contracts, `reports/m5_case5{a,b,c}_audit.json`, `reports/m5_fault_injection.json`, `reports/m5_summary.json`, `reports/m5_lean_axioms_audit.txt`, and `lean/GeneratedFilterCert{A,B,C}.lean`.

2. **AC2 — Schema & Cross-Field Validation (Positive + Negative)**:
   - 100% of emitted `safety_filter_spec@1`, `runtime_monitor_cert@1`, `fallback_event@1`, and reused M0 `@1` / M4 `@1` records pass Draft 2020-12 JSON Schema validation and the full Section 3.2 cross-field invariant matrix, with positive validation fixtures exercising all **five** `runtime_monitor_cert@1.verdict` values (`certified_nominal`, `certified_filtered`, `certified_degraded`, `certified_fallback_latched`, `rejected_assumption_violation`).
   - Negative validation checks deterministically reject malformed payloads across all three schemas: undeclared extra keys, binary floats, unreduced or zero-denominator `exact_rational` objects, `benchmark_case` / `filter_domain` mismatch, `source_format` / `provenance_tier` mismatch, foreign-key mismatch (`ag_contract_id != linked_m4_contract_ref.ag_contract_id`, `discrepancy_cert_id != linked_m1_audit_ref.discrepancy_cert_id`, or unidirectional `mechanism_ref_id`/`graph_sha256` nullity), missing M4/M1 references or `cbf_budget`/`fallback_action` mismatch on Case 5A, `d_x_eff < d_x_m1`, `nominal_residual_loss_tau_eff_max < nominal_residual_loss_m1` or `nominal_residual_loss_tau_eff_max != nominal_residual_loss_m1` when `tau_eff_max_min == tau_min`, `delta_unit` / `state_unit` / `ceiling_unit` / `layer1_unit` mismatch, `layer1_bound_mode` / `layer1_bound_basis` mismatch against case or regime, `cbf_parameters == null` on Case 5A/5B or non-null `cbf_parameters` / nonzero `input_dimension` on monitor-only Case 5C, `len(input_channels) != input_dimension`, inverted `u_min > certified_u_min` or `certified_u_max > u_max`, non-positive `qp_weight <= 0`, closed unit-enum violations, `delay_max_min > tau_min` or `max_age_min != (max_consecutive_dropouts + 1) * tau_min` or `tau_eff_max_min != max_age_min + delay_max_min`, `issf_delta_excess_max > degraded_margin_eta` or ISSf clearance violation (`certified_box_ceiling + issf_delta_excess_max / gamma > safety_envelope_ceiling`), `stuck_sensor_window_k` or `stuck_sensor_active_channels` mismatch against per-case locks, negative `betting_deadband < 0` or degenerate `betting_deadband >= Δ_{1,min}`, `betting_rounding_grid_den < 1`, `betting_grid` weight sum $\neq 1$ or $\lambda_j \ge 1/\mu_0$, `betting_alpha_alarm >= betting_alpha_warn`, `cusum_h_alarm <= cusum_h_warn`, `fallback_is_absorbing == false`, `mode_counts` sum $\neq$ `steps_evaluated`, verdict-inconsistent mode/latch/trigger/event combinations across all five verdicts (including non-null `fallback_event_id`, non-empty `fallback_event_ids`, or any emitted `fallback_event@1` record on `certified_nominal`, `certified_filtered`, or `certified_degraded`; `certified_nominal` with `Filtered > 0`; `certified_filtered` with `Filtered == 0`; `certified_degraded` with `Degraded == 0` or `fallback_latched == true`; `certified_fallback_latched` with `layer1_discrepancy_breach`; or `rejected_assumption_violation` with `filter_box_infeasible`), invalid weighted KKT stationarity/complementarity, missing `first_farkas_witness.barrier_id` or non-positive `first_farkas_witness.deficit`, missing Case 5C banks in `per_channel_max_abs_residuals`, `primary_trigger` violating exact 10-level precedence, `fallback_event@1` with `new_mode != "Fallback"` or `latch_engaged != true`, and `lean_status == "verified"` with `lean_theorem_name == null`.

3. **AC3 — Independent Lean 4 `v4.36.0` Kernel Verification & Axiom Audit**:
   - From `modules/m5_online_safety_filters/lean/`,
     ```bash
     lake build SafetyFilterFoundations GeneratedFilterCertA GeneratedFilterCertB GeneratedFilterCertC
     ```
     exits with code `0` under Lean 4 `v4.36.0` `module` syntax and explicit `set_option maxHeartbeats` budgets, verifying all 17 foundation theorems and all per-case certificates with **zero `sorry`**, **zero custom `axiom`**, **zero `native_decide`**, and standard axioms only (`[propext, Classical.choice, Quot.sound]`), recorded verbatim in `reports/m5_lean_axioms_audit.txt`.

4. **AC4 — Nine Mandatory Deterministic Verification Checks (3 per Case, 9/9 Passed, Zero Disjunctions)**:
   - Recorded in `reports/m5_fault_injection.json`, every check is explicitly categorized (`synthetic_fault_injection`, `real_data_detection`, or `lean_kernel_tamper`) and asserts BOTH the exact `active_triggers` set and canonical-precedence `primary_trigger` at a pinned injection state (verified not to trigger higher-priority Levels 1–2 prematurely), complementing `5A-05b`'s dedicated `stuck_sensor_fault` Lean certificate:

   | ID | Case | Category | Stimulus & Pinned Injection State | Expected `active_triggers` $\to$ `primary_trigger` / Kernel Outcome | Expected RTA / Kernel Verdict |
   | :--- | :--- | :--- | :--- | :--- | :--- |
   | `FI-5A-1` | `5A` | Synthetic fault injection (`5A-04`, Regime A) | Abrupt exothermic CSTR kinetics shift injected at a pinned interior step inside $k = 0\dots 4$ ($c_A \in [12/25, 51/100]$, $T \in [353, 357]\ \text{K}$, $h(T) = 365 - T > 0$, Levels 1–2 inactive) violating time-indexed Layer-1 Gronwall bound $|e_k| > \Delta_{1,k}$ | `["layer1_discrepancy_breach"]` $\to$ `layer1_discrepancy_breach` | `rejected_assumption_violation` (`emergency_shutdown`, 1-step absorbing latch + Lean contrapositive refutation) |
   | `FI-5A-2` | `5A` | Synthetic fault injection (`5A-06`, Regime A) | Delay $d = 1/50\ \text{min}$, $m_{\max} = 0$, pre-committed $\tau_{\text{eff}}^{\max} = 1/25\ \text{min}$, and pinned pre-hold input `u_{-1} = 290 K` applied over $[t_0, t_0 + d]$ (`d_x_eff = 0.7276 K`, $\nu_{\text{nom}}(2\tau) \approx 1.7912\ \text{K/min}$, $M_{\text{total}}(2\tau) \approx 13.20318\ \text{K/min}$) over `[579/2, 581/2] K`: pre-hold certification guarantees $h(x(t)) \ge 0$ on $[0, d]$ (noting `cbf(290) = 12.2414 < M_total(2τ) = 13.2032`), feasible at step 0, hitting genuine Farkas infeasibility at step 1 (`(0.49581, 355.1538)`, attainable max `13.12030 < 13.20318`, deficit `13.20318 - 13.12030 ≈ 0.0829 K/min`, requiring `u <= 289.460 K < 289.5 K`, Levels 1–3 inactive) | `["filter_box_infeasible"]` $\to$ `filter_box_infeasible` | `certified_fallback_latched` (`emergency_shutdown`, certified `first_farkas_witness` with `barrier_id = "thermal_runaway_365K"` + absorbing latch) |
   | `FI-5A-3` | `5A` | Lean kernel tamper check | Tampered weighted KKT multiplier, `first_farkas_witness`, or CBF margin in `GeneratedFilterCertA.lean` | Lean kernel rejection (`lake env lean` non-zero exit `1`) | `lean_kernel_rejection` |
   | `FI-5B-1` | `5B` | Real-data degradation detection | Real degrading 20-h AEM electrolyzer trace (`IrOx-ionomer`, `10.5281/zenodo.14868077`, sustained `+10.53..+19.86 mV/h` drift) evaluated while $E_{\text{meas}}$ remains strictly below hard voltage ceiling and Layer-1 breach (Levels 1–6 and CUSUM alarm inactive at the pinned alarm step) | `["layer2_betting_alarm", "layer2_drift_warning"]` (`layer2_drift_warning` is deterministically co-active whenever `layer2_betting_alarm` fires because $1/\alpha_{\text{alarm}} > 1/\alpha_{\text{warn}}$) $\to$ `layer2_betting_alarm` | `certified_fallback_latched` (`emergency_current_shutdown` at $W'_k \ge 100$ before ceiling breach; `0` false alarms on held-out stabilized segments) |
   | `FI-5B-2` | `5B` | Synthetic fault injection | Frozen-potentiostat stuck-voltage fault (`K_stuck` identical samples under active `2 A/cm^2` load) injected at a pinned in-bounds voltage on a held-out stabilized `IrOx-additives-ionomer` segment (Levels 1–5 inactive) | `["stuck_sensor_fault"]` $\to$ `stuck_sensor_fault` | `certified_fallback_latched` (`emergency_current_shutdown`, absorbing latch) |
   | `FI-5B-3` | `5B` | Lean kernel tamper check | Tampered floored betting wealth term, grid weight sum, or alarm step index in `GeneratedFilterCertB.lean` | Lean kernel rejection (`lake env lean` non-zero exit `1`) | `lean_kernel_rejection` |
   | `FI-5C-1` | `5C` | Real-data anomaly detection | Real anomalous distillation mini-plant run (`test_anormal_experiment_001.csv`, `10.5281/zenodo.17628963`, `89` anomalous rows: `T210/T212`, `PDIC201`, `M203/A203`) at first threshold crossing while `PIC101` remains below hard pressure ceiling (Levels 1–2 and Layer-2 triggers inactive at the pinned first-crossing step) | `["layer1_discrepancy_breach"]` $\to$ `layer1_discrepancy_breach` | `rejected_assumption_violation` (`emergency_feed_reduction_shutdown`, `0` false fallbacks on chronological 40% held-out validation rows `95..157`) |
   | `FI-5C-2` | `5C` | Synthetic fault injection | Telemetry packet-dropout burst exceeding `max_consecutive_dropouts` and `max_age_min` injected at a pinned in-bounds row of the held-out normal validation slice `rows 95..157` (Levels 1–4 inactive) | `["dropout_or_staleness_exceeded"]` $\to$ `dropout_or_staleness_exceeded` | `certified_fallback_latched` (`emergency_feed_reduction_shutdown`, absorbing latch) |
   | `FI-5C-3` | `5C` | Lean kernel tamper check | Tampered multi-sensor bank residual bound, CUSUM accumulator, or absorbing latch proof in `GeneratedFilterCertC.lean` | Lean kernel rejection (`lake env lean` non-zero exit `1`) | `lean_kernel_rejection` |

5. **AC5 — Honest Scientific, Legal & Epistemic Fidelity Audit (`FIDELITY_REVIEW.md`)**:
   - `FIDELITY_REVIEW.md` explicitly documents all eight items (a)–(h) and includes the mandatory **Kernel-Verified vs. Empirical Observation Matrix**:
     - **(a) Upstream Boundary**: The `FormalControl@31578b895c2adef39962ae1d083af10fedde10d7` SHA-256 table pinned to a recorded read-only interface audit of the sibling repository (with explicit disclosure that `FormalControl` is **not** required as a local checkout or Lake dependency to build or reproduce Module 5), the exact five closed interface gaps, and honest disclosure that `FormalChem` is not mounted locally in this workspace (optional `mechanism_ref@1` hooks only).
     - **(b) CSTR Parameter Separation, Regime A / Regime B Split & 2-D Extension**: Strict separation between Module 1 Target C Henson–Seborg `ExothermicCSTR` (`FormalControl@cb298e60...`) and upstream `FormalControl` `cstrExample` (`31578b89...`); explicit split between **Regime A** (`5A-01`, `5A-02`, `5A-04`, `5A-05`, `5A-06`: verbatim M1/M4 `[579/2, 581/2] K` input box, single-face barrier $h(T) = 365 - T$, and Level-2 non-invariant 5-step transient domain-box validity guard `[12/25, 51/100] × [353, 357] K` where $\dot{c}_A < 0$) and **Regime B** (`5A-03` 40-step, `0.8 min` process time *synthetic accelerated heat-transfer degradation ramp*—rather than physical multi-hour fouling kinetics—and `5A-07` 2-D `(Tc, F_feed)` weighted KKT over freshly interval-certified equilibrium box `[4/5, 19/20] × [318, 336] K` around `(0.87725 mol/L, 324.4754 K)` at `u_eq = 300 K`, with self-contained quadratic ISS Lyapunov ultimate bound `iss_lyapunov_ultimate_bound_sound` and $T < T_{\text{in}} = 350\ \text{K}$).
     - **(c) Case 5A Real-Plant RTD Noise Scope**: Full disclosure for Manipal Pilot-Plant CSTR (`10.5281/zenodo.22753301`, `CC-BY-4.0`): non-exothermic thermal-mixing plant, `222` trailing missing rows filtered out leaving `3,131` valid rows (`0..1565 s`, `0.5 s`, $\sigma_{T_r} = 0.0311\ \text{K}$ grounding `sensor_bound_K = 0.30 K`), and missing hot-oil actuator engineering units.
     - **(d) Case 5B Electrolyzer Scope, Out-of-Sample Burn-In Split & Proxy**: Full disclosure for Hou et al. 2025 (`10.5281/zenodo.14868077`, `CC-BY-4.0`): constant `2 A/cm^2`, `70 °C` `(time/h, Ewe/V)` logs without per-step $T(t)$ or in-situ HFR $R_{\text{ohm}}(t)$, explicit 2-h burn-in calibration vs. 18-h + replicates 2–3 holdout split, explicit steady-state ohmic-slope proxy for 1-D current derating, and cross-system caveat when referencing M1 Target B's 60 °C PEM $\delta^* \approx 30.66\ \text{mV}$.
     - **(e) Case 5C Mini-Plant Units, Holdout Split & Raw Fidelity**: Full disclosure for Muraleedharan et al. 2025 (`10.5281/zenodo.17628963`, `CC-BY-4.0`): zero downsampling on matched `operating_point_001` files (`81.1 KB` + `112.1 KB` + `~4 KB` YAML `= ~197 KB`), chronological 60% (`rows 0..94`) calibration vs. 40% (`rows 95..157`) held-out normal validation split, and explicit attribution of physical units (`C`, `mbar`, `kg/h`, `kg`, `%`) from companion `.yaml` and preprint `10.31224/5631` because raw CSV headers omit units.
     - **(f) Excluded Dataset Justification & `NOTICE` Attribution**: Explicit legal and technical rationale excluding Tennessee Eastman Process (`10.7910/DVN/6C3JR1`: missing SPDX `CC0` tag, mutable `TermsOfUse`, `1.40 GB` `.RData`, 50-state Fortran 77 DAE) and UCI Gas Sensor Drift (`null` API license), plus `NOTICE` attribution for `CC-BY-4.0` Zenodo deposits and MIT `Robby955/FormalSLT` methodological inspiration.
     - **(g) Two-Tier Epistemic Boundary (Kernel-Verified vs. Empirical Observation Matrix)**:

       | Claim / Property | Case 5A (Simulated CSTR) | Case 5B (Real AEM Traces) | Case 5C (Real Mini-Plant) | Epistemic Category |
       | :--- | :--- | :--- | :--- | :--- |
       | Certified-box single-face 1-D / weighted $m$-D KKT optimality, named-barrier Farkas infeasibility, single-step tube/barrier & multi-step delay invariance, and ISSf clearance | **Kernel-verified** in Lean 4 (`SafetyFilterFoundations` + `GeneratedFilterCertA`) | **Kernel-verified** 1-D derating projection under labeled ohmic-slope proxy (`GeneratedFilterCertB`) | N/A (monitor-only, `input_dimension = 0`) | **Kernel-Verified Mathematical Theorem** |
       | Layer-1 contrapositive refutation of linked M1 / ISS `ModelAssumptions` | **Kernel-verified** deductive refutation (`layer1_discrepancy_breach_refutes_model`; `m1_hard_bound` on Regime A, self-contained `iss_lyapunov_ultimate_bound_sound` + `iss_lyapunov_hard_bound` on Regime B) | Empirical-baseline breach only (`empirical_burnin_baseline`; no upstream M1 hard-bound cert) | Empirical-baseline breach only (`empirical_burnin_baseline`; no upstream M1 hard-bound cert) | **Kernel-Verified (5A) vs. Empirical Threshold (5B/5C)** |
       | Layer-2 time-uniform Type-I bound $\mathbb{P}_{H_0}(\exists k \le n, W'_k \ge 1/\alpha) \le \alpha$ | **Kernel-verified** conditional on $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$ (holds **exactly** under Regime B stationary open-loop equilibrium predictor where $e_k = \epsilon_k$ is conditionally independent) | **Not claimed** probabilistically (real traces have physical serial autocorrelation) | **Not claimed** probabilistically (real traces have physical serial autocorrelation) | **Tier-1 Conditional Proof (5A) vs. Out-of-Sample Empirical Evaluation (5B/5C)** |
       | Exact-rational floored betting wealth $W'_k$, CUSUM $S_k$, minimal alarm indices & absorbing RTA latch | **Kernel-verified** deterministic replay | **Kernel-verified** deterministic replay (`GeneratedFilterCertB`) | **Kernel-verified** deterministic replay (`GeneratedFilterCertC`) | **Tier-2 Kernel-Verified Deterministic Replay** |
       | False-alarm rate & detection latency on physical lab hardware | RTD noise grounding via Manipal slice ($\sigma_{T_r} = 0.0311\ \text{K}$) | **Empirical observation** on held-out 18 h + reps 2–3 & degrading traces | **Empirical observation** on held-out `rows 95..157` & `test_anormal` | **Empirical Observation** |

     - **(h) Lean 4 Kernel Trust Boundary**: Exact accounting of `verified` vs. `not_run` certificates, self-contained `iss_lyapunov_ultimate_bound_sound` + `ville_maximal_ineq_v436` + `floored_supermartingale_step` (zero external `FormalControl` or `FormalSLT` Lake dependency), single-chain `lakefile.toml` requiring only `FormalChemLabM4`, and standard axioms `[propext, Classical.choice, Quot.sound]` only.

6. **AC6 — Public-Repository Hygiene & Immutability**:
   - Zero CJK characters, zero local filesystem absolute paths, and zero personal or internal machine identifiers across all tracked Module 5 files.
   - Every tracked file under `modules/m5_online_safety_filters/data/raw/` is strictly `<= 300 KB` (large downloads reside only in gitignored `outputs/cache/`); zero `tests/` directory; zero tracked `*.log` or `outputs/` files; clean `lake-manifest.json` with relative local paths only; `NOTICE` file attributing `CC-BY-4.0` deposits and MIT inspiration.
   - Zero modifications to sibling repositories (`FormalControl/FormalControl`) and zero modifications to the immutable Module 0 (six `@1`), Module 3 (two `@1`), or Module 4 (three `@1`) schemas.

---

## 6. Step-1 Verification & Open Unknowns Table

Per [AI-POLICY.md](../AI-POLICY.md) Rule 4, every empirical parameter, trace length, or kernel scaling budget not yet locally measured is tracked below and MUST be locked during Step 1 before emitting final certificates:

| Scope | Explicit Unknown / Open Item | Required Step-1 Verification Action |
| :--- | :--- | :--- |
| **Case 5A — Manipal Pilot-Plant CSTR Slice (`10.5281/zenodo.22753301`)** | Exact SHA-256 digest of `CSTR_24aug_PRBS_dataset.xlsx` and the extracted `3,131`-row CSV slice (`<= 120 KB`), plus exact column indices of the missing hot-oil units and filtered `222` trailing missing rows. | Download into `outputs/cache/`, compute SHA-256 digests, verify $\sigma_{T_r} = 0.0311\ \text{K}$ on first differences over `0..1565 s`, and lock provenance in `data/manifest_5a_cstr.json`. |
| **Case 5A — Regime A Truncation Bound $\varepsilon_{\text{disc}}(k)$ & `5A-06` Exact Delay Rationals** | Exact rational discretization remainder $\varepsilon_{\text{disc}}(k)$ for the pure open-loop nominal predictor over $k = 0\dots 4$ on `[12/25, 51/100] × [353, 357] K`, exact reduced rational encodings of `d_x_eff` ($\approx 0.7276\ \text{K}$) and `nominal_residual_loss_tau_eff_max` ($\nu_{\text{nom}}(2\tau) \approx 1.7912\ \text{K/min}$, $M_{\text{total}}(2\tau) \approx 13.20318\ \text{K/min}$) for `5A-06` ($d = 1/50\ \text{min}$, $\tau_{\text{eff}}^{\max} = 1/25\ \text{min}$), and pinned pre-hold input `u_{-1} = 290 K` applied over $[t_0, t_0 + d]$. | Compute exact rational interval enclosures, lock deterministic Regime A fixture parameters and `5A-06` pre-hold `u_{-1} = 290 K` in `data/raw/case_5a/`, `data/manifest_5a_cstr.json`, and `assumed_runtime_parameters`; verify `satHalfSpace1D_sound`, `single_step_tube_and_barrier_sound`, `zoh_delay_mr_cbf_multi_step_sound`, and `satHalfSpace_infeasible_iff` on exact step-0/step-1 witnesses in Steps 2–3. |
| **Case 5A — Regime B Equilibrium Box, ISS Lyapunov Ultimate Bound & `5A-07` 2-D Budget** | Exact rational interval-certified $(\delta_{\text{eq}}, L_{x,\text{eq}}, L_{u,\text{eq}}, \nu_{\text{nom,eq}}(\tau_{\text{eff}}^{\max}))$ over the Regime B equilibrium box `[4/5, 19/20] mol/L × [318, 336] K` around `(0.87725 mol/L, 324.4754 K)` at `u_eq = 300 K`; exact `2 × 2` rational symmetric positive-definite Lyapunov matrix $P \in \mathbb{Q}^{2 \times 2}$ (verified locally via exact Sylvester minors $P_{00} > 0, \det P > 0$, decay rate $\lambda > 0$, and disturbance gain $\beta \ge 0$ in self-contained `iss_lyapunov_ultimate_bound_sound`, citing `FormalControl`'s `ControlPaperLib/Stability/LyapunovAndISS.lean` [`fb49fd07080291504283044733f3108daa7e666b3b97e911c4a3ab5f442892c9`] strictly as conceptual reference) and time-uniform ultimate bound $d_{\text{ISS}}(\delta_{\text{eq}})$ for `5A-03` (40-step synthetic accelerated $UA$ degradation ramp); and fresh 2-D interval-certified $(\delta_{2D}, L_{x,2D}, L_{u,2D}, \nu_{\text{nom},2D}(\tau_{\text{eff}}^{\max}))$ over $[F_{\min}, F_{\max}]$ plus positive weights $(w_1, w_2)$ for `5A-07`. | Compute exact rational interval enclosures, `2 × 2` rational Lyapunov matrix $P$ + Sylvester-minor witnesses, and `5A-07` 2-D KKT fixtures in Step 1; archive full Regime B constants in `data/manifest_5a_cstr.json` and `assumed_runtime_parameters`; discharge `boxQP_kkt_optimality_sound` and `iss_lyapunov_ultimate_bound_sound` in Steps 2–3. |
| **Case 5A — Layer-2 Betting & CUSUM Calibration Parameters** | Exact rational Layer-2 monitor parameters $(\mu_0, \texttt{betting\_deadband}, \lambda_j, w_j, G, \alpha_{\text{warn}}, \alpha_{\text{alarm}}, \kappa, h_{\text{warn}}, h_{\text{alarm}})$ for Regime A and Regime B (`5A-03` 40-step synthetic accelerated $UA$ degradation ramp), plus `degraded_margin_eta` and `issf_delta_excess_max` satisfying $0 \le \delta_{\text{excess},\max} \le \eta_{\text{deg}}$ and $T_{\text{box,hi}} + \delta_{\text{excess},\max}/\gamma \le 365\ \text{K}$. | Calibrate against Manipal RTD noise scale ($\sigma_{T_r} = 0.0311\ \text{K}$) and exact Regime B equilibrium null distribution $e_k = \epsilon_k$ to verify $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$, zero false alarms in `5A-01`, and timely `Degraded -> Fallback` (`W'_k >= 100`) detection in `5A-03`; lock exact rationals in `data/manifest_5a_cstr.json`. |
| **Case 5B — Zenodo `10.5281/zenodo.14868077` 1-Min Downsampled AEM Slice & Burn-In Split** | Exact sheet names, SHA-256 digests of the raw `.xlsx` files and 8-trace 1-min CSV slice (`<= 220 KB`), exact rational $(\mu_0, \varepsilon_{\text{noise}}, \varepsilon_{\text{deadband}}, \lambda_j, w_j, \kappa, h_{\text{warn}}, h_{\text{alarm}})$ calibrated strictly on the 2-h burn-in of `IrOx-additives-ionomer` rep 1 achieving `0` false alarms on the held-out remaining 18 h + reps 2–3 while triggering `W'_k >= 100` early on degrading traces, and exact steady-state ohmic-slope proxy value. | Unpack `14868077` in `outputs/cache/`, generate the deterministic 1-min mean CSV (`<= 220 KB`), perform strict 2-h burn-in calibration with zero leakage from held-out segments or degrading traces, and archive all parameters in `data/manifest_5b_electrolyzer.json`. |
| **Case 5C — Zenodo `10.5281/zenodo.17628963` Mini-Plant 60%/40% Split & Residual Thresholds** | Exact SHA-256 digests of `ContinuousDistillationData.zip`, `train_normal_experiment_001.csv` (`81.1 KB`), `test_anormal_experiment_001.csv` (`112.1 KB`), and `.yaml` fault logs (`~4 KB`); exact column names for `TH*`, `T210/T212`, `PDIC201`, `M203/A203`, and `PIC101`; exact 4-bank normalization scales $\sigma_{\text{cal},c}$ calibrated strictly on `rows 0..94` achieving `0` false fallbacks on held-out `rows 95..157` and deterministic detection latency on `test_anormal_experiment_001.csv`. | Unpack `ContinuousDistillationData.zip` in `outputs/cache/`, copy raw `operating_point_001` files verbatim into `data/raw/case_5c/`, transcribe `.yaml` physical units with provenance into `data/manifest_5c_miniplant.json`, and lock exact rational calibration thresholds strictly from `rows 0..94`. |
| **Lean 4 `v4.36.0` Kernel Scaling (`SafetyFilterFoundations.lean` & `GeneratedFilterCert{A,B,C}.lean`)** | Actual `lake build` wall-clock time and `maxHeartbeats` consumption for (a) self-contained `ville_maximal_ineq_v436` + `floored_supermartingale_step` in Lean `v4.36.0` + Mathlib `v4.36.0`, and (b) step-wise floored exact-rational betting wealth replay ($G = \texttt{betting\_rounding\_grid\_den}$) over 150–1,200 step trajectories. | Prototype `ville_maximal_ineq_v436` and `floored_supermartingale_step` early in Step 3, benchmark `maxHeartbeats` for floored trace replay at $G = 10^6$ (tuning $G$ if needed while keeping denominator bit-width bounded and supermartingale soundness 100% kernel-proved). |

---

## 7. Verified Bibliography

Every identifier below is live-verified against primary scholarly or repository metadata (and archived in `data/bib_resolution.json` during Step 1):

### Control Barrier Functions, ISSf, Sampled-Data Control & Runtime Assurance
1. **Ames, A. D., Xu, X., Grizzle, J. W., & Tabuada, P.** (2017). Control Barrier Function Based Quadratic Programs for Safety Critical Systems. *IEEE Transactions on Automatic Control*, 62(8), 3861–3876. DOI: `10.1109/TAC.2016.2638961`.
2. **Ames, A. D., Coogan, S., Egerstedt, M., Notomista, G., Sreenath, K., & Tabuada, P.** (2019). Control Barrier Functions: Theory and Applications. *European Control Conference (ECC)*, 3420–3431. DOI: `10.23919/ECC.2019.8796030`.
3. **Kolathaya, S., & Ames, A. D.** (2019). Input-to-State Safety With Control Barrier Functions. *IEEE Control Systems Letters*, 3(1), 108–113. DOI: `10.1109/LCSYS.2018.2853698`.
4. **Xiao, W., & Belta, C.** (2022). High-Order Control Barrier Functions. *IEEE Transactions on Automatic Control*, 67(7), 3655–3662. DOI: `10.1109/TAC.2021.3105491`.
5. **Breeden, J., Garg, K., & Panagou, D.** (2022). Control Barrier Functions in Sampled-Data Systems. *IEEE Control Systems Letters*, 6, 367–372. DOI: `10.1109/LCSYS.2021.3076127` (`arXiv:2103.03677`).
6. **Breeden, J., & Panagou, D.** (2023). Robust Control Barrier Functions under High Relative Degree and Input Constraints for Satellite Trajectories. *Automatica*, 155, 111109. DOI: `10.1016/j.automatica.2023.111109` (`arXiv:2107.04094`).
7. **Sha, L.** (2001). Using Simplicity to Control Complexity. *IEEE Software*, 18(4), 20–28. DOI: `10.1109/MS.2001.936213`.
8. **Mitsch, S., & Platzer, A.** (2016). ModelPlex: Verified Runtime Validation of Verified Cyber-Physical System Models. *Formal Methods in System Design*, 49, 33–74. DOI: `10.1007/s10703-016-0241-z`.
9. **Hobbs, K. L., Mote, M. L., Abate, M., Coogan, S. D., & Feron, E. M.** (2023). Runtime Assurance for Safety-Critical Systems: An Introduction to Safety Filtering Approaches for Complex Control Systems. *IEEE Control Systems Magazine*, 43(2), 28–65. DOI: `10.1109/MCS.2023.3234380`.

### Anytime-Valid Betting E-Processes, Sequential Change Detection & Formal Statistics
10. **Page, E. S.** (1954). Continuous Inspection Schemes. *Biometrika*, 41(1/2), 100–115. DOI: `10.1093/biomet/41.1-2.100`.
11. **Lorden, G.** (1971). Procedures for Reacting to a Change in Distribution. *The Annals of Mathematical Statistics*, 42(6), 1897–1908. DOI: `10.1214/aoms/1177693055`.
12. **Howard, S. R., Ramdas, A., McAuliffe, J. D., & Sekhon, J. S.** (2021). Time-Uniform, Nonparametric, Nonasymptotic Confidence Sequences. *The Annals of Statistics*, 49(2), 1055–1080. DOI: `10.1214/20-AOS1991`.
13. **Waudby-Smith, I., & Ramdas, A.** (2024). Estimating Means of Bounded Random Variables by Betting. *Journal of the Royal Statistical Society Series B: Statistical Methodology*, 86(1), 1–27. DOI: `10.1093/jrsssb/qkad009`.
14. **`Robby955/FormalSLT`** (Methodology reference only; not imported as a Lake dependency). Lean 4 formalization of empirical Bernstein inequalities and time-uniform bounds. License: `MIT`. URL: `https://github.com/Robby955/FormalSLT`.

### Chemical Process Models, Experimental Datasets & Upstream Formal Libraries
15. **Henson, M. A., & Seborg, D. E.** (1997). *Nonlinear Process Control*. Prentice Hall. ISBN: `978-0-13-625179-8`.
16. **Uppal, A., Ray, W. H., & Poore, A. B.** (1974). On the Dynamic Behavior of Continuous Stirred Tank Reactors. *Chemical Engineering Science*, 29(4), 967–985. DOI: `10.1016/0009-2509(74)80089-8`.
17. **Manipal Pilot-Plant CSTR PRBS Dataset** (`CSTR_24aug_PRBS_dataset.xlsx`, 0.5 s RTD thermal-mixing benchmark). Zenodo DOI: `10.5281/zenodo.22753301`. License: `CC-BY-4.0`.
18. **Hou, Y., Sekar, A., Jaramillo, T. F., Boettcher, S. W., et al.** (2025). Anion-exchange membrane water electrolysis durability dataset (`Fig. 2 IrOx-additives-ionomer.xlsx`, 20-h chronopotentiometry at `2 A/cm^2`, `70 °C`). *Science*, DOI: `10.1126/science.adw7100`; Zenodo DOI: `10.5281/zenodo.14868077`. License: `CC-BY-4.0`.
19. **Chen** (2026). 1D PEM Water Electrolyzer Model and Experimental Polarization/EIS Data (`LCWE_25_10`, 40/50/60 °C; Module 1 Target B anchor). Zenodo DOI: `10.5281/zenodo.23086317`. License: `CC-BY-4.0`.
20. **Muraleedharan, A., Ferre, A., Burger, J., et al.** (2025). Experimental time series data with and without anomalies from a continuous distillation mini-plant (`ContinuousDistillationData.zip`, RPTU / Fraunhofer ITWM). Zenodo DOI: `10.5281/zenodo.17628963` (License: `CC-BY-4.0`); Companion Preprint DOI: `10.31224/5631`.
21. **`FormalControl/FormalControl`** (Read-only upstream Lean 4 `v4.36.0` control library). Audited `HEAD = 31578b895c2adef39962ae1d083af10fedde10d7` (and Module 1/4 benchmark pin `cb298e6018301cc8ae07d4428750f751ffae3a71`). License: `Apache-2.0`.
