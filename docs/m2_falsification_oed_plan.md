# Module 2 Research Plan: Contrapositive Mechanism Falsification & Discriminative Optimal Experimental Design (OED)

> **Status**: Planned research and prototype design (grounded in [docs/m0_baseline.md](m0_baseline.md), [docs/m1_uncertainty_plan.md](m1_uncertainty_plan.md), and the verified Module 1 implementation under [modules/m1_uncertainty/README.md](../modules/m1_uncertainty/README.md)).  
> **Governance**: Governed by [AI-POLICY.md](../AI-POLICY.md), [ROADMAP.md](../ROADMAP.md), and the [Apache-2.0 License](../LICENSE).  
> **Scope Boundary**: This plan defines the mathematical formulation, Lean 4 verification architecture, three-case experimental and benchmark prototype suite, directory layout, and acceptance criteria for Module 2 (`modules/m2_falsification_oed/`). Module 2 does **not** modify any sibling repository (`FormalChem/FormalChem`, `FormalChem/FormalChemGen`, `FormalControl/FormalControl`) and does **not** alter the six normative `@1` JSON schemas specified in [docs/m0_baseline.md](m0_baseline.md) Section 4.2.

---

## Status Ledger: Verified Foundations vs. Planned Module 2 Components

In accordance with [AI-POLICY.md](../AI-POLICY.md), the ledger below strictly separates verified upstream and Module 1 artifacts from planned Module 2 components.

| Component | Repository / Path | Current Status |
| :--- | :--- | :--- |
| Exact rational interval arithmetic, range-reduced `exp`/`ln` enclosures, JSON contract validators, and Lean 4 certificate emitter | `FormalChemLab`: `modules/m1_uncertainty/src/intervals.py`, `transcendentals.py`, `contracts.py`, `lean_emitter.py` | **Existing / Verified** (Module 1) |
| Lean 4 `v4.36.0` uncertainty & contrapositive foundations (`RatInterval.disjoint`, `RatInterval.not_mem_of_disjoint`, `linear_discrepancy_falsification`, `log_discrepancy_falsification`, `arrhenius_log_enclosure`, `polarization_enclosure`) | `FormalChemLab`: `modules/m1_uncertainty/lean/CertFoundations.lean` | **Existing / Verified** (Module 1; zero `sorry`, zero `native_decide`, standard axioms only) |
| Tracked primary PEMWE polarization & HFR datasets (Chen 2026, `10.5281/zenodo.23086317`, `CC-BY-4.0`, 60 °C, 19 polarization + HFR points) | `FormalChemLab`: `modules/m1_uncertainty/data/raw/target_b/polarization.csv`, `modules/m1_uncertainty/data/raw/target_b/hfr.csv` | **Existing / Verified** (Module 1) |
| Electrocatalytic Tafel identifiability library (10 modules: `Foundations`, `ECModel`, `VHModel`, `VTModel`, `FrumkinModel`, `MultistepModel`, `AssumptionLedger`, `NonUniqueness`, `EvidenceBounds`, `Main`) with 13 `MechanismClass` constructors | `FormalChem/FormalChem`: `ChemPaperLib/Electrochemistry/TafelIdentifiability/` | **Existing / Verified** (upstream, Lean `v4.36.0`) |
| Family-wide contrapositive falsification theorems (`falsify_singleStepBVForward_of_alpha_ge_one`, `falsify_ecIrrev2_of_alpha_ge_one`, `falsify_vhIrrev2_of_alpha_ge_two`, `falsify_vhIrrev2_of_prior_beta_bound`, `falsify_vtSteady_of_alpha_ge_two`, `falsify_vtQE_of_alpha_ge_two`, `falsify_reversible_of_alpha_ge_adjusted_bound`) | `FormalChem/FormalChem`: `ChemPaperLib/Electrochemistry/TafelIdentifiability/EvidenceBounds.lean` | **Existing / Verified** (upstream) |
| Cardinal-slope non-identifiability collisions (`approx_120_vh_duality`, `approx_60_ec_vs_temkinVT`, `approx_40_vh_vs_vt`, `approx_30_two_way_collision`) and multi-observable separation theorems (`reactionOrder_separates_temkinVH_from_ec_and_temkinVT`, `reactionOrder_separates_temkinEC_from_vh_irrev2`, `highEta_separates_chemical_from_electrochemical_rds`, `vhDuality_theta_strict_separation`, `benchmark_minimal_separating_observable`) | `FormalChem/FormalChem`: `ChemPaperLib/Electrochemistry/TafelIdentifiability/NonUniqueness.lean` & `Main.lean` | **Existing / Verified** (upstream) |
| Normative Draft 2020-12 JSON Schemas `discrimination_task@1` and `discrimination_result@1` (alongside the four instantiated Module 1 schemas) | `FormalChemLab`: [docs/m0_baseline.md](m0_baseline.md) Section 4.2 | **Existing / Specified** (immutable `@1` contracts) |
| Rational set-separation evaluator with verified branch-and-bound subdivision, deterministic and cost-weighted OED optimizer, classical statistical baselines (Hunter–Reiner, Box–Hill, Buzzi-Ferraris–Forzatti), finite-sample Empirical Bernstein bracket builder, `DiscriminationFoundations.lean` + generated Lean 4 `v4.36.0` certificates, diagnostic audit logs (`reports/m2_*_audit.json`), and `FIDELITY_REVIEW.md` | `FormalChemLab`: `modules/m2_falsification_oed/` | **Planned** (Module 2 deliverable) |

---

## 1. Problem Statement & Formal Mathematical Formulation

### 1.1 From Module 1 Envelopes to Competing-Mechanism Falsification

Module 1 certifies that under a single mechanistic hypothesis $M_i$, a locked rational parameter box $\Theta_i \subset \mathbb{R}^{p_i}$, and a locked non-negative structural discrepancy bound $\delta_i \in \mathbb{Q}_{\ge 0}$ (with declared `delta_semantics = "observable_residual"` and `delta_space` $\in \{\text{"linear"}, \text{"log"}\}$), the true observable $y_{\text{true}}(u)$ at operating condition $u \in \mathcal{U}$ is enclosed in a certified rational interval:
$$E_i(u) = \bigl[L_i(u),\; H_i(u)\bigr] \subset \mathbb{R}, \qquad L_i(u), H_i(u) \in \mathbb{Q}, \quad L_i(u) \le H_i(u),$$
where $E_i(u)$ lives in observable units when `delta_space = "linear"` or in logarithmic units ($\ln y$) when `delta_space = "log"` (requiring strictly positive observables $y > 0$).

Module 2 lifts single-model enclosure to **competing-mechanism discrimination**. Given a finite set of rival candidate mechanisms $\mathcal{M} = \{M_1, \dots, M_m\}$ ($m \ge 2$), each anchored by a `mechanism_ref@1` record with locked parameter intervals $\Theta_i$ (`parameter_interval@1`) and locked discrepancy bound $\delta_i$, define the **pairwise certified envelope gap** between mechanisms $M_i$ and $M_j$ at candidate operating condition $u \in \mathcal{U}$:
$$\operatorname{gap}_{ij}(u) := \max\bigl(0,\; L_i(u) - H_j(u),\; L_j(u) - H_i(u)\bigr).$$
By construction, $\operatorname{gap}_{ij}(u) > 0$ if and only if $E_i(u) \cap E_j(u) = \emptyset$, and $\operatorname{gap}_{ij}(u)$ equals the exact Euclidean distance between the two closed rational intervals in the declared `delta_space`.

### 1.2 Guaranteed Single-Experiment Falsification Theorem (Contrapositive Separation Predicate)

