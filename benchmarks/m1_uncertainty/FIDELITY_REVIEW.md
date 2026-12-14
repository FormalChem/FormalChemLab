# Module 1 Physical-to-Mathematical Fidelity Review

> **Methodology**: Inspired by the physical-to-mathematical transcription audit pattern of `mrdouglasny/seiberg-witten` (`Apache-2.0`), this document audits every assumption, transcription step, `#print axioms` output, trust boundary, and honest negative finding across FormalChemLab Module 1 (`CertFoundations`, Target A, Target B, and Target C). Governed by [AI-POLICY.md](../../AI-POLICY.md).

---

## 1. Zero Physical Axioms & `#print axioms` Audit

A static scan across all Lean 4 sources in `modules/m1_uncertainty/lean/` (`CertFoundations.lean`, `GeneratedCertA.lean`, `GeneratedCertB.lean`, `GeneratedCertC.lean`) confirms:
- **Zero** `axiom` declarations (no physical axioms or unproved numerical postulates).
- **Zero** `sorry` or `admit` terms.
- **Zero** `native_decide` calls (all numerical checks remain inside the Lean 4 `v4.36.0` kernel via `norm_num`, `linarith`, and `decide`).

| Lean Module | Toolchain & Exit Code | Audited Public Theorems | `#print axioms` Output | Audit Artifact |
| :--- | :---: | :---: | :--- | :--- |
| `CertFoundations` | `leanprover/lean4:v4.36.0` (`0`) | 15 reusable lemmas (`RatInterval.not_mem_of_disjoint`, linear/log discrepancy enclosure & falsification, `exp`/`log` rational brackets, `arrhenius_log_enclosure`, `polarization_enclosure`, `gronwall_budget_{pos,neg}_upper`, `robust_cbf_budget_nonneg`) | Transitively audited via every generated theorem below; zero custom `axiom`, `sorry`, `admit`, or `native_decide` in source | [CertFoundations.lean](lean/CertFoundations.lean) |
| `GeneratedCertA` | `leanprover/lean4:v4.36.0` (`0`) | 6 (`tightStar`, `publishedZero`, `translatedFault`, `tightenedFault`, `translatedFaultRefutation`, `tightenedFaultRefutation`) | `[propext, Classical.choice, Quot.sound]` | [target_a_axioms.txt](reports/target_a_axioms.txt) |
| `GeneratedCertB` | `leanprover/lean4:v4.36.0` (`0`) | 20 (`envelope1`–`envelope19`, `refuteTranslation`) | `[propext, Classical.choice, Quot.sound]` | [target_b_axioms.txt](reports/target_b_axioms.txt) |
| `GeneratedCertC` | `leanprover/lean4:v4.36.0` (`0`) | 10 (`referenceBounds`, `hotCornerNegative`, `fullTube`, `localTube`, `fullBudgetRejected`, `fullTemperatureEnvelope`, `localBudget`, `robustResidual`, `heldResidual`, `temperatureEnvelope`) | `[propext, Classical.choice, Quot.sound]` | [target_c_axioms.txt](reports/target_c_axioms.txt) |

---

## 2. Physical-to-Mathematical Transcription & Trust-Boundary Audit

Every formal theorem in Module 1 proves a **conditional logical implication** ($M \wedge \text{Assumptions} \implies \text{Envelope}$ or its contrapositive). The table below audits the exact mapping from physical chemistry and raw datasets into Lean 4 theorem statements and marks what lies **inside** versus **outside** the Lean 4 trusted kernel.

