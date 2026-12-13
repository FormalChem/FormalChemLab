# Module 1 Research Plan: Measurement Uncertainty, Interval Arithmetic, and Model Discrepancy ($\delta$)

> **Status**: Planned research and prototype design (grounded in [docs/m0_baseline.md](m0_baseline.md) contracts and sibling-repository audit).  
> **Governance**: Governed by [AI-POLICY.md](../AI-POLICY.md), [ROADMAP.md](../ROADMAP.md), and the [Apache-2.0 License](../LICENSE).  
> **Scope Boundary**: This plan defines the mathematical formulation, two-tier verification architecture, candidate experimental targets, and acceptance criteria for Module 1 (`modules/m1_uncertainty/`). No sibling repository (`FormalChem/FormalChem`, `FormalChem/FormalChemGen`, `FormalControl/FormalControl`) is modified by Module 1.

---

## Status Ledger: Verified Capabilities vs. Planned Components

To maintain strict separation between existing verified artifacts and planned prototypes (per [AI-POLICY.md](../AI-POLICY.md)), the table below distinguishes verified sibling-repository assets from Module 1 work yet to be built.

| Component | Repository / Path | Current Status |
| :--- | :--- | :--- |
| Lean 4 chemical kinetics, electrochemistry, reactor & Tafel identifiability foundations (`v4.36.0`) | `FormalChem/FormalChem` (`ChemPaperLib/Kinetics/*`, `ChemPaperLib/Electrochemistry/*`, `ChemPaperLib/ChemicalEngineering/*`, `ChemPaperLib/Electrochemistry/TafelIdentifiability/*`) | **Existing / Verified** (upstream) |
| Compositional mechanism synthesis & `graph_sha256`-keyed specs (`her_surface`, `oer_surface`, `ReactorKineticSpec`) | `FormalChem/FormalChemGen` (`formalchemgen/schema.py`, `formalchemgen/screen.py`, `formalchemgen/certificate.py`) | **Existing / Verified** (upstream) |
| Gronwall inequality, `ExothermicCSTR`, digital implementation specs, `RatLDLT` + kernel `decide`, and Lipschitz robust CBF (`v4.36.0`) | `FormalControl/FormalControl` (`ControlPaperLib/Foundations/GronwallAndComparison.lean`, `ControlPaperLib/Applications/Benchmarks.lean`, `ControlPaperLib/Safety/ControlBarrierFunctions.lean`, `ControlPaperLib/DigitalImplementation/Assumptions.lean`, `ControlPaperLib/CertificateCheckers/Core.lean`) | **Existing / Verified** (upstream) |
| Six normative sidecar JSON contracts (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) | `FormalChemLab` ([docs/m0_baseline.md](m0_baseline.md) Section 4.2) | **Specified** (Module 1 instantiates 4 of 6; `discrimination_*@1` reserved for Module 2) |
| Rational/interval propagation engine, dataset manifests, $\delta$-sensitivity audit, fault-injection suite, and standalone Lean 4 certificate checker | `modules/m1_uncertainty/` | **Planned** (to be implemented after target selection) |

---

## 1. Problem Statement & Formal Mathematical Formulation

### 1.1 Core Research Question

Formal verification proves logical implication ($M \implies Y$), never the empirical truth of a chemical model $M$. In wet-lab and process chemistry, no kinetic parameter, thermodynamic constant, operating condition, or sensor reading is known as an exact real number in $\mathbb{R}$, and every mechanistic model omits physical effects (non-Arrhenius temperature dependence, secondary side reactions, mass-transport limitations, catalyst degradation, or non-ideal heat transfer).

Module 1 addresses a single foundational question:

> **How do real experimental error bars (rate parameters, activation energies, temperature/potential drift, concentration/current noise) and explicit model-discrepancy bounds ($\delta \ge 0$) enter kernel-verifiable formal statements so that a formal proof certifies a physical *operating envelope* rather than an idealized point on $\mathbb{R}$?**

### 1.2 Three-Layer Error Decomposition

To prevent parameter uncertainty, measurement noise, and structural modeling error from being conflated into an opaque fudge factor, Module 1 decomposes uncertainty into three typed, separately attributed layers.

#### Layer 1: Parametric Uncertainty
Model parameters $\theta \in \mathbb{R}^p$ are restricted to a closed rational axis-aligned box:
$$\theta \in \Theta = \prod_{i=1}^{p} [\underline{\theta}_i, \overline{\theta}_i] \subset \mathbb{R}^p, \qquad \underline{\theta}_i, \overline{\theta}_i \in \mathbb{Q}, \quad \underline{\theta}_i \le \overline{\theta}_i.$$
Each parameter interval $[\underline{\theta}_i, \overline{\theta}_i]$ is stored as one `parameter_interval@1` record with exact rational endpoints (`lower`, `upper`), physical `unit`, explicit epistemic `basis` $\in \{\text{"literature"}, \text{"fitted"}, \text{"assumed"}\}$, `provenance`, and foreign-key linkage (`mechanism_ref_id`, plus echoed `graph_sha256` when `source_type == "formalchemgen"`).

*Conservatism Note (Correlated Parameters)*: Axis-aligned boxes $\Theta$ over correlated kinetic parameters—such as pre-exponential factor $A$ and activation energy $E_a$ compensation in Arrhenius rate laws—are inherently conservative because box corners include parameter pairs inconsistent with joint regression confidence regions. Module 1 deliberately adopts axis-aligned rational boxes as its minimal, kernel-checkable MVP representation, decomposes envelope width in Acceptance Criterion 3 into **baseline parametric-box width ($\delta = 0$)** versus **incremental $\delta$ inflation**, and stages correlated affine or Taylor-model parameter sets as a named follow-on enhancement.

#### Layer 2: Measurement and Operating-Condition Uncertainty
Experimental inputs and outputs are represented as closed rational intervals in `observable_observation@1`:
1. **Operating-condition box** $u \in U = \prod_{j=1}^{m} [\underline{u}_j, \overline{u}_j] \subset \mathbb{R}^m$ with $\underline{u}_j, \overline{u}_j \in \mathbb{Q}$, encoded in `operating_conditions` as `{"lower": "<rat>", "upper": "<rat>", "unit": "<unit>"}` per variable (capturing temperature drift $\Delta T$, applied potential or current-density tolerance, feed composition/flow uncertainty, or sampling-period jitter).
2. **Observed quantity bracket** $Y_{\text{obs}} = [\underline{y}_{\text{obs}}, \overline{y}_{\text{obs}}] \subset \mathbb{R}$ with exact rational endpoints `value_lower` $= \underline{y}_{\text{obs}}$ and `value_upper` $= \overline{y}_{\text{obs}}$ ($\underline{y}_{\text{obs}} \le \overline{y}_{\text{obs}}$), distinct from the reported scalar measurement $y_{\text{meas}}$ (or $k_{\text{meas}}$):
   - For additive symmetric sensor error $|y_{\text{meas}} - y_{\text{true}}(u)| \le \epsilon_{\text{meas}}$, the bracket is $Y_{\text{obs}} = [y_{\text{meas}} - \epsilon_{\text{meas}},\, y_{\text{meas}} + \epsilon_{\text{meas}}]$.
   - For strictly positive quantities spanning orders of magnitude (such as elementary rate constants $k_{\text{meas}} > 0$) with relative uncertainty $r \in (0, 1)$, the strict positivity condition $r \in (0, 1)$ guarantees $k_{\text{meas}}(1 - r) > 0$, giving $Y_{\text{obs}} = [k_{\text{meas}}(1 - r),\, k_{\text{meas}}(1 + r)]$ or its outward-rounded exact rational log-space enclosure.
