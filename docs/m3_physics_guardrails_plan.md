# Module 3 Research Plan: Physics Guardrails for Chemical Foundation Models and MLIPs

> **Status**: Planned research and prototype design (grounded in [docs/m0_baseline.md](m0_baseline.md), [docs/m1_uncertainty_plan.md](m1_uncertainty_plan.md), [docs/m2_falsification_oed_plan.md](m2_falsification_oed_plan.md), and the verified Module 1 and Module 2 implementations under [modules/m1_uncertainty/README.md](../modules/m1_uncertainty/README.md) and [modules/m2_falsification_oed/README.md](../modules/m2_falsification_oed/README.md)).  
> **Governance**: Governed by [AI-POLICY.md](../AI-POLICY.md), [ROADMAP.md](../ROADMAP.md), and the [Apache-2.0 License](../LICENSE).  
> **Scope Boundary**: This plan defines the literature positioning, exact mathematical formulations, additive normative JSON schemas, Lean 4 `v4.36.0` kernel verification architecture, three-case benchmark prototype suite, directory layout, and acceptance criteria for Module 3 (`modules/m3_physics_guardrails/`). Module 3 does **not** modify any sibling repository (`FormalChem/FormalChem`, `FormalChem/FormalChemGen`, `FormalControl/FormalControl`) and does **not** alter the six immutable `@1` JSON schemas specified in [docs/m0_baseline.md](m0_baseline.md) Section 4.2.

---

## Status Ledger: Verified Foundations vs. Planned Module 3 Components

In accordance with [AI-POLICY.md](../AI-POLICY.md), the ledger below strictly separates verified upstream, Module 1, and Module 2 artifacts from planned Module 3 deliverables and audited upstream gaps.