Envelope disjointness alone ($\operatorname{gap}_{ij}(u) > 0$) does not guarantee that a noisy measurement will refute one of the two mechanisms: an observation interval wide enough to straddle the gap can intersect both $E_i(u)$ and $E_j(u)$ simultaneously. Suppose a planned experiment at design point $u^* \in \mathcal{U}$ yields a measurement center $\hat{y}(u^*) \in \mathbb{R}$ with certified or anticipated observation half-width $\epsilon_{\text{obs}}(u^*) \in \mathbb{Q}_{\ge 0}$, forming the closed observation bracket of diameter $2\epsilon_{\text{obs}}(u^*)$:
$$Y_{\text{obs}}(u^*) = \bigl[\hat{y}(u^*) - \epsilon_{\text{obs}}(u^*),\; \hat{y}(u^*) + \epsilon_{\text{obs}}(u^*)\bigr].$$

**Theorem 1 (Guaranteed Single-Experiment Falsification / Contrapositive Separation Predicate).** *For any competing envelopes $E_i(u^*) = [L_i(u^*), H_i(u^*)]$ and $E_j(u^*) = [L_j(u^*), H_j(u^*)]$ and observation half-width $\epsilon_{\text{obs}}(u^*) \ge 0$,*
$$\operatorname{gap}_{ij}(u^*) > 2\epsilon_{\text{obs}}(u^*) \implies \forall \hat{y} \in \mathbb{R},\; \bigl(Y_{\text{obs}}(u^*) \cap E_i(u^*) = \emptyset\bigr) \lor \bigl(Y_{\text{obs}}(u^*) \cap E_j(u^*) = \emptyset\bigr).$$

*Proof.* Assume $\operatorname{gap}_{ij}(u^*) > 2\epsilon_{\text{obs}}(u^*)$ and suppose for contradiction that for some $\hat{y} \in \mathbb{R}$ there exist $z_i \in Y_{\text{obs}}(u^*) \cap E_i(u^*)$ and $z_j \in Y_{\text{obs}}(u^*) \cap E_j(u^*)$. Since both $z_i$ and $z_j$ lie in $[\hat{y} - \epsilon_{\text{obs}}(u^*),\, \hat{y} + \epsilon_{\text{obs}}(u^*)]$, we have $|z_i - z_j| \le 2\epsilon_{\text{obs}}(u^*)$. Because $\operatorname{gap}_{ij}(u^*) > 2\epsilon_{\text{obs}}(u^*) \ge 0$, either $L_i(u^*) - H_j(u^*) > 2\epsilon_{\text{obs}}(u^*)$ or $L_j(u^*) - H_i(u^*) > 2\epsilon_{\text{obs}}(u^*)$. In the first case, $z_i \ge L_i(u^*)$ and $z_j \le H_j(u^*)$ imply $z_i - z_j \ge L_i(u^*) - H_j(u^*) > 2\epsilon_{\text{obs}}(u^*)$; the second case symmetrically yields $z_j - z_i > 2\epsilon_{\text{obs}}(u^*)$. Both contradict $|z_i - z_j| \le 2\epsilon_{\text{obs}}(u^*)$. $\square$

Theorem 1 is the core soundness target for Module 2's Lean 4 formalization (`DiscriminationFoundations.lean`): regardless of what numerical measurement outcome $\hat{y}$ nature produces, executing a single experiment at $u^*$ with half-width $\epsilon_{\text{obs}}(u^*)$ guarantees that at least one of $(M_i, \Theta_i, \delta_i)$ or $(M_j, \Theta_j, \delta_j)$ becomes disjoint from $Y_{\text{obs}}(u^*)$.

#### Domain & Space Conditions for Applying Theorem 1 (Relative, Asymmetric, and Log-Space Brackets)
To keep the design-time predicate strictly sound across all error structures:
1. **Shared `delta_space`**: Both $\operatorname{gap}_{ij}(u, o)$ and $\epsilon_{\text{obs}}(u, o)$ MUST be computed in the same declared `delta_space` (`"linear"` or `"log"`).
2. **Asymmetric brackets via full diameter**: If an observation bracket $Y_{\text{obs}} = [\underline{y}_{\text{obs}}, \overline{y}_{\text{obs}}]$ is asymmetric around its nominal value (e.g., the logarithmic image $[\ln(1 - r), \ln(1 + r)]$ of a relative error bar), the design-time parameter $\epsilon_{\text{obs}}$ MUST satisfy $\epsilon_{\text{obs}} \ge \frac{1}{2}(\overline{y}_{\text{obs}} - \underline{y}_{\text{obs}})$ (half the full bracket diameter) so that the symmetric ball of diameter $2\epsilon_{\text{obs}}$ soundly covers the actual bracket.
3. **Relative / multiplicative error bars carried in log space**: For relative uncertainties $\pm r \hat{y}$ ($r \in (0, 1)$), the linear-space half-width depends on the unknown measurement outcome $\hat{y}$ and is ill-defined prior to measurement. Module 2 therefore evaluates relative-uncertainty design criteria in `delta_space = "log"`, where the full bracket diameter $\ln(1 + r) - \ln(1 - r)$ (and hence $\epsilon_{\text{obs}} = \frac{1}{2}\ln\frac{1+r}{1-r}$) is independent of $\hat{y}$.
4. **Post-hoc empirical elimination**: Once a real measurement is obtained, post-hoc empirical elimination tests disjointness directly against the actual (possibly asymmetric) observed interval $Y_{\text{obs}} = [\underline{y}_{\text{obs}}, \overline{y}_{\text{obs}}]$ via Module 1's `linear_discrepancy_falsification` / `log_discrepancy_falsification`; the symmetric diameter reduction is required only for the pre-measurement design-time guarantee of Theorem 1.

#### Epistemic Distinction Inherited from Module 1
Disjointness $Y_{\text{obs}}(u^*) \cap E_i(u^*) = \emptyset$ invokes Module 1's contrapositive implication (`linear_discrepancy_falsification` or `log_discrepancy_falsification`), whose empirical strength is strictly governed by `observable_observation@1.bound_interpretation`:
- When `bound_interpretation == "hard_bound"` (`coverage_factor = null`), disjointness yields **`"falsified_hard_bound"`** in `model_discrepancy_cert@1.empirical_verdict` — a deterministic refutation of the premise bundle $(\theta \in \Theta_i \wedge \text{discrepancy} \le \delta_i)$ assuming the hard measurement ceiling holds.
- When `bound_interpretation` is `"expanded_uncertainty"` or `"standard_uncertainty"` at declared `coverage_factor` $k$ (including finite-sample Empirical Bernstein brackets at confidence $1 - \alpha$), disjointness yields **`"inconsistent_at_coverage"`** — statistical inconsistency at the declared coverage/confidence level, never overstated as deterministic absolute refutation.

Whenever a candidate ID is placed in `discrimination_result@1.falsified_ref_ids`, Module 2 pairs it with the corresponding `model_discrepancy_cert@1` and records the exact `empirical_verdict` and `bound_interpretation` in the companion diagnostic audit (`reports/m2_*_audit.json`). Membership in `falsified_ref_ids` alone does **not** assert deterministic hard-bound refutation; consumers must always read it jointly with the companion certificate's `empirical_verdict` and `bound_interpretation` so statistical inconsistency (`"inconsistent_at_coverage"`) is never conflated with hard-bound refutation (`"falsified_hard_bound"`).

#### Two Complementary Falsification Regimes
Module 2 explicitly distinguishes and supports two distinct logical scopes of mechanism invalidation:

1. **Parameter-Box Invalidation (Module 1 Envelope Disjointness)**: Refutes the triple $(M_i, \Theta_i, \delta_i)$ for a locked parameter box $\Theta_i$ and locked discrepancy bound $\delta_i$. This regime applies broadly to catalytic and electrochemical rate laws where physically bounded parameter priors are known, but does not rule out parameters outside $\Theta_i$.
2. **Family-Wide Mechanistic Invalidation (Universal Quantification `∀ p`)**: Connects directly to `FormalChem/FormalChem`'s `ChemPaperLib/Electrochemistry/TafelIdentifiability/EvidenceBounds.lean`, where `falsify_*` theorems quantify universally over the entire physically admissible parameter space of a mechanism family. For example, `falsify_singleStepBVForward_of_alpha_ge_one` and `falsify_ecIrrev2_of_alpha_ge_one` prove that observing $\alpha_{\text{app}} \ge 1$ (with certified lower bracket $\underline{\alpha}_{\text{obs}} \ge 1$) refutes **every** single-step forward Butler–Volmer or irreversible two-step EC parameterization regardless of exchange current density or kinetic rate constants.

### 1.3 Breaking Non-Identifiability via Multi-Observable Expansion

A central result already formalized in `FormalChem/FormalChem` (`ChemPaperLib/Electrochemistry/TafelIdentifiability/NonUniqueness.lean`) is that single-observable discrimination can be **structurally impossible**:
- The four cardinal Tafel-slope collision theorems (`approx_120_vh_duality`, `approx_60_ec_vs_temkinVT`, `approx_40_vh_vs_vt`, `approx_30_two_way_collision`) prove `CollisionWithin` witnesses where distinct `MechanismClass` families produce indistinguishable apparent transfer coefficients $\alpha_{\text{app}}$ (corresponding to approximately 120, 60, 40, and 30 mV/dec at 298 K), and `vhDuality_current_eq` proves exact current-density equivalence between Volmer-RDS and Heyrovsky-RDS dual parameterizations.
- Whenever two competing families collide on observable channel $o_1$ across the entire operating domain $\mathcal{U}$, we have $\operatorname{gap}_{ij}(u, o_1) = 0$ for every $u \in \mathcal{U}$: no operating-point search within $o_1$ can satisfy Theorem 1.

Module 2 therefore lifts the experimental design space from operating points $u \in \mathcal{U}$ to **operating-point and observable-channel pairs** $(u, o) \in \mathcal{U} \times \mathcal{O}$, where $o \in \mathcal{O}$ indexes available physical measurement modalities (e.g., steady-state polarization/Tafel $\alpha_{\text{app}}$, concentration-dependent reaction order $\rho = \partial \ln j / \partial \ln c$ via `reactionOrder`, high-overpotential asymptote `highEtaAlphaLimit`, or in-situ surface coverage $\theta$). Computing $\operatorname{gap}_{ij}(u, o) > 2\epsilon_{\text{obs}}(u, o)$ across $\mathcal{U} \times \mathcal{O}$ directly operationalizes `FormalChem`'s `benchmark_minimal_separating_observable` and its four multi-observable separation theorems (`reactionOrder_separates_temkinVH_from_ec_and_temkinVT`, `reactionOrder_separates_temkinEC_from_vh_irrev2`, `highEta_separates_chemical_from_electrochemical_rds`, and `vhDuality_theta_strict_separation`).

### 1.4 Deterministic & Cost-Weighted OED Criteria vs. Classical Statistical Baselines

Let $\mathcal{S}_t \subseteq \{1, \dots, m\}$ denote the set of surviving (unfalsified) mechanisms at experimental round $t$, and let $\mathcal{P}_t = \{(i, j) \in \mathcal{S}_t \times \mathcal{S}_t : i < j\}$ denote the active unordered competing pairs. Module 2 implements all three normative criteria declared in `discrimination_task@1.criterion` (using exact rational evaluation over candidate design grids or sub-boxes) and benchmarks them against three classical statistical OED criteria.

#### Normative Deterministic & Cost-Weighted Criteria (`discrimination_task@1.criterion`)
1. **`set_disjointness`** — maximizes the count of surviving pairs guaranteed to split under a single experiment at $(u, o)$:
   $$J_{\text{disj}}(u, o) := \left|\left\{(i, j) \in \mathcal{P}_t : \operatorname{gap}_{ij}(u, o) > 2\epsilon_{\text{obs}}(u, o)\right\}\right|.$$
   Ties are broken deterministically by maximum excess margin $\max_{(i,j)\in\mathcal{P}_t}(\operatorname{gap}_{ij}(u,o) - 2\epsilon_{\text{obs}}(u,o))$, then minimum cost $c(u, o)$ (tie-break diagnostics recorded in `reports/m2_*_audit.json`).
2. **`max_interval_separation`** — maximizes the certified worst-case excess separation margin above the observation diameter:
   $$J_{\text{sep}}(u, o) := \max_{(i, j) \in \mathcal{P}_t} \bigl(\operatorname{gap}_{ij}(u, o) - 2\epsilon_{\text{obs}}(u, o)\bigr)$$
   (with the minimax variant $\min_{(i,j) \in \mathcal{P}_t}(\operatorname{gap}_{ij}(u,o) - 2\epsilon_{\text{obs}}(u,o))$ logged as a diagnostic when simultaneous separation of all surviving pairs is achievable). A positive value $J_{\text{sep}}(u^*, o^*) > 0$ certifies that $u^*$ satisfies Theorem 1 for at least one active pair.
3. **`cost_weighted_separation`** — maximizes guaranteed separation margin per unit physical experiment cost $c(u, o) > 0$:
   $$J_{\text{cost}}(u, o) := \frac{\max_{(i, j) \in \mathcal{P}_t} \max\bigl(0,\; \operatorname{gap}_{ij}(u, o) - 2\epsilon_{\text{obs}}(u, o)\bigr)}{c(u, o)},$$
   where $c(u, o) \in \mathbb{Q}_{>0}$ models real laboratory resource asymmetry (for example, thermal equilibration during a reactor temperature ramp or switching to an in-situ spectroscopic channel carries higher cost than an isothermal feed-composition change).

#### Classical Statistical Comparators (Audit Baselines Only)
To evaluate sample efficiency, cost, and error rates fairly without diluting formal soundness, Module 2 computes three classical statistical criteria alongside deterministic OED in `reports/m2_*_audit.json`:
- **Hunter & Reiner (1965)** (*Technometrics*, DOI `10.1080/00401706.1965.10490265`):
  $$D_{\text{HR}}(u) = \sum_{(i, j) \in \mathcal{P}_t} \bigl(\hat{y}_i(u) - \hat{y}_j(u)\bigr)^2.$$
- **Box & Hill (1967)** (*Technometrics*, DOI `10.1080/00401706.1967.10490441`; multi-response generalization Prasad & Someswara Rao, 1977):
  $$D_{\text{BH}}(u) = \frac{1}{2} \sum_{(i, j) \in \mathcal{P}_t} \Pi_{i,t}\,\Pi_{j,t} \left[ \frac{\bigl(\sigma_i^2(u) - \sigma_j^2(u)\bigr)^2}{\bigl(\sigma^2 + \sigma_i^2(u)\bigr)\bigl(\sigma^2 + \sigma_j^2(u)\bigr)} + \bigl(\hat{y}_i(u) - \hat{y}_j(u)\bigr)^2 \left(\frac{1}{\sigma^2 + \sigma_i^2(u)} + \frac{1}{\sigma^2 + \sigma_j^2(u)}\right) \right],$$
  where $\Pi_{i,t}$ is the current posterior probability of $M_i$, $\sigma_i^2(u)$ is its linearized prediction variance, and $\sigma^2$ is the measurement noise variance.
- **Buzzi-Ferraris & Forzatti (1983, 1984)** (*Chem. Eng. Sci.* 38(2):225–232; *Chem. Eng. Sci.* 39:81):
  $$T_{\text{BFF}}(u) = \max_{(i, j) \in \mathcal{P}_t} \frac{\bigl(\hat{y}_i(u) - \hat{y}_j(u)\bigr)^2}{2\sigma^2 + \sigma_i^2(u) + \sigma_j^2(u)}$$
  (and its multi-response quadratic-form generalization when $\dim y > 1$).