3. **Explicit Epistemic & Statistical Attribution**:
   - Every observation carries `uncertainty_type` from the normative 7-element enum (`"reported_error_bar"`, `"replicate_spread"`, `"instrument_spec"`, `"bot_eot_drift"`, `"digitized_assumed"`, `"assumed"`, `"simulated_benchmark"`), strictly keeping `"digitized_assumed"` separate from `"simulated_benchmark"` per [AI-POLICY.md](../AI-POLICY.md) Rule 4 so missing error bars or digitized plots are never disguised as replicate measurements or simulated benchmarks.
   - Every observation declares `bound_interpretation` and `coverage_factor`:
     - `"hard_bound"` (`coverage_factor = null`): a deterministic worst-case enclosure (e.g., certified instrument tolerance ceiling) asserted to contain $y_{\text{true}}(u)$ with certainty under the measurement specification.
     - `"standard_uncertainty"` (`coverage_factor = "1"`, $k = 1$) or `"expanded_uncertainty"` (e.g., `coverage_factor = "2"`, $k = 2$): statistical uncertainty intervals that do **not** guarantee $y_{\text{true}}(u) \in Y_{\text{obs}}$ with probability 1.
     - Any explicit inflation step (such as scaling a reported $k = 1$ standard uncertainty to $k = 2$) must be declared explicitly via `bound_interpretation`, `coverage_factor`, and `source` provenance—never applied silently.

#### Layer 3: Structural Model Discrepancy ($\delta \ge 0$)
Unmodeled physics is bounded explicitly by a locked, non-negative rational parameter $\delta \in \mathbb{Q}_{\ge 0}$ (`delta_bound`). Because algebraic/steady-state models and continuous-time dynamical models propagate discrepancy differently—and because strictly positive kinetic observables often compose naturally in log space—`model_discrepancy_cert@1` enforces two orthogonal enums: `delta_semantics` $\in \{\text{"observable\_residual"}, \text{"vector\_field\_bound"}\}$ and `delta_space` $\in \{\text{"linear"}, \text{"log"}\}$.

1. **Observable-level discrepancy (`delta_semantics = "observable_residual"`)**:
   - **Linear space (`delta_space = "linear"`)**:
     $$\forall u \in U,\qquad \bigl|y_{\text{true}}(u) - y_{\text{model}}(u; \theta)\bigr| \le \delta,$$
     composing additively with the parametric model envelope $[L_{\text{model}}, H_{\text{model}}]$ as $[L_{\text{model}} - \delta,\; H_{\text{model}} + \delta]$.
   - **Logarithmic space (`delta_space = "log"`)**: Requires strictly positive observables $y_{\text{model}}(u; \theta) > 0$ and $y_{\text{true}}(u) > 0$ ($0 < L_{\text{model}} \le y_{\text{model}}(u; \theta) \le H_{\text{model}}$) and bounds logarithmic discrepancy $\delta_{\ln} \in \mathbb{Q}_{\ge 0}$:
     $$\forall u \in U,\qquad \bigl|\ln y_{\text{true}}(u) - \ln y_{\text{model}}(u; \theta)\bigr| \le \delta_{\ln},$$
     which composes additively in $\ln y$ as $[\ln L_{\text{model}} - \delta_{\ln},\; \ln H_{\text{model}} + \delta_{\ln}]$, or equivalently multiplicatively in linear space as $[L_{\text{model}} e^{-\delta_{\ln}},\; H_{\text{model}} e^{+\delta_{\ln}}]$ (outward-rounded into exact rational endpoints $[L, H]$ using the certified `exp` enclosure).
   - *Domain match*: Algebraic and steady-state input-output models, including Arrhenius rate laws (`delta_space = "log"`), Butler–Volmer/Tafel polarization curves (`delta_space = "linear"`), and the $\varepsilon$-envelopes already formalized in `FormalChem/FormalChem` (`ChemPaperLib/Electrochemistry/TafelIdentifiability/AssumptionLedger.lean` and `ChemPaperLib/Electrochemistry/TafelIdentifiability/EvidenceBounds.lean`).

2. **Vector-field discrepancy (`delta_semantics = "vector_field_bound"`)**:
   $$\forall t \in [0, \tau],\qquad \bigl\|\dot{x}_{\text{true}}(t) - f_{\text{model}}(x_{\text{true}}(t), u(t); \theta)\bigr\| \le \delta.$$
   *Required Gronwall Hypotheses on $[0, \tau]$*:
   - Both the true trajectory $x_{\text{true}} : [0, \tau] \to \mathbb{R}^n$ and nominal model trajectory $x_{\text{model}} : [0, \tau] \to \mathbb{R}^n$ exist on $[0, \tau]$, accompanied by a certified enclosure of $x_{\text{model}}(t)$ over $[0, \tau]$.
   - There exists a forward-invariant trapping region $\mathcal{D}_{\text{trap}} \subset \mathbb{R}^n$ (with input box $U$) containing **both** $x_{\text{true}}(t)$ and $x_{\text{model}}(t)$ for all $t \in [0, \tau]$.
   - $f_{\text{model}}(\cdot, u; \theta)$ satisfies an $L_f$-Lipschitz (or one-sided/contracting comparison) constant $L_f \in \mathbb{R}$ in $x$ on $\mathcal{D}_{\text{trap}}$ for all $u \in U, \theta \in \Theta$.
   - Initial-state discrepancy satisfies $\|x_{\text{true}}(0) - x_{\text{model}}(0)\| \le d_0$ (`initial_bound_d0` $\in \mathbb{Q}_{\ge 0}$).

   Under these hypotheses, Gronwall comparison (`FormalControl/FormalControl`, `ControlPaperLib/Foundations/GronwallAndComparison.lean`) maps `(d_0, delta)` to a certified time-varying trajectory-deviation bound valid for any $L_f \in \mathbb{R}$ (both $L_f > 0$ and contracting $L_f < 0$, with continuous removable limit at $L_f = 0$):
   $$d_{\text{traj}}(t) = \begin{cases} d_0 e^{L_f t} + \dfrac{\delta}{L_f}\bigl(e^{L_f t} - 1\bigr), & L_f \neq 0, \\[6pt] d_0 + \delta t, & L_f = 0. \end{cases}$$

   *Bridge to Robust CBF (`ControlPaperLib/Safety/ControlBarrierFunctions.lean`)*: Over a zero-order-hold sampling interval $[0, \tau]$, let:
   - $L_x$ (`lipschitz_Lx`) and $L_u$ (`lipschitz_Lu`) be the state and input Lipschitz constants of **`cbfResidual`** on the relevant domain;
   - $\mathrm{cbfResidual}(z_{\text{ref}}, u_{\text{ref}})$ be **`cbfResidual` evaluated at the reference state/input $(z_{\text{ref}}, u_{\text{ref}})$** (the pre-deviation safety margin);
   - $d_X$ (`trajectory_bound_dX`) dominate the combined worst-case trajectory deviation $\sup_{t \in [0, \tau]} d_{\text{traj}}(t)$ plus the sensor measurement error budget `MeasurementErrorSpec.maxError` (`ControlPaperLib/DigitalImplementation/Assumptions.lean`);
   - $d_U$ (`input_bound_dU`) bound actuator, quantization, and input deviations relative to $u_{\text{ref}}$.

   Then `robust_cbf_residual_nonneg_of_lipschitz` directly certifies safety invariance whenever:
   $$L_x \, d_X + L_u \, d_U \le \mathrm{cbfResidual}(z_{\text{ref}}, u_{\text{ref}}).$$

### 1.3 Certificate Soundness & Empirical Falsifiability Contract

Module 1 formalizes both the forward certification direction and its conditional contrapositive invalidation interface to Module 2.

