# Module 2: Contrapositive Mechanism Falsification & Discriminative Optimal Experimental Design (OED)

Module 2 (`modules/m2_falsification_oed/`) extends [Module 1](../m1_uncertainty/README.md)'s exact rational uncertainty and discrepancy bridge (`CertFoundations.lean`) from single-model enclosure into **competing-mechanism falsification**, **multi-observable non-identifiability breaking**, and **cost-weighted discriminative optimal experimental design (OED)**. It maintains FormalChemLab's two-tier verification architecture (**compute outside in Python with exact `fractions.Fraction` intervals, verify inside the Lean 4 `v4.36.0` kernel**) without mutating any sibling repository or altering the six normative `@1` JSON schemas specified in [docs/m0_baseline.md](../../docs/m0_baseline.md) Section 4.2.

---

## Architecture & Key Artifacts

- **Tier 1 (Exact Rational Discrimination & OED Engine — `src/`)**:
  - [m1_bridge.py](src/m1_bridge.py): Reuses Module 1's exact rational interval and transcendental primitives (`intervals.py`, `transcendentals.py`, `contracts.py`).
  - [subdivision.py](src/subdivision.py): Adaptive branch-and-bound parameter-box subdivision with exact finite-partition cover checks (`verify_box_cover`, `subdivide_enclosure`) to mitigate dependency wrapping in rational catalytic rate laws.
  - [rat_sqrt.py](src/rat_sqrt.py): Exact rational square-root upper bounds (`sqrt_interval`, `sqrt_upper`) and Maurer–Pontil fixed-$n$ Empirical Bernstein half-width computation (`empirical_bernstein_halfwidth`).
  - [oed_engine.py](src/oed_engine.py): Exact pairwise rational interval gaps (`interval_gap`), normative OED criteria (`set_disjointness`, `max_interval_separation`, `cost_weighted_separation`), and classical statistical diagnostic comparators (Hunter–Reiner 1965, Box–Hill 1967, Buzzi-Ferraris–Forzatti 1983).
  - [contracts_m2.py](src/contracts_m2.py) & `schemas/`: Verbatim Draft 2020-12 JSON Schema and cross-field validators for `mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, and `discrimination_result@1`.
  - [case_2a_odhe.py](src/case_2a_odhe.py), [case_2b_electrochem.py](src/case_2b_electrochem.py), [case_2c_bff83.py](src/case_2c_bff83.py): End-to-end pipelines for Cases 2A, 2B, and 2C emitting validated contract bundles, audit JSONs, fault-injection checks, and standalone Lean 4 certificates.
- **Tier 2 (Lean 4 `v4.36.0` Kernel Checker — `lean/`)**:
  - [DiscriminationFoundations.lean](lean/DiscriminationFoundations.lean): Reusable, fully proved foundations (`intervalGap`, `guaranteed_single_experiment_falsification`, `guaranteed_bracket_falsification`, `subbox_cover_enclosure`, `interval_hull_pair_mem`, `rat_sqrt_upper_sound`, `empirical_bernstein_upper_sound`, `family_falsify_of_strict_upper_bound`, `family_falsify_of_strict_lower_bound`, `family_falsify_of_range_disjoint`, `multi_observable_separates_pair`, `pos_div_enclosure`).
  - [GeneratedDiscCertA.lean](lean/GeneratedDiscCertA.lean), [GeneratedDiscCertB.lean](lean/GeneratedDiscCertB.lean), [GeneratedDiscCertC.lean](lean/GeneratedDiscCertC.lean): Generated standalone Lean 4 `v4.36.0` certificates checked with zero custom axioms, zero `sorry`, and zero `native_decide`.
- **Audit Reports & Fidelity Review**:
  - [reports/case_2a_report.md](reports/case_2a_report.md) — Case 2A: ODHE catalysis over MoVTeNb mixed metal oxides (primary wet-lab, honest negative separation)
  - [reports/case_2b_report.md](reports/case_2b_report.md) — Case 2B: Dual-track electrochemistry (60 °C PEMWE polarization & NiFe LDH multi-observable OER)
  - [reports/case_2c_report.md](reports/case_2c_report.md) — Case 2C: Buzzi-Ferraris–Forzatti (1983) sequential OED comparator (`simulated_benchmark`)
  - [reports/m2_oed_comparison.md](reports/m2_oed_comparison.md) — Cross-case OED master comparison (AC4)
  - [FIDELITY_REVIEW.md](FIDELITY_REVIEW.md) — Physical-to-mathematical transcription, `#print axioms`, trust-boundary, and honest negative-finding audit

