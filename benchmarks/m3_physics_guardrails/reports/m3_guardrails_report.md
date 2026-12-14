# Module 3 Empirical Evaluation Report: Inference-Time Physics Guardrails

> **Scope**: This report presents the measured empirical results of FormalChemLab Module 3 across reaction stoichiometry and barrier–enthalpy consistency (Case 3A), Wegscheider/Hess thermodynamic cycle closure (Case 3B), and MLIP rigid-body momentum and non-conservatism filtering (Case 3C). Every figure is grounded in [m3_summary.json](m3_summary.json), [m3_case3a_audit.json](m3_case3a_audit.json), [m3_case3b_audit.json](m3_case3b_audit.json), [m3_case3c_audit.json](m3_case3c_audit.json), [m3_fault_injection.json](m3_fault_injection.json), and [m3_lean_axioms_audit.txt](m3_lean_axioms_audit.txt). Physical assumptions and epistemic boundaries are audited in [../FIDELITY_REVIEW.md](../FIDELITY_REVIEW.md).

---

## 1. Executive Summary & Contract Validation

Running `uv run python scripts/reproduce.py` completes end-to-end on CPU in **`454.506 s`** (`exit 0`), validating **`1,696 / 1,696`** contract records (`1,694` newly emitted records plus `2` reused Module 0 `@1` records), **`11 / 11`** positive control records, **`45 / 45`** negative schema and cross-field rejection checks, **`9 / 9`** adversarial fault-injection checks, **`22 / 22`** literature citation resolutions, and **`64 / 64`** public Lean 4 `v4.36.0` theorems using standard axioms only.

### 1.1 Contract & Verdict Distribution by Case

| Case | `guardrail_spec@1` | `mechanism_ref@1` | `guardrail_cert@1` | `pass` | `repaired_certified` | `rejected_hard_invariant` | `rejected_non_conservative` | Lean `verified` / `not_run` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Case 3A** | `3` | `1` (+ `2` reused M0) | `1,570` | `394` | `394` | `782` | `0` | `11` / `1,559` |
| **Case 3B** | `4` | `1` | `10` | `4` | `4` | `2` | `0` | `6` / `4` |
| **Case 3C** | `9` | `0` | `96` | `62` | `31` | `1` | `2` | `3` / `93` |
| **Total** | **`16`** | **`2`** (+ `2` reused M0) | **`1,676`** | **`460`** | **`429`** | **`785`** | **`2`** | **`20` / `1,656`** |

### 1.2 Positive & Negative Schema Validation (`contracts_m3.py`)

- **Positive Controls (`11 / 11` accepted)**: `5` valid `guardrail_spec@1` specs spanning all five `invariant_class` values, `5` valid `guardrail_cert@1` certificates covering all four verdicts (including both measured-Jacobian and unmeasured-Jacobian `mlip_path_work_conservatism` forms), and `1` reused Module 1 `parameter_interval@1` (`Ea_over_R`).
- **Negative Rejection Suite (`45 / 45` deterministically rejected)**: Enforces strict `additionalProperties: false`, reduced canonical `{"num", "den"}` rationals (rejecting unreduced pairs, zero denominators, and negative squared tolerances), `invariant_class` × `repair_policy` × `epistemic_mode` × anchor × tolerance nullability rules (including `curl_ratio_sq_tolerance <= 1` and `residual_sq_tolerance == quadrature_tolerance^2`), verdict × `witness_kind` × residual/displacement consistency across all four verdicts, `lean_status == "verified"` requiring non-null `lean_theorem_name`, `jacobian_measured` vs. curl-witness consistency (rejecting missing flags, curl fields on unmeasured trajectories, and vacuous zero-denominator measured norms), `synthetic_closing_leg == 1` prohibition on `real_ab_initio_md` provenance, `spec_id` uniqueness and foreign-key integrity, and Module 0 rational-string format enforcement (`m0.object`, `m0.denominator`).

---

## 2. Case 3A: Reaction Stoichiometry, Charge & Barrier–Enthalpy Guardrail