#### Comparative Summary

| Criterion | Inputs Used | Accounts for Model Discrepancy $\delta$? | Accounts for Experiment Cost $c(u)$? | Worst-Case Single-Run Falsification Guarantee? | Primary Failure Mode |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `set_disjointness` (Normative) | Certified rational envelopes $E_i(u)$, $\epsilon_{\text{obs}}(u)$ | Yes (explicit locked $\delta_i$) | Tie-break only | **Yes** (Theorem 1, Lean-checked) | May return 0 if envelopes are overly conservative |
| `max_interval_separation` (Normative) | Certified rational envelopes $E_i(u)$, $\epsilon_{\text{obs}}(u)$ | Yes (explicit locked $\delta_i$) | No | **Yes** whenever $J_{\text{sep}} > 0$ | Can prefer expensive boundary extremes |
| `cost_weighted_separation` (Normative) | Certified envelopes $E_i(u)$, $\epsilon_{\text{obs}}(u)$, cost $c(u)$ | Yes (explicit locked $\delta_i$) | **Yes** | **Yes** whenever $J_{\text{cost}} > 0$ | Sensitive to mis-specified cost weights $c(u)$ |
| Hunter–Reiner (1965) | Point predictions $\hat{y}_i(u)$ | No | No | No | Selects high-uncertainty regions where variance masks mean gap |
| Box–Hill (1967) | $\hat{y}_i(u)$, $\sigma_i^2(u)$, $\sigma^2$, posteriors $\Pi_{i,t}$ | No | No | No (asymptotic Gaussian Bayes) | False elimination under non-Gaussian noise or structural mismatch |
| Buzzi-Ferraris–Forzatti (1983/1984) | $\hat{y}_i(u)$, $\sigma_i^2(u)$, $\sigma^2$ | No | No | No (local linearization) | Can mis-rank nonlinear parameter boxes or unmodeled $\delta$ |

### 1.5 Finite-Sample Replicate Brackets (Empirical Bernstein Bridge)