#### 1. Enclosure Soundness (Formal Theorem)
Let $M$ denote a declared model $y_{\text{model}}(u; \theta)$, with rational boxes $\Theta = [\underline{\theta}, \overline{\theta}]$, $U = [\underline{u}, \overline{u}]$, and locked `delta_bound` $\delta \in \mathbb{Q}_{\ge 0}$. Suppose exact interval arithmetic certifies rational bounds $[L_{\text{model}}, H_{\text{model}}] \subset \mathbb{R}$ satisfying:
$$\forall \theta \in \Theta,\; \forall u \in U,\qquad L_{\text{model}} \le y_{\text{model}}(u; \theta) \le H_{\text{model}}.$$
- **When `delta_semantics = "observable_residual"` and `delta_space = "linear"`**: Setting $L = L_{\text{model}} - \delta$ (`envelope_L`) and $H = H_{\text{model}} + \delta$ (`envelope_H`), the kernel-verified certificate proves:
  $$\forall \theta \in \Theta,\; \forall u \in U,\; \forall y_{\text{true}} \in \mathbb{R},\qquad \bigl|y_{\text{true}} - y_{\text{model}}(u; \theta)\bigr| \le \delta \implies y_{\text{true}} \in [L, H].$$
- **When `delta_semantics = "observable_residual"` and `delta_space = "log"`** (requiring $0 < L_{\text{model}}$ and $y_{\text{true}} > 0$): Let $[\underline{\ell}_{\text{model}}, \overline{\ell}_{\text{model}}]$ be a certified rational enclosure of $[\ln L_{\text{model}}, \ln H_{\text{model}}]$ and let $[L, H]$ be outward-rounded rational bounds satisfying $L \le L_{\text{model}} e^{-\delta_{\ln}}$ and $H_{\text{model}} e^{+\delta_{\ln}} \le H$. The kernel-verified certificate proves:
  $$\forall \theta \in \Theta,\; \forall u \in U,\; \forall y_{\text{true}} > 0,\qquad \bigl|\ln y_{\text{true}} - \ln y_{\text{model}}(u; \theta)\bigr| \le \delta_{\ln} \implies \ln y_{\text{true}} \in [\underline{\ell}_{\text{model}} - \delta_{\ln},\; \overline{\ell}_{\text{model}} + \delta_{\ln}] \;\wedge\; y_{\text{true}} \in [L, H].$$
- **When `delta_semantics = "vector_field_bound"`**: Under the full Gronwall hypotheses of Section 1.2 (trajectory existence on $[0, \tau]$, forward-invariant $\mathcal{D}_{\text{trap}}$ containing both $x_{\text{true}}$ and $x_{\text{model}}$, $L_f$-Lipschitz $f_{\text{model}}$, initial bound $d_0$, and certified enclosure of $x_{\text{model}}(t)$), the certificate proves that $x_{\text{true}}(t) \in B(x_{\text{model}}(t), d_{\text{traj}}(t))$ and that its observable projection stays inside $[L(t), H(t)]$ on $[0, \tau]$.

#### 2. Empirical Consistency vs. Conditional Contrapositive Invalidation (Bridge to Module 2)
Let $\text{PremiseBundle}(u^*, y_{\text{true}})$ denote the conjunction $\theta \in \Theta \;\wedge\; u^* \in U \;\wedge\; \text{DiscrepancyBound}(y_{\text{true}}(u^*), y_{\text{model}}(u^*; \theta), \delta)$ (under the declared `delta_semantics` and `delta_space`). Given an observation bracket $Y_{\text{obs}} = [\underline{y}_{\text{obs}}, \overline{y}_{\text{obs}}]$ at $u^* \in U$, the Lean 4 theorem proves the **conditional logical implication**:
$$y_{\text{true}}(u^*) \in Y_{\text{obs}} \;\wedge\; \bigl(Y_{\text{obs}} \cap [L, H] = \emptyset\bigr) \implies \neg\,\text{PremiseBundle}(u^*, y_{\text{true}}).$$

How disjointness maps to `empirical_verdict` in `model_discrepancy_cert@1` depends strictly on `observable_observation@1.bound_interpretation`:
- **`"consistent"`**: $Y_{\text{obs}} \cap [L, H] \neq \emptyset$, equivalently $\max(\underline{y}_{\text{obs}}, L) \le \min(\overline{y}_{\text{obs}}, H)$. Consistency confirms that the observation does not refute $\text{PremiseBundle}$; it does **not** prove $M$ is true.
- **`"inconsistent_at_coverage"`**: $Y_{\text{obs}} \cap [L, H] = \emptyset$ when `bound_interpretation` is `"expanded_uncertainty"` or `"standard_uncertainty"` at declared `coverage_factor` $k$. Because $y_{\text{true}}(u^*) \in Y_{\text{obs}}$ is a statistical coverage statement rather than a deterministic certainty, disjointness establishes **statistical inconsistency at declared coverage $k$**, not deterministic refutation.
- **`"falsified_hard_bound"`**: $Y_{\text{obs}} \cap [L, H] = \emptyset$ **reserved strictly** for observations with `bound_interpretation == "hard_bound"` (`coverage_factor = null`). Only under a certified hard bound does disjointness refute at least one premise in $\text{PremiseBundle}$ (or the hard-bound instrument specification itself).
- **`"not_evaluated"`**: Recorded when no observations were evaluated (`observation_ids = []`).

*Bridge to Module 2 (Discriminative OED)*: Disjoint certified envelopes $[L_1(u), H_1(u)] \cap [L_2(u), H_2(u)] = \emptyset$ provide the **set-separation predicate** on which Module 2's cost-weighted discriminative optimal experimental design (`discrimination_task@1` / `discrimination_result@1`) builds. Envelope disjointness alone does not refute a mechanism; actual empirical discrimination at $u$ requires an experimental observation $Y_{\text{obs}}$ at $u$ that is consistent with one envelope while disjoint from the rival (e.g., $Y_{\text{obs}} \cap [L_1(u), H_1(u)] \neq \emptyset$ and $Y_{\text{obs}} \cap [L_2(u), H_2(u)] = \emptyset$, which for anticipated observation half-width $\epsilon_{\text{obs}}$ motivates planning conditions whose envelope separation exceeds $2\epsilon_{\text{obs}}$).

#### 3. Strict `AI-POLICY.md` Guard on $\delta$
Per [AI-POLICY.md](../AI-POLICY.md) (Rules 1, 3, and 4):
- `delta_bound`, `delta_semantics`, `delta_space`, $\Theta$, $U$, and $Y_{\text{obs}}$ (including `bound_interpretation` and `coverage_factor`) are **immutable, explicitly locked inputs** in `model_discrepancy_cert@1` and in the generated Lean 4 theorem statement.
- No automated optimization, proof-repair, or agent loop may silently inflate `delta_bound`, widen $\Theta$, or alter $Y_{\text{obs}}$ to convert an inconsistent, falsified, or failed check into a pass.
- When an audit script computes the minimum empirical discrepancy $\delta^*$ required to cover a dataset, $\delta^*$ must be reported strictly as a diagnostic sensitivity metric alongside the $\delta = 0$ baseline and any pre-declared domain threshold $\delta_{\text{spec}}$—never silently substituted into a specification certificate.

---

## 2. Two-Tier Computational & Verification Architecture

Module 1 adopts a decoupled **"compute outside, verify inside"** architecture aligned with the Module 0 audit and the repository's Apache-2.0 license.

```mermaid
flowchart LR
    D["Primary Dataset & Manifest (DOI, License, SHA-256)"] --> P["Tier 1: Python Rational Interval Engine"]
    M["Module 0 Contracts (mechanism_ref@1, parameter_interval@1)"] --> P
    P --> J["Validated JSON Artifacts (observable_observation@1, model_discrepancy_cert@1)"]
    P --> A["Sensitivity Sweep & Fault-Injection Audit (reports/)"]
    P --> L["Generated Standalone .lean Rational Certificate"]
    L --> K["Tier 2: Lean 4 v4.36.0 Kernel Checker (zero sorry, zero native_decide)"]
    K --> V["Verified Verdict + #print axioms Audit (reports/)"]
```