Source dataset: Grambow, Pattanaik & Green (2020) `wb97xd3.csv` (`CC-BY-4.0`, `11,961` full rows; `200`-reaction deterministic tracked slice, `42,114` bytes; [../data/manifest_3a_grambow.json](../data/manifest_3a_grambow.json)).

### 2.1 Raw DFT Slice Audit & Controlled Stoichiometric Hallucination Suite

- **Raw DFT Slice (`provenance_tier = "real_dft_benchmark"`, `200` reactions)**: `194 / 200` pass exact element and formal-charge conservation (`E nu = 0`), while **`6 / 200`** real formal-charge imbalances present in the full `11,961`-row CSV (`idx = 412, 1756, 2659, 4005, 4615, 7763`, each reactant charge `0`, product charge `+1`, residual `+1`) are preserved and hard-rejected (`rejected_hard_invariant`). All `200` rows satisfy `ea - reverse = dh` (with reverse barriers derived as `ea - dh`), and `0` rows have negative / ZPE-submerged barriers (`min ea = 10.727258 kcal/mol`, `min reverse = 0.022747 kcal/mol`).
- **Controlled Hallucination Corpus (`provenance_tier = "synthetic_perturbation_over_real_data"`, `776` cases)**: Injecting four deterministic error classes (`atom_drop`, `heteroatom_swap`, `charge_shift`, `unbalanceable`) onto the `194` balanced slice reactions yields **`776 / 776` (`100%`)** hard rejections with concrete integer row witnesses and **`0`** fabricated projections.

### 2.2 Independent Barrier/Enthalpy Perturbation & 4-Region KKT Cone Projection

Evaluating `197` perturbed barrier–enthalpy triples (`194` independent perturbations with signed noise in `2–6 kcal/mol` using `seed = 3`, plus `3` targeted boundary constructions) under both `affine_only` and `nonnegative_cone` modes eliminates 100% of energetic residuals to exact `0/1`:

| Projection Mode | Repaired Count | Total Raw Residual Sq (`(kcal/mol)^2`) | Total Projected Residual Sq | Total Projection Displacement Sq (`(kcal/mol)^2`) |
| :--- | :---: | :---: | :---: | :---: |
| `affine_only` | `197 / 197` | `529547/50` (`10,590.940`) | **`0/1`** | `529547/150` (`3,530.313`) |
| `nonnegative_cone` | `197 / 197` | `11035859/1000` (`11,035.859`) | **`0/1`** | `59300399/15000` (`3,953.360`) |

Active-set coverage across all four KKT regions demonstrates why exact cone projection is strictly required over naive post-affine clipping:

| KKT Region | Count | Naive Clip Failures | Representative Example (`idx`, variant) | Raw Input `(x_hat, y_hat, z_hat)` (`kcal/mol`) | Exact KKT Projection `(x*, y*, z*)` | Exact Duals `(mu_x, mu_y)` | Naive Clip Residual `x_clip - y_clip - z_clip` |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- | :---: |
| **Region 1 (Interior)** | `171` | `0 / 171` | `0`, `independent` | `(1074/25, 1851/100, 637/20)` (`42.96, 18.51, 31.85`) | `(3407/75, 4813/300, 1763/60)` (`45.43, 16.04, 29.38`) | `(0, 0)` | `0/1` (`0.00`) |
| **Region 2 (`x* = 0` face)** | `1` | **`1 / 1`** | `5134`, `reverse_direction` | `(-249/50, 3357/50, -1728/25)` (`-4.98, 67.14, -69.12`) | `(0, 6813/100, -6813/100)` (`0.00, 68.13, -68.13`) | `(597/100, 0)` | `199/50` (`+3.98`) |
| **Region 3 (`y* = 0` face)** | `24` | **`24 / 24`** | `5134`, `low_reverse` | `(3357/50, -249/50, 1728/25)` (`67.14, -4.98, 69.12`) | `(6813/100, 0, 6813/100)` (`68.13, 0.00, 68.13`) | `(0, 597/100)` | `-199/50` (`-3.98`) |
| **Region 4 (Vertex)** | `1` | **`1 / 1`** | `1689`, `scaled_tenth` | `(-351/100, -403/100, 38/25)` (`-3.51, -4.03, 1.52`) | `(0, 0, 0)` (`0.00, 0.00, 0.00`) | `(199/100, 111/20)` | `-89/75` (`-1.19`) |