When wet-lab datasets provide replicate measurements $Y_1, \dots, Y_n$ ($n \ge 2$) bounded within a known physical range $[a, b]$ ($R = b - a > 0$) with sample mean $\bar{Y}_n = \frac{1}{n}\sum_{k=1}^n Y_k$ and unbiased sample variance $\hat{V}_n = \frac{1}{n-1}\sum_{k=1}^n (Y_k - \bar{Y}_n)^2$, Module 2 supports non-asymptotic, distribution-free **Empirical Bernstein** confidence brackets (Maurer & Pontil, 2009):
$$\epsilon_{\text{EB}}(n, \alpha) = \sqrt{\frac{2\hat{V}_n \ln(2/\alpha)}{n}} + \frac{7 R \ln(2/\alpha)}{3(n - 1)}.$$
*(Confidence-factor note: in Maurer & Pontil 2009 Theorem 4, $\ln(2/\alpha)$ bounds one-sided tail probability by $\alpha$ and two-sided tail probability by $2\alpha$; for a two-sided $(1 - \alpha)$ bracket, substituting $\alpha \mapsto \alpha/2$ replaces $\ln(2/\alpha)$ with $\ln(4/\alpha)$. Both the one-sided parameter and the exact two-sided confidence level are recorded explicitly in the audit metadata and outward-rounded into exact rationals using Module 1's certified `ln` together with a new Module 2 exact rational `sqrt` upper-bound primitive—since Module 1 does not implement `sqrt`—verified via $q^2 \ge x \implies q \ge \sqrt{x}$ for $q \ge 0$.)*

For sequential OED loops with adaptive stopping, fixed-$n$ bounds do not automatically hold uniformly across stopping times. `Robby955/FormalSLT` (`MIT`, `EmpiricalBernsteinCS.lean`) formalizes time-uniform Empirical Bernstein confidence sequences in Lean 4; however, its toolchain compatibility with `leanprover/lean4:v4.36.0` is currently `unknown` and will be audited before deciding whether to depend on it or prove a compact self-contained rational Empirical Bernstein lemma directly inside `DiscriminationFoundations.lean`.

**Small-Sample Practical Caveat**: When replicate counts are very small ($n = 2\text{–}3$, as in Case 2B-2), the $\frac{7R \ln(\cdot)}{3(n-1)}$ range term dominates and makes Empirical Bernstein intervals markedly wider than empirical replicate spread. Module 2 therefore reports Empirical Bernstein brackets alongside standard replicate spread transparently in diagnostic reports, and **always** encodes replicate-derived observations with `uncertainty_type = "replicate_spread"` and `bound_interpretation = "expanded_uncertainty"` (with explicit rational `coverage_factor` and confidence provenance in `source`), never mislabeling them as `"hard_bound"`.

---

## 2. Architecture, Lean 4 Verification & Sibling-Repo Bridge

### 2.1 System Dataflow Architecture

```mermaid
flowchart LR
    M1["Module 1 Rational Engine & CertFoundations.lean"] --> OED["Module 2 Set-Separation & Cost-Weighted OED Engine (Python)"]
    DATA["Competing Mechanisms & Audited Datasets (Cases 2A, 2B, 2C)"] --> OED
    OED --> NORM["Normative JSON Contracts (discrimination_task@1 & discrimination_result@1)"]
    OED --> AUDIT["Diagnostic Audit Logs (reports/m2_*_audit.json: traces, cost, baselines)"]
    OED --> LEANGEN["Generated Lean 4 Certificates (GeneratedDiscCertA/B/C.lean)"]
    LEANGEN --> LEANK["Lean 4 v4.36.0 Kernel Checker (DiscriminationFoundations.lean)"]
    M1 --> LEANK
    LEANK --> BRIDGE["Bridge Specification to FormalChem/FormalChem TafelIdentifiability"]
```

### 2.2 Verbatim Normative Contract Discipline (`docs/m0_baseline.md` §4.2)

Both Module 2 normative schemas in [docs/m0_baseline.md](m0_baseline.md) Section 4.2 enforce `"additionalProperties": false` and exact rational string encoding (`"^-?[0-9]+(/[1-9][0-9]*)?$"`):

1. **`discrimination_task@1`** — exact required fields:
   - `"schema"`: `"discrimination_task@1"`
   - `"candidate_ref_ids"`: array of $\ge 2$ `mechanism_ref@1.mechanism_ref_id` strings
   - `"condition_domain"`: object mapping each operating variable to `{"lower": "<rat>", "upper": "<rat>", "unit": "<unit>"}` (`lower <= upper`)
   - `"criterion"`: one of `"set_disjointness"`, `"max_interval_separation"`, `"cost_weighted_separation"`
2. **`discrimination_result@1`** — exact required fields:
   - `"schema"`: `"discrimination_result@1"`
   - `"candidate_ref_ids"`: array of $\ge 2$ `mechanism_ref@1.mechanism_ref_id` strings
   - `"condition_domain"`: object mapping each operating variable to `{"lower": "<rat>", "upper": "<rat>", "unit": "<unit>"}`
   - `"criterion"`: one of `"set_disjointness"`, `"max_interval_separation"`, `"cost_weighted_separation"`
   - `"witness_conditions"`: object mapping each operating variable to `{"lower": "<rat>", "upper": "<rat>", "unit": "<unit>"}` lying within `condition_domain`
   - `"falsified_ref_ids"`: array of strings forming a subset of `candidate_ref_ids`

Module 2 **never** adds undeclared fields (such as `task_id`, `observation_budget`, `cost_model_ref`, or per-round traces) to `discrimination_task@1` or `discrimination_result@1`. Because `discrimination_task@1` and `discrimination_result@1` encode only operating-variable `condition_domain` / `witness_conditions` under `"additionalProperties": false`, multi-observable cases (such as Case 2B-2 across $\alpha_{\text{app}}$ and $\rho_{\text{OH}^-}$) emit **one `discrimination_task@1` / `discrimination_result@1` pair per observable channel $o \in \mathcal{O}$**, keyed together in the companion audit file. All auxiliary OED configuration and evaluation metadata—task identifiers, observable-channel tags, observation budgets, physical cost-model definitions $c(u, o)$, per-round sequential OED trajectories, sub-box subdivision counts, per-mechanism `model_discrepancy_cert@1` references (carrying `empirical_verdict`), Empirical Bernstein vs. replicate-spread comparisons, and classical statistical baseline metrics—are stored in separate Module 2 diagnostic audit files (`reports/m2_*_audit.json`).

### 2.3 Verified Branch-and-Bound Parameter-Box Subdivision (Wrapping Mitigation)

Multivariable rational catalytic rate laws (such as LHHW and Mars–van Krevelen in Case 2A and `M1`–`M5` in Case 2C) contain repeated appearances of kinetic parameters in both numerator and denominator, as well as strong compensation between pre-exponential factors and activation energies. Evaluating a single axis-aligned box $\Theta_i$ with naive interval arithmetic suffers from severe **dependency and parameter-correlation wrapping**, which can inflate $E_i(u)$ until $\operatorname{gap}_{ij}(u)$ collapses to zero even when rival mechanisms are physically well separated.

To prevent wrapping-induced blindness without sacrificing exact rational soundness, Module 2's Python interval engine implements **verified branch-and-bound domain subdivision**:
- Partition a parameter box $\Theta_i$ into a finite cover of rational sub-boxes $\Theta_i = \bigcup_{k=1}^{K} \Theta_{i,k}$ (bisecting adaptively along the coordinate with highest sensitivity or denominator dependency up to a deterministic sub-box budget $K_{\max}$).
- Compute exact `fractions.Fraction` enclosures $[L_{i,k}(u), H_{i,k}(u)]$ on each sub-box $\Theta_{i,k}$.
- Take the exact rational hull across all sub-boxes before applying locked structural discrepancy $\delta_i$:
  $$L_i(u) = \min_{1 \le k \le K} L_{i,k}(u) - \delta_i, \qquad H_i(u) = \max_{1 \le k \le K} H_{i,k}(u) + \delta_i$$
  (or the analogous log-space composition when `delta_space = "log"`).

Soundness is preserved unconditionally because every parameter vector $\theta \in \Theta_i$ belongs to at least one sub-box $\Theta_{i,k}$ ($\forall \theta \in \Theta_i,\; \exists k \in \{1, \dots, K\},\; \theta \in \Theta_{i,k}$). Crucially, finite-cover hulls translate directly into elementary case-split proofs in Lean 4 without introducing any floating-point approximations or relaxation heuristics.

### 2.4 Lean 4 `v4.36.0` Theorem Obligations & Sibling-Repo Bridge

All Lean 4 files under `modules/m2_falsification_oed/lean/` target `leanprover/lean4:v4.36.0` + Mathlib `v4.36.0` and import Module 1's `CertFoundations.lean` (zero `sorry`, zero `native_decide`, standard axioms `[propext, Classical.choice, Quot.sound]` only).

1. **Reusable Foundations (`DiscriminationFoundations.lean`)**:
   - `intervalGap (a b : RatInterval) : ℚ := max 0 (max (a.lo - b.hi) (b.lo - a.hi))`
   - `guaranteed_single_experiment_falsification`: proves that for rational intervals `E_i E_j : RatInterval` and `eps_obs : ℚ` (`0 ≤ eps_obs`), if `2 * eps_obs < intervalGap E_i E_j`, then for all `y_hat : ℝ`, either `∀ z, |z - y_hat| ≤ eps_obs → ¬ E_i.mem z` or `∀ z, |z - y_hat| ≤ eps_obs → ¬ E_j.mem z`.
   - `subbox_cover_enclosure`: proves that if a finite list of rational sub-boxes covers $\Theta_i$ and each sub-box maps into $[L_{i,k}, H_{i,k}]$, then the rational hull $[\min_k L_{i,k}, \max_k H_{i,k}]$ soundly encloses the image of $\Theta_i$.
   - Optional compact rational Empirical Bernstein upper-bound lemma (if `FormalSLT` is incompatible with `v4.36.0` or brings excessive dependency weight).

2. **Concrete Generated Certificates (`GeneratedDiscCertA.lean`, `GeneratedDiscCertB.lean`, `GeneratedDiscCertC.lean`)**:
   - **(a) Witness Separation**: Certifies that the selected witness condition $u^*$ satisfies `2 * eps_obs < intervalGap E_i E_j` over exact rational enclosures (including verified sub-box covers for rational catalytic rate laws).
   - **(b) Empirical Contrapositive Refutation**: Given the actual observed bracket $Y_{\text{obs}}(u^*)$, invokes Module 1's `linear_discrepancy_falsification` or `log_discrepancy_falsification` to prove that each eliminated rival in `falsified_ref_ids` is refuted under its locked parameter box and discrepancy bound.
   - **(c) Family-Wide Electrochemical Falsification Lemmas**: For Case 2B-2, certifies the bridge obligations matching `FormalChem/FormalChem` `ChemPaperLib/Electrochemistry/TafelIdentifiability/EvidenceBounds.lean` (`falsify_singleStepBVForward_of_alpha_ge_one`, `falsify_ecIrrev2_of_alpha_ge_one`, `falsify_vhIrrev2_of_alpha_ge_two`, `falsify_vhIrrev2_of_prior_beta_bound`, `falsify_vtSteady_of_alpha_ge_two`, `falsify_vtQE_of_alpha_ge_two`, `falsify_reversible_of_alpha_ge_adjusted_bound`).

3. **Audited Bridge Caveats to `FormalChem/FormalChem` `TafelIdentifiability`**:
   - **`DecidableEq` Locality**: Upstream `MechanismClass` defines a local `DecidableEq` instance; Module 2's bridge specification must respect upstream instance scoping and never mutate `FormalChem/FormalChem`.
   - **Arbitrary-Parameter Quantification vs. `MechanismWitness`**: Upstream `MechanismWitness` packages representative subfamily parameterizations rather than all admissible kinetic parameters. Arbitrary-parameter family-wide falsification therefore targets the parametric current definitions (`ecIrrev2Current p c`, `vhIrrev2Current p c`, etc.) directly through `EvidenceBounds.lean` theorems.
   - **Explicit `apparentAlpha` Side Conditions**: Upstream `apparentAlpha` requires explicit `0 < j η` (strictly positive current density) and `DifferentiableAt` hypotheses; any formal link from experimental Tafel-slope brackets to `EvidenceBounds.lean` must state and discharge both hypotheses explicitly.

---

## 3. Three-Case Prototype Suite (Verified Primary Data + Algorithmic Comparator)

Module 2 is grounded in **two primary `CC-BY-4.0` wet-lab case studies** spanning heterogeneous catalysis and electrochemistry, paired with **one explicitly labeled `simulated_benchmark` sequential OED comparator** for controlled algorithmic benchmarking.

### 3.1 Case 2A — Heterogeneous Catalysis: ODHE over MoVTeNb Mixed Metal Oxides (Primary Wet-Lab, `CC-BY-4.0`)

- **Primary Data Source**: Oxidative dehydrogenation of ethane (ODHE) over MoVTeNb mixed metal oxide catalysts — Hinrichsen (2020, Mendeley Data DOI `10.17632/dtvyn28tzx.1`; *Chem. Eng. J.* DOI `10.1016/j.cej.2019.123195`), accessed via curated archive `10.5281/zenodo.24381513` (`CC-BY-4.0` data, `MIT` processing scripts; newly screened for Module 2 outside [docs/m0_baseline.md](m0_baseline.md) §2.1, with all summary ranges below subject to Step-1 manifest hashing and verification in `data/manifest_2a_odhe.json` and `FIDELITY_REVIEW.md`):
  - `ethane_low_conversion_15pct_master.csv`: 52 low-conversion runs ($X_{\text{C}_2\text{H}_6} < 15\%$, minimizing integral-reactor transport distortion) containing **10 replicate condition groups** (preliminary screening count).
  - `ethane_feed_all_103.csv`: 103 total runs containing **19 replicate condition groups**, spanning $T \in [566.6, 653.5]\ \text{K}$, $p_{\text{O}_2} \in [0.044, 0.373]\ \text{bar}$, and $p_{\text{C}_2\text{H}_6} \in [0.045, 0.365]\ \text{bar}$, with carbon balance in `[0.9881, 1.0194]` (all pending Step-1 manifest archival).
- **Competing Mechanisms**:
  - **$M_1$ (Power-Law)**:
    $$r_1(T, p_{\text{C}_2\text{H}_6}, p_{\text{O}_2}) = k(T)\, p_{\text{C}_2\text{H}_6}^{\alpha}\, p_{\text{O}_2}^{\beta}.$$
  - **$M_2$ (Ethane-Saturation LHHW / Eley–Rideal)**:
    $$r_2(T, p_{\text{C}_2\text{H}_6}, p_{\text{O}_2}) = \frac{k(T)\, p_{\text{C}_2\text{H}_6}^{\alpha}\, p_{\text{O}_2}^{\beta}}{1 + K_E(T)\, p_{\text{C}_2\text{H}_6}^{\alpha}}.$$
  - **$M_3$ ($\text{O}_2$-Saturation / Mars–van Krevelen Redox)**:
    $$r_3(T, p_{\text{C}_2\text{H}_6}, p_{\text{O}_2}) = \frac{k_{\text{red}}(T)\, p_{\text{C}_2\text{H}_6}\, k_{\text{ox}}(T)\, p_{\text{O}_2}^{n}}{k_{\text{red}}(T)\, p_{\text{C}_2\text{H}_6} + \nu\, k_{\text{ox}}(T)\, p_{\text{O}_2}^{n}}.$$
- **Design Space & Cost Asymmetry**: Operating conditions $u = (T, p_{\text{C}_2\text{H}_6}, p_{\text{O}_2})$ over the experimental box, evaluated under a physical cost model $c(u)$ that assigns higher cost to reactor temperature changes $|\Delta T|$ (thermal equilibration time) than to isothermal feed partial-pressure switches $(\Delta p_{\text{C}_2\text{H}_6}, \Delta p_{\text{O}_2})$. Replicate groups supply real empirical error brackets (`uncertainty_type = "replicate_spread"`, `bound_interpretation = "expanded_uncertainty"`).
- **Step-1 Open Check**: Verify prior to freezing parameter boxes whether verified branch-and-bound parameter-box subdivision achieves strict separation $\operatorname{gap}_{ij}(u^*) > 2\epsilon_{\text{obs}}(u^*)$ on held-out experimental runs without wrapping collapse; if any pair remains overlapping over the available wet-lab pool, report non-separability honestly rather than artificially shrinking $\Theta_i$ or $\delta_i$.

### 3.2 Case 2B — Electrochemistry: Dual-Track Mechanism & Multi-Observable Discrimination (Primary Wet-Lab, `CC-BY-4.0`)

Case 2B pairs a local tracked polarization-curve discrimination benchmark with a multi-observable alkaline OER dataset to exercise both parameter-box invalidation and family-wide multi-observable separation.

#### Track 2B-1 — PEMWE Polarization Model Discrimination (Local Tracked Data)
- **Primary Data Source**: Reuses Module 1's audited Chen (2026, Zenodo DOI `10.5281/zenodo.23086317`, `CC-BY-4.0`) 60 °C dataset already tracked in `modules/m1_uncertainty/data/raw/target_b/polarization.csv` (19 current-density points) and `hfr.csv`.
- **Competing Models**:
  - **$M_1$**: Single-slope Tafel + Ohmic polarization ($E(j) = E_{\text{rev}} + b \ln(j / j_0) + j R_{\text{ohm}}$).
  - **$M_2$**: Tafel + Ohmic + logarithmic mass-transport overpotential ($-c_{\text{mt}} \ln(1 - j / j_{\lim})$).
  - **$M_3$**: Dual-regime / coverage-transition Tafel + Ohmic polarization.
- **Pre-Implementation Audit Findings**: Exploratory fits against the 60 °C polarization curve measured maximum absolute residuals (`max_err`) of `21.09 mV` for $M_1$, `7.45 mV` for $M_2$ (which achieves this residual only by driving the mass-transport prefactor to an unphysical value $c_{\text{mt}} = 118.5\ \text{mV} \gg RT / 2F \approx 14.3\ \text{mV}$ at 60 °C), and `1.48 mV` for $M_3$. Under a physically constrained $c_{\text{mt}}$ box, $M_1$ and $M_2$ become falsifiable by high- and mid-current-density witnesses while $M_3$ remains consistent.
- **Explicit Exclusion (Butler–Volmer vs. Tafel)**: Full Butler–Volmer vs. forward Tafel discrimination is explicitly excluded on this dataset because at the lowest measured current density ($j = 0.02\ \text{A/cm}^2$) the two models differ by only $1.16 \times 10^{-7}\ \text{mV}$ — orders of magnitude below instrument resolution and physically non-discriminable.

#### Track 2B-2 — Multi-Observable Alkaline OER Tafel + Reaction-Order Discrimination with Replicates
- **Primary Data Source**: NiFe LDH Alkaline OER dataset (Zenodo DOI `10.5281/zenodo.8031660`; *ChemElectroChem* 2023, DOI `10.1002/celc.202300235`, `CC-BY-4.0`; newly screened for Module 2 outside [docs/m0_baseline.md](m0_baseline.md) §2.1, with all summary figures below subject to Step-1 manifest hashing and verification in `data/manifest_2b_electrochem.json` and `FIDELITY_REVIEW.md`):
  - `Figure 4.csv`: 9-step steady-state chronoamperometry with solution resistance $R_s$ and `M1`/`M2` replicates (preliminary `iR`-corrected Tafel slope `92.7 mV/dec` for `M1 NiFeC`).
  - `Figure 5.csv`: 5 KOH concentrations spanning `0.2–1.0 M` with measured pH `13.13–13.68` and preliminary $\text{OH}^-$ reaction orders in `0.68–1.12`.
- **Formal Discrimination Objective**: Demonstrates breaking single-observable Tafel non-identifiability (`FormalChem` `CollisionWithin`) by jointly observing $(\alpha_{\text{app}}, \rho_{\text{OH}^-})$ across the augmented design space $(u, o)$ and invoking family-wide `falsify_*` bounds from `EvidenceBounds.lean`.
- **Audited Data Hygiene Caveats**:
  1. Upstream CSV files `Figure 1.csv`, `Figure 3.csv`, `Figure 4.csv`, and `Figure S5.csv` contain an audited header typographical anomaly reading `pH 16.67`, whereas `Figure 5.csv` and `Figure 7.csv` record the physically consistent `pH 13.68` for 1.0 M KOH. Module 2 will preserve raw hashes verbatim and document this anomaly in `data/manifest_2b_electrochem.json` and `FIDELITY_REVIEW.md` after Step-1 verification against the primary paper methods, never silently editing upstream raw files.
  2. Replicate counts are small (`n = 2–3`), so Step-1 must compare Empirical Bernstein brackets against standard replicate spread transparently to assess whether `n = 2–3` Empirical Bernstein intervals remain tight enough for strict separation.

### 3.3 Case 2C — Sequential OED Algorithmic Comparator (Buzzi-Ferraris & Forzatti 1983, `MIT`, Explicitly `simulated_benchmark`)

- **Source & Attribution**: Five competing rational catalytic rate laws `M1`–`M5` from Buzzi-Ferraris & Forzatti (1983, *Chem. Eng. Sci.* 38(2):225–232), cross-checked against the audited `MIT`-licensed reference implementation in `cog-imperial/GPdoemd` (`bff1983.py`). Every observation generated in Case 2C is strictly tagged `uncertainty_type = "simulated_benchmark"`, `dataset_doi = "10.1016/0009-2509(83)85004-0"`, and `dataset_license = "MIT"`, keeping the DOI cleanly resolvable while completely segregating Case 2C from wet-lab Cases 2A and 2B via `uncertainty_type`.
- **Benchmark Objective**: Controlled closed-loop sequential experimental design where `M5` is the known data-generating ground truth. Evaluates all three normative deterministic criteria (`set_disjointness`, `max_interval_separation`, `cost_weighted_separation`) against Hunter–Reiner (1965), Box–Hill (1967), and Buzzi-Ferraris–Forzatti (1983) on three quantitative metrics:
  1. Number of sequential experiments required to eliminate all 4 false mechanisms (`M1`–`M4`);
  2. Cumulative experimental cost $\sum_{t} c(u_t)$;
  3. False-falsification rate on the true mechanism `M5` (guaranteed `0%` for deterministic set-separation whenever the observation bracket and discrepancy bound are valid, contrasted empirically against statistical false-elimination rates under Gaussian/linearized approximations).

### 3.4 Explicitly Excluded Datasets (with Audited Reasons)

Per [AI-POLICY.md](../AI-POLICY.md), negative dataset-screening outcomes are recorded explicitly so rejected candidates are not reintroduced accidentally:

| Candidate Dataset | Source / Identifier | Audited Exclusion Reason |
| :--- | :--- | :--- |
| ReSpecTh `k10003002.xml` alone (2-param vs. 3-param Arrhenius) | ReSpecTh v2.1 (`10.24388/k10003002`) | Narrow 275 K temperature window causes severe unphysical overfitting of the 3-parameter modified Arrhenius model ($n = +16.27$, $E_a / R = -16795.8\ \text{K}$); unsuitable for genuine mechanism discrimination. |
| ReSpecTh `t10003001.xml` | ReSpecTh v2.1 (`10.24388/t10003001`) | Theoretical calculation (Eq. 16a) tagged `sourcetype="estimated"`, not primary wet-lab experimental data. |
| Acetone hydrogenation kinetics | Mendeley Data `10.17632/4sgtjvc752.1` | Licensed under `CC-BY-NC-3.0` (non-commercial restriction incompatible with `Apache-2.0` open-source redistribution). |
| CRAN `IPEC` `data(isom)` | CRAN package `IPEC` | Licensed under `GPL >= 2` (strong copyleft incompatible with `Apache-2.0` distribution). |

---

## 4. Prototype Directory Layout & 6 Concrete, Measurable Acceptance Criteria

### 4.1 Directory Layout (`modules/m2_falsification_oed/`)

Module 2 reuses Module 1's exact rational interval and contract primitives (`modules/m1_uncertainty/src/{intervals,transcendentals,contracts}.py` and `modules/m1_uncertainty/lean/CertFoundations.lean`), respects [.gitignore](../.gitignore) (storing git-tracked acceptance evidence under `reports/` as `.md`/`.json`/`.txt`, never `*.log`, and regenerable full JSON dumps under git-ignored `outputs/`), and caps tracked raw `CC-BY-4.0` data slices at $\le 300\ \text{KB}$ per file (well below the repository's 1 MB threshold so unmodified upstream CSVs such as `Figure_4.csv` at `265.5 KB` retain verbatim SHA-256 provenance):