| Component | Repository / Path | Current Status |
| :--- | :--- | :--- |
| Exact rational interval arithmetic, range-reduced `exp`/`ln` enclosures, M0 JSON contract validators, and Lean 4 `v4.36.0` foundations (`CertFoundations.lean`) | `FormalChemLab`: `modules/m1_uncertainty/src/{intervals,transcendentals,contracts}.py`, `modules/m1_uncertainty/lean/CertFoundations.lean` | **Existing / Verified** (Module 1; zero `sorry`, zero `native_decide`, standard axioms only) |
| Verified rational branch-and-bound subdivision, rational square-root bounds, discriminative OED engine, and Lean 4 `v4.36.0` `module` certificate pipeline (`DiscriminationFoundations.lean`, `GeneratedDiscCertA/B/C.lean`) | `FormalChemLab`: `modules/m2_falsification_oed/` | **Existing / Verified** (Module 2; zero `sorry`, zero `native_decide`, standard axioms only) |
| Six immutable Draft 2020-12 `@1` JSON Schemas (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) | `FormalChemLab`: [docs/m0_baseline.md](m0_baseline.md) Section 4.2 | **Existing / Immutable** (never mutated by Module 3) |
| Stoichiometry, element/charge conservation, open-system three-block conservation, and Farkas/Stiemke/Gordan impossibility witnesses (`StoichMatrix`, `ElementMatrix`, `elementBalanced_iff_mul_eq_zero`, `fullStoichMatrix`, `openFullMatrix`, `openSystem_full_conservation`, `not_exists_pos_balancing_of_row`, `exists_pos_balancing_iff`, `farkas_eq`, `stiemke_int`) | `FormalChem/FormalChem`: `ChemPaperLib/Foundations/{Stoichiometry,ReactionBalancing,Farkas}.lean`, `ChemPaperLib/Thermodynamics/StoichiometryBridge.lean` | **Existing / Verified** (upstream, read-only, Lean `v4.36.0`) |
| Thermochemistry, Hess cycles, open thermodynamics, and mass-action Wegscheider detailed balance (`hess_sum`, `hess_path_independence`, `hess_cycle`, `reactionEnthalpy_reverse`, `kirchhoff_phase_transition`, `entropyProduction_nonneg`, `LocalDetailedBalance`, `wegscheider_closed_loop`, `wegscheider_closed_loop_zpow`, `LogCycleCondition`, `ProductCycleCondition`, `logCycle_iff_potential`, `exists_balanced_iff_productCycle`, `productCycle_iff_chemicalPotential`) | `FormalChem/FormalChem`: `ChemPaperLib/Thermodynamics/{Thermochemistry,OpenThermodynamics,ChemicalEquilibrium}.lean`, `ChemPaperLib/Kinetics/{DetailedBalance,MassAction,EquilibriumFromKinetics}.lean` | **Existing / Verified** (upstream, read-only; note Hess's law resides in `Thermochemistry.lean`, not a separate `HessLaw.lean`) |
| Conservative force fields, O(3)/SO(3) equivariance, rigid-body zero net force/torque, and normal-mode Hessian zero modes (`Config`, `translate`, `applyOrth`, `IsTranslationInvariant`, `IsO3Invariant`, `IsSO3Invariant`, `force`, `force_translate`, `force_orthogonal_equivariant`, `sum_force_eq_zero`, `sum_torque_eq_zero_of_SO3`, `sum_torque_eq_zero_of_O3`, `MolecularMechanicsForceField.potential_rigid`, `RegularAt`, `weightedHessian_rigid_zero`) | `FormalChem/FormalChem`: `ChemPaperLib/ComputationalChemistry/{Equivariance,MolecularMechanicsForceField,NormalModesThermochemistry}.lean` | **Existing / Verified** (upstream, read-only) |
| Arrhenius forward/reverse barrier–enthalpy coupling ($E_a^+ - E_a^- = \Delta_r H$) | `FormalChem/FormalChem`: `ChemPaperLib/Kinetics/ArrheniusLaw.lean` (unidirectional only) & `TransitionStateTheory.lean` (Gibbs-form `microscopicReversibility` only) | **Verified Upstream Gap** (to be proved locally in Module 3 `GuardrailFoundations.lean`; future upstream candidate without mutating `FormalChem`) |
| Multi-reaction Gibbs free-energy minimization over $\{x : E x = E x_0,\, x \ge 0\}$ | `FormalChem/FormalChem`: `ChemPaperLib/Thermodynamics/ChemicalEquilibrium.lean` (single-reaction 1D extent $\xi$ `equilibrium_exists_unique` only) | **Verified Upstream Gap** (out of scope for Module 3 minimal prototype; documented honestly) |
| Additive Module 3 schemas (`guardrail_spec@1`, `guardrail_cert@1`), exact rational Filter + KKT Projection engines (Classes I–IV), three benchmark pipelines (Cases 3A, 3B, 3C), `GuardrailFoundations.lean` + `GeneratedGuardCertA/B/C.lean`, tracked audit reports (`reports/`), and `FIDELITY_REVIEW.md` | `FormalChemLab`: `modules/m3_physics_guardrails/` | **Planned** (Module 3 deliverable) |

---

## 1. Literature Context, Positioning Gap & Core Contribution

### 1.1 Audited 2023–2026 Landscape: Physical Violations in Chemical Foundation Models and MLIPs

Recent empirical evaluations demonstrate that frontier chemical language models, reaction graph neural networks (GNNs), and machine-learning interatomic potentials (MLIPs) systematically violate exact physical invariants even when achieving low aggregate benchmark error:

1. **Chemical LLMs and Reaction Property Predictors**:
   - **ChemBench** (Mirza, Jablonka et al., `arXiv:2404.01475`), **ChemCoTBench** (`arXiv:2505.21318`), **Atom-anchored LLMs** (`arXiv:2510.16590`), **HalluMat** (`arXiv:2512.22396`), and recent analyses of chemical chain-of-thought hallucination (Li et al., `arXiv:2607.20935`) show that general and chemistry-tuned LLMs frequently emit unbalanced reaction equations, drop or invent atoms across multi-step syntheses, and violate formal charge conservation.
   - Supervised reaction property networks—such as directed message-passing GNNs trained on **Grambow, Pattanaik & Green** (*J. Phys. Chem. Lett.* 2020, DOI `10.1021/acs.jpclett.0c00500`) and **Chemprop v2** (Heid et al., *J. Chem. Inf. Model.* 2024, DOI `10.1021/acs.jcim.3c01250`)—predict activation barriers $E_a^+$, reverse barriers $E_a^-$, and reaction enthalpies $\Delta_r H$ or rate constants independently unless explicitly constrained, producing non-zero energetic cycle errors ($E_a^+ - E_a^- \neq \Delta_r H$) and breaking Wegscheider/Hess thermodynamic closure across reversible reaction networks.
   - Physics-constrained GNN architectures—including thermodynamic-consistency layers (Rittig & Mitsos, *Chem. Sci.* 2024, `arXiv:2407.18372`) and kinetically/thermodynamically constrained neural surrogates (Talapatra et al., *Comput. Phys. Commun.* 2025, `arXiv:2409.12284`)—require architectural coupling or retraining, and emit floating-point predictions without machine-checked proof certificates.

2. **Non-Conservative Direct-Force and Non-Equivariant MLIPs**:
   - High-throughput universal MLIPs increasingly adopt direct force prediction heads or relax strict $\mathrm{SO}(3)$ equivariance to accelerate inference: **EquiformerV2** (`arXiv:2306.12059`), **OMat24** (`arXiv:2410.12771`), **Orb** (`arXiv:2410.22570`), **Orb-v3** (`arXiv:2504.06231`), **EScAIP** (`arXiv:2410.24169`), **MatterSim** (`arXiv:2405.04967`), and **UMA** (`arXiv:2506.23971`), alongside conservative architectures such as **eSEN** (`arXiv:2502.12147`).
   - **Bigi, Langer & Ceriotti** (*The dark side of the forces*, `arXiv:2412.11569`, ICML 2025 Oral) quantified the failure modes of non-conservative direct-force MLIPs using the antisymmetric force-Jacobian ratio $\lambda = \|\mathbf{J}_{\text{anti}}\|_F / \|\mathbf{J}\|_F$: non-zero curl produces non-zero closed-loop work, microcanonical (NVE) energy drift, spurious drift in total linear and angular momentum (non-zero net force and net torque), and degraded long-horizon molecular dynamics stability—echoing earlier MD stability warnings in **Fu et al.** (*Forces are not Enough*, `arXiv:2210.07237`).
   - **PESCert-Bench** (Hänseroth & Dreßler, `arXiv:2610.00585`) further underscores the need for systematic physical certification of learned potential energy surfaces beyond static force MAE.

### 1.2 Formal/Hybrid Precedents and Exact Methodological Gap

Existing formal and hybrid chemical verification tools leave an explicit gap at inference-time physics certification for untrusted ML models:

| System / Tool | Reference / License | Audited Scope | Exact Gap Addressed by Module 3 |
| :--- | :--- | :--- | :--- |
| **MolLean** | Li & Bian (`arXiv:2610.20459`; license `unknown`) | Discrete molecular-graph edit verification inside Lean during LLM reasoning | Does not handle continuous thermodynamic cycle projections, barrier–enthalpy KKT projections, or MLIP continuum force/torque/path-work invariants. |
| **LeanLJ** | Ugwuanyi et al. (`arXiv:2505.09095`) | Verifies analytical properties of a fixed Lennard-Jones pair potential | Static verification of a closed-form analytical potential; not a model-agnostic inference-time guardrail for untrusted ML predictions. |
| **RMG-Py / Arkane** | MIT (Reaction Mechanism Generator) | Floating-point Python thermodynamic/kinetic network checks and estimation | Floating-point checks without exact-rational projection, optimality witnesses, or machine-checked proof certificates. |
| **Physics-Informed / Equivariant ML** | Rittig & Mitsos (`arXiv:2407.18372`), eSEN (`arXiv:2502.12147`) | Training-time architectural inductive biases | Model-specific, requires retraining, cannot wrap arbitrary closed-weight LLMs or legacy direct-force MLIPs, and produces no formal certificate. |

### 1.3 Module 3 Core Contribution

Module 3 introduces a **model-agnostic, inference-time physics guardrail layer** combining three tightly coupled components:

1. **Exact-Rational Filter**: Evaluates physical invariants over $\mathbb{Z}$ / $\mathbb{Q}$ and either certifies admissibility (`pass`) or emits an independently checkable violation witness (`rejected_hard_invariant` or `rejected_non_conservative`).
2. **Certified Exact-Rational Minimum-Norm Projection**: For continuous invariants whose feasible set $\mathcal{F}$ is a closed convex affine subspace or polyhedral cone, computes the exact rational minimum-norm projection $x^* = \Pi_{\mathcal{F}, W}(\hat{x}) \in \mathbb{Q}^n$ together with exact rational Karush–Kuhn–Tucker (KKT) / Lagrange multipliers $\lambda^*, \mu^*$.
3. **Lean 4 `v4.36.0` Machine-Checked Certificate**: Verifies in the Lean kernel (zero `sorry`, zero `axiom`, zero `native_decide`, standard axioms only) that (a) $x^* \in \mathcal{F}$ holds **identically**, (b) $x^*$ is the **globally optimal and unique** $W$-weighted minimum-distortion repair over $\mathcal{F}$ via the KKT variational inequality $\langle \hat{x} - x^*, y - x^* \rangle_W \le 0$, and (c) raw or tampered violating inputs are formally rejected.

---

## 2. Unified Guardrail Architecture & Mathematical Formulation

### 2.1 Three-Stage Inference-Time Architecture

Every Module 3 guardrail follows FormalChemLab's two-tier trust boundary: untrusted chemical foundation models, GNNs, or MLIPs emit candidate predictions $\hat{x}$; Python computes exact integer/rational residuals, minimum-norm projections $x^*$, and dual KKT witnesses $(\lambda^*, \mu^*)$ using `fractions.Fraction`; and the Lean 4 `v4.36.0` kernel independently checks feasibility, optimality, and negative-case rejection without trusting any floating-point linear algebra solver.

```mermaid
flowchart LR
    ML["Untrusted Chemical Model Output (LLM / GNN / MLIP)"] --> S1["Stage 1: Exact-Rational Filter (Z / Q Residual & Witness)"]
    SPEC["guardrail_spec@1 (Invariant Class, Mode, Tolerance)"] --> S1
    S1 -->|"Hard Discrete Violation or Non-Conservative Field"| REJ["Reject + Violation Witness (No Silent Invention)"]
    S1 -->|"Zero Residual"| PASS["Pass Certificate"]
    S1 -->|"Convex Continuous Violation"| S2["Stage 2: Exact-Rational Projection x* + KKT Witness (lambda*, mu*)"]
    S2 --> S3["Stage 3: Lean 4 v4.36.0 Kernel Checker (GuardrailFoundations.lean)"]
    PASS --> S3
    REJ --> S3
    S3 --> CERT["guardrail_cert@1 + Tracked Audits (reports/)"]
    M1["Module 1 CertFoundations.lean"] --> S3
    FC["FormalChem/FormalChem (Read-Only Reference Theorems)"] -.->|"Bridge Specification"| S3
```

Crucially, Module 3 enforces a strict **epistemic repair boundary**:
- **Hard-reject only** (no projection): Discrete stoichiometry/charge hallucinations (Class I — never silently invent or drop atoms to force balance) and non-conservative force vector fields (Class IV-B — integrability $\mathbf{F} = -\nabla V$ is a global vector-field condition that cannot be repaired at a single configuration frame by a pointwise algebraic projection).
- **Certified projection permitted**: Continuous convex linear/conic invariants where the minimum-distortion physical repair is mathematically unique and verifiable via KKT duality — barrier–enthalpy consistency (Class II), Hess/Wegscheider cycle closure (Class III), and per-frame rigid-body momentum conservation (Class IV-A).

---

### 2.2 Class I — Discrete Stoichiometry & Charge Conservation ($E \nu = 0$)

Let a proposed chemical reaction involve $n_s$ distinct species across $n_e$ chemical elements plus net formal charge. Deterministic SMILES or formula parsing produces:
- an exact integer element-and-charge matrix $E \in \mathbb{Z}^{(n_e + 1) \times n_s}$, where rows $1, \dots, n_e$ record element counts per species and row $n_e + 1$ records integer formal charge;
- an exact integer stoichiometric vector $\nu \in \mathbb{Z}^{n_s}$ (negative for reactants, positive for products).

**Exact Invariant & Rejection Witness**:
- **Admissibility condition**: $E \nu = \mathbf{0} \in \mathbb{Z}^{n_e + 1}$ (matching upstream `FormalChem`'s `elementBalanced_iff_mul_eq_zero`).
- **Imbalance witness**: Whenever $E \nu \neq \mathbf{0}$, Stage 1 emits an exact integer witness tuple $(e^*, (E\nu)_{e^*})$ identifying a concrete element or charge row $e^*$ with $(E\nu)_{e^*} \neq 0$, and returns `verdict = "rejected_hard_invariant"`.
- **Unbalanceable-template witness**: When evaluating whether a reactant/product species set admits *any* strictly positive balancing vector $\nu_{\text{pos}} \in \mathbb{Z}_{>0}^{n_s}$ (with reactant columns sign-flipped), Stage 1 checks for a single-row constant-sign impossibility witness (all entries in row $e^*$ non-negative and not all zero, or all non-positive and not all zero), aligning directly with `ReactionBalancing.not_exists_pos_balancing_of_row`. This single-row test is a **sufficient** (not complete) impossibility certificate; complete refutation for arbitrary multi-element templates requires full Stiemke/Farkas elimination over $\mathbb{Q}$ (`exists_pos_balancing_iff`).
- **No silent projection**: Discrete hallucinations are strictly rejected; the guardrail never fabricates counterions, spectator molecules, or altered atom counts.

---

### 2.3 Class II — Barrier Positivity & Forward/Reverse Energetic Consistency

For an elementary reversible reaction $R \rightleftharpoons P$ with forward activation barrier $x = E_a^+$, reverse activation barrier $y = E_a^-$, and reaction enthalpy $z = \Delta_r H = H_P - H_R$, elementary thermochemical consistency requires:
$$x - y - z = 0 \quad \Longleftrightarrow \quad E_a^+ - E_a^- = \Delta_r H,$$
and under non-negative activation barriers relative to both reactants and products ($E_{\text{TS}} \ge \max(E_R, E_P)$):
$$x \ge 0 \quad \land \quad y \ge 0.$$

#### Epistemic Separation of ZPE-Submerged Transition States
Real quantum-chemical datasets (including Grambow, Pattanaik & Green 2020 at $\omega\text{B97X-D3/def2-TZVP}$ with harmonic zero-point energy corrections) contain genuine barrierless or ZPE-submerged transition states where ZPE-corrected $E_a^+$ or $E_a^-$ is slightly negative while $E_a^+ - E_a^- = \Delta_r H$ still holds identically. Module 3 therefore never silently filters or discards submerged-TS reactions; instead, `guardrail_spec@1` explicitly declares one of two epistemic modes:
1. **`affine_only`**: Enforces the universal affine thermodynamic identity
   $$\mathcal{F}_{\text{aff}} = \{(x, y, z) \in \mathbb{R}^3 : x - y - z = 0\}.$$
2. **`nonnegative_cone`**: Enforces the closed convex polyhedral cone
   $$\mathcal{F}_{\text{cone}} = \{(x, y, z) \in \mathbb{R}^3 : x - y - z = 0,\; x \ge 0,\; y \ge 0\}.$$

All submerged-TS rows in raw benchmark data are counted and reported transparently in `reports/m3_case3a_audit.json` and `FIDELITY_REVIEW.md`.

#### Exact Closed-Form 4-Region KKT Euclidean Projection onto $\mathcal{F}_{\text{cone}}$
**Crucial mathematical warning**: Projecting onto $\mathcal{F}_{\text{aff}}$ and subsequently clipping negative $x$ or $y$ to $0$ **destroys** the equality $x - y = z$. Instead, Module 3 implements the exact closed-form rational Euclidean projection $\Pi_{\mathcal{F}_{\text{cone}}}(\hat{x}, \hat{y}, \hat{z})$ derived directly from the KKT optimality conditions.

Parameterize every point $u \in \mathcal{F}_{\text{cone}}$ by $(x, y) \in \mathbb{R}_{\ge 0}^2$ with $u(x, y) = (x, y, x - y)$, where all three components share the common energy unit $\text{kcal mol}^{-1}$ (matching Grambow 2020). Note that this Euclidean projection adjusts $z = \Delta_r H$ jointly with $(x, y)$ to achieve minimum $L_2$ distortion in $\mathbb{R}^3$; the constrained variant that holds $z$ fixed and projects only $(x, y)$ is an explicit non-goal of Module 3. Given raw prediction $\hat{u} = (\hat{x}, \hat{y}, \hat{z}) \in \mathbb{Q}^3$, minimizing $f(x, y) = \frac{1}{2}\|u(x, y) - \hat{u}\|_2^2$ over $x \ge 0,\, y \ge 0$ yields the gradient:
$$\nabla f(x, y) = \begin{pmatrix} 2x - y - p \\ -x + 2y - q \end{pmatrix} = G \begin{pmatrix} x \\ y \end{pmatrix} - \begin{pmatrix} p \\ q \end{pmatrix}, \qquad p := \hat{x} + \hat{z}, \quad q := \hat{y} - \hat{z},$$
where the Gram matrix $G = \begin{pmatrix} 2 & -1 \\ -1 & 2 \end{pmatrix} \succ 0$ has exact rational inverse $G^{-1} = \frac{1}{3}\begin{pmatrix} 2 & 1 \\ 1 & 2 \end{pmatrix}$.

1. **Unconstrained affine projection ($\mathcal{F}_{\text{aff}}$)**:
   $$x_{\text{aff}} = \frac{2p + q}{3} = \frac{2\hat{x} + \hat{y} + \hat{z}}{3}, \qquad y_{\text{aff}} = \frac{p + 2q}{3} = \frac{\hat{x} + 2\hat{y} - \hat{z}}{3}, \qquad z_{\text{aff}} = x_{\text{aff}} - y_{\text{aff}} = \frac{\hat{x} - \hat{y} + 2\hat{z}}{3}.$$
   The residual vector satisfies $\hat{u} - u_{\text{aff}} = \frac{\hat{x} - \hat{y} - \hat{z}}{3}(1, -1, -1) \perp \mathcal{F}_{\text{aff}}$.

2. **Active-set KKT solution on $\mathcal{F}_{\text{cone}}$** (primal $x^*, y^* \ge 0$; dual $\mu_x = \partial_x f(x^*, y^*) \ge 0$, $\mu_y = \partial_y f(x^*, y^*) \ge 0$; complementary slackness $\mu_x x^* = \mu_y y^* = 0$):

   | Region | Exact Rational Condition | Optimal Projection $(x^*, y^*, z^*)$ | Exact Dual Multipliers $(\mu_x, \mu_y)$ |
   | :--- | :--- | :--- | :--- |
   | **Region 1 (Interior)** | $x_{\text{aff}} \ge 0 \;\land\; y_{\text{aff}} \ge 0$ | $(x_{\text{aff}},\; y_{\text{aff}},\; z_{\text{aff}})$ | $(0,\; 0)$ |
   | **Region 2 ($x^* = 0$ face)** | $x_{\text{aff}} < 0 \;\land\; q > 0$ | $\left(0,\; \dfrac{\hat{y} - \hat{z}}{2},\; -\dfrac{\hat{y} - \hat{z}}{2}\right)$ | $\left(-\dfrac{3}{2}x_{\text{aff}},\; 0\right)$ |
   | **Region 3 ($y^* = 0$ face)** | $y_{\text{aff}} < 0 \;\land\; p > 0$ | $\left(\dfrac{\hat{x} + \hat{z}}{2},\; 0,\; \dfrac{\hat{x} + \hat{z}}{2}\right)$ | $\left(0,\; -\dfrac{3}{2}y_{\text{aff}}\right)$ |
   | **Region 4 (Vertex)** | $p \le 0 \;\land\; q \le 0$ | $(0,\; 0,\; 0)$ | $(-p,\; -q)$ |

   *Partition & Disjointness Proof*: Since $3x_{\text{aff}} = 2p + q$ and $3y_{\text{aff}} = p + 2q$:
   - If $p > 0$ and $q > 0$, then $x_{\text{aff}} > 0$ and $y_{\text{aff}} > 0$ (Region 1); hence **Regions 2 and 3 can never overlap** (Region 2 requires $2p + q < 0$ with $q > 0 \implies p < 0$, contradicting Region 3's $p > 0$).
   - If $p \le 0$ and $q > 0$, either $2p + q \ge 0$ (which forces $p + 2q = (2p + q) + (q - p) > 0$, Region 1) or $2p + q < 0$ (Region 2). The case $p > 0, q \le 0$ is symmetric between Regions 1 and 3.
   - Regions 1 and 4 meet continuously only at the single boundary point $p = q = 0$, where both formulas yield $(0, 0, 0)$ with $(\mu_x, \mu_y) = (0, 0)$.

   *Universal Lean 4 Optimality Identity*: For any feasible $(x, y, z) \in \mathcal{F}_{\text{cone}}$ ($z = x - y$, $x \ge 0$, $y \ge 0$) and any KKT triple $(x^*, y^*, \mu_x, \mu_y)$ satisfying $\mu_x = 2x^* - y^* - p \ge 0$, $\mu_y = -x^* + 2y^* - q \ge 0$, and $\mu_x x^* = \mu_y y^* = 0$:
   $$\|u - \hat{u}\|_2^2 - \|u^* - \hat{u}\|_2^2 = \|u - u^*\|_2^2 + 2\bigl(\mu_x x + \mu_y y\bigr) \ge \|u - u^*\|_2^2 \ge 0.$$
   Crucially, `barrier_cone_kkt_optimal` is **unconditional on the 4-region dispatch table**: any candidate $(x^*, y^*, \mu_x, \mu_y)$ satisfying the primal/dual/complementarity hypotheses is certified as the unique global minimizer directly by `ring`, `nlinarith`, and `positivity`, without requiring region-totality proofs inside Lean. The 4-region table guarantees completeness of Python's exact rational solver.

---

### 2.4 Class III — Wegscheider Detailed-Balance & Hess Thermodynamic Cycle Closure ($C^\top x = 0$)

Consider a reversible chemical reaction network with integer stoichiometric kernel matrix $K \in \mathbb{Z}^{n_k \times n_r}$, where $K = S \in \mathbb{Z}^{n_s \times n_r}$ for a closed subnetwork (such as the closed $\text{H}_2/\text{O}_2$ network in Case 3B) and $K = \text{openFullMatrix}$ (including reservoir and electron rows) for any open-system augmentation. Let $C \in \mathbb{Z}^{n_r \times n_c}$ be an exact integer **spanning basis** of $\ker_{\mathbb{Q}}(K)$—satisfying both
$$K C = 0 \in \mathbb{Z}^{n_k \times n_c} \qquad \text{and} \qquad \operatorname{rank}_{\mathbb{Q}}(C) = n_c = n_r - \operatorname{rank}_{\mathbb{Q}}(K),$$
verified by exact rational rank computation over $\mathbb{Q}$. Both the projection constraint and any infeasibility witness MUST use the same kernel matrix $K$.

- **Hess Thermodynamic Cycle Closure**: Every thermodynamically consistent vector of standard reaction free energies $x = \Delta_r G^\circ(T) \in \mathbb{R}^{n_r}$ (or reaction enthalpies $\Delta_r H^\circ(T)$) satisfies $x = K^\top g$ for species/reservoir potentials $g \in \mathbb{R}^{n_k}$, and therefore $C^\top x = C^\top K^\top g = (KC)^\top g = \mathbf{0}$.
- **Wegscheider Detailed-Balance Closure**: Every detailed-balanced vector of log equilibrium constants / log rate-constant ratios $\omega_r = \ln(k_r^+ / k_r^-) \in \mathbb{R}^{n_r}$ satisfies $C^\top \omega = \mathbf{0}$. Conversely, because $\operatorname{span}_{\mathbb{Q}}(C) = \ker_{\mathbb{Q}}(K)$ (verified via $\operatorname{rank}_{\mathbb{Q}}(C) = n_r - \operatorname{rank}_{\mathbb{Q}}(K)$), we have exact equality $\ker(C^\top) = \operatorname{row}(K)$ (matching upstream `FormalChem`'s `logCycle_iff_potential`), which guarantees constructive recovery of consistent species potentials $\mu^* \in \mathbb{Q}^{n_k}$ satisfying $K^\top \mu^* = x^*$ (for a closed network where $K = S$, $n_k = n_s$ and $S^\top \mu^* = x^*$).

#### Exact Rational Weighted Orthogonal Projection & KKT Certificate
Let $W = \operatorname{diag}(w_1, \dots, w_{n_r})$ with strictly positive rational weights $w_r \in \mathbb{Q}_{>0}$ ($W = I$ for unweighted $L_2$, or $w_r = 1 / \sigma_r^2$ for inverse-variance uncertainty weighting). Given raw ML prediction $\hat{x} \in \mathbb{Q}^{n_r}$, minimizing $\frac{1}{2}\|x - \hat{x}\|_W^2 = \frac{1}{2}\sum_{r=1}^{n_r} w_r (x_r - \hat{x}_r)^2$ subject to $C^\top x = \mathbf{0}$ yields the exact rational normal equations:
$$(C^\top W^{-1} C)\,\lambda^* = C^\top \hat{x}, \qquad \lambda^* \in \mathbb{Q}^{n_c}, \qquad x^* = \hat{x} - W^{-1} C \lambda^* \in \mathbb{Q}^{n_r}.$$
Because $W^{-1} \succ 0$ and $C$ has full column rank, $C^\top W^{-1} C \in \mathbb{Q}^{n_c \times n_c}$ is symmetric positive definite and invertible over $\mathbb{Q}$ using exact fraction elimination (zero floating-point drift).

**In-Kernel Lean 4 Verification Without Matrix Inversion**: Lean never inverts $C^\top W^{-1} C$. Python passes exact rational $(x^*, \lambda^*)$ to the generated Lean certificate, and Lean verifies only two finite rational linear identities (lifted to $\mathbb{R}$):
1. **Feasibility**: $C^\top x^* = \mathbf{0}$;
2. **Orthogonality / KKT stationarity**: $W(\hat{x} - x^*) = C \lambda^*$.

From (1) and (2), a single universal theorem in `GuardrailFoundations.lean` proves the **exact Pythagorean optimality and uniqueness identity** for every $y \in \mathbb{R}^{n_r}$ satisfying $C^\top y = \mathbf{0}$:
$$\|y - \hat{x}\|_W^2 = \|x^* - \hat{x}\|_W^2 + \|y - x^*\|_W^2 \ge \|x^* - \hat{x}\|_W^2,$$
because $\langle y - x^*, x^* - \hat{x} \rangle_W = -(y - x^*)^\top C \lambda^* = -(C^\top y - C^\top x^*)^\top \lambda^* = 0$.

#### Audited Upstream Structural Distinctions (Preserved Verbatim)
1. **Three Distinct Detailed-Balance Notions**: Upstream `FormalChem` distinguishes (a) `MassAction.IsDetailedBalanced` (complex-pair flux balance), (b) `DetailedBalance.Balanced` (per-reaction flux balance), and (c) `OpenThermodynamics.LocalDetailedBalance` (chemical-potential coupling with reservoirs). Module 3 explicitly targets per-reaction `LogCycleCondition` / `ProductCycleCondition` (`DetailedBalance.lean`) for closed reversible kinetic networks and `OpenThermodynamics.wegscheider_closed_loop` only when loops close in the full stoichiometric kernel.
2. **Open-System Full-Kernel Rule**: For any open network with external chemostats or electron transfer, cycle closure MUST be checked against `openFullMatrix` (`StoichiometryBridge.lean`), never solely against internal species rows (internal-only loops with non-zero reservoir exchange have non-zero thermodynamic affinity and do **not** satisfy Wegscheider closure).

---

### 2.5 Class IV — MLIP Rigid-Body Momentum Conservation & Non-Conservatism / Path-Work Guardrail

Module 3 separates MLIP force certification into two strictly distinct sub-classes: a **certified per-frame projection** for rigid-body momentum conservation (Class IV-A) and a **strict filter** for non-conservatism / path-work violation (Class IV-B).

#### Part IV-A: Certified Rigid-Body Zero Net Force & Zero Net Torque Projection
Given an $N$-atom configuration with exact rational coordinates $\mathbf{R}_1, \dots, \mathbf{R}_N \in \mathbb{Q}^3$, define the geometric centroid $\bar{\mathbf{R}} = \frac{1}{N}\sum_{i=1}^N \mathbf{R}_i$, centered coordinates $\tilde{\mathbf{R}}_i = \mathbf{R}_i - \bar{\mathbf{R}}$ (so $\sum_i \tilde{\mathbf{R}}_i = \mathbf{0}$), and the geometric inertia tensor:
$$I_{\text{geom}} = \sum_{i=1}^N \left(\|\tilde{\mathbf{R}}_i\|_2^2\, I_3 - \tilde{\mathbf{R}}_i \tilde{\mathbf{R}}_i^\top\right) \in \mathbb{Q}^{3 \times 3}.$$

For any **non-collinear** molecular configuration—which includes both 3D molecules (e.g., paracetamol) and planar molecules (e.g., uracil, where out-of-plane $I_{zz} = I_{xx} + I_{yy} > 0$)—the tensor $I_{\text{geom}}$ is strictly positive definite ($\det I_{\text{geom}} > 0$, explicitly checked over $\mathbb{Q}$). Singular configurations ($\det I_{\text{geom}} = 0$) follow an explicit exact rational rule in Python:
- **Rank-2 (collinear linear molecules)**: Let $\mathbf{d} \in \ker(I_{\text{geom}}) \setminus \{\mathbf{0}\}$ be the molecular axis; the total torque $\mathbf{T} = \sum_i \tilde{\mathbf{R}}_i \times \hat{\mathbf{F}}_i$ lies identically in $\operatorname{range}(I_{\text{geom}}) = \mathbf{d}^\perp$, so Python solves the exact rational $2 \times 2$ reduced system on $\operatorname{range}(I_{\text{geom}})$ with $\mathbf{b}^* \perp \mathbf{d}$ (the Lean optimality theorem `rigid_body_proj_pythagorean_optimal` requires only the zero-sum and stationarity identities, never invertibility of $I_{\text{geom}}$, so it applies unchanged).
- **Rank-0 (all atoms coincident, violating `RegularAt`)**: Hard-rejected with `verdict = "rejected_hard_invariant"`.

Because $\sum_{i=1}^N \tilde{\mathbf{R}}_i = \mathbf{0}$, the translational and rotational constraints decouple exactly, yielding the unique $L_2$-optimal projection of raw MLIP forces $\hat{\mathbf{F}}_i \in \mathbb{Q}^3$ onto the rigid-body invariant subspace $\mathcal{F}_{\text{rb}} = \{\mathbf{F} : \sum_i \mathbf{F}_i = \mathbf{0},\; \sum_i \tilde{\mathbf{R}}_i \times \mathbf{F}_i = \mathbf{0}\}$:
$$\mathbf{a}^* = \frac{1}{N} \sum_{i=1}^N \hat{\mathbf{F}}_i, \qquad \mathbf{b}^* = I_{\text{geom}}^{-1}\!\left(\sum_{i=1}^N \tilde{\mathbf{R}}_i \times \hat{\mathbf{F}}_i\right), \qquad \mathbf{F}_i^* = \hat{\mathbf{F}}_i - \mathbf{a}^* - \mathbf{b}^* \times \tilde{\mathbf{R}}_i.$$

*Exact Algebraic Verification*:
- Zero net force: $\sum_i \mathbf{F}_i^* = \sum_i \hat{\mathbf{F}}_i - N\mathbf{a}^* - \mathbf{b}^* \times \sum_i \tilde{\mathbf{R}}_i = \mathbf{0}$.
- Zero net torque: $\sum_i \tilde{\mathbf{R}}_i \times (\mathbf{b}^* \times \tilde{\mathbf{R}}_i) = \sum_i \bigl(\|\tilde{\mathbf{R}}_i\|^2 \mathbf{b}^* - (\tilde{\mathbf{R}}_i \cdot \mathbf{b}^*)\tilde{\mathbf{R}}_i\bigr) = I_{\text{geom}} \mathbf{b}^*$, so $\sum_i \tilde{\mathbf{R}}_i \times \mathbf{F}_i^* = \sum_i \tilde{\mathbf{R}}_i \times \hat{\mathbf{F}}_i - \mathbf{0} - I_{\text{geom}}\mathbf{b}^* = \mathbf{0}$.
- Origin-invariance: Because $\sum_i \mathbf{F}_i^* = \mathbf{0}$ and $\sum_i (\mathbf{R}_i - \bar{\mathbf{R}}) \times \mathbf{F}_i^* = \mathbf{0}$, for **every** choice of origin $\mathbf{O} \in \mathbb{R}^3$,
  $$\sum_{i=1}^N (\mathbf{R}_i - \mathbf{O}) \times \mathbf{F}_i^* = \sum_{i=1}^N (\mathbf{R}_i - \bar{\mathbf{R}}) \times \mathbf{F}_i^* + (\bar{\mathbf{R}} - \mathbf{O}) \times \sum_{i=1}^N \mathbf{F}_i^* = \mathbf{0}.$$
- KKT Pythagorean optimality & uniqueness: For any $\mathbf{G} \in \mathcal{F}_{\text{rb}}$, using the scalar triple product $(\mathbf{b}^* \times \tilde{\mathbf{R}}_i) \cdot \mathbf{v}_i = \mathbf{b}^* \cdot (\tilde{\mathbf{R}}_i \times \mathbf{v}_i)$,
  $$\sum_{i=1}^N (\hat{\mathbf{F}}_i - \mathbf{F}_i^*) \cdot (\mathbf{F}_i^* - \mathbf{G}_i) = \mathbf{a}^* \cdot \sum_{i=1}^N (\mathbf{F}_i^* - \mathbf{G}_i) + \mathbf{b}^* \cdot \sum_{i=1}^N \tilde{\mathbf{R}}_i \times (\mathbf{F}_i^* - \mathbf{G}_i) = 0,$$
  giving $\sum_i \|\mathbf{G}_i - \hat{\mathbf{F}}_i\|_2^2 = \sum_i \|\mathbf{F}_i^* - \hat{\mathbf{F}}_i\|_2^2 + \sum_i \|\mathbf{G}_i - \mathbf{F}_i^*\|_2^2 \ge \sum_i \|\mathbf{F}_i^* - \hat{\mathbf{F}}_i\|_2^2$.

As in Class III, Lean never inverts $I_{\text{geom}}$: Python passes exact rational $(\mathbf{F}^*, \mathbf{a}^*, \mathbf{b}^*)$, and Lean checks the three algebraic identities directly, proving feasibility, origin-independent zero torque, and global $L_2$ optimality (aligning with upstream `FormalChem`'s `Equivariance.sum_force_eq_zero` and `sum_torque_eq_zero_of_SO3`).

#### Part IV-B: Path-Integral Work & Antisymmetric Force-Jacobian Non-Conservatism Filter
A force field $\mathbf{F} : \mathbb{R}^{3N} \to \mathbb{R}^{3N}$ can satisfy Class IV-A identically at every frame while still failing to be conservative ($\mathbf{F} \neq -\nabla V$). Module 3 therefore pairs Class IV-A with two complementary non-conservatism filters:

1. **Exact-Rational Trapezoidal Path-Work Residual**:
   Along a trajectory segment $(\mathbf{R}_0, \dots, \mathbf{R}_L)$ with reference potential energies $E_k$ and forces $\mathbf{F}_k$ (flattened in $\mathbb{Q}^{3N}$), the exact rational trapezoidal work is
   $$W_{\text{trap}} = \sum_{k=0}^{L-1} \frac{1}{2}(\mathbf{F}_k + \mathbf{F}_{k+1}) \cdot (\mathbf{R}_{k+1} - \mathbf{R}_k) \in \mathbb{Q}.$$
   Since conservative forces obey $\int_{\mathbf{R}_0}^{\mathbf{R}_L} (-\nabla V)\cdot d\mathbf{R} = -(E_L - E_0)$, an open segment passes iff $|W_{\text{trap}} + (E_L - E_0)| \le \epsilon_{\text{quad}}$, and a closed conformational loop ($\mathbf{R}_L = \mathbf{R}_0$) passes iff $|W_{\text{loop}}| \le \epsilon_{\text{loop}}$, where $\epsilon_{\text{quad}}, \epsilon_{\text{loop}} \in \mathbb{Q}_{>0}$ are explicitly calibrated and declared quadrature discretization tolerances (never hidden or tuned post-hoc).

2. **Local Curl / Antisymmetric Force-Jacobian Witness**:
   To separate genuine non-conservatism cleanly from finite-step quadrature truncation error, Module 3 evaluates the force Jacobian $J_{ab}(\mathbf{R}) = \partial F_a(\mathbf{R}) / \partial R_b$ (row index $a \in \{1, \dots, 3N\}$ = flattened force component, column index $b \in \{1, \dots, 3N\}$ = flattened coordinate), its antisymmetric part $\mathbf{J}_{\text{anti}} = \frac{1}{2}(\mathbf{J} - \mathbf{J}^\top)$, and the squared Bigi–Langer–Ceriotti non-conservatism ratio:
   $$\lambda^2 := \begin{cases} 0 & \text{if } \|\mathbf{J}\|_F^2 = 0 \text{ (constant conservative field)}, \\[4pt] \dfrac{\|\mathbf{J}_{\text{anti}}\|_F^2}{\|\mathbf{J}\|_F^2} \in \mathbb{Q}_{\ge 0} & \text{if } \|\mathbf{J}\|_F^2 > 0, \end{cases}$$
   with both exact rationals $\|\mathbf{J}_{\text{anti}}\|_F^2$ and $\|\mathbf{J}\|_F^2$ recorded explicitly in `rational_witnesses` so the ratio is independently verifiable.

   For any $C^2$ conservative potential ($\mathbf{J} = -\nabla^2 V = \mathbf{J}^\top$), $\mathbf{J}_{\text{anti}} = 0$ and $\lambda^2 = 0$ identically. To construct an exact **frame-invariant non-conservative benchmark that passes Class IV-A identically at every configuration $\mathbf{R}_k$**, choose two distinct atom pairs $\{a, b\} \neq \{c, d\}$ with non-zero bond lengths in an $N$-atom molecule ($N \ge 3$), define the exact $O(3)$-invariant squared half-distances $u(\mathbf{R}) = \frac{1}{2}\|\mathbf{R}_a - \mathbf{R}_b\|_2^2$ and $v(\mathbf{R}) = \frac{1}{2}\|\mathbf{R}_c - \mathbf{R}_d\|_2^2$, and set:
   $$\delta\mathbf{F}(\mathbf{R}) := \gamma\Bigl(v(\mathbf{R})\,\nabla u(\mathbf{R}) - u(\mathbf{R})\,\nabla v(\mathbf{R})\Bigr), \qquad \gamma \in \mathbb{Q} \setminus \{0\}.$$
   This polynomial pair-coupled force field satisfies four exact properties across **every** configuration $\mathbf{R} \in \mathbb{Q}^{3N}$:
   - *Exact Class IV-A closure at every frame*: Because $\nabla u(\mathbf{R})$ and $\nabla v(\mathbf{R})$ are central pair forces along $(\mathbf{R}_a - \mathbf{R}_b)$ and $(\mathbf{R}_c - \mathbf{R}_d)$, $\sum_i \delta\mathbf{F}_i(\mathbf{R}) = \mathbf{0}$ and $\sum_i \mathbf{R}_i \times \delta\mathbf{F}_i(\mathbf{R}) = \mathbf{0}$ hold **identically at every frame** (and $\delta\mathbf{F}$ is even strictly $O(3)$-equivariant, modeling an equivariant direct-force MLIP head).
   - *Exact analytical rational antisymmetric Jacobian*: Under $J_{ab} = \partial F_a / \partial R_b$, differentiating $\delta F_a = \gamma(v\,(\nabla u)_a - u\,(\nabla v)_a)$ gives $J_{ab} = \gamma\bigl((\nabla u)_a(\nabla v)_b - (\nabla v)_a(\nabla u)_b + v(\nabla^2 u)_{ab} - u(\nabla^2 v)_{ab}\bigr)$. Since $\nabla^2 u$ and $\nabla^2 v$ are symmetric,
     $$\mathbf{J}_{\text{anti}}(\mathbf{R}) = \gamma\Bigl(\nabla u(\mathbf{R})\,\nabla v(\mathbf{R})^\top - \nabla v(\mathbf{R})\,\nabla u(\mathbf{R})^\top\Bigr), \quad (\mathbf{J}_{\text{anti}})_{ab} = \gamma\bigl((\nabla u)_a(\nabla v)_b - (\nabla v)_a(\nabla u)_b\bigr),$$
     with exact rational Frobenius norm squared $\|\mathbf{J}_{\text{anti}}(\mathbf{R})\|_F^2 = 2\gamma^2\bigl(\|\nabla u\|_2^2\|\nabla v\|_2^2 - (\nabla u \cdot \nabla v)^2\bigr) > 0$, strictly positive whenever $\{a, b\} \neq \{c, d\}$ have non-zero bond lengths (guaranteeing linear independence of $\nabla u$ and $\nabla v$). In the Module 3 prototype, $\mathbf{J}$ is supplied analytically for the controlled non-conservative overlay (avoiding finite-difference truncation noise; applying the Jacobian witness to black-box external MLIPs requires an explicit finite-difference step size and error budget folded into `curl_ratio_sq_tolerance`).
   - *Non-zero closed-loop work*: By Green's theorem in the $(u, v)$ plane, $\oint_\Gamma \delta\mathbf{F}(\mathbf{R}) \cdot d\mathbf{R} = \gamma \oint_\Gamma (v\,du - u\,dv) = -2\gamma \cdot \operatorname{SignedArea}_{(u,v)}(\Gamma) \neq 0$ along any closed conformational loop enclosing non-zero signed area in $(u, v)$ space, and its discrete rational trapezoidal sum $W_{\text{trap}}(\mathbf{F}_{\text{ref}} + \delta\mathbf{F})$ is directly evaluated over $\mathbb{Q}$ against $\epsilon_{\text{loop}}$.

**Strict Non-Repair & Sample-Local Scope Principles**: Arbitrary non-conservative force fields cannot be made conservative at a single frame by a pointwise algebraic projection (integrability requires curl-free coupling across all nearby configurations in $\mathbb{R}^{3N}$). Accordingly, Class IV-B acts strictly as a **filter/rejection guardrail** (`verdict = "rejected_non_conservative"`), never falsely claiming pointwise repair of non-conservatism. Conversely, a Class IV-B `pass` ($\mathbf{J}_{\text{anti}} = \mathbf{0}$ at sampled frames and trapezoidal work within $\epsilon_{\text{quad}}$ / $\epsilon_{\text{loop}}$) certifies only a **sample-local necessary condition** for conservativeness, not a proof of global integrability across unsampled regions or non-simply-connected configuration domains.

---

## 3. Normative Sidecar Contracts & Lean 4 `v4.36.0` Verification Design

### 3.1 Immutable Module 0 `@1` Schemas & Zero-Mutation Sibling Boundary

Module 3 preserves all six normative `@1` schemas defined in [docs/m0_baseline.md](m0_baseline.md) Section 4.2 (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) **verbatim and untouched**. Whenever a guardrail evaluates a chemical mechanism anchored in `FormalChemGen` or standalone literature (Cases 3A and 3B), it links externally via `mechanism_ref_id` and `graph_sha256` without ever modifying `FormalChemGen`'s hash-locked `MechanismGraph`.

### 3.2 Additive Module 3 Sidecar Schemas (`guardrail_spec@1` and `guardrail_cert@1`)

Module 3 introduces **two additive Draft 2020-12 JSON Schemas** under `modules/m3_physics_guardrails/schemas/`. Top-level contract objects and structured sub-objects (`exact_rational`, `tolerances`, `witness_payload`) enforce `"additionalProperties": false`, while `domain_parameters`, `rational_witnesses`, and `integer_witnesses` are typed extension maps whose multi-dimensional arrays (e.g., cycle matrices $C$, coordinates $\mathbf{R}$, projected forces $\mathbf{F}^*$) are encoded in row-major flattened 1-D arrays accompanied by explicit shape integers (with full raw inputs anchored via `input_manifest_sha256`). Both schemas encode exact rationals via canonical reduced integer pairs `{"num": <int>, "den": <int >= 1>}` (with cross-field invariant $\gcd(|\text{num}|, \text{den}) = 1$, representing exact zero as `{"num": 0, "den": 1}`). Module 3 uses integer-pair objects rather than M0's rational-string regex (`"^-?[0-9]+(/[1-9][0-9]*)?$"`) so that positive-denominator bounds (`"minimum": 1`) are enforceable directly at the JSON Schema layer without string parsing, while `contracts_m3.py` continues to accept and validate reused M0 `@1` records using M0's exact rational-string encoding unaltered. All residual fields (`raw_residual_sq`, `projected_residual_sq`, `residual_sq_tolerance`) use **exact rational squared Euclidean norms** (defined explicitly per class below, consistent with `projection_displacement_sq` and `curl_ratio_sq_tolerance`).

#### Cross-Field Invariant Matrix (Enforced by `contracts_m3.py` across `guardrail_spec@1` & `guardrail_cert@1`)

| `invariant_class` | Required Target Anchor | Allowed `epistemic_mode` | Required `repair_policy` | `quadrature_tolerance` & `curl_ratio_sq_tolerance` | Allowed `verdict` Values |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `stoichiometry_charge` | `mechanism_ref_id != null`, `molecule_id == null` | `exact_integer` | `filter_only` | Both `null` | `pass`, `rejected_hard_invariant` |
| `barrier_enthalpy_cone` | `mechanism_ref_id != null`, `molecule_id == null` | `affine_only`, `nonnegative_cone` | `certified_projection` | Both `null` | `pass`, `repaired_certified`, `rejected_hard_invariant` |
| `wegscheider_hess_cycle` | `mechanism_ref_id != null`, `molecule_id == null` | `unweighted_l2`, `weighted_inverse_variance` | `certified_projection` | Both `null` | `pass`, `repaired_certified`, `rejected_hard_invariant` |
| `mlip_rigid_body_momentum` | `molecule_id != null` | `rigid_body_l2` | `certified_projection` | Both `null` | `pass`, `repaired_certified`, `rejected_hard_invariant` |
| `mlip_path_work_conservatism` | `molecule_id != null` | `calibrated_quadrature_bound` | `filter_only` | **Both non-null** (`num >= 0`; `curl_ratio_sq_tolerance.num <= den`) | `pass`, `rejected_non_conservative` |

*Per-class definition of `raw_residual_sq` (and `projected_residual_sq`)*:
- `stoichiometry_charge`: $\|E\nu\|_2^2 = \sum_e (E\nu)_e^2 \in \mathbb{Z}_{\ge 0}$.
- `barrier_enthalpy_cone`: $(\hat{x} - \hat{y} - \hat{z})^2$ under `affine_only`; $(\hat{x} - \hat{y} - \hat{z})^2 + \max(0, -\hat{x})^2 + \max(0, -\hat{y})^2$ under `nonnegative_cone` (zero iff feasible, while `projection_displacement_sq` separately records $\|\hat{u} - u^*\|_2^2$).
- `wegscheider_hess_cycle`: $\|C^\top \hat{x}\|_2^2 = \sum_c (C^\top \hat{x})_c^2$.
- `mlip_rigid_body_momentum`: $\|\sum_i \hat{\mathbf{F}}_i\|_2^2 + \|\sum_i \tilde{\mathbf{R}}_i \times \hat{\mathbf{F}}_i\|_2^2$ (torque evaluated at the quantized geometric centroid $\bar{\mathbf{R}}$).
- `mlip_path_work_conservatism`: $(W_{\text{trap}} + E_L - E_0)^2$ on open trajectory segments or $W_{\text{loop}}^2$ on closed loops (with `residual_sq_tolerance == quadrature_tolerance^2` and $\lambda^2$ checked separately against `curl_ratio_sq_tolerance`).

*Verdict-level and identifier cross-field invariants (enforced jointly on `guardrail_spec@1` & `guardrail_cert@1`)*:
- Every `exact_rational` object MUST satisfy $\gcd(|\text{num}|, \text{den}) = 1$; all tolerance and squared-norm fields (`residual_sq_tolerance`, `quadrature_tolerance`, `curl_ratio_sq_tolerance`, `raw_residual_sq`, `projected_residual_sq`, `projection_displacement_sq`) MUST satisfy `num >= 0`; additionally, `curl_ratio_sq_tolerance` MUST satisfy `num <= den` (since $\lambda^2 \in [0, 1]$ identically).
- `spec_id` MUST be unique within each emitted run; `graph_sha256` MUST be non-null when referencing a `FormalChemGen` `MechanismGraph` and `null` for standalone literature/MD anchors. `cert.spec_id` MUST match a validated `guardrail_spec@1.spec_id`, and `cert.invariant_class` MUST equal `spec.invariant_class`.
- **`verdict == "pass"`**: `witness_kind == "pass_zero_residual"`, `projection_displacement_sq == null`, `projected_residual_sq == raw_residual_sq`, and `raw_residual_sq <= spec.tolerances.residual_sq_tolerance` (for `mlip_path_work_conservatism`, path-work residual $\le$ `quadrature_tolerance` and $\lambda^2 \le$ `curl_ratio_sq_tolerance`).
- **`verdict == "repaired_certified"`**: Requires `spec.repair_policy == "certified_projection"`, `witness_kind == "kkt_projection"`, `projected_residual_sq == {"num": 0, "den": 1}`, and `projection_displacement_sq != null` (`num >= 0`).
- **`verdict == "rejected_hard_invariant"` or `"rejected_non_conservative"`**: `witness_kind == "violation_witness"`, `projected_residual_sq == null`, and `projection_displacement_sq == null` (confirming no fabricated repair was applied).
- **`lean_status == "verified"`**: Requires `lean_theorem_name != null` and MAY be recorded only after an actual Lean 4 `v4.36.0` kernel build succeeds with zero `sorry`, zero custom axioms, and zero `native_decide`.

#### 1. `guardrail_spec@1` (`schemas/guardrail_spec.v1.schema.json`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "guardrail_spec@1",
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
    }
  },
  "required": [
    "schema",
    "spec_id",
    "invariant_class",
    "mechanism_ref_id",
    "graph_sha256",
    "molecule_id",
    "epistemic_mode",
    "repair_policy",
    "domain_parameters",
    "tolerances",
    "input_manifest_sha256"
  ],
  "properties": {
    "schema": { "const": "guardrail_spec@1" },
    "spec_id": { "type": "string", "minLength": 1 },
    "invariant_class": {
      "type": "string",
      "enum": [
        "stoichiometry_charge",
        "barrier_enthalpy_cone",
        "wegscheider_hess_cycle",
        "mlip_rigid_body_momentum",
        "mlip_path_work_conservatism"
      ]
    },
    "mechanism_ref_id": { "type": ["string", "null"], "minLength": 1 },
    "graph_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}$" },
    "molecule_id": { "type": ["string", "null"], "minLength": 1 },
    "epistemic_mode": {
      "type": "string",
      "enum": [
        "exact_integer",
        "affine_only",
        "nonnegative_cone",
        "unweighted_l2",
        "weighted_inverse_variance",
        "rigid_body_l2",
        "calibrated_quadrature_bound"
      ]
    },
    "repair_policy": {
      "type": "string",
      "enum": ["filter_only", "certified_projection"]
    },
    "domain_parameters": {
      "type": "object",
      "additionalProperties": {
        "oneOf": [
          { "$ref": "#/$defs/exact_rational" },
          { "type": "string", "minLength": 1 },
          { "type": "integer" }
        ]
      }
    },
    "tolerances": {
      "type": "object",
      "additionalProperties": false,
      "required": ["residual_sq_tolerance", "quadrature_tolerance", "curl_ratio_sq_tolerance"],
      "properties": {
        "residual_sq_tolerance": { "$ref": "#/$defs/exact_rational" },
        "quadrature_tolerance": {
          "oneOf": [
            { "$ref": "#/$defs/exact_rational" },
            { "type": "null" }
          ]
        },
        "curl_ratio_sq_tolerance": {
          "oneOf": [
            { "$ref": "#/$defs/exact_rational" },
            { "type": "null" }
          ]
        }
      }
    },
    "input_manifest_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" }
  }
}
```

#### 2. `guardrail_cert@1` (`schemas/guardrail_cert.v1.schema.json`)

All cross-field invariants for `guardrail_cert@1` are governed by the normative table above.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "guardrail_cert@1",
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
    }
  },
  "required": [
    "schema",
    "cert_id",
    "spec_id",
    "invariant_class",
    "verdict",
    "raw_residual_sq",
    "projected_residual_sq",
    "projection_displacement_sq",
    "witness_payload",
    "lean_theorem_name",
    "lean_status",
    "provenance_tier"
  ],
  "properties": {
    "schema": { "const": "guardrail_cert@1" },
    "cert_id": { "type": "string", "minLength": 1 },
    "spec_id": { "type": "string", "minLength": 1 },
    "invariant_class": {
      "type": "string",
      "enum": [
        "stoichiometry_charge",
        "barrier_enthalpy_cone",
        "wegscheider_hess_cycle",
        "mlip_rigid_body_momentum",
        "mlip_path_work_conservatism"
      ]
    },
    "verdict": {
      "type": "string",
      "enum": [
        "pass",
        "repaired_certified",
        "rejected_hard_invariant",
        "rejected_non_conservative"
      ]
    },
    "raw_residual_sq": { "$ref": "#/$defs/exact_rational" },
    "projected_residual_sq": {
      "oneOf": [
        { "$ref": "#/$defs/exact_rational" },
        { "type": "null" }
      ]
    },
    "projection_displacement_sq": {
      "oneOf": [
        { "$ref": "#/$defs/exact_rational" },
        { "type": "null" }
      ]
    },
    "witness_payload": {
      "type": "object",
      "additionalProperties": false,
      "required": ["witness_kind", "summary", "rational_witnesses", "integer_witnesses"],
      "properties": {
        "witness_kind": {
          "type": "string",
          "enum": ["pass_zero_residual", "kkt_projection", "violation_witness"]
        },
        "summary": { "type": "string", "minLength": 1 },
        "rational_witnesses": {
          "type": "object",
          "additionalProperties": {
            "oneOf": [
              { "$ref": "#/$defs/exact_rational" },
              { "type": "array", "items": { "$ref": "#/$defs/exact_rational" } }
            ]
          }
        },
        "integer_witnesses": {
          "type": "object",
          "additionalProperties": {
            "oneOf": [
              { "type": "integer" },
              { "type": "string", "minLength": 1 },
              { "type": "array", "items": { "type": "integer" } }
            ]
          }
        }
      }
    },
    "lean_theorem_name": { "type": ["string", "null"], "minLength": 1 },
    "lean_status": { "type": "string", "enum": ["verified", "not_run", "failed"] },
    "provenance_tier": {
      "type": "string",
      "enum": [
        "real_dft_benchmark",
        "real_curated_mechanism",
        "real_ab_initio_md",
        "synthetic_perturbation_over_real_data"
      ]
    }
  }
}
```