Across all `26` non-interior cases (`1` Region 2 + `24` Region 3 + `1` Region 4), naive post-affine clipping breaks $E_a^+ - E_a^- = \Delta_r H$ on `26 / 26` (`100%`) instances, whereas the closed-form 4-region KKT projection preserves exact `0/1` feasibility and global Euclidean optimality (all four regions kernel-verified in `GeneratedGuardCertA.lean`).

---

## 3. Case 3B: Wegscheider Detailed-Balance & Hess Cycle Closure Guardrail

Source dataset: Curated closed reversible $\text{H}_2/\text{O}_2$ subnetwork from `RMG-database` (`MIT`, commit `2cb99fa455b0cd65663bb85e84ecde81b38bf1bd`, `8` species, `18` reactions, `21,309`-byte tracked slice; [../data/manifest_3b_rmg.json](../data/manifest_3b_rmg.json)).

### 3.1 Exact Cycle Basis, Open-System Kernel & Baseline Quantization Audit

- **Network Algebra (`real_curated_mechanism`)**: Exact rational RREF verifies `rank(S) = 6`, `nullity(S) = rank(C) = 12`, `ES = 0`, and `SC = 0` over $\mathbb{Z}$ (kernel-checked in `CertB.integer_kernel`), guaranteeing constructive rational species-potential recovery $S^\top \mu^* = x^*$ for every cycle-closed vector $x^*$. Augmenting $S$ with two synthetic reservoir exchanges (`H2_res -> H2`, `H -> H_res`) produces a `10 x 20` `openFullMatrix` (`rank = 8`, `nullity = 12`) that rejects an internal-only pseudo-cycle with zero internal residual and reservoir residual `[-1, 2]` (fault `3B-i`).
- **NASA7 Quantization Baseline (`298.15 K` and `1000 K`)**: Species-first evaluation (`S^T g` after `1e-9` rounding) achieves exact `0` cycle residual (`max_abs_species_first_cycle_residual_nano = 0`); independently rounded reaction values show quantization residuals of at most `2e-9` (`298.15 K`) and `1e-9` (`1000 K`), while binary64 floating-point cycle residuals reach `2.13e-14 kJ/mol` (`298.15 K`) and `5.68e-14 kJ/mol` (`1000 K`). All `18` upstream kinetic entries are forward-only (`independent_reverse_arrhenius_count = 0`), so baseline $\omega_r = -\Delta_r G^\circ/(RT)$ is strictly definitional.

### 3.2 Unweighted $L_2$ vs. Inverse-Variance Weighted Projection (`1000 K`)

Independent synthetic ML prediction noise (`provenance_tier = "synthetic_perturbation_over_real_data"`, with `4x` larger uncertainty $\sigma_r$ on reactions involving `HO2` or `H2O2`) is applied to both `hess` ($\Delta_r G^\circ$ in `kJ/mol`, `seed = 3101`, $\sigma_r \in \{1, 4\}$) and `wegscheider` (dimensionless $\omega_r$, `seed = 3102`, $\sigma_r \in \{1/8, 1/2\}$):