```text
modules/m2_falsification_oed/
├── README.md                              # Case summaries, provenance, reproduction & Lean build commands
├── FIDELITY_REVIEW.md                     # Physical-to-mathematical transcription, #print axioms & negative-finding audit
├── pyproject.toml                         # Lightweight uv/Python config (permissive dependencies only)
├── schemas/                               # Verbatim Draft 2020-12 JSON Schemas from docs/m0_baseline.md §4.2
│   ├── discrimination_task.v1.schema.json
│   └── discrimination_result.v1.schema.json
├── data/
│   ├── manifest_2a_odhe.json              # DOI, URL, CC-BY-4.0/MIT license, SHA-256, replicate & anomaly notes
│   ├── manifest_2b_electrochem.json       # Chen (2026) & NiFe LDH (2023) manifests + pH 16.67 anomaly record
│   ├── manifest_2c_bff1983.json           # Explicitly labeled simulated_benchmark (MIT)
│   └── raw/                               # Tracked CC-BY-4.0 slices <= 100 KB only (larger archives fetched via manifest)
│       ├── case_2a/
│       └── case_2b/
├── src/
│   ├── __init__.py
│   ├── subdivision.py                     # Verified rational branch-and-bound parameter-box subdivision & hull
│   ├── separation.py                      # Pairwise gap_ij(u, o), Theorem 1 predicate & contrapositive elimination
│   ├── oed_criteria.py                    # set_disjointness, max_interval_separation, cost_weighted_separation
│   ├── statistical_baselines.py           # Hunter-Reiner (1965), Box-Hill (1967), Buzzi-Ferraris-Forzatti (1983)
│   ├── empirical_bernstein.py             # Fixed-n Empirical Bernstein rational bracket builder + replicate-spread audit
│   ├── contracts_m2.py                    # Draft 2020-12 & cross-field validators for discrimination_*@1 + M1 contracts
│   ├── lean_emitter_m2.py                 # Emits standalone Lean 4 v4.36.0 separation & refutation certificates
│   ├── case_2a_odhe.py                    # Case 2A ODHE MoVTeNb pipeline
│   ├── case_2b_electrochem.py             # Case 2B PEMWE (2B-1) + NiFe LDH multi-observable OER (2B-2) pipeline
│   └── case_2c_bff1983.py                 # Case 2C Buzzi-Ferraris-Forzatti sequential OED comparator pipeline
├── lean/
│   ├── lean-toolchain                     # leanprover/lean4:v4.36.0
│   ├── lakefile.lean                      # Mathlib v4.36.0 + local import of Module 1 CertFoundations
│   ├── DiscriminationFoundations.lean     # intervalGap, guaranteed_single_experiment_falsification, subbox_cover_enclosure
│   ├── GeneratedDiscCertA.lean            # Case 2A witness separation & contrapositive elimination certificate
│   ├── GeneratedDiscCertB.lean            # Case 2B witness separation, refutation & Tafel family-wide lemmas
│   └── GeneratedDiscCertC.lean            # Case 2C witness separation & sequential elimination certificate
├── scripts/
│   └── reproduce.py                       # Single-command end-to-end execution, schema validation & Lean build
├── reports/                               # Git-tracked acceptance evidence (.md/.json/.txt; never *.log)
│   ├── m2_case2a_audit.json
│   ├── m2_case2b_audit.json
│   ├── m2_case2c_audit.json
│   ├── m2_oed_comparison.md
│   ├── m2_fault_injection.json
│   └── m2_lean_axioms_audit.txt
└── outputs/                               # Git-ignored (.gitignore): full JSON contract bundles & intermediate traces
```