### 3.3 Lean 4 `v4.36.0` Module Architecture

All Lean files under `modules/m3_physics_guardrails/lean/` target `leanprover/lean4:v4.36.0` + Mathlib `v4.36.0` using a `lakefile.toml` with `autoImplicit = false` and a local path dependency on Module 1 (`../../m1_uncertainty/lean` for `CertFoundations`). Every file uses strict Lean 4 `v4.36.0` module syntax (`module`, `public import`, `public section`, and `import all GuardrailFoundations` in generated certificates) and explicit `set_option maxHeartbeats` budgets (following M1/M2's 2–3M convention for generated rational certificate files), with zero `sorry`, zero custom `axiom`, zero `native_decide`, and verified standard axioms (`[propext, Classical.choice, Quot.sound]`) only.

1. **Reusable Foundations (`GuardrailFoundations.lean`, namespace `FormalChemLab.M3`)**:
   - **Class I (Discrete Conservation & Refutation)**:
     - `stoich_imbalance_refutes_balanced`: given an element/charge row witness $e^*$ with $(E\nu)_{e^*} \neq 0$, proves $E\nu \neq 0$.
     - `row_sign_refutes_pos_balancing`: proves that a single constant-sign non-zero row witness refutes the existence of any strictly positive balancing vector (mirroring `ReactionBalancing.not_exists_pos_balancing_of_row`).
   - **Class II (Arrhenius Barrier–Enthalpy Coupling & 4-Region Cone Projection — Local Closure of Upstream Gap)**:
     - `arrhenius_barrier_enthalpy_consistent`: formalizes the forward/reverse barrier–enthalpy relation $E_a^+ - E_a^- = \Delta_r H$ and proves $\ln(k_f / k_r) = \ln(A_f / A_r) - \Delta_r H / (RT)$ for positive pre-exponential factors $A_f, A_r > 0$ and $R, T > 0$.
     - `barrier_affine_proj_feasible` & `barrier_affine_proj_optimal`: proves feasibility and exact Pythagorean $L_2$ optimality (plus uniqueness) of $(x_{\text{aff}}, y_{\text{aff}}, z_{\text{aff}})$ onto $\mathcal{F}_{\text{aff}}$.
     - `barrier_cone_kkt_optimal`: universal, region-independent KKT theorem proving that any $(x^*, y^*, x^* - y^*) \in \mathcal{F}_{\text{cone}}$ with duals $\mu_x, \mu_y \ge 0$, $\mu_x x^* = \mu_y y^* = 0$, $\mu_x = 2x^* - y^* - (\hat{x} + \hat{z})$, $\mu_y = -x^* + 2y^* - (\hat{y} - \hat{z})$ achieves global unique minimum Euclidean distance over all $(x, y, z) \in \mathcal{F}_{\text{cone}}$. Because certificate soundness relies solely on this theorem, Lean never needs to prove region-dispatch totality.
     - `barrier_cone_region_sound_{1,2,3,4}`: optional four-lemma check confirming each closed-form region formula satisfies the KKT inequalities under its guard conditions.
   - **Class III (Weighted Cycle-Closure Projection)**:
     - `cycle_proj_pythagorean_optimal`: given finite index type `Fin n`, positive weights $w : \mathrm{Fin}\; n \to \mathbb{R}$ ($w_r > 0$), cycle matrix $C : \mathrm{Fin}\; n \to \mathrm{Fin}\; m \to \mathbb{R}$, raw $\hat{x}$, projection $x^*$, and multipliers $\lambda^*$, proves that if $C^\top x^* = 0$ and $\forall r,\; w_r (\hat{x}_r - x^*_r) = \sum_c C_{r,c} \lambda^*_c$, then for every $y$ with $C^\top y = 0$:
       $$\sum_r w_r (y_r - \hat{x}_r)^2 = \sum_r w_r (x^*_r - \hat{x}_r)^2 + \sum_r w_r (y_r - x^*_r)^2 \ge \sum_r w_r (x^*_r - \hat{x}_r)^2,$$
       together with strict uniqueness (`y = x*` whenever equality holds).
     - `cycle_violation_witness`: proves that a single cycle index $c^*$ with $(C^\top \hat{x})_{c^*} \neq 0$ refutes cycle closure $C^\top \hat{x} = 0$.
   - **Class IV (Rigid-Body Momentum Projection & Non-Conservatism Filter)**:
     - `cross3` (exact 3D cross product on `Fin 3 → ℝ`) with proved `cross3_dot_swap` ($(\mathbf{b} \times \mathbf{r}) \cdot \mathbf{v} = \mathbf{b} \cdot (\mathbf{r} \times \mathbf{v})$) and `cross3_sum_left`/`right`.
     - `rigid_body_torque_origin_invariant`: proves $\sum_i \mathbf{F}_i^* = \mathbf{0} \land \sum_i (\mathbf{R}_i - \bar{\mathbf{R}}) \times \mathbf{F}_i^* = \mathbf{0} \implies \forall \mathbf{O},\; \sum_i (\mathbf{R}_i - \mathbf{O}) \times \mathbf{F}_i^* = \mathbf{0}$.
     - `rigid_body_proj_pythagorean_optimal`: given $\sum_i \mathbf{F}_i^* = \mathbf{0}$, $\sum_i \tilde{\mathbf{R}}_i \times \mathbf{F}_i^* = \mathbf{0}$, and $\forall i,\; \hat{\mathbf{F}}_i - \mathbf{F}_i^* = \mathbf{a}^* + \mathbf{b}^* \times \tilde{\mathbf{R}}_i$, proves global $L_2$ optimality and uniqueness over all rigid-body-balanced force arrays $\mathbf{G}$.
     - `path_work_exceeds_bound_refutes` & `antisym_jacobian_nonzero_refutes_conservative`: formal rejection theorems certifying that a trapezoidal work residual exceeding $\epsilon_{\text{quad}}$ or a non-zero off-diagonal antisymmetric entry $J_{ab} - J_{ba} \neq 0$ refutes admissibility under the declared bound / $C^2$ conservative symmetry.

2. **Generated Concrete Certificates (`GeneratedGuardCertA.lean`, `GeneratedGuardCertB.lean`, `GeneratedGuardCertC.lean`)**:
   - **`GeneratedGuardCertA.lean`**: Certifies exact element/charge balance on representative Grambow reactions, explicit row-imbalance rejection on stoichiometric hallucination cases, and exact feasibility + KKT optimality of both affine and 4-region nonnegative-cone barrier–enthalpy projections (including explicit witness examples in every active KKT region).
   - **`GeneratedGuardCertB.lean`**: Certifies integer cycle basis $S C = 0$ on the curated reversible $\text{H}_2/\text{O}_2$ subnetwork, rejection of perturbed ML free-energy / log-rate vectors via concrete cycle witnesses, and exact feasibility + Pythagorean optimality of both unweighted ($W = I$) and uncertainty-weighted ($W = \operatorname{diag}(1/\sigma_r^2)$) projections.
   - **`GeneratedGuardCertC.lean`**: Certifies rigid-body projection feasibility, origin-independent zero torque, and global $L_2$ optimality on perturbed rMD17 molecular frames (with explicit $\det I_{\text{geom}} > 0$ check), plus exact rational rejection of the $O(3)$-equivariant, zero-net-force/torque pair-coupled non-conservative field $\delta\mathbf{F} = \gamma(v\nabla u - u\nabla v)$ via closed-loop trapezoidal work and non-zero $\mathbf{J}_{\text{anti}}$ witnesses.

### 3.4 Audited Upstream `FormalChem/FormalChem` Bridge & Documented Arrhenius Gap

Module 3 treats `FormalChem/FormalChem` as a **read-only mathematical specification anchor** (never mutated). The mapping below records the exact correspondence and explicitly flags the verified upstream Arrhenius gap:

| Module 3 Theorem / Check | Upstream `FormalChem/FormalChem` Anchor | Status / Bridge Note |
| :--- | :--- | :--- |
| Class I element & charge balance ($E \nu = 0$) | `Stoichiometry.elementBalanced_iff_mul_eq_zero`, `element_conservation_on_compatClass`, `StoichiometryBridge.openSystem_full_conservation` | **Direct correspondence** (exact integer matrix check) |
| Class I unbalanceable template refutation | `ReactionBalancing.not_exists_pos_balancing_of_row`, `exists_pos_balancing_iff`, `Farkas.stiemke_int` | **Direct correspondence** (single-row constant-sign witness) |
| Class II Arrhenius barrier–enthalpy identity ($E_a^+ - E_a^- = \Delta_r H$) | `Kinetics/ArrheniusLaw.lean` (unidirectional `arrhenius A Ea R T` only); `Kinetics/TransitionStateTheory.lean` (Gibbs-form `microscopicReversibility` only) | **Verified Upstream Gap**: proved locally in `GuardrailFoundations.lean`; recorded as a clean future upstream PR candidate without touching `FormalChem` |
| Class III Hess & Wegscheider cycle closure ($C^\top x = 0$) | `Thermochemistry.hess_cycle`, `hess_path_independence`, `DetailedBalance.LogCycleCondition`, `logCycle_iff_potential`, `OpenThermodynamics.wegscheider_closed_loop` | **Direct correspondence** (with strict separation of the 3 detailed-balance notions and open-system `openFullMatrix` kernel rule) |
| Class IV-A rigid-body zero net force & zero net torque | `ComputationalChemistry/Equivariance.lean` (`sum_force_eq_zero`, `sum_torque_eq_zero_of_SO3`, `sum_torque_eq_zero_of_O3`), `MolecularMechanicsForceField.lean` (`potential_rigid`, `RegularAt`), `NormalModesThermochemistry.weightedHessian_rigid_zero` | **Direct correspondence** (`RegularAt` pairwise non-overlap checked explicitly on input coordinates) |

---

## 4. Three-Case Benchmark Prototype Suite

Module 3 is grounded in **three primary open-licensed scientific datasets** (`CC-BY-4.0`, `MIT`, `CC0-1.0`), with strictly separated provenance tiers distinguishing raw benchmark audits from controlled synthetic ML perturbation benchmarks overlaid on real physical inputs.

### 4.1 Case 3A — Reaction Stoichiometry, Charge & Barrier–Enthalpy Guardrail (`src/case_3a_barrier_stoich.py`)

- **Primary Data Source**: **Grambow, Pattanaik & Green (2020)**, *Deep Learning of Activation Energies*, *J. Phys. Chem. Lett.* 11(8):2992–2997 (DOI `10.1021/acs.jpclett.0c00500`), dataset archive `wb97xd3.csv` on Zenodo (`10.5281/zenodo.3715478`, `CC-BY-4.0`, ~2.7 MB full file).
  - *Storage hygiene*: The full 2.7 MB `wb97xd3.csv` is downloaded and cached only under gitignored `outputs/cache/`; a deterministic curated slice of **200 reactions** (`<= 80 KB`, preserving representative reaction diversity plus every boundary/submerged-TS category) is tracked under `data/raw/case_3a/` with full SHA-256 provenance of both raw archive and slice in `data/manifest_3a_grambow.json`.
- **Three Sub-Benchmarks**:
  1. **Raw DFT Slice Integrity Audit** (`provenance_tier = "real_dft_benchmark"`): Exact deterministic SMILES parsing (`rsmi >> psmi`) checking $E \nu = 0$ across all elements and formal charges on all 200 reactions, paired with a transparent census of ZPE-submerged transition states ($E_a^+ < 0$ or $E_a^- = E_a^+ - \Delta_r H < 0$).
  2. **Controlled LLM/GNN Stoichiometric Hallucination Suite** (`provenance_tier = "synthetic_perturbation_over_real_data"`): Deterministic fault corpus injecting realistic chemical-LLM errors onto real Grambow reactions (single-atom drop, heteroatom swap, unbalanced formal charge, unbalanceable reactant/product stoichiometry). Verifies **100% hard rejection** (`rejected_hard_invariant`) with concrete row witnesses and zero fabricated repairs.
  3. **Independent Barrier/Enthalpy Predictor Perturbation Benchmark** (`provenance_tier = "synthetic_perturbation_over_real_data"`): Injects deterministic synthetic independent-head prediction noise (representative amplitude scale ~2–6 $\text{kcal mol}^{-1}$) independently onto $(\hat{E}_a^+, \hat{E}_a^-, \widehat{\Delta_r H})$. Evaluates both `affine_only` and `nonnegative_cone` (4-region KKT) certified projections, demonstrating:
     - reduction of barrier–enthalpy residuals from nonzero ML error to exact `0/1`;
     - active coverage of all four KKT regions (including explicit comparison showing that naive post-affine clipping breaks $E_a^+ - E_a^- = \Delta_r H$, whereas 4-region KKT projection preserves exact feasibility with minimal $L_2$ distortion);
     - Lean 4 `v4.36.0` verification of feasibility, optimality, and rejection certificates in `GeneratedGuardCertA.lean`.

### 4.2 Case 3B — Wegscheider Detailed-Balance & Hess Thermodynamic Cycle Guardrail (`src/case_3b_cycle_closure.py`)

- **Primary Data Source**: **RMG-database** (`https://github.com/ReactionMechanismGenerator/RMG-database`, `MIT` license), specifically the `BurkeH2O2inN2` / `BurkeH2O2` kinetic library paired with `primaryThermoLibrary` NASA7 thermochemistry.
  - *Curated subnetwork & storage hygiene*: Extract a clean, self-contained closed reversible $\text{H}_2/\text{O}_2$ elementary subnetwork (~12–20 reversible elementary reactions, 8–10 species, stoichiometric cycle-space dimension $\dim \ker(S) \ge 3$) tracked verbatim under `data/raw/case_3b/` (`<= 30 KB`), with exact upstream commit SHA, per-file license header verification, and SHA-256 digests in `data/manifest_3b_rmg.json`.
  - *Optional secondary cross-check*: eQuilibrator / openTECR (`10.5281/zenodo.3978439`, `CC-BY-4.0`) is documented as an optional non-blocking secondary biochemical cross-check if additional validation is desired.
- **Three Sub-Benchmarks**:
  1. **Exact Integer Spanning Cycle Basis & Open-System Kernel Verification** (`provenance_tier = "real_curated_mechanism"`): Constructs an exact integer spanning basis $C \in \mathbb{Z}^{n_r \times n_c}$ of $\ker_{\mathbb{Q}}(S)$ verifying both $S C = 0$ over $\mathbb{Z}$ and $\operatorname{rank}_{\mathbb{Q}}(C) = n_c = n_r - \operatorname{rank}_{\mathbb{Q}}(S)$ (ensuring $\ker(C^\top) = \operatorname{row}(S)$), verifies constructive rational solvability of $S^\top \mu^* = x^*$, and explicitly demonstrates that any open-system augmentation with chemostat reservoirs checks closure against the full stoichiometric kernel $K = \text{openFullMatrix}$ (rejecting pseudo-cycles that close only on internal species).
  2. **Reference RMG Thermochemistry / Kinetics Baseline** (`provenance_tier = "real_curated_mechanism"`): Strictly separates two quantities at $T = 1000\ \text{K}$ and $T = 298.15\ \text{K}$:
     - *NASA7 thermochemistry*: Evaluates species Gibbs energies $g(T)$ and $\Delta_r G^\circ(T) = S^\top g(T)$, explicitly labeling $C^\top S^\top g = 0$ as a **numerical / quantization consistency check** (not an independent empirical validation).
     - *Kinetic log-rate ratios $\omega_r = \ln(k_r^+ / k_r^-)$*: Uses independently tabulated forward and reverse Arrhenius parameters wherever the RMG library provides both; for reactions whose reverse rate is computed by RMG from $K_r = \exp(-\Delta_r G^\circ/(RT))$, $\omega_r := -\Delta_r G^\circ/(RT)$ is explicitly labeled **definitional** in `reports/m3_case3b_audit.json` and `FIDELITY_REVIEW.md` under AC5.
  3. **Independent ML Prediction Perturbation & Weighted Projection Comparison** (`provenance_tier = "synthetic_perturbation_over_real_data"`): Injects realistic independent ML prediction noise onto $\Delta_r G^\circ(T)$ and $\ln(k_r^+ / k_r^-)$ (modeling independent per-reaction GNN/LLM estimators with heterogeneous uncertainty $\sigma_r$). Compares **unweighted $L_2$** ($W = I$) vs. **uncertainty-weighted** ($W = \operatorname{diag}(1/\sigma_r^2)$) certified projections, reporting:
     - exact `0/1` post-projection cycle residual ($C^\top x^* = 0$);
     - weighted vs. unweighted distortion trade-offs (showing how inverse-variance weighting shifts corrections away from high-confidence reactions onto uncertain ones);
     - constructive exact-rational recovery of a consistent species potential vector $\mu^* \in \mathbb{Q}^{n_s}$ satisfying $S^\top \mu^* = x^*$ (guaranteed by the verified spanning condition $\operatorname{rank}_{\mathbb{Q}}(C) = n_r - \operatorname{rank}_{\mathbb{Q}}(S)$);
     - Lean 4 `v4.36.0` verification of $S C = 0$, violation witnesses, and Pythagorean optimality in `GeneratedGuardCertB.lean`.

### 4.3 Case 3C — MLIP Rigid-Body Momentum & Non-Conservatism Path-Work Guardrail (`src/case_3c_mlip_forces.py`)

- **Primary Data Source**: **rMD17** (*Revised MD17*, Christensen & von Lilienfeld, Figshare DOI `10.6084/m9.figshare.12672038`, `CC0-1.0` public domain; DFT PBE/def2-SVP energies and conservative forces with tight SCF convergence). Target molecule: **`uracil`** (12 atoms, planar non-collinear, $\det I_{\text{geom}} > 0$) or **`paracetamol`** (20 atoms, 3D non-collinear; exact selection finalized in Step 1 based on `old_indices` trajectory contiguity and Lean compile time).
  - *Storage hygiene*: The full 1.02 GB `.tar.bz2` archive is cached strictly under gitignored `outputs/cache/`; a deterministic slice of **30–50 contiguous `old_indices` trajectory frames** plus a **closed / near-closed conformational loop** (`<= 150 KB`) is tracked under `data/raw/case_3c/` with raw and slice SHA-256 checksums in `data/manifest_3c_rmd17.json`.
- **Two Sub-Benchmarks**:
  1. **Raw PBE/def2-SVP Conservative Force Audit** (`provenance_tier = "real_ab_initio_md"`): Quantizes DFT coordinates, energies, and forces into exact rationals and measures baseline net force $\|\sum_i \mathbf{F}_i\|_2^2$, net torque $\|\sum_i \tilde{\mathbf{R}}_i \times \mathbf{F}_i\|_2^2$ (evaluated strictly at the exact geometric centroid $\bar{\mathbf{R}}$ of the quantized coordinates so the raw torque residual is reproducible even when $\sum_i \mathbf{F}_i \neq \mathbf{0}$ in binary64), pairwise interatomic non-overlap (`RegularAt`), and exact trapezoidal path-work residual $|W_{\text{trap}} + (E_L - E_0)|$, establishing the empirically calibrated quadrature discretization bound $\epsilon_{\text{quad}}$ / $\epsilon_{\text{loop}}$.
  2. **Non-Equivariant / Direct-Force MLIP Perturbation Benchmark** (`provenance_tier = "synthetic_perturbation_over_real_data"`):
     - *Sub-test IV-A (Rigid-Body Drift)*: Injects non-zero net force and net torque drift (representative of non-equivariant direct-force heads) onto real rMD17 frames, applies the exact rational rigid-body projection $(\mathbf{a}^*, \mathbf{b}^*, \mathbf{F}^*)$, and certifies exact `0/1` net force, exact `0/1` origin-invariant net torque, and Lean 4 global $L_2$ optimality.
     - *Sub-test IV-B (Frame-Invariant Equivariant Non-Conservatism)*: Forms the composite force field $\mathbf{F}_{\text{test}}(\mathbf{R}) = \Pi_{\text{rb}}(\mathbf{F}_{\text{ref}}(\mathbf{R})) + \delta\mathbf{F}(\mathbf{R})$ where $\delta\mathbf{F}(\mathbf{R}) = \gamma(v(\mathbf{R})\nabla u(\mathbf{R}) - u(\mathbf{R})\nabla v(\mathbf{R}))$ ($\{a, b\} \neq \{c, d\}$, $\gamma \in \mathbb{Q} \setminus \{0\}$). Because $\delta\mathbf{F}(\mathbf{R})$ is strictly $O(3)$-equivariant and satisfies $\sum_i \delta\mathbf{F}_i(\mathbf{R}) = \mathbf{0}$ and $\sum_i \mathbf{R}_i \times \delta\mathbf{F}_i(\mathbf{R}) = \mathbf{0}$ **identically at every frame**, $\mathbf{F}_{\text{test}}$ passes Class IV-A with exact `0/1` residual at every frame! Demonstrates that the Class IV-B filter catches and rejects it (`rejected_non_conservative`) via (a) closed-loop trapezoidal work $W_{\text{loop}}(\mathbf{F}_{\text{test}})$ exceeding $\epsilon_{\text{loop}}$, and (b) the exact analytical antisymmetric Jacobian witness of the perturbation $\mathbf{J}_{\text{anti}}(\delta\mathbf{F}) = \gamma(\nabla u\nabla v^\top - \nabla v\nabla u^\top)$ yielding $\lambda^2(\delta\mathbf{F}) > 0$, proving empirically and mathematically why pointwise momentum projection cannot substitute for integrability filtering.

### 4.4 Provenance Tiers & Explicitly Excluded Sources

Every emitted `guardrail_cert@1` carries an immutable `provenance_tier` tag (`real_dft_benchmark`, `real_curated_mechanism`, `real_ab_initio_md`, or `synthetic_perturbation_over_real_data`) so raw physical dataset measurements are never conflated with synthetic ML perturbation overlays ([AI-POLICY.md](../AI-POLICY.md) Rule 2). Datasets with non-commercial (`CC-BY-NC-*`), strong-copyleft (`GPL-*`), or restricted redistribution terms (e.g., NIST SRD 69 bulk dumps) are excluded from the repository.

---

## 5. Directory Layout, Execution Sequence & Six Measurable Acceptance Criteria

### 5.1 Planned Directory Layout (`modules/m3_physics_guardrails/`)

Module 3 mirrors the verified layout of `modules/m2_falsification_oed/`, contains **no `tests/` directory** (verification relies on `scripts/reproduce.py`, `lake build`, `#print axioms` audit, and 9 deterministic fault-injection checks), respects [.gitignore](../.gitignore) (zero tracked `*.log` or `outputs/`), and keeps every tracked raw data slice strictly `<= 300 KB`:

```text
modules/m3_physics_guardrails/
├── README.md                              # Case summaries, provenance, reproduction & Lean build commands
├── FIDELITY_REVIEW.md                     # Physical-to-mathematical transcription, #print axioms, upstream gaps & epistemic audit
├── pyproject.toml                         # Lightweight uv/Python config (permissive dependencies only)
├── schemas/                               # Additive Draft 2020-12 Module 3 JSON Schemas
│   ├── guardrail_spec.v1.schema.json
│   └── guardrail_cert.v1.schema.json
├── data/
│   ├── manifest_3a_grambow.json           # Zenodo 10.5281/zenodo.3715478 (CC-BY-4.0), raw & slice SHA-256, ZPE census
│   ├── manifest_3b_rmg.json               # RMG-database (MIT) commit SHA, license-header check, subnetwork SHA-256
│   ├── manifest_3c_rmd17.json             # Figshare 10.6084/m9.figshare.12672038 (CC0-1.0), raw & slice SHA-256
│   └── raw/                               # Tracked slices strictly <= 300 KB each (large archives in outputs/cache/ only)
│       ├── case_3a/                       # 200-reaction deterministic wb97xd3 slice (<= 80 KB)
│       ├── case_3b/                       # Curated reversible H2/O2 RMG subnetwork (<= 30 KB)
│       └── case_3c/                       # Deterministic rMD17 contiguous segment + loop slice (<= 150 KB)
├── src/
│   ├── __init__.py
│   ├── rational_linalg.py                 # Exact Fraction Gaussian elimination, nullspace, cycle basis & 3x3 inertia solve
│   ├── contracts_m3.py                    # Draft 2020-12 & cross-field validators for guardrail_spec@1, guardrail_cert@1 & M0 @1
│   ├── guard_stoich_barrier.py            # Class I (E*nu=0, row witnesses) & Class II (affine + 4-region KKT cone projection)
│   ├── guard_cycle_closure.py             # Class III (integer SC=0 basis, unweighted & W^-1 weighted orthogonal projection)
│   ├── guard_mlip_forces.py               # Class IV-A (rigid-body force/torque projection) & Class IV-B (path-work + J_anti filter)
│   ├── lean_emitter_m3.py                 # Emits Lean 4 v4.36.0 module certificates (GeneratedGuardCertA/B/C.lean)
│   ├── case_3a_barrier_stoich.py          # End-to-end Case 3A pipeline + 3 fault-injection checks
│   ├── case_3b_cycle_closure.py           # End-to-end Case 3B pipeline + 3 fault-injection checks
│   └── case_3c_mlip_forces.py             # End-to-end Case 3C pipeline + 3 fault-injection checks
├── lean/
│   ├── lean-toolchain                     # leanprover/lean4:v4.36.0
│   ├── lakefile.toml                      # Mathlib v4.36.0 + local require FormalChemLabM1 (autoImplicit = false)
│   ├── GuardrailFoundations.lean          # Reusable Class I-IV theorems (zero sorry, zero axiom, zero native_decide)
│   ├── GeneratedGuardCertA.lean           # Case 3A stoichiometry, hallucination rejection & 4-region cone KKT certificates
│   ├── GeneratedGuardCertB.lean           # Case 3B SC=0, cycle rejection & weighted/unweighted Pythagorean certificates
│   └── GeneratedGuardCertC.lean           # Case 3C rigid-body projection & curl-nonzero non-conservatism rejection certificates
├── scripts/
│   └── reproduce.py                       # Single-command CPU end-to-end execution, schema validation, fault injection & Lean build
├── reports/                               # Git-tracked acceptance evidence (.md/.json/.txt only; never *.log)
│   ├── m3_case3a_audit.json
│   ├── m3_case3b_audit.json
│   ├── m3_case3c_audit.json
│   ├── m3_fault_injection.json
│   ├── m3_summary.json
│   ├── m3_guardrails_report.md
│   └── m3_lean_axioms_audit.txt
└── outputs/                               # Git-ignored (.gitignore): outputs/cache/ large downloads + full JSON contract dumps
```

### 5.2 Staged Implementation & Verification Execution Plan

1. **Step 1 — Dataset Acquisition, Manifest Archival & Unknown Resolution**: Download full primary archives into gitignored `outputs/cache/`, compute SHA-256 digests, resolve all four items in Section 6 (Step-1 Open Unknowns Table), extract deterministic tracked slices (`<= 80 KB`, `<= 30 KB`, `<= 150 KB`), and write `data/manifest_3{a,b,c}_*.json`.
2. **Step 2 — Schemas & Core Exact-Rational Engine**: Write `schemas/guardrail_{spec,cert}.v1.schema.json`, `contracts_m3.py`, `rational_linalg.py`, and the three guardrail engines (`guard_stoich_barrier.py`, `guard_cycle_closure.py`, `guard_mlip_forces.py`).
3. **Step 3 — Lean 4 `v4.36.0` Foundations**: Author and compile `lean/GuardrailFoundations.lean` with zero `sorry`, zero custom axioms, and zero `native_decide`, verifying clean `module` import compatibility with Module 1's `CertFoundations.lean`.
4. **Step 4 — Three Case Pipelines, Certificate Emission & Fault Injection**: Implement `case_3a_barrier_stoich.py`, `case_3b_cycle_closure.py`, `case_3c_mlip_forces.py`, `lean_emitter_m3.py`, and `scripts/reproduce.py`, executing all 9 mandatory fault-injection checks (3 per case, including tampered Lean certificates).
5. **Step 5 — Fidelity Review, Hygiene Audit & Cross-Model Code Review**: Complete `FIDELITY_REVIEW.md`, `README.md`, and `reports/m3_guardrails_report.md`; verify all six acceptance criteria (AC1–AC6) before requesting merge review.

### 5.3 Six Concrete, Measurable Acceptance Criteria

Module 3 is complete—and ready to advance to Module 4—only when **all six** criteria below pass verbatim:

1. **AC1 — Single-Command Deterministic CPU Reproduction**:
   - From `modules/m3_physics_guardrails/`, executing
     ```bash
     uv run python scripts/reproduce.py
     ```
     exits with code `0` on CPU, deterministically regenerating all emitted contracts, `reports/m3_case3{a,b,c}_audit.json`, `reports/m3_fault_injection.json`, `reports/m3_summary.json`, `reports/m3_lean_axioms_audit.txt`, and `lean/GeneratedGuardCert{A,B,C}.lean`.

2. **AC2 — Schema & Contract Validation (Positive + Negative)**:
   - 100% of emitted `guardrail_spec@1`, `guardrail_cert@1`, and reused M0 `@1` records pass Draft 2020-12 JSON Schema validation and the full Section 3.2 cross-field invariant matrix (reduced `{"num", "den"}` rationals, `invariant_class` × `repair_policy` × tolerance nullability consistency, `verdict` × `witness_kind` × `raw_residual_sq` / `projected_residual_sq` / `projection_displacement_sq` consistency across all four verdicts, and M0 rational-string compatibility).
   - Negative schema validation checks deterministically reject malformed payloads across **all four verdicts** and class/policy bindings (undeclared extra keys, unreduced or zero-denominator rationals, `stoichiometry_charge` with `certified_projection`, `mlip_path_work_conservatism` with `null` quadrature/curl tolerances, `pass` with non-null `projection_displacement_sq` or mismatched `witness_kind`, `repaired_certified` with non-zero `projected_residual_sq`, and rejected verdicts with non-null projection fields).

3. **AC3 — Independent Lean 4 `v4.36.0` Kernel Verification & Axiom Audit**:
   - From `modules/m3_physics_guardrails/lean/`,
     ```bash
     lake build GuardrailFoundations GeneratedGuardCertA GeneratedGuardCertB GeneratedGuardCertC
     ```
     exits with code `0` using Lean 4 `v4.36.0` `module` syntax and explicit `set_option maxHeartbeats` budgets, with **zero `sorry`**, **zero custom `axiom`**, **zero `native_decide`**, and standard axioms only (`[propext, Classical.choice, Quot.sound]`), recorded verbatim in `reports/m3_lean_axioms_audit.txt`.

4. **AC4 — Nine Deterministic Fault-Injection Checks (3 per Case, 9/9 Rejected)**:
   - Recorded in `reports/m3_fault_injection.json`, every case executes and deterministically rejects three adversarial fault scenarios:
     - *Case 3A*: (i) stoichiometric atom-drop/charge hallucination hard-rejected with row witness; (ii) naive post-affine clipped barrier triple rejected for breaking $E_a^+ - E_a^- = \Delta_r H$; (iii) tampered KKT multiplier or projected barrier in `GeneratedGuardCertA.lean` causes `lake env lean` non-zero exit.
     - *Case 3B*: (i) open-system pseudo-cycle closing only on internal species rejected against full stoichiometric kernel; (ii) perturbed $\Delta_r G^\circ$ / $\ln(k_r^+/k_r^-)$ vector rejected with concrete cycle witness; (iii) tampered Lagrange multiplier $\lambda^*$ or projected $x^*$ in `GeneratedGuardCertB.lean` causes `lake env lean` non-zero exit.
     - *Case 3C*: (i) degenerate coincident-atom configuration (`RegularAt` / rank-0 $I_{\text{geom}}$ violation) hard-rejected as `rejected_hard_invariant` (no fabricated repair), while a raw rigid-body-drifted frame is rejected for `verdict = "pass"` (`raw_residual_sq > residual_sq_tolerance`) and repaired strictly via `repaired_certified` with `0/1` residual; (ii) $O(3)$-equivariant, zero-net-force/torque pair-coupled non-conservative field $\delta\mathbf{F} = \gamma(v\nabla u - u\nabla v)$ (passing Class IV-A identically at every frame) rejected by Class IV-B closed-loop path-work and $\mathbf{J}_{\text{anti}}$ filter (confirming no false pointwise repair); (iii) tampered $\mathbf{a}^*$, $\mathbf{b}^*$, or $\mathbf{F}^*$ in `GeneratedGuardCertC.lean` causes `lake env lean` non-zero exit.

5. **AC5 — Honest Scientific & Epistemic Fidelity Audit (`FIDELITY_REVIEW.md`)**:
   - `FIDELITY_REVIEW.md` explicitly documents: (a) full census and handling of ZPE-submerged transition states in Case 3A without silent dropping; (b) the verified upstream Arrhenius barrier–enthalpy gap in `FormalChem/FormalChem` and its local Module 3 formalization; (c) the strict distinction in Case 3B between NASA7 numerical/quantization consistency (`C^T S^T g = 0`), independently tabulated forward/reverse kinetics, and definitional $\omega_r = -\Delta_r G^\circ/(RT)$; (d) the strict structural separation between pointwise rigid-body projection (Class IV-A) and non-repairable vector-field non-conservatism filtering (Class IV-B), explicitly recording Class IV-B `pass` as a **sample-local necessary condition only** alongside calibrated tolerances ($\epsilon_{\text{quad}}$, $\epsilon_{\text{loop}}$); and (e) complete dataset provenance, SPDX licenses, and SHA-256 manifests.

6. **AC6 — Public-Repository Hygiene & Immutability**:
   - Zero CJK characters, zero local filesystem absolute paths, and zero personal or internal machine labels across all tracked Module 3 files.
   - Every tracked file under `modules/m3_physics_guardrails/data/raw/` is strictly `<= 300 KB` (per file; large archives reside only in gitignored `outputs/cache/`); zero `tests/` directory; zero tracked `*.log` or `outputs/` files.
   - Zero modifications to sibling repositories (`FormalChem`, `FormalChemGen`, `FormalControl`) and zero modifications to the six immutable M0 `@1` schemas.

---

## 6. Step-1 Verification & Open Unknowns Table

Per [AI-POLICY.md](../AI-POLICY.md) Rule 4, every empirical quantity, bibliographic identifier, or file property not yet verified locally is marked open below and MUST be verified during Step 1 before locking benchmark slices, tolerances, reports, or Lean certificate batch sizes.

| Scope | Explicit Unknown / Open Item | Required Step-1 Verification Action |
| :--- | :--- | :--- |
| **Case 3A — Grambow (2020) `wb97xd3.csv`** (`10.5281/zenodo.3715478`, `CC-BY-4.0`) | Exact SHA-256 digest of `wb97xd3.csv`, exact count and magnitude distribution of ZPE-submerged negative barriers (`ea < 0` or `ea - dh < 0`) in the full dataset and 200-reaction slice, SMILES parsing edge cases (radicals, formal charges, stereochemistry), and exact slice file size. | Download into `outputs/cache/`, compute SHA-256, run deterministic atom/charge parser across all rows, log exact submerged-TS counts and parser edge cases in `data/manifest_3a_grambow.json`, and verify the 200-reaction slice is `<= 80 KB`. |
| **Case 3B — RMG-database $\text{H}_2/\text{O}_2$ Subnetwork** (`BurkeH2O2inN2` / `BurkeH2O2` + `primaryThermoLibrary`, `MIT`) | Exact upstream commit SHA, per-file SPDX/license headers (confirming zero third-party restricted thermo entries), exact species/reaction counts, exact spanning cycle-space rank ($\operatorname{rank}_{\mathbb{Q}} C = n_r - \operatorname{rank}_{\mathbb{Q}} S \ge 3$), exact rational solvability of $S^\top \mu^* = x^*$, whether any reactions have independent forward+reverse Arrhenius tabulations vs. definitional $K_r$, NASA7 temperature-range validity at `298.15 K` and `1000 K`, and baseline quantization residuals. | Fetch pinned commit into `outputs/cache/`, audit file headers, extract the closed reversible subnetwork (`<= 30 KB`), verify $S C = 0$ over $\mathbb{Z}$, $\operatorname{rank}_{\mathbb{Q}} C = n_r - \operatorname{rank}_{\mathbb{Q}} S \ge 3$, and $S^\top \mu^* = x^*$ solvability over $\mathbb{Q}$, record independent vs. definitional $\omega_r$ provenance, and archive in `data/manifest_3b_rmg.json`. |
| **Case 3C — rMD17 `uracil` / `paracetamol`** (`10.6084/m9.figshare.12672038`, `CC0-1.0`) | Exact `.tar.bz2` and `.npz` SHA-256 digests, contiguity of `old_indices` trajectories for `uracil` (12 atoms) vs. `paracetamol` (20 atoms), empirical PBE/def2-SVP net force, centroid-referenced net torque, pairwise interatomic minimum distance (`RegularAt`), non-zero $(u, v)$ signed loop area for the pair-coupled perturbation $\delta\mathbf{F} = \gamma(v\nabla u - u\nabla v)$, and trapezoidal path-work residuals ($\epsilon_{\text{quad}}$, $\epsilon_{\text{loop}}$) on the chosen 30–50 frame segment and near-closed loop. | Download `.tar.bz2` into `outputs/cache/`, verify SHA-256, inspect `old_indices` ordering and compute baseline DFT residuals and $(u, v)$ loop areas for both molecules, select the cleaner trajectory/loop slice (`<= 150 KB`), and record calibrated quadrature bounds in `data/manifest_3c_rmd17.json`. |
| **Lean 4 `v4.36.0` Compile-Time & Heartbeat Scaling** (`GeneratedGuardCertA/B/C.lean`) | Actual `lake build` wall-clock time and `set_option maxHeartbeats` consumption for exact-rational `norm_num` / `ring` verification of 12–20-reaction cycle-closure projections (Case 3B) and 12–20-atom 3D cross-product / rigid-body projections (Case 3C) under `v4.36.0` `module` syntax. | Benchmark `GuardrailFoundations.lean` and one representative multi-reaction / multi-atom theorem early in Step 3 before finalizing the exact number of inline-certified frames/reactions and `maxHeartbeats` budget per generated `.lean` file so full `lake build` stays fast and deterministic on CPU. |
| **Literature Identifier Resolution** (Sections 1.1–1.2 arXiv IDs & DOIs) | Live primary-metadata resolution of every cited arXiv ID and DOI in Sections 1.1–1.2 (including late-2026 preprints such as `arXiv:2607.20935`, `arXiv:2610.00585`, and `arXiv:2610.20459`, plus `MolLean` SPDX license). | Resolve every cited arXiv ID and DOI against primary registry metadata during Step 1 before locking `README.md`, `FIDELITY_REVIEW.md`, and `reports/m3_guardrails_report.md`, dropping or correcting any identifier that does not resolve cleanly. |