| Target Quantity | Projection Mode | Raw Cycle Residual Sq | Projected Residual Sq & `S^T mu* = x*` Residual Sq | Total Unweighted `l2_sq` | Total Weighted `inverse_variance_sq` | High-Confidence Subset `l2_sq` | High-Sigma (`HO2`/`H2O2`) `l2_sq` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Hess (`kJ/mol`)** | `unweighted_l2` | `239.107985` (`11955399241/50000000`) | **`0/1` / `0/1`** | `98.740414` | `11.116126` | `5.274507` | `93.465907` |
| **Hess (`kJ/mol`)** | `weighted_inverse_variance` | `239.107985` | **`0/1` / `0/1`** | `104.305264` (`+5.6%`) | **`7.626843` (`-31.4%`)** | **`1.181615` (`-77.6%`)** | `103.123649` |
| **Wegscheider (dimless)** | `unweighted_l2` | `26.099021` (`1304951063/50000000`) | **`0/1` / `0/1`** | `3.247484` | `27.874122` | `0.248070` | `2.999414` |
| **Wegscheider (dimless)** | `weighted_inverse_variance` | `26.099021` | **`0/1` / `0/1`** | `3.519311` (`+8.4%`) | **`15.324385` (`-45.0%`)** | **`0.020786` (`-91.6%`)** | `3.498526` |

Inverse-variance weighting shifts corrective adjustments away from well-constrained reactions onto high-uncertainty (`HO2`/`H2O2`) reactions, reducing squared distortion on high-confidence reactions by **`77.6%`** (Hess) and **`91.6%`** (Wegscheider) and reducing total inverse-variance cost by **`31.4%`** and **`45.0%`** respectively, at the cost of a modest **`5.6%–8.4%`** increase in unweighted $L_2$ norm. All four projections and their constructive species potentials $\mu^*$ are kernel-verified in `GeneratedGuardCertB.lean`.

---

## 4. Case 3C: MLIP Rigid-Body Momentum & Non-Conservatism Path-Work Guardrail

Source dataset: rMD17 `uracil` (`CC0-1.0`, `PBE/def2-SVP`, `12` atoms, `30` contiguous `old_indices` frames `110453..110482`, `20,909`-byte tracked slice; [../data/manifest_3c_rmd17.json](../data/manifest_3c_rmd17.json)).

### 4.1 Raw PBE/def2-SVP Baseline & Class IV-A Rigid-Body Projection

- **Raw DFT Audit (`real_ab_initio_md` on frames & open segment; `synthetic_perturbation_over_real_data` on closed loop)**: All `30 / 30` frames satisfy `RegularAt` (minimum interatomic distance `0.980080 A`) and strict non-collinearity ($\min \det I_{\text{geom}} \approx 28,815.137\ \text{A}^6$). Quantized raw net force squared spans `[1e-12, 1.9e-11] (kcal/(mol A))^2` and centroid-referenced net torque squared spans `[2.310e-7, 1.134e-4] (kcal/mol)^2`, passing `residual_sq_tolerance = 1/1000` on `30 / 30` frames. Open-segment trapezoidal work (`5.934472 kcal/mol`) matches $-\Delta E$ (`+5.917985 kcal/mol`) within `0.016487 kcal/mol` (`<= 1/10`), while the closed loop incorporating one synthetic linear closing leg (`-5.021337 kcal/mol`, `synthetic_closing_leg = 1`) has residual `0.913135 kcal/mol` (`<= 1`). Both raw path certificates set `jacobian_measured = 0` and omit curl witnesses because rMD17 provides no DFT Hessian.
- **Rigid-Body Drift Projection (`synthetic_perturbation_over_real_data`)**: Adding drift `[1, -2, 3]` to atom `0` across all `30` frames produces raw squared residuals around `44.38` (e.g., frame `110453`: `44.382016`), all `30 / 30` of which are repaired (`repaired_certified`) to exact **`0/1`** net force and exact **`0/1`** net torque verified across three distinct origins (`[0, 0, 0]`, `[1, -2, 3]`, `[-5, 7, 11]`), with KKT optimality kernel-verified on frame `110468` (`CertC.projectionOptimal`). Edge-case tests additionally verify exact `0/1` repair on a rank-2 collinear 3-atom configuration (`raw_residual_sq ≈ 9,044.989` -> `0/1`, displacement `≈ 3,856.570`) and strict `rejected_hard_invariant` on a rank-0 coincident-atom configuration (`raw_residual_sq ≈ 3,995.548`, no fabricated projection).