### 4.2 Six Concrete, Measurable Acceptance Criteria

Module 2 is complete—and ready to advance to Module 3—only when **all six** criteria below pass and their verification evidence is recorded in `modules/m2_falsification_oed/reports/` and `FIDELITY_REVIEW.md`:

1. **Provenance, License & Attribution Integrity**:
   - Every raw and extracted input file is SHA-256 hashed in `data/manifest_*.json` with primary DOI/URL and SPDX license identifier.
   - Zero non-commercial (`CC-BY-NC-*`) or strong-copyleft (`GPL-*`) datasets enter the repository or distribution.
   - Case 2C is strictly isolated and labeled `uncertainty_type = "simulated_benchmark"`, never conflated with wet-lab Cases 2A and 2B.
   - Upstream metadata anomalies (specifically the `pH 16.67` CSV header typo in `Figure 1/3/4/S5.csv` of `10.5281/zenodo.8031660`) are documented explicitly in manifests and `FIDELITY_REVIEW.md` rather than silently patched in raw files.

2. **Normative Contract Compliance**:
   - `schemas/discrimination_task.v1.schema.json` and `schemas/discrimination_result.v1.schema.json` are extracted verbatim from [docs/m0_baseline.md](m0_baseline.md) Section 4.2 (preserving `"additionalProperties": false` and exact required field sets).
   - Every emitted `mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, and `discrimination_result@1` record passes Draft 2020-12 JSON Schema validation and cross-field checks (rational string syntax, `lower <= upper`, `witness_conditions` inside `condition_domain`, `falsified_ref_ids` subset of `candidate_ref_ids`, and `empirical_verdict` consistent with `bound_interpretation`).

3. **Certified Set-Separation & Contrapositive Elimination**:
   - On all three cases (2A, 2B-1/2B-2, 2C), the engine computes certified exact-rational envelopes (using verified branch-and-bound parameter-box subdivision where required), identifies witness condition(s) $u^*$ (and observable channel $o^*$ in Case 2B-2), and demonstrates empirical elimination of at least one rival mechanism while retaining consistent candidate(s)—or, if $\operatorname{gap}_{ij}(u) \le 2\epsilon_{\text{obs}}(u)$ everywhere on $\mathcal{U}$ for any pair under locked priors, reports non-separability honestly without relaxing $\Theta_i$ or $\delta_i$.

4. **Quantitative OED Baseline Comparison**:
   - `reports/m2_oed_comparison.md` and `reports/m2_*_audit.json` report a reproducible quantitative comparison of deterministic criteria (`set_disjointness`, `max_interval_separation`, `cost_weighted_separation`) against Hunter–Reiner (1965), Box–Hill (1967), and Buzzi-Ferraris–Forzatti (1983): on closed-loop sequential Case 2C (where ground-truth `M5` is known), tabulating experiments-to-elimination, cumulative physical cost, and **false-falsification count**; on wet-lab offline pool selection Cases 2A and 2B (where no prior ground-truth mechanism exists), tabulating pool-selected witness conditions, cumulative physical cost, and eliminated vs. surviving mechanism counts.

5. **Three Deterministic Fault-Injection Negative Checks per Case**:
   - Recorded in `reports/m2_fault_injection.json`, each of Cases 2A, 2B, and 2C executes and deterministically rejects three fault-injection scenarios:
     1. *Non-separable / overlapping witness*: Passing a condition $u$ with $\operatorname{gap}_{ij}(u) \le 2\epsilon_{\text{obs}}(u)$ is deterministically rejected as a guaranteed-falsification witness by both Python and Lean checkers.
     2. *Swapped / mis-attributed observation or silently weakened $\delta$*: Injecting a mismatched `observation_id`/operating condition or lowering $\delta_i$ below its locked manifest value triggers deterministic contract/digest or inconsistency rejection.
     3. *Tampered Lean 4 certificate*: Perturbing a certified rational gap endpoint or falsification bound in a generated `.lean` file causes deterministic Lean 4 kernel rejection (`lake env lean` exit code `1`).

6. **Independent Lean 4 `v4.36.0` Kernel Verification & Single-Command Reproducibility**:
   - From `modules/m2_falsification_oed/lean/`, `lake build DiscriminationFoundations GeneratedDiscCertA GeneratedDiscCertB GeneratedDiscCertC` exits with code `0`, zero `sorry`, zero `native_decide`, and standard axioms only (`[propext, Classical.choice, Quot.sound]`), recorded verbatim in `reports/m2_lean_axioms_audit.txt`.
   - Running a single command from `modules/m2_falsification_oed/`:
     ```bash
     uv run python scripts/reproduce.py
     ```
     reproduces all JSON contracts, diagnostic audit logs, OED comparison tables, fault-injection verdicts, and Lean 4 build checks, accompanied by a complete `FIDELITY_REVIEW.md`.

---

## 5. Explicit Unknowns & Pre-Implementation Verification Checklist

Per [AI-POLICY.md](../AI-POLICY.md) Rule 4, every unverified dependency or numerical property is tracked explicitly below and must be resolved in Step 1 before finalizing parameter boxes or Lean dependencies.

| Scope | Explicit Unknown / Open Risk | Required Pre-Implementation Step-1 Verification |
| :--- | :--- | :--- |
| New Module 2 Archives (`10.5281/zenodo.24381513`, `10.5281/zenodo.8031660`) | Both archives were screened after [docs/m0_baseline.md](m0_baseline.md) §2.1 was frozen; their exact raw SHA-256 digests, SPDX licenses, replicate-group counts, carbon-balance ranges, and preliminary Tafel/reaction-order numbers are not yet archived in tracked manifests. | Download and unpack both archives in Step 1, record immutable SHA-256 checksums, SPDX licenses, and verified summary statistics in `data/manifest_2a_odhe.json`, `data/manifest_2b_electrochem.json`, and `FIDELITY_REVIEW.md` before locking any $\Theta_i$ or $\delta_i$. |
| Case 2A (ODHE MoVTeNb) | Whether verified branch-and-bound parameter-box subdivision achieves strict separation $\operatorname{gap}_{ij}(u^*) > 2\epsilon_{\text{obs}}(u^*)$ on held-out runs of `ethane_low_conversion_15pct_master.csv` / `ethane_feed_all_103.csv` without wrapping collapse. | Run exploratory rational subdivision benchmarks across $M_1, M_2, M_3$ over the audited replicate groups and record exact gap-to-diameter ratios before locking $\Theta_i$ and $\delta_i$. |
| Case 2B-2 (NiFe LDH OER) | Exact experimental confirmation of the `pH 16.67` CSV header typo (`Figure 1/3/4/S5.csv` vs. `pH 13.68` in `Figure 5/7.csv`) against the *ChemElectroChem* 2023 methods section, plus tightness of Maurer–Pontil Empirical Bernstein brackets at small replicate count (`n = 2–3`). | Audit the published methods text for electrolyte molarity and measured pH; compute and tabulate Empirical Bernstein vs. standard replicate spread intervals side by side before choosing observation brackets. |
| Lean 4 Statistical Bridge (`FormalSLT`) | Compatibility of `Robby955/FormalSLT` (`MIT`, `EmpiricalBernsteinCS.lean`) with `leanprover/lean4:v4.36.0` and Mathlib `v4.36.0`, plus build-time overhead. | Test `FormalSLT` toolchain alignment in an isolated check; if incompatible or heavy, prove a compact self-contained rational Empirical Bernstein lemma directly inside `DiscriminationFoundations.lean`. |
| Optional HER Multi-pH Extension | Availability of an open `CC-BY` wet-lab HER dataset containing multi-pH reaction-order and/or in-situ surface coverage $\theta$ measurements suitable for exercising `FormalChem`'s `vhDuality_theta_strict_separation`. | Conduct a targeted Zenodo/literature check as a non-blocking enhancement; Module 2 delivery proceeds on audited Track 2B-1 (PEMWE) and Track 2B-2 (NiFe LDH OER) regardless of outcome. |
