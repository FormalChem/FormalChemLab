# Target C Audit Report: Non-Isothermal Exothermic CSTR Gronwall & Robust-CBF Safety Envelope

> **Scope & Epistemic Status**: This report records the audited computational and Lean 4 kernel verification results for Module 1 Target C (`modules/m1_uncertainty/src/target_c_cstr.py`). Per [AI-POLICY.md](../../../AI-POLICY.md), Target C has **no open wet-lab trajectory dataset**; all trajectory checks are explicitly labeled `uncertainty_type = "simulated_benchmark"` (`dataset_doi = "none (local simulation)"`, `dataset_license = "Apache-2.0"`). Every numerical bound, obstruction witness, and theorem name matches [target_c_audit.json](target_c_audit.json), [target_c_axioms.txt](target_c_axioms.txt), [manifest_c.json](../data/manifest_c.json), and [GeneratedCertC.lean](../lean/GeneratedCertC.lean) verbatim.

---

## 1. Benchmark Provenance & System Definition

### 1.1 Literature & Upstream Model References

| Reference | Role |
| :--- | :--- |
| Henson & Seborg (1997), *Nonlinear Process Control*, ISBN `978-0-13-625179-8` | First-order non-isothermal exothermic CSTR benchmark |
| Seborg et al. (2016), *Process Dynamics and Control*, 4th ed., Table 2.3 | Nominal parameters and mass/energy balances |
| Uppal, Ray & Poore (1974), DOI `10.1016/0009-2509(74)80089-8` | Nonlinear reactor dynamics and multiplicity |
| Garcia-Hernandez et al. (2019), *Thermochimica Acta* 682, 178409, DOI `10.1016/j.tca.2019.178409` | Calorimetric enthalpy uncertainty context (acetic anhydride hydrolysis); the 3% `H_coeff` relative half-width is assumed independently |
| `FormalControl/FormalControl@cb298e6018301cc8ae07d4428750f751ffae3a71` | Upstream Lean definitions: `ControlPaperLib/Applications/Benchmarks.lean#ExothermicCSTR.vectorField` and `ControlPaperLib/Safety/ControlBarrierFunctions.lean#cbfResidual` |

### 1.2 Governing Equations, Nominal Parameters & Safety Specification

State coordinates are $z = (c_A, T)$ with jacket input $T_c$ (`mechanism_ref_id = "ExothermicCSTR"`, `equation_sha256 = "923443985109a7a4a3bc67c33532391958863e7a2c098e56d9831ca73f1571c0"`):
$$r(c_A, T) = A_0 \exp\!\left(-\frac{E_a / R}{T}\right) c_A,$$
$$\dot{c}_A = D(c_{\text{in}} - c_A) - r(c_A, T), \qquad \dot{T} = D(T_{\text{in}} - T) + H_{\text{coeff}}\, r(c_A, T) - U_{\text{cool}}(T - T_c).$$