### 2.1 Tier 1 — Untrusted / Reproducible Python Prototype Engine

As a design target, Tier 1 is structured to run standalone in pure Python on any lightweight workstation with zero Lean compilation required during development, data ingestion, or parameter exploration.

- **Exact Rational Interval Arithmetic**:
  - Algebraic operations ($+, -, \times, \div$, integer powers, rational inequalities) are executed over Python's exact `fractions.Fraction`, eliminating IEEE-754 rounding drift in interval endpoints $[\underline{q}, \overline{q}] \in \mathbb{Q}^2$.
- **Rigorous Rational Enclosures for Transcendental Functions (`exp`, `ln`)**:
  - Arrhenius kinetics ($k(T) = A \exp(-E_a / RT)$) and Butler–Volmer/Tafel/Nernst relations require sound bounds on $\exp(x)$ and $\ln(x)$.
  - **`exp(x)` enclosure**:
    - Because $\exp : \mathbb{R} \to \mathbb{R}_{>0}$ is strictly increasing, interval evaluation $\exp([\underline{x}, \overline{x}])$ evaluates **only at the two endpoints** $\underline{x}$ and $\overline{x}$ (lower enclosure at $\underline{x}$, upper enclosure at $\overline{x}$), preventing dependency blow-up.
    - For a scalar $x \in \mathbb{Q}$, choose integer $k \ge 0$ such that $r = x / 2^k$ satisfies $|r| \le 1/2$. Because $|r| \le 1/2 \implies e^{|r|} \le e^{1/2} < 2$, the Lagrange remainder of the degree-$n$ Taylor polynomial satisfies the explicit rational bound:
      $$\left|e^r - \sum_{j=0}^{n} \frac{r^j}{j!}\right| \le \frac{|r|^{n+1}}{(n+1)!} e^{|r|} < \frac{|r|^{n+1}}{(n+1)!} \cdot 2.$$
    - Reconstructing $e^x = (e^r)^{2^k}$ via $k$ repeated exact rational interval squarings amplifies the relative width roughly by a factor of $2^k$ (since $(1 + \varepsilon)^{2^k} \approx 1 + 2^k \varepsilon$); therefore the Taylor truncation degree $n$ is selected dynamically to compensate for $k$ and maintain target tightness.
  - **`ln(x)` enclosure**:
    - Strict positivity $x > 0$ is mandatory: **any input interval $[\underline{x}, \overline{x}]$ with $\underline{x} \le 0$ is rejected immediately as a domain error**.
    - Because $\ln : \mathbb{R}_{>0} \to \mathbb{R}$ is strictly increasing, interval evaluation $\ln([\underline{x}, \overline{x}])$ evaluates **only at the two endpoints** $\underline{x}$ and $\overline{x}$ (zero dependency blow-up).
    - For a rational scalar $x > 0$, perform dyadic range reduction with a **signed integer exponent $m \in \mathbb{Z}$** (explicitly allowing $m < 0$ when $0 < x < 1$) so that $x = 2^m \cdot s$ with $s \in [1, 2]$, giving $\ln x = m \ln 2 + \ln s$.
    - Transform $s \in [1, 2]$ to $z = \frac{s - 1}{s + 1} \in [0, 1/3]$ and evaluate the positive-term series:
      $$\ln s = 2\,\operatorname{artanh}(z) = 2\sum_{j=0}^{n} \frac{z^{2j+1}}{2j+1} + R_n(z), \qquad 0 \le R_n(z) \le \frac{2 z^{2n+3}}{(2n+3)(1 - z^2)}.$$
      Combining the exact rational bracket for $\ln s$ with certified rational brackets $[\underline{\ell}_2, \overline{\ell}_2] \ni \ln 2$ (handling the sign of $m$ in exact interval multiplication) yields a strictly sound rational enclosure of $\ln x$.
  - `mpmath` (BSD-3-Clause) is used exclusively as an **untrusted numerical oracle** for cross-checking tightness and sanity during prototyping—never as a soundness dependency of any certified bound.
  - **Optional future external cross-checkers** (deferred past Module 1 MVP): `dReal4` (Apache-2.0) for $\delta$-decidable nonlinear arithmetic, and Julia `IntervalArithmetic.jl` / `TaylorModels.jl` (MIT) for higher-order ODE Taylor models in Module 5.
