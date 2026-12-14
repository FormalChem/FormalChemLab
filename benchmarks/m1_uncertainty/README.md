# Module 1: Measurement Uncertainty, Interval Arithmetic, and Model Discrepancy ($\delta$)

Module 1 (`benchmarks/m1_uncertainty/`) grounds real-world experimental data and physical tolerances upward into Layer-3 `ModelAssumptions` via certified exact rational intervals, explicit model discrepancy $\delta \ge 0$, contrapositive falsification theorems, and online residual checks. It follows a decoupled two-tier architecture (**compute outside in Python, verify inside the Lean 4 `v4.36.0` kernel**) without mutating any sibling repository (`FormalChem/FormalChem`, `FormalChem/FormalChemGen`, `FormalControl/FormalControl`).

---

## Architecture & Key Artifacts

- **Tier 1 (Exact Rational Interval Engine — `src/`)**:
  - `intervals.py`, `transcendentals.py`, `gronwall.py`: Exact `fractions.Fraction` interval arithmetic with sound rational `exp` / `ln` enclosures and Gronwall trajectory tubes.
  - `contracts.py`, `schemas/`: Normative JSON Schema validators for `mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, and `model_discrepancy_cert@1` (specified in [docs/m0_baseline.md](../../docs/m0_baseline.md) Section 4.2).
  - `target_a_respecth.py`, `target_b_electrolysis.py`, `target_c_cstr.py`: Reproducible pipelines emitting JSON sidecar bundles, sensitivity sweeps, fault-injection audits, and standalone Lean 4 certificates.
- **Tier 2 (Lean 4 `v4.36.0` Kernel Checker — `lean/`)**:
  - [CertFoundations.lean](../../lean/FormalChemLab/Uncertainty/CertFoundations.lean): Reusable, fully proved rational-interval, linear/log-space discrepancy, contrapositive falsification, transcendental bracket, Arrhenius, Tafel/ohmic polarization, Gronwall, and robust-CBF foundations.
  - [GeneratedCertA.lean](lean/GeneratedCertA.lean), [GeneratedCertB.lean](lean/GeneratedCertB.lean), [GeneratedCertC.lean](lean/GeneratedCertC.lean): Generated standalone rational certificates checked with zero custom axioms, zero `sorry`, and zero `native_decide`.
- **Audit Reports & Fidelity Review**:
  - [reports/target_a_report.md](reports/target_a_report.md) — Target A (ReSpecTh Arrhenius kinetics)
  - [reports/target_b_report.md](reports/target_b_report.md) — Target B (PEM/AEM water electrolysis)
  - [reports/target_c_report.md](reports/target_c_report.md) — Target C (Exothermic CSTR Gronwall + robust CBF)
  - [FIDELITY_REVIEW.md](FIDELITY_REVIEW.md) — Physical-to-mathematical transcription, `#print axioms`, trust-boundary, and honest negative-finding audit

---

## Reproduction Commands

All commands below are run from `benchmarks/m1_uncertainty/` unless noted otherwise.

### 1. Environment Setup

```bash
uv sync
```

### 2. Full End-to-End Reproduction (All 3 Targets + Lean 4 Build)

```bash
uv run python scripts/reproduce.py
```

Pass `--skip-lean` to skip `lake build` and retain per-target kernel checks:

```bash
uv run python scripts/reproduce.py --skip-lean
```

### 3. Per-Target Execution

```bash
uv run python -m src.target_a_respecth
uv run python -m src.target_b_electrolysis
uv run python -m src.target_c_cstr
```

*(Target B runs offline from the tracked raw slices in `data/raw/target_b/`; run `uv run --with openpyxl python -m src.target_b_electrolysis --extract` to re-download and re-extract from the Zenodo archives.)*

### 4. Standalone Lean 4 `v4.36.0` Kernel Build

From `lean/`:

```bash
lake build FormalChemLab.Uncertainty.CertFoundations
for f in ../benchmarks/m1_uncertainty/lean/GeneratedCert*.lean; do lake env lean "$f" || exit 1; done
```

---

## Master Summary Table: Targets A, B, and C