- **Nominal parameters**: $D = 1\ \text{min}^{-1}$, $c_{\text{in}} = 1\ \text{mol/L}$, $T_{\text{in}} = 350\ \text{K}$, $A_0 = 7.2 \times 10^{10}\ \text{min}^{-1}$, $E_a/R = 8750\ \text{K}$, $H_{\text{coeff}} = 50000/239\ \text{K}\cdot\text{L/mol}$, $U_{\text{cool}} = 500/239\ \text{min}^{-1}$.
- **Baseline full assumed parameter relative half-widths (`scale = 1`)**: $A_0$: $\pm 1/50$ (`2%`), $E_a/R$: $\pm 1/500$ (`0.2%`), $H_{\text{coeff}}$: $\pm 3/100$ (`3%`), $U_{\text{cool}}$: $\pm 1/20$ (`5%`); $D, c_{\text{in}}, T_{\text{in}}$ fixed at nominal literature values.
- **Weighted state norm (in $\text{K}$)**: $\|(\Delta c_A, \Delta T)\| = \max\!\left(\frac{50000}{239}|\Delta c_A|,\; |\Delta T|\right)$.
- **Safety barrier & CBF**: $h(T) = 365 - T$ ($\text{K}$), decay rate $\gamma = 2\ \text{min}^{-1}$, reference point $(c_{A,\text{ref}}, T_{\text{ref}}, T_{c,\text{ref}}) = (1/2, 355, 290)$, zero-order-hold (ZOH) sampling period $\tau = 1/50\ \text{min}$ (`0.02 min`), initial error $d_0 = 1/5\ \text{K}$ (`0.2 K`), sensor error $3/10\ \text{K}$ (`0.3 K`), actuator error $d_U = 1/2\ \text{K}$ (`0.5 K`, applied jacket $T_c \in [579/2, 581/2] = [289.5, 290.5]\ \text{K}$).
- **Reference CBF residual** $\mathrm{cbfResidual}(z_{\text{ref}}, u_{\text{ref}}) = \gamma h(T_{\text{ref}}) - \dot{T}(z_{\text{ref}}, u_{\text{ref}})$: kernel-enclosed by `referenceBounds` in `[1224142387/100000000, 306035597/25000000]` $\approx [12.24142387,\; 12.24142388]\ \text{K/min}$.
- **Nominal one-hold state enclosure** (Python interval Picard enclosure over $t \in [0, 1/50]\ \text{min}$): $c_A \in [24777881/50000000,\; 1/2] = [0.49555762,\; 0.5]\ \text{mol/L}$, $T \in [355,\; 17761133663/50000000] = [355.0,\; 355.22267326]\ \text{K}$; nominal residual drift loss over the hold is `44778843/50000000` $\approx 0.895577\ \text{K/min}$.

---

## 2. Side-by-Side Comparison: Global Operating Box (REJECTED) vs. Local One-Hold Trapping Subdomain (VERIFIED)

### 2.1 Honest Negative Result: Why the Original Global Box (`[0.25, 0.90] x [320, 365]`) Is Rejected

Auditing the original global operating box $c_A \in [1/4, 9/10]\ \text{mol/L}$, $T \in [320, 365]\ \text{K}$, $T_c \in [280, 370]\ \text{K}$ under full parameter tolerances (`scale = 1`) uncovered three independent, mathematically verified obstructions (`forward_invariant: false`, `nonnegative_delta_feasible: false`):

1. **Failure of forward invariance at the thermal boundary**: At the admissible corner $(c_A, T, T_c) = (9/10, 365, 290)$, the outward temperature derivative satisfies $\dot{T} \in [8852172057/25000000,\; 35408688229/100000000] \approx [354.08688228,\; 354.08688229]\ \text{K/min} > 0$, immediately exiting $T \le 365\ \text{K}$.
2. **CBF Lipschitz budget failure even at zero model discrepancy ($\delta = 0$)**: Across the global box, the temperature partial derivative of `cbfResidual` alone satisfies $|\partial/\partial T| \ge 669083097/20000000 \approx 33.454155\ \text{min}^{-1}$. Multiplied by the irreducible initial-plus-sensor floor $d_0 + \text{sensor} = 1/5 + 3/10 = 0.5\ \text{K}$, the minimum budget from temperature alone is `669083097/40000000` $\approx 16.727077\ \text{K/min}$, which strictly exceeds $\mathrm{cbfResidual}(z_{\text{ref}}, u_{\text{ref}}) \le 12.24142388\ \text{K/min}$. Lean theorem `fullBudgetRejected` formally proves that for **any** $d_X \ge 1/5 + 3/10$, $L_x d_X + L_u d_U > \mathrm{cbfResidual}(z_{\text{ref}}, u_{\text{ref}})$ (so no $\delta \ge 0$ can satisfy the global-box budget).
3. **Direct physical counterexample at the reference state**: At the reference state $(1/2, 355, 290)$ with **zero** state or input error, the admissible hot parameter corner ($A_0 = 73440000000$, $E_a/R = 17465/2$, $H_{\text{coeff}} = 51500/239$, $U_{\text{cool}} = 475/239$) produces a strictly negative CBF residual in `[-998046759/100000000, -499023379/50000000]` $\approx [-9.980468,\; -9.980468]\ \text{K/min} < 0$. This physical counterexample is formally proved in Lean by `hotCornerNegative`.