### 4.2 Class IV-B Non-Conservatism Filter on Equivariant Curl-Nonzero Overlay

Forming $\mathbf{F}_{\text{test}} = \Pi_{\text{rb}}(\mathbf{F}_{\text{ref}}) + \gamma(v\nabla u - u\nabla v)$ on uracil bond pairs `(4, 5)` and `(5, 7)` with $\gamma = -10$ creates a strictly $O(3)$-equivariant non-conservative field that satisfies Class IV-A identically at every frame yet is cleanly caught by Class IV-B:

| Evaluation Metric | Raw DFT (`real_ab_initio_md`) | Composite Non-Conservative Overlay (`gamma = -10`) | Declared Tolerance | Verdict |
| :--- | :---: | :---: | :---: | :---: |
| Class IV-A Per-Frame Net Force & Torque | `30 / 30` `pass` (`<= 1/1000`) | **`30 / 30` `pass` (exact `0/1`)** | `0/1` (composite) | Momentum projection cannot detect curl |
| Open-Segment Work Residual `\|W_trap + dE\|` (`kcal/mol`) | `0.016487` | **`2.314362`** | `1/10` (`0.10`) | **`rejected_non_conservative`** (`CertC.openRejected`) |
| Closed-Loop Work `\|W_loop\|` (`kcal/mol`) | `0.913135` | **`1.530175`** | `1/1` (`1.00`) | **`rejected_non_conservative`** (`CertC.loopRejected`) |
| Analytical Overlay Curl Ratio $\lambda^2 = \|\mathbf{J}_{\text{anti}}\|_F^2 / \|\mathbf{J}\|_F^2$ | N/A (no DFT Hessian) | **`0.599463`–`0.629619`** (peak frame `110468`) | `1/100` (`0.01`) | **`rejected_non_conservative`** (`CertC.curlRejected`) |
| Off-Diagonal Jacobian Witness `(J_{12,21}, J_{21,12})` | N/A | **`(-0.28923905179, +0.28923905179)`** | `J_{ab} = J_{ba}` | **`rejected_non_conservative`** (`CertC.jacobianRejected`) |

---

## 5. Complete AC4 Fault-Injection Summary (`9 / 9` Rejected)

All nine adversarial fault injections recorded in [m3_fault_injection.json](m3_fault_injection.json) were deterministically rejected:

| Fault ID | Case | Adversarial Fault Scenario | Concrete Witness / Tampering Detail | Outcome |
| :--- | :---: | :--- | :--- | :---: |
| **`3A-i`** | 3A | Stoichiometric atom-drop & charge-shift hallucinations | Row `1` (`H`, residual `-1`) and Row `4` (`charge`, residual `+1`) on `idx = 0` (`rejected_hard_invariant`) | **Rejected** |
| **`3A-ii`** | 3A | Naive post-affine clipping on Region-2 cone boundary | Clipped `(0, 3307/50, -1753/25)` on `idx = 5134` leaves affine residual `199/50` (`sq = 39601/2500`) | **Rejected** |
| **`3A-iii`** | 3A | Tampered KKT multiplier in `GeneratedGuardCertA.lean` | `mu_x` mutated `199/100 -> 299/100` in `CertA.coneRegion4`; `lake env lean` returned **`exit 1`** | **Rejected** |
| **`3B-i`** | 3B | Open-system internal-only pseudo-cycle | `10 x 20` `openFullMatrix` (`H2_res`, `H_res`): internal residual `0`, full residual `[0..0, -1, 2]` | **Rejected** |
| **`3B-ii`** | 3B | Perturbed Hess & Wegscheider prediction vectors | Cycle `0` witness `[0, 1, -1, 1, 0..0]`: Hess residual `3589/5000`, Wegscheider residual `1423/10000` | **Rejected** |
| **`3B-iii`** | 3B | Tampered Lagrange multiplier in `GeneratedGuardCertB.lean` | `wegscheiderWeightedLambda[0] += 1` in `CertB.wegscheiderWeighted_optimal`; **`exit 1`** | **Rejected** |
| **`3C-i`** | 3C | Coincident atoms (`RegularAt` fail) & raw drifted frame | Coincident hard-rejected (`rejected_hard_invariant`); drifted `110453` (`raw_residual_sq ≈ 44.38`) fails `pass`, repairs strictly via `repaired_certified` (`0/1`) | **Rejected** |
| **`3C-ii`** | 3C | Equivariant zero-force/torque non-conservative overlay | Passes Class IV-A on `30/30` frames, rejected by Class IV-B (`work_ok = false`, `curl_ok = false`, null projection fields) | **Rejected** |
| **`3C-iii`** | 3C | Tampered translational multiplier in `GeneratedGuardCertC.lean` | `aStar[0] += 1` in `CertC.stationarity`; `lake env lean` returned **`exit 1`** | **Rejected** |

