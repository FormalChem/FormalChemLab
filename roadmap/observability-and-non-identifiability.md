# Track: Observability & Non-Identifiability

- **Status**: `active-planning`
- **Governance**: Human-steered under [GOVERNANCE.md](../GOVERNANCE.md) and [DECISION_MAKING.md](../DECISION_MAKING.md)
- **Review Gates**: [correctness-and-axioms.md](../review/rubrics/correctness-and-axioms.md), [physical-and-experimental-fidelity.md](../review/rubrics/physical-and-experimental-fidelity.md), [feasibility-scope-and-honesty.md](../review/rubrics/feasibility-scope-and-honesty.md)

---

## 1. Motivation: Formalizing What Bounded Data Cannot Distinguish

Formal verification in experimental chemistry is as valuable for proving **non-identifiability** and **impossibility** as it is for certifying positive safety or separation claims. Across FormalChemLab's v1.0 benchmarks, rigorous interval propagation and fidelity auditing repeatedly exposed fundamental physical, algebraic, and finite-sample limits where competing mechanisms or process faults cannot be separated from the available measurements.

Rather than treating these negative results as defects to tune away, this track elevates them into first-class formal objects: constructive impossibility theorems, minimal infeasibility witnesses, and finite-sample detection lower bounds.

---

## 2. Verified Empirical Grounding from v1.0 Prototypes

### 2.1 Module 2 — Mechanism Non-Separation & Prior-Sensitivity Boundaries

Audited in [modules/m2_falsification_oed/FIDELITY_REVIEW.md](../modules/m2_falsification_oed/FIDELITY_REVIEW.md):

- **Case 2A (MoVTeNb ODHE Catalysis — Complete Holdout Non-Separation)**:
  - On Hinrichsen (2020, `10.17632/dtvyn28tzx.1`, `10.5281/zenodo.24381513`, `CC-BY-4.0`), **`0 / 15` held-out conditions** (`T_K >= 600 K`) strictly separate the three competing kinetic mechanisms (`M1`, `M2`, `M3`) under locked training parameter boxes, locked discrepancy bounds ($\delta_1 = 7.3491$, $\delta_2 = 8.3722$, $\delta_3 = 6.2642$), and pooled replicate uncertainty ($2\epsilon_{\text{obs}} \approx 10.02155\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$).
  - Every holdout run yields `intervalGap = 0` and **`0 / 3` models eliminated**, even after verified subdivision reduces `M3`'s bare width by `17.11%` (`5.2286 -> 4.3338`). The Lean theorem `redoxContrapositive` in `GeneratedDiscCertA.lean` is strictly a conditional schema for a future disjoint bracket, not an empirical refutation on Run 4.
  - Across the 103-run dataset, only **1 exact replicate group** (`ids = [87, 96]`, `n = 2`) exists; with physical support $R = 324$, 95% Empirical Bernstein half-widths (`1658.84` to `3358.59`) exceed the entire rate domain and prevent non-vacuous Empirical Bernstein discrimination.
- **Case 2B-1 (60 °C PEMWE — Limiting-Current Prior Collapse & Microvolt Indistinguishability)**:
  - On Chen (2026, `10.5281/zenodo.23086317`, `CC-BY-4.0`), all `7 / 19` eliminations of mass-transport model `M2` depend strictly on the unidentifiable scenario prior $j_{\lim} \in [4, 6]\ \text{A/cm}^2$ (measurements stop at $j_{\max} = 2.00\ \text{A/cm}^2$).
  - Widening $j_{\lim}$ to `[2.01, 6] A/cm^2` at fixed kinetics sets `wider_j_lim_M2_disjoint = false` on all `19` points, collapsing `M2` eliminations from **`7` to `0`**.
  - At the lowest measured current density (`0.02 A/cm^2`), the certified difference between symmetric Butler–Volmer and forward Tafel is strictly `< 1.161e-7 mV`, more than seven orders of magnitude below the `1 mV` observation radius.