### 2.2 Quantitative Side-by-Side Comparison Table

| Metric | Original Global Box (`full`, `scale = 1`) — **REJECTED** | Local One-Hold Subdomain (`single_hold`, `scale = 1/20`) — **VERIFIED** |
| :--- | :--- | :--- |
| **State Domain $(c_A, T)$** | `[1/4, 9/10]` mol/L $\times$ `[320, 365]` K (`[0.25, 0.90] x [320, 365]`) | `[12/25, 51/100]` mol/L $\times$ `[353, 357]` K (`[0.48, 0.51] x [353, 357]`) |
| **Jacket Domain $T_c$** | `[280, 370]` K | `[280, 370]` K |
| **Parameter Tolerance Scale** | `1` ($\pm 2\%$ $A_0$, $\pm 0.2\%$ $E_a/R$, $\pm 3\%$ $H_{\text{coeff}}$, $\pm 5\%$ $U_{\text{cool}}$) | `1/20` ($\pm 0.1\%$ $A_0$, $\pm 0.01\%$ $E_a/R$, $\pm 0.15\%$ $H_{\text{coeff}}$, $\pm 0.25\%$ $U_{\text{cool}}$) |
| **Vector-Field Discrepancy $\delta$ ($\text{K/min}$)** | `20802683/312500` (`66.568586`) | `127180493/100000000` (`1.271805`) |
| **State Lipschitz Constant $L_f$ ($\text{min}^{-1}$)** | `239623749/6250000` (`38.339800`) | `1459094519/100000000` (`14.590945`) |
| **$\exp(L_f \tau)$ Upper Bracket ($\tau = 1/50$)** | `2152857429654137/1000000000000000` (`2.152857`) | `669430266564283/500000000000000` (`1.338861`) |
| **CBF State / Input Lipschitz $(L_x, L_u)$ ($\text{min}^{-1}$)** | `906193741/25000000` (`36.247750`), `500/239` (`2.092050`) | `624944749/50000000` (`12.498895`), `500/239` (`2.092050`) |
| **Tube + Sensor Bound $d_X$ ($\text{K}$)** | `34153169/12500000` (`2.732254`) | `11946171/20000000` (`0.597309`) |
| **CBF Budget Cost $L_x d_X + L_u d_U$ ($\text{K/min}$)** | `7475028727964539731/74687500000000000` (`100.084067`) | `2034301544068352881/239000000000000000` (`8.511722`) |
| **Reference CBF Margin Slack ($\text{K/min}$)** | `-6560747382673914731/74687500000000000` (`-87.842643`) | `+891398760861647119/239000000000000000` (`+3.729702`) |
| **Held Margin After Drift & Direct $\delta$ ($\text{K/min}$)** | `-11599477016405164731/74687500000000000` (`-155.306805`) | `+373394513051647119/239000000000000000` (`+1.562320`) |
| **CBF Budget Verdict** | **`passes: false` (REJECTED)** | **`passes: true` (VERIFIED)** |
| **Certified Temperature Envelope ($\text{K}$)** | `[4403346831/12500000, 17897746339/50000000]` (`[352.267746, 357.954927]`) | `[7088053829/20000000, 35581998181/100000000]` (`[354.402691, 355.819982]`) |
| **True One-Hold Picard State Enclosure** | $c_A \in [0.492507, 0.500956]$, $T \in [354.268890, 356.139326]$ | $c_A \in [0.494194, 0.500956]$, $T \in [354.800000, 355.527743]$ |
| **Perturbed RK4 Corner Trajectories** | `128` trajectories (`100` steps), peak $T = 355.900171\ \text{K}$, max norm error `0.725461 K` | `128` trajectories (`100` steps), peak $T = 355.436658\ \text{K}$, max norm error `0.260381 K` |