| Dimension | Target A: Gas-Phase Arrhenius Kinetics | Target B: PEM / AEM Water Electrolysis | Target C: Non-Isothermal Exothermic CSTR |
| :--- | :--- | :--- | :--- |
| **Data Provenance** | ReSpecTh v2.1 (`10.5281/zenodo.2632008`, `CC-BY-4.0`), `k10003002.xml` (`10.24388/k10003002`, 9 pts) + Sivaramakrishnan et al. (2010, `10.1021/jp104759d`). `native_uncertainty_columns = 0` (`assumed` $\pm 10\%$ $k$, $\pm 10\ \text{K}$); native XML parser audited on `x10003006.xml` & `x60010002.xml`. | Chen (2026, `10.5281/zenodo.23086317`, `CC-BY-4.0`, 10-cell `LCWE_25_10` PEMWE, 40/50/60 °C, 19 pol + 5 EIS pts/T, `std_column = false`, `assumed` $\pm 1\ \text{mV}$) + Hou et al. (2025, `10.1126/science.adw7100`, `10.5281/zenodo.14868077`, `CC-BY-4.0`, 3-replicate 20-h AEM `bot_eot_drift`). | Henson & Seborg (1997, ISBN `978-0-13-625179-8`), Uppal–Ray–Poore (1974, `10.1016/0009-2509(74)80089-8`), Garcia-Hernandez et al. (2019, `10.1016/j.tca.2019.178409`). Explicitly labeled `simulated_benchmark` (`none (local simulation)`, `Apache-2.0`); no wet-lab trajectories. |
| **`delta_semantics` / `delta_space`** | `observable_residual` / `log` | `observable_residual` / `linear` | `vector_field_bound` / `linear` |
| **Key Quantitative Results** | Tight box: `8/9` at $\delta_{\ln}=0$ (misses `1287 K`), $\delta_{\ln}^* = 173420181/1250000000 \approx 0.138736$ for `9/9`. Literature box: `9/9` at $\delta_{\ln}^* = 0$, but baseline width (`4.73e+12` mean) is nearly $2\times$ tight+$\delta_{\ln}^*$ (`2.38e+12` mean). | `8/19` at $\delta=0$ for 40/50/60 °C; $\delta^* = 21.0113\ \text{mV}$ (40 °C), `25.8176 mV` (50 °C), `30.6567 mV` (60 °C). AEM 20-h `bot_eot_drift` mean `70.3325 mV` (`32.92–102.60 mV`, ratio `2.2942` vs. 60 °C $\delta^*$; cross-system caveat). | Global box `[0.25, 0.90] x [320, 365]` **REJECTED** (`passes = false`, slack `-87.84 K/min`, hot-corner residual `-9.98 K/min < 0`). Local subdomain `[0.48, 0.51] x [353, 357]` (`1/20` scale) **VERIFIED** ($\delta = 1.2718\ \text{K/min}$, $d_X = 0.5973\ \text{K}$, slack `+3.7297 K/min`, held margin `+1.5623 K/min`, $\delta_{\max} \approx 14.1207\ \text{K/min}$, 256 RK4 corner trajectories inside tube & $< 365\ \text{K}$). |
| **Fault Injection (3 / 3 Cases)** | `translatedFault` (+2500 K $E_a/R$) & `tightenedFault` ($\delta_{\ln}^*/2$): `inconsistent_at_coverage` + Lean refutations; `tampered_endpoint` (`-1` on `envelope_H`): Python rejected + Lean `exit_code = 1`. | `translation` (+0.2 V $E_{\text{rev}}$): `inconsistent_at_coverage` + Lean `refuteTranslation`; `tightened_delta` ($\delta^*/2$): `inconsistent_at_coverage` (Python); `tampered_endpoint` (`-1 mV` on `envelope_H19`): Lean `exit_code = 1` (line `1146`). | `translated_box` (-500 K $E_a/R$, mismatch `459.55 > 66.57`): rejected; `inflated_delta` (`14.1208 K/min`, slack `-2.91e-5`): rejected; `tampered_lean` (`tubeRadius` +1.0): Python rejected + Lean `exit_code = 1` (`localBudget`, line `138`). |
| **Lean 4 `v4.36.0` Verdict & Scope** | `exit_code = 0`; **6 theorems** verified at `1287 K` (`4` of `146` certs Lean-verified; `142` Python-only); standard axioms only. | `exit_code = 0`; **20 theorems** verified at `60 °C` (`19` points + `refuteTranslation`); `40 °C` and `50 °C` explicitly `not_run`; standard axioms only. | `exit_code = 0`; **10 theorems** verified (reference, hot-corner counterexample, global rejection, local Gronwall/CBF/held residual/temperature envelopes); standard axioms only. |