| Target | Physical / Experimental Source | Explicit Named Premises in Lean | What Lean 4 Actually Proves (Inside Kernel) | What Remains Outside the Lean 4 Kernel (Untrusted / External) |
| :--- | :--- | :--- | :--- | :--- |
| **Target A** (`C2H5OH + OH -> PRODUCTS`) | ReSpecTh `k10003002.xml` (`10.24388/k10003002`, 9 pts) + Sivaramakrishnan et al. (2010, `10.1021/jp104759d`) | $A \in [A_{\text{lo}}, A_{\text{hi}}]$, $B = E_a/R \in [B_{\text{lo}}, B_{\text{hi}}]$, $T \in [1277, 1297]$, $y > 0$, $|\ln y - \ln(A \exp(-B/T))| \le \delta_{\ln}$ (with $R = 1$ since $B = E_a/R$ is in $\text{K}$) | Exact rational `exp`/`log` enclosures via `Real.exp_bound` ($n=15$, $k=6$), log-space Arrhenius monotonicity, conditional linear-space envelopes (`tightStar`, `publishedZero`, `translatedFault`, `tightenedFault`), and disjoint-interval contrapositive refutations (`translatedFaultRefutation`, `tightenedFaultRefutation`) at $1287\ \text{K}$. | ZIP/XML ingestion (`target_a_respecth.py`), unit normalization (`cm3 mol-1 s-1`), Avogadro conversion & rounding audit, validity of assumed $\pm 10\%$ $k$ and $\pm 10\ \text{K}$ error bars (`coverage_factor = 2`, unknown coverage probability), and the remaining `142` Python-only grid/row certificates (`checker_backend = "python_interval"`). |
| **Target B** (PEMWE polarization & AEM drift) | Chen (2026, `10.5281/zenodo.23086317`, 10-cell `LCWE_25_10` stack, 40/50/60 °C) + Hou et al. (2025, `10.5281/zenodo.14868077`, 20-h AEM durability) | $E_{\text{rev}} \in [239/200, 241/200]$, $b \in [24471/1000000, 3059/125000]$, $j_0 \in [1377/10^{9}, 13771/10^{10}]$, $R_{\text{ohm}} \in [1793/10000, 113/625]$, exact setpoint $j$, and $|y - (E_{\text{rev}} + b \ln(j/j_0) + j R_{\text{ohm}})| \le \delta^*_{60\,^\circ\text{C}}$ | Exact rational `exp`/`log` enclosures (`n=10`, `k=5`), monotonic Tafel+ohmic polarization enclosures (`model1`–`model19`), linear-discrepancy envelopes (`envelope1`–`envelope19`) across all 19 setpoints at `60 °C`, and contrapositive refutation (`refuteTranslation`) for $+0.2\ \text{V}$ shifted $E_{\text{rev}}$ at $j = 2\ \text{A/cm}^2$. | Excel extraction from `Model.zip` and `Fig. 2 IrOx-additives-ionomer.xlsx`, stack-to-mean-cell division (`Voltage_V / 10`), setpoint current density (`Currentset_A / 25`), OLS fitting of $b$ and $j_0$ (rounding-only brackets, not statistical confidence intervals), assumed $\pm 1\ \text{mV}$ standard uncertainty & $\pm 5\ \text{mV}$ $E_{\text{rev}}$ & $\pm 0.0005\ \Omega\cdot\text{cm}^2$ contact tolerance, all `40 °C` and `50 °C` certificates (`proof_status = "not_run"`), `tightened_delta` negative check (`proof_status = "not_run"`), and AEM `bot_eot_drift` cross-system comparison. |
| **Target C** (Non-isothermal exothermic CSTR) | Henson & Seborg (1997), Seborg et al. (2016), Uppal–Ray–Poore (1974), Garcia-Hernandez et al. (2019), `FormalControl` `ExothermicCSTR.vectorField` & `cbfResidual` | Numeric reference state $(1/2, 355, 290)$, $\gamma = 2$, $T_{\max} = 365$, $\tau = 1/50$, $d_0 = 1/5$, sensor $= 3/10$, $d_U = 1/2$, external Lipschitz/discrepancy/drift scalars ($L_f, L_x, L_u, \delta$, drift `44778843/50000000`), and hypothesis `|res - reference| <= Lx * dx + Lu * du` (or held-drift variant) | Exact rational `exp` brackets (`referenceExp`, `hotExp`, `fullTubeExp`, `localTubeExp`), reference CBF residual bracket (`referenceBounds`), negative CBF residual at admissible hot corner (`hotCornerNegative`), Gronwall+sensor tube upper bounds (`fullTube`, `localTube`), impossibility of global-box CBF budget (`fullBudgetRejected`), local CBF budget satisfaction (`localBudget`), robust and held-drift residual nonnegativity (`robustResidual`, `heldResidual`), and conditional temperature safety envelopes $\le 365\ \text{K}$ (`fullTemperatureEnvelope`, `temperatureEnvelope`). | Exact rational interval computation of Jacobian Lipschitz constants ($L_f, L_x$), supremum vector-field discrepancy ($\delta$), Picard one-hold state enclosures, and nominal reference drift loss (`target_c_cstr.py`); binary64 RK4 simulation of `256` corner trajectories (`uncertainty_type = "simulated_benchmark"`); single-hold-only scope (no multi-hold forward invariance proof); and absence of wet-lab CSTR trajectory measurements. |

---

## 3. Complete Ledger of Honest Negative Findings & Limitations

Per [AI-POLICY.md](../../AI-POLICY.md) Rules 1, 2, and 4, every negative finding, upstream data anomaly, and unverified boundary discovered during Module 1 execution is preserved verbatim rather than concealed or patched silently:

1. **Target A — Missing Native Uncertainty Column & `sourcetype="estimated"` in `k10003002.xml`**:
   - `k10003002.xml` (`10.24388/k10003002`) has `native_uncertainty_columns = 0`, and its `rate constant` property is marked `sourcetype="estimated"`. All rate/temperature brackets on `k10003002.xml` are explicitly attributed as `uncertainty_type = "assumed"` (`±10%` relative $k$, `±10 K`, `coverage_factor = "2"`, unknown coverage probability).
2. **Target A — Upstream ReSpecTh XML Unit/Reference Anomaly in `x10003006.xml`**:
   - Auditing native `<property name="uncertainty">` parsing revealed that `x10003006.xml` (`10.24388/x10003006`) declares `label="d_T"` with `units="K"` but sets `reference="ignition delay"`, whose property unit is `us` (`reference_unit_matches: false`). By contrast, `x60010002.xml` (`10.24388/x60010002`, `d_[NH2]`, `kind="relative"`, `2/5`) passes unit matching (`reference_unit_matches: true`).
3. **Target A — Literature Endpoint Rounding Discrepancy (`10.1021/jp104759d`)**:
   - The five-significant-digit rounded molar lower endpoint `1.2466e13` (`12466000000000`) exceeds the exact Avogadro-converted lower endpoint `12465831373200` by `168626800 cm3 mol-1 s-1`. Both exact and rounded figures are recorded transparently in [target_a_audit.json](reports/target_a_audit.json).
4. **Target A — Partial Lean Scope**:
   - Only `4` of `146` validated certificate contracts (`tightStar`, `publishedZero`, `translatedFault`, `tightenedFault`, all at $T = 1287\ \text{K}$) are Lean-verified; the remaining `142` sweep/row certificates are Python-verified only.
5. **Target B — Missing Per-Point Standard Deviations in Chen (2026)**:
   - Unpacking `Model.zip` (`10.5281/zenodo.23086317`) confirmed `std_column = false` in both `Polarization_DataPoint_End10Mean.xlsx` and `EIS_Polarization_DataPoint_End10Mean.xlsx`. Mean cell voltages carry an explicitly attributed assumed standard uncertainty of `±1 mV` (`k = 1`), and OLS parameter intervals for $b$ and $j_0$ enclose numerical rounding only rather than statistical confidence sets.
6. **Target B — Cross-System Caveat on AEM Durability Drift (`10.5281/zenodo.14868077`)**:
   - The 3-replicate 20-h AEM `bot_eot_drift` (`32.92–102.60 mV`, mean `70.33 mV` at `70 °C`, `2.0 A/cm^2`) is strictly an order-of-magnitude context comparison against PEM 60 °C $\delta^* = 30.66\ \text{mV}$ (`ratio = 2.2942`), not a population bound or cross-chemistry transfer guarantee.
7. **Target B — Explicit `not_run` Lean Status for 40 °C and 50 °C**:
   - Lean 4 verification covers all 19 polarization points plus `refuteTranslation` at `60 °C` only; all 38 certificates at `40 °C` and `50 °C` (and the `tightened_delta` negative check) remain `proof_status = "not_run"` (`python_interval` only).
8. **Target C — Absence of Open Wet-Lab Calorimetry Trajectories**:
   - No open, documented wet-lab exothermic CSTR trajectory dataset with error bars was found; all 256 RK4 corner trajectories are explicitly tagged `uncertainty_type = "simulated_benchmark"` (`dataset_doi = "none (local simulation)"`).
9. **Target C — Rejection of Original Global Operating Box (`[0.25, 0.90] x [320, 365]`)**:
   - The global box fails forward invariance (`dT/dt ≈ +354.09 K/min > 0` at corner `(9/10, 365, 290)`), fails the CBF Lipschitz budget even at $\delta = 0$ (`fullBudgetRejected`: minimum temperature-partial budget `16.73 K/min > 12.24 K/min`), and admits a direct negative-residual physical counterexample at the reference state with zero input error (`hotCornerNegative`: `-9.98 K/min < 0`). Positive certification holds **only** on the separate local one-hold subdomain `[0.48, 0.51] x [353, 357]` at `1/20` parameter tolerances, with no multi-hold invariance claim.
10. **Target C — External ODE/Jacobian Interval Hypotheses**:
    - Lean 4 verifies the exponential brackets, Gronwall tube arithmetic, CBF budget rejection/acceptance, hot-corner counterexample, and conditional residual/temperature theorems, while the ODE Picard inclusion, Jacobian Lipschitz maximization, and reference drift bounds remain external exact-rational interval computations in Python.