**Scope Clarification**: Across both configurations, all `256` perturbed binary64 RK4 corner trajectories (`128` in `full` + `128` in `single_hold`, `100` steps per trajectory over $\tau = 1/50\ \text{min}$) remain strictly inside their respective Gronwall tubes (`max_error_to_tube_ratio = 1.0`, attained at $t = 0$; `comparison_tolerance_K = 1e-11`) and well below $T_{\max} = 365\ \text{K}$. Both trajectories share the same applied jacket input during the hold, and Target C certifies a **single ZOH hold** only (no multi-hold invariance claim).

---

## 3. Discrepancy ($\delta$) & Initial-Error ($d_0$) Sensitivity (Local One-Hold Subdomain)

In the local one-hold subdomain (`[0.48, 0.51] x [353, 357]`), the exact rounded Gronwall + nominal-residual CBF budget threshold is:
- **Maximum passing $\delta_{\max}$**: `1196234896542272013535123/84715133282141500000000` ($\approx 14.120675\ \text{K/min}$, slack $+4.4055 \times 10^{-8}\ \text{K/min}$, `passes: true`).
- **First rejected probe**: `1196243368055600227685123/84715133282141500000000` ($\approx 14.120775\ \text{K/min}$, slack $-2.9078 \times 10^{-5}\ \text{K/min}$, `passes: false`).