- **Normative Sidecar JSON Contracts (Exact Alignment with [docs/m0_baseline.md](m0_baseline.md) Section 4.2)**:
  - [docs/m0_baseline.md](m0_baseline.md) Section 4.2 is the single normative specification of the **six** `FormalChemLab` sidecar JSON contracts. Module 1 instantiates **four of the six** (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`), while `discrimination_task@1` and `discrimination_result@1` are reserved for Module 2.
  - Every contract uses `"schema"` as its version discriminator and references the exact field names, types, and enum values specified in [docs/m0_baseline.md](m0_baseline.md) Section 4.2:
    1. **`mechanism_ref@1`** (produced by a `FormalChemLab` adapter; never mutates `FormalChemGen`): `schema`, `mechanism_ref_id`, `source_type` $\in \{\text{"formalchemgen"}, \text{"standalone\_literature"}\}$, `graph_sha256` (required 64-hex if `"formalchemgen"`, else `null`), `spec_sha256` (required 64-hex if `"formalchemgen"`, else `null`), `equation_sha256` (required 64-hex if `"standalone_literature"`—no hashless escape hatch), `family` $\in \{\text{"her\_surface"}, \text{"oer\_surface"}, \text{"catalytic\_reactor"}, \text{"elementary\_kinetics"}, \text{"electrolysis\_polarization"}\}$, `name`, `module_prefix` (required `"M<graph_sha12>"` if `"formalchemgen"`, else `null`), `required_theorems`, `sibling_repo_ref`, `screen_status` $\in \{\text{"pass"}, \text{"fail"}, \text{"not\_applicable"}, \text{"unknown"}\}$, `cert_status` $\in \{\text{"verified"}, \text{"failed"}, \text{"not\_run"}\}$.
    2. **`parameter_interval@1`** (one record per parameter): `schema`, `mechanism_ref_id`, `graph_sha256` (echoed from `mechanism_ref@1`, or `null`), `parameter`, exact rational `lower` and `upper`, `unit`, `basis` $\in \{\text{"literature"}, \text{"fitted"}, \text{"assumed"}\}$, `provenance`.
    3. **`observable_observation@1`**: `schema`, `observation_id`, `quantity`, `operating_conditions` (map variable $\to$ `{"lower", "upper", "unit"}`), exact rational `value_lower` and `value_upper`, `unit`, `uncertainty_type` $\in \{\text{"reported\_error\_bar"}, \text{"replicate\_spread"}, \text{"instrument\_spec"}, \text{"bot\_eot\_drift"}, \text{"digitized\_assumed"}, \text{"assumed"}, \text{"simulated\_benchmark"}\}$, `bound_interpretation` $\in \{\text{"hard\_bound"}, \text{"expanded\_uncertainty"}, \text{"standard\_uncertainty"}\}$, `coverage_factor` (exact rational string, or `null` for `"hard_bound"`), `dataset_doi`, `dataset_license`, `data_sha256`, `source`.
    4. **`model_discrepancy_cert@1`**: `schema`, `cert_id`, `mechanism_ref_id`, `input_digests` (`{"mechanism_ref_sha256", "parameter_intervals_sha256", "observations_sha256"}`), `observation_ids`, `domain` (map state/input var $\to$ `{"lower", "upper", "unit"}`), `delta_bound`, `delta_semantics` $\in \{\text{"observable\_residual"}, \text{"vector\_field\_bound"}\}$, `delta_space` $\in \{\text{"linear"}, \text{"log"}\}$, `envelope_L`, `envelope_H`, `initial_bound_d0`, `trajectory_bound_dX`, `input_bound_dU`, `lipschitz_Lx`, `lipschitz_Lu`, `checker_backend` $\in \{\text{"python\_interval"}, \text{"lean4\_rat"}, \text{"lean4\_floatlib"}\}$, `lean_certificate_path`, `proof_status` $\in \{\text{"verified"}, \text{"failed"}, \text{"not\_run"}\}$, `empirical_verdict` $\in \{\text{"consistent"}, \text{"inconsistent\_at\_coverage"}, \text{"falsified\_hard\_bound"}, \text{"not\_evaluated"}\}$.
    5. **`discrimination_task@1` & `discrimination_result@1`** *(reserved for Module 2)*: `schema`, `candidate_ref_ids`, `condition_domain` (`{"lower", "upper", "unit"}`), `criterion` $\in \{\text{"set\_disjointness"}, \text{"max\_interval\_separation"}, \text{"cost\_weighted\_separation"}\}$, plus `witness_conditions` and `falsified_ref_ids` in `discrimination_result@1`.

### 2.2 Tier 2 — Kernel-Verified Lean 4 Certificate Checker

Tier 2 independently verifies the mathematical soundness of the envelopes emitted by Tier 1 inside the Lean 4 kernel (`leanprover/lean4:v4.36.0` + Mathlib `v4.36.0`, matching both `FormalChem/FormalChem` and `FormalControl/FormalControl`).

- **Primary Minimal Path (Zero Third-Party Dependency Risk)**:
  - Tier 1 emits compact, self-contained `.lean` certificate snippets with exact `ℚ` endpoints and rational Taylor / $\operatorname{artanh}$ witnesses.
  - Verification follows two established patterns from the sibling repositories:
    1. `FormalControl/FormalControl`'s `ControlPaperLib/CertificateCheckers/Core.lean` (`RatLDLT` + in-kernel `decide` verification pattern—strictly forbidding `native_decide` so verification never leaves the Lean kernel);
    2. `FormalChem/FormalChem`'s `ChemPaperLib/Electrochemistry/TafelIdentifiability/Foundations.lean` rational bracketing and `ChemPaperLib/Electrochemistry/TafelIdentifiability/AssumptionLedger.lean` / `ChemPaperLib/Electrochemistry/TafelIdentifiability/EvidenceBounds.lean` contrapositive structure.
  - Transcendental enclosures (`Real.exp`, `Real.log`) are checked using lightweight Mathlib4 lemmas (`Real.exp_bound`, `Real.exp_bound'`, `Real.exp_nat_mul`, monotonicity of `Real.exp`/`Real.log`, and geometric-series remainder bounds), reducing every enclosure and disjointness/invalidation obligation to pure `ℚ` arithmetic closed by `norm_num` or kernel `decide`.
  - Every verified certificate must pass `#print axioms` with **zero `sorry`**, **zero `native_decide`**, and only the three standard Lean axioms (`propext`, `Classical.choice`, `Quot.sound`).
- **Secondary Evaluation Path (Benchmark Before Adoption)**:
  - Before taking any external Lean interval/symbolic library as a hard dependency, Module 1 will run a small isolated compatibility and compile-time benchmark against `leanprover/lean4:v4.36.0` for `lean-dojo/FloatLib` (MIT), `alerad/leancert` (Apache-2.0), and `lean-dojo/SymLean` (Apache-2.0). Module 1 delivery does not block on third-party library compatibility with `v4.36.0`.
- **Toolchain Footprint Design Targets**:
  - *Design target (Python)*: The prototype under `modules/m1_uncertainty/` runs standalone with zero Lean build requirement.
  - *Design target (Lean)*: Generated `.lean` certificate files stay compact and import only standard Mathlib4 modules already cached for `v4.36.0`, targeting kernel checking times under a few seconds on any user-space `elan` install or existing `v4.36.0` Lean host (actual wall-clock timings will be measured and recorded during implementation rather than assumed in advance).

---

## 3. Candidate Experimental Targets (Structured Comparison)

To keep Module 1 grounded in verifiable data rather than toy synthetic formulas, three concrete candidate targets were audited against primary open data sources and sibling-repository modules.

### Target A — Gas-Phase Elementary Arrhenius Kinetics & Ignition Delay Envelope (ReSpecTh)

- **Primary Data Source**: **ReSpecTh** kinetics repository (Turányi, Zsély et al., *Scientific Data* 2025, DOI `10.1038/s41597-025-05272-6`, `CC-BY-4.0`, XML RKD v2.4). Target scope: one clean elementary reaction rate-coefficient dataset—direct wet-lab $k(T)$ measurements across temperature for a canonical $\text{H}_2/\text{O}_2$ or $\text{CH}_4$ elementary step (with an optional ignition-delay subset as a follow-on extension).
- **Observed Quantities & Error Structure**:
  - **Explicit Step 1 Verification Required**: While ReSpecTh RKD v2.4 natively encodes experimental uncertainty fields, the $\pm 10\text{–}20\%$ uncertainty figure audited in [docs/m0_baseline.md](m0_baseline.md) is reported in the paper for **ignition delay times (IDTs)**—it must **not** be assumed a priori for direct elementary $k(T)$ measurements. Step 1 of a Target A prototype must retrieve and inspect the RKD v2.4 XML files to verify which specific $\text{H}_2/\text{O}_2$ or $\text{CH}_4$ direct elementary $k(T)$ XML files exist, record their actual per-point uncertainty values (`uncertainty_type = "reported_error_bar"`), and determine their statistical interpretation (`bound_interpretation` and `coverage_factor`).
  - Separates parametric Arrhenius box $(A, E_a)$ (`parameter_interval@1`) and temperature uncertainty $\Delta T$ (`operating_conditions`) from experimental $k(T)$ brackets $Y_{\text{obs}}$.
  - Structural discrepancy $\delta_{\ln}$ uses **`delta_semantics = "observable_residual"`** with **`delta_space = "log"`** (requiring $k_{\text{model}}(T; \theta) > 0$ and $k_{\text{true}}(T) > 0$), composing additively in $\ln k(T)$ as $[\ln L_{\text{model}} - \delta_{\ln},\; \ln H_{\text{model}} + \delta_{\ln}]$—equivalently $[L_{\text{model}} e^{-\delta_{\ln}},\; H_{\text{model}} e^{+\delta_{\ln}}]$ in linear space—to bound non-Arrhenius curvature ($T^n$ deviation from two-parameter Arrhenius) and secondary-reaction interference.
- **Sibling-Repo Alignment**:
  - Directly connects to `FormalChem/FormalChem` (`ChemPaperLib/Kinetics/ArrheniusLaw.lean`, `ChemPaperLib/Kinetics/MassAction.lean`, `ChemPaperLib/Kinetics/Network.lean`).
  - Builds the exact RKD v2.4 XML parser, provenance manifest, and Arrhenius interval checker needed immediately for **Module 2** (competing kinetic mechanism falsification).
- **Trade-Offs**:
  - *Strength*: Strongest primary wet-lab uncertainty schema—the only audited public kinetics repository with native per-point error bars in a standardized XML schema (subject to Step 1 verification of specific direct $k(T)$ files).
  - *Limitation*: Purely algebraic/kinetic in Module 1; weaker immediate coupling to `FormalControl/FormalControl` closed-loop control benchmarks.

### Target B — Water Electrolysis Polarization, Tafel Slope & BOT/EOT Drift Envelope (PEM/AEM)

- **Primary Data Sources**:
  - Chen (2026), PEM electrolyzer measured cell voltage and high-frequency resistance (HFR) at 40/50/60 °C (Zenodo DOI `10.5281/zenodo.23086317`, `CC-BY-4.0`); and/or
  - Hou, Sekar, Jaramillo, Boettcher et al. (2025), AEM pure-water electrolysis beginning-of-test (BOT) vs. end-of-test (EOT) polarization and durability curves (Zenodo DOI `10.5281/zenodo.14868077`, `CC-BY-4.0`).
- **Observed Quantities & Error Structure**:
  - Cell polarization voltage $E(j, T)$ and iR-corrected activation overpotential $\eta_{\text{act}}(j) = E(j, T) - E_{\text{rev}}(T) - j \cdot \text{HFR}$ as a function of current density $j$, decomposing Nernst $E_{\text{rev}}(T)$, ohmic loss $j \cdot \text{HFR}$, Butler–Volmer/Tafel kinetics $(j_0, \alpha)$, and mass-transport overpotential.
  - **Thermodynamic & Non-Ohmic Bookkeeping**: Interval propagation must explicitly account for thermodynamic uncertainty in $E_{\text{rev}}(T)$ (temperature, pressure, and water/gas activity sensitivity) and for **non-ohmic / contact-resistance drift beyond HFR** between BOT and EOT, rather than silently absorbing them into activation overpotential.
  - **Explicit Step 1 Verification Required**: Public Zenodo landing pages for both records do not declare per-point replicate error bars. Step 1 of a Target B prototype **must** unpack and inspect the underlying spreadsheets for replicate measurements: if replicates are present, compute empirical spread (`uncertainty_type = "replicate_spread"`, with explicit `bound_interpretation` and `coverage_factor`); if absent, instrument/HFR tolerance bounds must be explicitly declared (`uncertainty_type = "instrument_spec"` or `"assumed"`), never presented as measured replicate error bars.
  - **Distinction Between Drift Observations and Model Discrepancy**: In the AEM durability dataset, observed BOT-to-EOT polarization drift is recorded in `observable_observation@1` with `uncertainty_type = "bot_eot_drift"`, which is kept strictly distinct from the locked model-discrepancy bound $\delta(j)$ (`delta_semantics = "observable_residual"`, `delta_space = "linear"`) in `model_discrepancy_cert@1` calibrated against that drift.
- **Sibling-Repo Alignment**:
  - Tightest immediate bridge to **both** `FormalChem/FormalChem` (`ChemPaperLib/Electrochemistry/NernstEquation.lean`, `ChemPaperLib/Electrochemistry/ButlerVolmer.lean`, and `ChemPaperLib/Electrochemistry/TafelIdentifiability/{Foundations,AssumptionLedger,EvidenceBounds}.lean`, which already contain $\varepsilon$-envelopes and `falsify_*` contrapositive theorems) **and** `FormalChem/FormalChemGen` (`her_surface` / `oer_surface` mechanism specs).
- **Trade-Offs**:
  - *Strength*: Fastest end-to-end Lean 4 + `FormalChemGen` closure leveraging existing `TafelIdentifiability` theorems on real energy-electrochemistry data.
  - *Limitation*: Per-point replicate error bars are unconfirmed prior to Step 1 unpacking and may require explicitly attributed instrument/assumed bounds; weaker immediate link to `FormalControl/FormalControl`.

### Target C — Non-Isothermal Exothermic CSTR Thermal Runaway Safety Envelope (`FormalChem × FormalControl`)

- **Primary Data Status (Explicitly Honest)**:
  - The Module 0 audit of public repositories found **no well-documented open raw wet-lab calorimetry trajectory dataset with error bars** for classic exothermic CSTR/hydrolysis benchmarks (acetic anhydride hydrolysis, $\text{H}_2\text{O}_2$ decomposition, propylene oxide hydrolysis): Zenodo record `10.5281/zenodo.22689367` lacks metadata and column specifications, while Garcia-Hernandez et al. (2019) publishes figures without machine-readable raw tables.
  - Accordingly, per [AI-POLICY.md](../AI-POLICY.md) Rule 4, Target C **must** be framed transparently as a **literature-calibrated physical benchmark**: published kinetic parameter intervals $(k_0, E_a, \Delta H_{\text{rxn}}, UA)$ (`basis = "literature"` or `"assumed"`) paired with trajectories whose `uncertainty_type` strictly separates digitized literature plots (`uncertainty_type = "digitized_assumed"`) from forward-simulated benchmark trajectories (`uncertainty_type = "simulated_benchmark"`)—never collapsing both into a single label or presenting either as raw wet-lab measurements.
- **Observed Quantities & Error Structure**:
  - State trajectories $(C_A(t), T(t))$ under jacket cooling temperature $T_c$, parameter intervals on $(k_0, E_a, \Delta H_{\text{rxn}}, UA)$, **initial-state error bound `initial_bound_d0` ($d_0$)**, sensor error `MeasurementErrorSpec.maxError`, actuator/quantization error `input_bound_dU` ($d_U$) and `InputSaturationSpec`, ZOH sampling period `SamplingSpec.period`, and vector-field discrepancy $\|\dot{x}_{\text{true}} - f_{\text{model}}(x_{\text{true}}, u)\| \le \delta$ (`delta_semantics = "vector_field_bound"`, `delta_space = "linear"`) mapped via Gronwall's inequality into `trajectory_bound_dX` ($d_X$) and checked against `cbfResidual` Lipschitz constants `lipschitz_Lx`, `lipschitz_Lu`.
- **Sibling-Repo Alignment**:
  - Uniquely spans **all three** sibling repositories simultaneously:
    - `FormalChem/FormalChem`: `ChemPaperLib/ChemicalEngineering/Reactors.lean`, `ChemPaperLib/ChemicalEngineering/AdiabaticReactor.lean`, `ChemPaperLib/Kinetics/ArrheniusLaw.lean`;
    - `FormalChem/FormalChemGen`: `ReactorKineticSpec`;
    - `FormalControl/FormalControl`: `ControlPaperLib/Applications/Benchmarks.lean` (`ExothermicCSTR`), `ControlPaperLib/Foundations/GronwallAndComparison.lean`, `ControlPaperLib/DigitalImplementation/Assumptions.lean`, `ControlPaperLib/Safety/ControlBarrierFunctions.lean` (`robust_cbf_residual_nonneg_of_lipschitz`).
- **Trade-Offs**:
  - *Strength*: Highest cross-repository architectural leverage (`FormalChem × FormalControl`) and direct runway into Module 5 online safety filters.
  - *Limitation*: Weakest primary wet-lab dataset provenance for Module 1 (literature parameter intervals + explicitly tagged `digitized_assumed` or `simulated_benchmark` trajectories rather than raw open experimental CSV/XML), plus higher ODE/Gronwall verification complexity.

### 3.1 Decision Comparison Matrix

| Criterion | Target A: ReSpecTh Arrhenius Kinetics | Target B: PEM/AEM Water Electrolysis | Target C: Exothermic CSTR Safety Envelope |
| :--- | :--- | :--- | :--- |
| **1. Primary Wet-Lab Provenance** | **High** — Open `CC-BY-4.0` XML repository (`10.1038/s41597-025-05272-6`) with raw experimental kinetic records | **High** — Open `CC-BY-4.0` Zenodo experimental PEM/AEM datasets (`23086317`, `14868077`) | **Low (Benchmark Only)** — No raw open wet-lab calorimetry tables with metadata; literature intervals + `digitized_assumed` / `simulated_benchmark` trajectories |
| **2. Native Error Bars** | **Yes (Native; Step 1 file check required)** — RKD v2.4 XML provides per-point uncertainties (paper reports typical IDT $\pm 10\text{–}20\%$; direct $k(T)$ per-file values and coverage factors verified in Step 1) | **Unconfirmed (Step 1 archive check required)** — Replicates checked after unpacking; BOT/EOT drift (`bot_eot_drift`) informs physical $\delta(j)$ (`observable_residual`), tracking $E_{\text{rev}}(T)$ and non-ohmic/contact-resistance drift | **No** — Literature parameter intervals (`basis = literature`/`assumed`); digitized points labeled `digitized_assumed` and simulated trajectories labeled `simulated_benchmark` (never conflated) |
| **3. Algebraic vs. ODE Complexity** | **Low (Algebraic)** — Two-parameter Arrhenius (`exp`/`ln`), `delta_space = "log"`, exact rational enclosure | **Low–Moderate (Algebraic)** — Nernst + ohmic HFR + Tafel/Butler–Volmer (`ln`/`exp`), `delta_space = "linear"` | **High (Nonlinear ODE)** — Coupled $(C_A, T)$ ODE + trapping region $\mathcal{D}_{\text{trap}}$ + $d_0$ + Gronwall tube $d_X$ + ZOH-CBF |
| **4. `FormalChem/FormalChem` Alignment** | **High** — `ChemPaperLib/Kinetics/ArrheniusLaw.lean`, `ChemPaperLib/Kinetics/MassAction.lean`, `ChemPaperLib/Kinetics/Network.lean` | **Very High** — `ChemPaperLib/Electrochemistry/NernstEquation.lean`, `ChemPaperLib/Electrochemistry/ButlerVolmer.lean`, `ChemPaperLib/Electrochemistry/TafelIdentifiability/{Foundations,AssumptionLedger,EvidenceBounds}.lean` | **High** — `ChemPaperLib/ChemicalEngineering/Reactors.lean`, `ChemPaperLib/ChemicalEngineering/AdiabaticReactor.lean`, `ChemPaperLib/Kinetics/ArrheniusLaw.lean` |
| **5. `FormalChem/FormalChemGen` Alignment** | **Moderate** — Connects via `mechanism_ref@1` (`standalone_literature` or kinetic rate adapter) | **High** — Direct match to `her_surface` / `oer_surface` electrocatalysis specs | **High** — Direct match to `ReactorKineticSpec` |
| **6. `FormalControl/FormalControl` Alignment** | **Low** — No closed-loop control dynamics in Module 1 | **Low** — Steady-state polarization; control enters only if stack dynamics are added later | **Very High** — Direct match to `ControlPaperLib/Applications/Benchmarks.lean` (`ExothermicCSTR`), `ControlPaperLib/Foundations/GronwallAndComparison.lean`, `ControlPaperLib/DigitalImplementation/Assumptions.lean`, `ControlPaperLib/Safety/ControlBarrierFunctions.lean` |
| **7. Direct Runway to Modules 2 / 5** | **Direct runway to Module 2** (competing kinetic mechanism falsification on ReSpecTh) | **Strong runway to Module 2** (electrocatalytic Tafel pathway falsification) | **Direct runway to Module 5** (online ZOH-CBF safety filters + residual monitoring) |

### 3.2 Transparent Selection Recommendation

Target selection depends on which research objective takes priority for Module 1:

1. **Select Target A (ReSpecTh Arrhenius Kinetics)** if the top priority is **strictest primary wet-lab error-bar schema and a direct runway into Module 2** (reusing the RKD v2.4 ingestion pipeline and exact `delta_space = "log"` interval certificates for competing kinetic mechanism falsification, subject to Step 1 inspection of direct elementary $k(T)$ XML files).
2. **Select Target B (PEM/AEM Electrolysis Polarization + BOT/EOT Drift)** if the top priority is **fastest end-to-end Lean 4 + `FormalChemGen` closure** on real energy-chemistry data by directly extending `FormalChem/FormalChem`'s existing `ChemPaperLib/Electrochemistry/TafelIdentifiability` $\varepsilon$-envelopes and `falsify_*` theorems (subject to Step 1 unpacking verification of replicate error bars and accounting for $E_{\text{rev}}(T)$ and non-ohmic/contact-resistance drift).
3. **Select Target C (Exothermic CSTR)** only if the top priority is **immediately closing the `FormalChem × FormalControl` Gronwall + ZOH-CBF loop** toward Module 5, while explicitly accepting a literature-calibrated benchmark (`digitized_assumed` / `simulated_benchmark`) rather than raw open wet-lab trajectories in Module 1.

*(Note: Targets A and B both use `delta_semantics = "observable_residual"` and share the exact same Tier 1 rational `exp`/`ln` interval engine and Tier 2 Lean 4 certificate checker; Target C adds the `delta_semantics = "vector_field_bound"` Gronwall layer, which can also be staged cleanly as Module 5 preparation once Module 1 establishes the core rational certificate machinery.)*

---

## 4. Prototype Architecture, Directory Layout & Acceptance Criteria

### 4.1 Directory Layout (`modules/m1_uncertainty/`)

All Module 1 code, schemas, provenance manifests, tracked acceptance reports, and standalone Lean 4 certificate files live under `modules/m1_uncertainty/`. To respect [.gitignore](../.gitignore) (which ignores `outputs/` and `*.log`), **git-tracked acceptance evidence** (sensitivity tables, fault-injection summaries, and Lean `#print axioms` transcripts using `.md`/`.json`/`.txt` extensions) lives under `modules/m1_uncertainty/reports/`, while large regenerable raw/intermediate artifacts and full contract dumps live under git-ignored `modules/m1_uncertainty/outputs/`:

```text
modules/m1_uncertainty/
├── README.md                     # Target description, data provenance, reproduction & Lean check commands
├── pyproject.toml                # Lightweight uv/Python config (permissive dependencies only)
├── schemas/                      # Normative JSON Schema Draft 2020-12 files (from docs/m0_baseline.md §4.2)
│   ├── mechanism_ref.v1.schema.json
│   ├── parameter_interval.v1.schema.json
│   ├── observable_observation.v1.schema.json
│   └── model_discrepancy_cert.v1.schema.json
├── data/
│   ├── manifest.json             # DOI, URL, license, retrieval metadata, SHA-256 checksums, uncertainty_type policy
│   └── raw/                      # Fetched via manifest/script (never commit large >1 MB archives; gitignored if >1 MB)
├── src/
│   ├── __init__.py
│   ├── intervals.py              # Exact fractions.Fraction interval arithmetic (no float rounding in bounds)
│   ├── transcendentals.py        # Outward-rounded rational Taylor/artanh range-reduced enclosures for exp and ln
│   ├── contracts.py              # Loaders, JSON Schema validators, and SHA-256 contract linkage
│   ├── model.py                  # Target physical model evaluator + linear/log & vector-field discrepancy bounds
│   ├── audit.py                  # Delta-sensitivity sweep (delta=0 vs delta*) & fault-injection negative checks
│   └── lean_emitter.py           # Emits standalone Lean 4 v4.36.0 rational certificate snippets
├── lean/
│   ├── lean-toolchain            # leanprover/lean4:v4.36.0
│   ├── lakefile.lean             # Minimal Mathlib v4.36.0 configuration (checked on any v4.36.0 host)
│   ├── CertFoundations.lean      # Rational interval & Taylor/artanh exp/ln remainder lemmas (zero sorry / native_decide)
│   └── GeneratedCert.lean        # Auto-emitted target certificate & #print axioms check
├── scripts/
│   └── reproduce.py              # Single-command end-to-end pipeline + contract validation + audit report
├── reports/                      # Git-tracked acceptance evidence (.md/.json/.txt; never *.log)
│   ├── delta_sensitivity.md      # Reproducible sensitivity summary table (parametric-box width vs delta inflation)
│   ├── fault_injection.json      # Deterministic negative-check verdicts (Python + Lean)
│   └── lean_axioms_audit.txt     # Recorded lean/lake command, exit status, and #print axioms output
└── outputs/                      # Git-ignored (.gitignore): regenerable full JSON contracts & intermediate artifacts
```

### 4.2 Concrete, Measurable Acceptance Criteria

Module 1 is considered complete—and ready to advance to Module 2—only when **all six** criteria below pass and their verification artifacts are recorded in `modules/m1_uncertainty/reports/`:

1. **Data Provenance & Attribution (Target-Conditional)**:
   - `modules/m1_uncertainty/data/manifest.json` records the primary DOI/URL, open license, extraction/processing provenance, and 64-hex SHA-256 checksum for every input file.
   - Every emitted `parameter_interval@1` record carries a valid `basis` (`"literature"`, `"fitted"`, `"assumed"`), and every emitted `observable_observation@1` record carries a valid `uncertainty_type` (from the 7-value unified enum), `bound_interpretation`, and `coverage_factor`. Zero unattributed numbers or hidden error-bar estimates are permitted.
   - *For Targets A / B (primary wet-lab targets)*: Observations are extracted from unpacked primary `CC-BY-4.0` datasets after Step 1 verification of actual per-point error bars or replicates; any missing per-point uncertainties are transparently attributed as `"instrument_spec"` or `"assumed"`.
   - *For Target C (literature-calibrated physical benchmark)*: Parameter intervals cite published literature (`basis = "literature"` / `"assumed"`), while trajectories strictly distinguish digitized published plots (`uncertainty_type = "digitized_assumed"`) from simulated benchmark trajectories (`uncertainty_type = "simulated_benchmark"`) and are never labeled as raw wet-lab measurements.

2. **Sound Interval Enclosure**:
   - The Python engine (`src/intervals.py`, `src/transcendentals.py`) computes guaranteed rational operating envelopes $[L(u), H(u)] \in \mathbb{Q}^2$ from `parameter_interval@1` and locked `delta_bound` (respecting `delta_semantics` and `delta_space`) using exact `fractions.Fraction` arithmetic, endpoint monotonicity for `exp`/`ln`, strict domain rejection of $\underline{x} \le 0$ in `ln`, and analytic remainder bounds.
   - Zero untrusted floating-point heuristics enter the certified endpoints; any `mpmath` comparison is confined strictly to external diagnostic reporting.

3. **Explicit $\delta$ Sensitivity & Tightness Audit (Target-Conditional, Width-Decomposed)**:
   - `scripts/reproduce.py` writes a reproducible quantitative table under `modules/m1_uncertainty/reports/delta_sensitivity.md` sweeping $\delta$ across a declared grid—explicitly including the idealized $\delta = 0$ baseline, any pre-declared domain threshold $\delta_{\text{spec}}$, and the minimum empirically covering discrepancy $\delta^*$.
   - Every row reports both **empirical coverage rate** (fraction of observations satisfying $Y_{\text{obs}} \cap [L, H] \neq \emptyset$) and **decomposed mean/max envelope width**, explicitly separating:
     - **Baseline parametric-box width at $\delta = 0$** (quantifying axis-aligned box conservatism over correlated parameters), and
     - **Incremental $\delta$ inflation** (the additional width introduced by $\delta > 0$).
   - *For Targets A / B*: Demonstrates quantitatively where idealized $\delta = 0$ envelopes fail to cover real wet-lab measurements (or BOT/EOT drift) and quantifies the coverage-vs.-width trade-off up to $\delta^*$.
   - *For Target C*: Quantifies how vector-field discrepancy $\delta$ (and `initial_bound_d0`) propagates via Gronwall's inequality into `trajectory_bound_dX` and the CBF safety budget $L_x d_X + L_u d_U \le \mathrm{cbfResidual}(z_{\text{ref}}, u_{\text{ref}})$, identifying the maximum admissible $\delta_{\max}$ before safety-margin violation alongside any digitized/simulated trajectory coverage comparison.

4. **Controlled Negative / Fault-Injection Checks**:
   - At least **three** deterministic fault-injection cases must be generated, recorded in `modules/m1_uncertainty/reports/fault_injection.json`, and **rejected** by the declared checkers:
     1. *Translated parameter box*: **Translating** $\Theta \mapsto \Theta + \Delta\theta$ away from the physically consistent parameter region (noting that merely widening $\Theta$ enlarges $[L, H]$ and therefore cannot cause disjointness) shifts the certified envelope off the observed data, triggering $Y_{\text{obs}} \cap [L, H] = \emptyset$. Expected rejection: Python emits `empirical_verdict = "inconsistent_at_coverage"` (for statistical bounds) or `"falsified_hard_bound"` (for hard bounds), and Lean 4 verifies the corresponding conditional contrapositive refutation certificate.
     2. *Artificially tightened $\delta$*: Reducing `delta_bound` below the covering or safety-margin requirement causes either observation disjointness (rejected with `inconsistent_at_coverage` / `falsified_hard_bound` + Lean contrapositive check) or failure of the declared `vector_field_bound` / CBF inequality (rejected by both Python and Lean checkers).
     3. *Tampered certificate endpoint*: Shrinking `[envelope_L, envelope_H]` by a minimal rational perturbation $\epsilon > 0$ (increasing $L$ to $L + \epsilon$ or decreasing $H$ to $H - \epsilon$) causes deterministic rejection by the Lean 4 kernel checker (non-zero exit code; proof fails to typecheck) and failure of the Python enclosure verification check.

5. **Independent Lean 4 Kernel Verification**:
   - `lean/CertFoundations.lean` and the generated `lean/GeneratedCert.lean` pass typechecking under `leanprover/lean4:v4.36.0` + Mathlib `v4.36.0` with:
     - **zero `sorry`**,
     - **zero `native_decide`**,
     - **standard axioms only** (`propext`, `Classical.choice`, `Quot.sound`), verified by an explicit `#print axioms` check.
   - The Lean verification command, actual exit status, and `#print axioms` output are recorded honestly in `modules/m1_uncertainty/reports/lean_axioms_audit.txt`, and `model_discrepancy_cert@1.proof_status` is set to `"verified"` only after an actual `lean`/`lake` pass (`"not_run"` if executed on a Python-only host without a Lean toolchain; `"failed"` on non-zero exit).

6. **One-Command Reproducibility & Contract Validation**:
   - Running a single command:
     ```bash
     uv run python modules/m1_uncertainty/scripts/reproduce.py
     ```
     reproducibly generates and JSON-Schema-validates the four instantiated Module 0 contracts (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`) under git-ignored `modules/m1_uncertainty/outputs/`, writes the tracked acceptance evidence (`delta_sensitivity.md`, `fault_injection.json`) under git-tracked `modules/m1_uncertainty/reports/`, and emits `lean/GeneratedCert.lean`—without modifying any file in `FormalChem/FormalChem`, `FormalChem/FormalChemGen`, or `FormalControl/FormalControl`.

---

## 5. Scope Guardrails & Risk Mitigation

- **No Silent Dependency Bloat**: Keep Tier 1 pure Python with minimal permissive packages and Tier 2 on stock Mathlib `v4.36.0`; benchmark `FloatLib`, `leancert`, and `SymLean` separately before considering adoption.
- **No Unchecked Floating-Point-to-Rational Coercion**: Rational conversion of input decimal data must parse decimal strings directly (`Fraction("1.23e-4")`), never via binary IEEE-754 `float` intermediates.
- **Strict Honesty on Verification, Statistical Coverage & Data Status**: Never mark `proof_status = "verified"` without an actual kernel pass, never report `empirical_verdict = "falsified_hard_bound"` on statistical coverage intervals (`"expanded_uncertainty"` / `"standard_uncertainty"`), never conflate `"digitized_assumed"` with `"simulated_benchmark"`, and never label digitized or simulated benchmark points as primary wet-lab measurements.