- **Case 2B-2 (NiFe LDH OER — Tafel Collision & Finite-Replicate Bernstein Collapse)**:
  - On Berger et al. (2023, `10.5281/zenodo.8031660`, `10.1002/celc.202300235`, `CC-BY-4.0`), Volmer–Tafel and Volmer–Heyrovský Tafel slopes collide exactly (`intervalGap alphaVT alphaVH = 0`, Lean theorem `tafelCollision`), forcing multi-observable separation via reaction order $\rho_{\text{OH}^-}$.
  - Under `n = 2` replicates on `NiFeC`, 95% Empirical Bernstein half-widths (`20.5256` on $\alpha_{\text{app}}$, `41.2097` on $\rho_{\text{OH}^-}$) clip to full physical support (`eb_disjoint = []`), while `NiFeP` and `NiFeB` (`Figure_5`) have `n = 1` traces only.
  - Omitting a duplicate `0.525 V` column in `NiFeB M2` drops $\alpha_{\text{app}}$ from `[1.0373, 1.1849]` to `482201381/500000000 ≈ 0.9644 < 1`, invalidating the family-wide $\alpha \ge 1$ exclusion.

### 2.2 Module 5 — Sensor Observability & Fault Non-Identifiability Lower Bounds

Audited in [modules/m5_online_safety_filters/FIDELITY_REVIEW.md](../modules/m5_online_safety_filters/FIDELITY_REVIEW.md) (Sections 5 and 6):

| Benchmark | Measured Sensor Set | Verified Non-Identifiability / Observability Limit | Minimal Additional Sensing Required |
| :--- | :--- | :--- | :--- |
| **Case 5A** (Exothermic CSTR, RTD noise `10.5281/zenodo.22753301`) | Single reactor thermocouple $T(t)$ | Cooling-jacket fouling $\Delta U_{\text{cool}}$ and exothermic kinetics shift $\Delta(Hr)$ satisfying $\Delta(Hr) = \Delta U_{\text{cool}}(T - T_c)$ yield identical $\dot{T}(t)$—algebraically indistinguishable from $T(t)$ alone. | Jacket heat-duty calorimetry ($\Delta T_c$, $\dot{m}_c$) or inline reactant concentration $c_A(t)$ (FTIR/Raman/RI). |
| **Case 5B** (20-h AEM Electrolyzer, `10.5281/zenodo.14868077`, `10.1126/science.adw7100`) | Terminal cell voltage $E_{\text{we}}(t)$ at fixed `2 A/cm^2` | Cannot separate ohmic rise $j\Delta R_{\text{ohm}}$, kinetic loss $\Delta\eta_{\text{kin}}$, and early membrane pinhole $\text{H}_2$ crossover (which can approach `2%` vol. $\text{H}_2$-in-$\text{O}_2$ / `4%` LEL with negligible or slightly negative voltage shift). Autocorrelated real traces also preclude probabilistic i.i.d. martingale Type-I claims. | Online HFR/EIS for $R_{\text{ohm}}(t)$, anode-exhaust $\text{H}_2$-in-$\text{O}_2$ gas analyzer, and per-step $T(t)$. |
| **Case 5C** (Distillation Mini-Plant, `10.5281/zenodo.17628963`) | `85` normal columns (`A203`/`M203` absent in `train_normal`, intermittent zero in `test_anormal`) | Absence of continuous bottoms holdup/flow removes direct observability of bottom-section flooding or valve blockage until upstream propagation triggers mass-balance parity (`17.5 min` CSV / `18.5 min` YAML detection lag at row `103`). | Continuous, nonzero-verified bottoms flow/holdup (`A203`/`M203`) plus inline composition or density sensing. |

### 2.3 Two-Tier Epistemic Separation in Finite-Sample Monitoring

Module 5 also formalizes a sharp statistical observability boundary between its two verification tiers:
- **Tier 1 (Conditional Martingale Bound)**: `ville_maximal_ineq_v436` and `ratBettingWealth_supermartingale_and_typeI` prove $\mathbb{P}_{H_0}(\exists k \le N, W_k \ge 1/\alpha) \le \alpha$ strictly conditioned on $\mathbb{E}_{H_0}[Z_k \mid \mathcal{F}_{k-1}] \le \mu_0$. Within v1.0, this holds only for the simulated Case 5A Regime B independent bounded-noise perturbation model.
- **Tier 2 (Deterministic Exact-Rational Replay)**: On autocorrelated real laboratory trajectories (Cases 5B and 5C), `ratBetting_and_cusum_trace_replay_sound` certifies deterministic arithmetic replay of betting wealth, CUSUM state, and absorbing fallback latches without making any probabilistic i.i.d. Type-I false-alarm claim.