| Tolerance Scale | $\delta$ ($\text{K/min}$) | $d_X$ ($\text{K}$) | CBF Cost ($\text{K/min}$) | Slack ($\text{K/min}$) | Budget Passes | Baseline / Incr. / Total Width ($\text{K}$) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0` | `0.000000` | `0.567772` | `8.142549` | `+4.098875` | `true` | `1.358217` / `0.000000` / `1.358217` |
| `1/20` (nominal local) | `1.271805` | `0.597309` | `8.511722` | `+3.729702` | `true` | `1.358217` / `0.059073` / `1.417290` |
| `1/10` | `2.547376` | `0.626932` | `8.881988` | `+3.359436` | `true` | `1.358217` / `0.118321` / `1.476538` |
| `1/4` | `6.396832` | `0.716332` | `9.999388` | `+2.242036` | `true` | `1.358217` / `0.297120` / `1.655338` |
| `1/2` | `12.889293` | `0.867113` | `11.883985` | `+0.357439` | `true` | `1.358217` / `0.598683` / `1.956900` |
| $\delta_{\max}$ probe | `14.120675` | `0.895711` | `12.241424` | `+0.000000` | `true` | `1.358217` / `0.655878` / `2.014095` |
| First rejected probe | `14.120775` | `0.895713` | `12.241453` | `-0.000029` | `false` | `1.358217` / `0.655883` / `2.014100` |
| `1` | `26.168613` | `1.175513` | `15.738635` | `-3.497211` | `false` | `1.358217` / `1.215481` / `2.573699` |
| `2` | `53.959388` | `1.820926` | `23.805594` | `-11.564170` | `false` | `1.358217` / `2.506309` / `3.864526` |

In the global box (`full`), every sensitivity probe from `scale = 0` ($\delta = 0$, slack `-15.286174 K/min`) through `scale = 2` (slack `-166.422570 K/min`) and every initial-error probe (`d0` $\in \{0, 0.1, 0.2, 0.4\}\ \text{K}$) fails (`passes: false`, `delta_max: null`, `first_rejected_probe: 0`). In the local subdomain at `scale = 1/20`, all four initial-error probes pass: $d_0 = 0\ \text{K}$ (slack `+7.076557`), $0.1\ \text{K}$ (`+5.403130`), $0.2\ \text{K}$ (`+3.729702`), and $0.4\ \text{K}$ (`+0.382847 K/min`).

---

## 4. Fault-Injection Results

| Fault Case | Perturbation Applied | Quantified Rejection Signal | Outcome |
| :--- | :--- | :--- | :--- |
| **1. `translated_box`** | $E_a/R$ shifted by `-500 K` to `[16465/2, 16535/2]` (`[8232.5, 8267.5] K`) | Reference-state vector-field mismatch in `[9191098809/20000000, 22977747023/50000000]` (`[459.55494045, 459.55494046] K/min`), far exceeding locked $\delta = 20802683/312500$ (`66.568586 K/min`) | `rejected: true` |
| **2. `inflated_delta`** | Local-box $\delta$ inflated to `1196243368055600227685123/84715133282141500000000` (`14.120775 K/min`) | $d_X = 89571341/100000000$ (`0.895713 K`), budget cost `12.241453 K/min`, slack `-34748652379751/1195000000000000000` (`-2.9078e-5 K/min`) | `passes: false`, `rejected: true` |
| **3. `tampered_lean`** | `tubeRadius` ($d_X$) tampered from `11946171/20000000` (`0.597309`) to `31946171/20000000` (`1.597309`) in `GeneratedCertC.lean` | Rejected by Python (`python_rejected: true`) and Lean 4 kernel (`failed_theorem: "localBudget"`, line `138`, `exit_code: 1`) | `rejected: true` |

---

## 5. Lean 4 `v4.36.0` Verification Summary & Axiom Audit

- **Command**: `lake env lean GeneratedCertC.lean` (in `modules/m1_uncertainty/lean/`)
- **Toolchain**: `leanprover/lean4:v4.36.0`
- **Exit code**: `0`
- **Audited theorems (`reports/target_c_axioms.txt`)**: All `10` theorems depend exclusively on `[propext, Classical.choice, Quot.sound]` (zero custom axioms, zero `sorry`, zero `native_decide`):

| Lean Theorem (`FormalChemLab.M1.TargetC.*`) | Verified Mathematical Claim | Axioms Reported |
| :--- | :--- | :--- |
| `referenceBounds` | $\mathrm{cbfResidual}(z_{\text{ref}}, u_{\text{ref}}) \in [1224142387/100000000,\; 306035597/25000000]$ | `[propext, Classical.choice, Quot.sound]` |
| `hotCornerNegative` | Admissible hot parameter corner at $(1/2, 355, 290)$ with zero input error has CBF residual $< 0$ | `[propext, Classical.choice, Quot.sound]` |
| `fullTube` | Global-box Gronwall + sensor radius $\le 34153169/12500000$ | `[propext, Classical.choice, Quot.sound]` |
| `localTube` | Local-subdomain Gronwall + sensor radius $\le 11946171/20000000$ (`tubeRadius`) | `[propext, Classical.choice, Quot.sound]` |
| `fullBudgetRejected` | For all $d_X \ge 1/5 + 3/10$, global-box CBF cost strictly exceeds `reference` | `[propext, Classical.choice, Quot.sound]` |
| `fullTemperatureEnvelope` | Conditional one-hold temperature bound `[4403346831/12500000, 17897746339/50000000] <= 365` | `[propext, Classical.choice, Quot.sound]` |
| `localBudget` | Local-subdomain CBF cost `Lx * tubeRadius + Lu * (1/2) <= reference` | `[propext, Classical.choice, Quot.sound]` |
| `robustResidual` | Any residual within Lipschitz budget of `reference` for $d_x \le \text{tubeRadius}, d_u \le 1/2$ is $\ge 0$ | `[propext, Classical.choice, Quot.sound]` |
| `heldResidual` | Accounting separately for nominal hold drift (`44778843/50000000`) and plant mismatch (`127180493/100000000`), held CBF residual stays $\ge 0$ | `[propext, Classical.choice, Quot.sound]` |
| `temperatureEnvelope` | Conditional local temperature bound `[7088053829/20000000, 35581998181/100000000] <= 365` | `[propext, Classical.choice, Quot.sound]` |

*Boundary Note*: As documented in `target_c_audit.json` (`scope`), the ODE Picard enclosure, Jacobian Lipschitz estimates, discrepancy maximization, and reference-drift bounds are computed externally by exact rational interval arithmetic in Python and enter Lean as explicit theorem hypotheses.