---

## Reproduction Commands

All commands below are executed from `modules/m2_falsification_oed/` unless noted otherwise.

### 1. Environment Setup

```bash
uv sync
```

### 2. Full End-to-End Reproduction (All 3 Cases + Consolidated Reports + Lean 4 Build)

```bash
uv run python scripts/reproduce.py
```

This runs Cases 2A, 2B, and 2C via [scripts/reproduce.py](scripts/reproduce.py), consolidates `reports/m2_fault_injection.json`, `reports/m2_lean_axioms_audit.txt`, and `reports/m2_summary.json`, and builds all four Lean 4 targets. Pass `--skip-lean` to skip the final `lake build` check:

```bash
uv run python scripts/reproduce.py --skip-lean
```

*(Note: `scripts/reproduce.py` deterministically regenerates all machine JSON audits, `m2_fault_injection.json`, `m2_lean_axioms_audit.txt`, and `m2_summary.json`; the companion Markdown tables under `reports/*.md` are transcribed and audited against those JSON outputs.)*

### 3. Per-Case Execution

```bash
uv run python -m src.case_2a_odhe
uv run python -m src.case_2b_electrochem
uv run python -m src.case_2c_bff83
```

### 4. Standalone Lean 4 `v4.36.0` Kernel Build

From `modules/m2_falsification_oed/lean/`:

```bash
lake build DiscriminationFoundations GeneratedDiscCertA GeneratedDiscCertB GeneratedDiscCertC
```

---

## Master Summary Table: Cases 2A, 2B, and 2C