---

## 6. Lean 4 `v4.36.0` Coverage, Axiom Audit & CPU Timings

| Lean Target / Stage | Public Theorems | Verified Certs Mapped | Axioms / Forbidden Tokens | Measured CPU Time |
| :--- | :---: | :---: | :--- | :---: |
| `GuardrailFoundations` | `29` | Reusable library | `[propext, Classical.choice, Quot.sound]`; `0` forbidden | `9.447 s` (standalone) |
| `GeneratedGuardCertA` | `11` | `11 / 1,570` (`1,559` `not_run`) | `[propext, Classical.choice, Quot.sound]`; `0` forbidden | `127.744 s` (full Case 3A) |
| `GeneratedGuardCertB` | `12` | `6 / 10` (`4` `not_run`) | `[propext, Classical.choice, Quot.sound]`; `0` forbidden | `119.455 s` (full Case 3B) |
| `GeneratedGuardCertC` | `12` | `3 / 96` (`93` `not_run`) | `[propext, Classical.choice, Quot.sound]`; `0` forbidden | `138.556 s` (full Case 3C) |
| Full `lake build` (all 4 targets, cached) | `64` | `20 / 1,676` (`1,656` `not_run`) | `exit 0` | `8.098 s` |
| `#print axioms` audit (`64` theorems) | `64` | `20 / 20` verified certs checked | `64/64` standard axioms; `0` `sorry`/`axiom`/`native_decide` | `50.311 s` |

---

## 7. Takeaways for Downstream Module 4 and Module 5 Integration

1. **Composable Sidecar Contracts (`guardrail_spec@1`, `guardrail_cert@1`)**: Because Module 3 never mutates the six M0 `@1` schemas and attaches guardrails externally via `mechanism_ref_id`, `graph_sha256`, and `molecule_id`, Module 4 (*Protocol-as-Proof* SOP compiler) can directly reuse Class I exact integer conservation (`stoichiometry_charge`) and `rejected_hard_invariant` witnesses to screen reagent-addition steps, mass balance, and incompatible species transformations without introducing a new rational contract encoding.
2. **Uncertainty-Aware Projection vs. Hard Rejection Discipline**: Case 3B demonstrates that inverse-variance weighted projection preserves high-confidence thermochemical anchors (`77.6%–91.6%` lower squared distortion) while certifying exact cycle closure and constructive species potentials, whereas Cases 3A and 3C demonstrate that discrete stoichiometry errors, singular `RegularAt` geometries, and non-conservative vector fields must remain hard-reject filters rather than silently repaired outputs.
3. **Runtime Residual Monitoring Bridge for Module 5**: Module 3's exact rational residual definitions (`raw_residual_sq`, calibrated `quadrature_tolerance`, and explicit `filter_only` vs. `certified_projection` policy tags) align directly with Module 5 (*Online Safety Filters & Residual Monitoring*), where runtime sensor-residual monitors must distinguish repairable projection corrections from unrepairable model-discrepancy or integrability drift outside certified operating envelopes.