---

## 3. Open Post-v1.0 Milestones

### Milestone 1: Formal Non-Identifiability & Impossibility Witnesses in Lean 4
- **Goal**: Upgrade empirical non-separation and sensor-indistinguishability observations into constructive, machine-checked Lean 4 impossibility theorems.
- **Technical Scope**:
  - Extend the structural non-uniqueness pattern of upstream `ChemPaperLib/Electrochemistry/TafelIdentifiability/NonUniqueness.lean` alongside Module 2's `DiscriminationFoundations` and Module 5's `SafetyFilterFoundations`.
  - Formalize algebraic fault-indistinguishability witnesses (e.g., explicit distinct parameter/fault pairs $(\theta_1, \theta_2)$ producing identical observable trajectories $y(t)$ under a declared sensor map $h$, proving no output-only observer can separate them without augmenting $h$).
  - Formalize interval-overlap impossibility theorems establishing that no experiment inside a bounded design box $\mathcal{X}$ can separate two mechanism families once $\delta_i + \delta_j + 2\epsilon_{\text{obs}}$ exceeds the maximal observable spread.
- **Acceptance Criteria**: Standard axioms only; constructive witness pairs checked inside Lean 4; paired with negative tests confirming that adding the minimal distinguishing sensor breaks the indistinguishability witness.

### Milestone 2: Sparse Exact-Rational Infeasibility Certificates (Farkas / Linear Programming)
- **Goal**: Generalize Module 5's single-barrier Farkas witness (`Scenario 5A-06`) to multi-constraint rational LP infeasibility and mutual mechanism infeasibility across coupled sensor banks.
- **Technical Scope**:
  - Separate untrusted floating-point active-set or interior-point search (Python) from a linear-time Lean 4 kernel verifier checking sparse exact-rational Farkas dual multipliers $y \ge 0$ with $A^\top y = 0$ and $b^\top y < 0$ (or bounded-box dual equivalents).
  - Evaluate **fraction-free Bareiss elimination** over $\mathbb{Z}$ (as outlined in [Module 5 Section 8.2](../modules/m5_online_safety_filters/FIDELITY_REVIEW.md)) to control rational denominator growth when verifying active-basis KKT and Farkas witnesses for $p \gg 1$ coupled thermal, pressure, stoichiometric, and kinetic constraints.
- **Acceptance Criteria**: Bit-for-bit Python-vs-Lean differential equivalence; `Apache-2.0` clean-room implementation without proprietary solver lock-in; verifiable minimal irreducible infeasible subset (IIS) witnesses.

### Milestone 3: Finite-Sample Anytime-Valid Detection Lower Bounds
- **Goal**: Formalize exact lower bounds on the minimum detectable drift magnitude $\Delta_{\min}(N, \alpha, \sigma, \rho)$ for runtime monitors and sequential falsification procedures.
- **Technical Scope**:
  - Build on Module 5's Tier-1 conditional martingale framework (`ville_maximal_ineq_v436`, `ratBettingWealth_supermartingale_and_typeI`) to characterize the finite-horizon trade-off between horizon length $N$, false-alarm budget $\alpha$, bounded-support or sub-Gaussian noise scale, and detectable drift floor.
  - Explicitly model temporal dependence (e.g., $\phi$-mixing or autoregressive residual envelopes) to bridge the epistemic gap between Tier-1 conditional martingale bounds (simulated CSTR) and Tier-2 deterministic trace replay on autocorrelated wet-lab trajectories (AEM electrolyzer and distillation mini-plant).
- **Acceptance Criteria**: Every probabilistic claim must carry explicit formal hypotheses in Lean 4; autocorrelated real-lab evaluations must remain strictly separated from i.i.d. Type-I claims per [feasibility-scope-and-honesty.md](../review/rubrics/feasibility-scope-and-honesty.md).

---

## 4. Non-Goals

- Tuning noise models, shrinking $\delta$ post-hoc, or silently dropping anomalous columns to manufacture artificial separability.
- Claiming probabilistic false-alarm guarantees on autocorrelated laboratory time series whose sampling assumptions have not been formally verified.