| Dimension | Case 2A: ODHE Catalysis (MoVTeNb) | Case 2B: Dual-Track Electrochemistry (PEMWE & NiFe LDH OER) | Case 2C: BFF83 Sequential OED Comparator |
| :--- | :--- | :--- | :--- |
| **Evidence Class & Provenance** | Primary `wet_lab` (`CC-BY-4.0`, `10.5281/zenodo.24381513`, Hinrichsen 2020 `10.17632/dtvyn28tzx.1`). 52 low-conversion / 103 full runs; 10 / 19 approximate replicate groups; **1** exact replicate group (`[87, 96]`). Manifest: [manifest_2a_odhe.json](data/manifest_2a_odhe.json). | Primary `wet_lab` (`CC-BY-4.0`). **2B-1**: Chen (2026, `10.5281/zenodo.23086317`, 60 °C PEMWE, 19 pts + 5 HFR). **2B-2**: Berger et al. (2023, `10.5281/zenodo.8031660`, `10.1002/celc.202300235`, `Figure_4.csv` + `Figure_5.csv` + `Material.csv`). Manifest: [manifest_2b_electrochem.json](data/manifest_2b_electrochem.json). | Explicitly isolated **`simulated_benchmark`** (`MIT`, `10.1016/0009-2509(83)85004-0`, GPdoemd `bff1983.py`, known ground truth `M5`, 6 noise-free initial calibration pts, 54-pt grid). Manifest: [manifest_2c_bff83.json](data/manifest_2c_bff83.json). |
| **Uncertainty & `bound_interpretation`** | Pooled training replicate spread (`replicate_spread`, `expanded_uncertainty`, `k = 2`, $2\epsilon_{\text{obs}} \approx 10.02155\ \text{mmol}/(\text{h}\cdot\text{g}_{\text{cat}})$), contrasted with 95% Empirical Bernstein (`1658.8–3358.6`). | **2B-1**: Assumed `±1 mV` (`standard_uncertainty`, `k = 1`). **2B-2**: `n = 2` replicate spread (`expanded_uncertainty`), contrasted with 95% Empirical Bernstein (clips to full support `[0, 2]` / `[-1, 3]`). | Bounded zero-mean symmetric & skewed noise (`hard_bound`, `coverage_factor = null`, $\epsilon_{\text{obs}} = 1/1000$, $\sigma^2 = 1/2500000$, 10 seeds each = 120 runs). |
| **Key Quantitative Findings** | **Honest negative separation**: `0/15` held-out runs (`T >= 600 K`) separate (`gap_ij = 0`, `0/3` models eliminated); zero silent tightening of $\Theta_i$ or $\delta_i$. Subdivision cuts `M3` bare width by **17.1%** (`5.2286 -> 4.3338`). | **2B-1**: All 6 OED criteria select `2.00 A/cm^2` (`pem60-19`); certified `M1/M3` gap **`15.693 mV`**; disjoint counts `8` (`M1`), `7` (`M2` under `j_lim in [4, 6]`), `0` (`M3`); widening `j_lim` to `[2.01, 6]` drops `M2` eliminations to `0`; BV vs. Tafel $\le 1.1601 \times 10^{-7}\ \text{mV}$. **2B-2**: `NiFeC` $\alpha_{\text{app}} \in [0.7933, 0.8448]$, $\rho_{\text{OH}^-} \in [0.6779, 0.8878]$; reaction-order gap **`0.5`** breaks VT/VH Tafel collision; omitting `0.525 V` in `NiFeB` drops $\alpha$ to `0.9644` (invalidating family-wide `>= 1` refutation). | All 6 methods eliminate `M1–M4` in `10/10` seeds across both regimes with **`0`** false falsifications on `M5`. Symmetric mean rounds/cost: `cost_weighted_separation` **`1.6` / `11.0`**, `set_disjointness`/`max_interval_separation`/HR/BFF `1.8` / `13.0`, Box–Hill `2.1` / `14.356`. Skewed: `set_disjointness`/`max_interval_separation`/HR/BFF **`1.7` / `12.5`**, Box–Hill `2.0` / `14.0`, `cost_weighted_separation` `2.0` / `15.0`. |
| **Validated Contracts** | **77** (`3` mech, `8` param, `15` obs, `45` cert, `3` task, `3` result) | **116** (`6` mech, `16` param, `21` obs, `63` cert, `5` task, `5` result) | **857** (`5` mech, `25` param, `223` obs, `392` cert, `106` task, `106` result) |
| **Fault Injection (`3/3` per Case)** | Overlapping witness (`exit 1`), swapped obs (digest mismatch), tampered `rate.hi` (`exit 1`) — **3/3 rejected** | Overlapping witness (`invalidSplit`, `exit 1`), swapped obs (`pem60-1` vs. `pem60-19`), tampered `M1.hi` (`pemGap`, `exit 1`) — **3/3 rejected** | Overlapping witness (`rejectOverlap`), swapped obs (round 2 vs. round 1), tampered `round1M1Env.lo` (`exit 1`) — **3/3 rejected** |
| **Lean 4 `v4.36.0` Verdict & Axioms** | [GeneratedDiscCertA.lean](lean/GeneratedDiscCertA.lean): `exit 0`, **19** theorem axiom lines ([m2_case_a_axioms.txt](reports/m2_case_a_axioms.txt)), standard axioms only | [GeneratedDiscCertB.lean](lean/GeneratedDiscCertB.lean): `exit 0`, **18** theorem axiom lines ([m2_case_b_axioms.txt](reports/m2_case_b_axioms.txt)), standard axioms only | [GeneratedDiscCertC.lean](lean/GeneratedDiscCertC.lean): `exit 0`, **13** theorem axiom lines for Seed 0 ([m2_case_c_axioms.txt](reports/m2_case_c_axioms.txt)), standard axioms only |
