# FormalChemLab v2.0 Lean 4 Build Spike Report (`PR-V2-1`)

- **PR / Branch**: `PR-V2-1` (`feat/v2-pr1-lean-bridge`)
- **License**: Apache-2.0
- **Governing Plan & Policy**: [v2_refactor_architecture_plan.md](./v2_refactor_architecture_plan.md) (§2.3, §5.1 `PR-V2-1`, §5.2 `R1`), [GOVERNANCE.md](../GOVERNANCE.md)
- **Lean Manifest & Lockfile**: [lean/lakefile.toml](../lean/lakefile.toml), [lean/lake-manifest.json](../lean/lake-manifest.json)

---

## 1. Executive Verdict (`R1` Decision Gate)

**Verdict: PASS — Retain Co-Hosted Dual Targets (`FormalChemLab` + `FormalChemLabControl`) in [lean/lakefile.toml](../lean/lakefile.toml).**

Co-hosting `FormalChemLab` (default chemistry library) and `FormalChemLabControl` (optional layered control library) inside the unified `lean/` package clears every `R1` budget threshold in [v2_refactor_architecture_plan.md](./v2_refactor_architecture_plan.md) §5.2 by wide margins on an 8 GiB CPU workstation. The fallback isolation path (`lean/control_bridge/`) is **not** triggered.

| `R1` Gate Metric | Plan Threshold (§5.2) | Measured Worst-Case (Both Targets) | Margin / Verdict |
| :--- | :---: | :---: | :---: |
| First build wall time *(Mathlib cache + `chemlib` oleans present)* | `<= 900 s` (`15 min`) | `167.26 s` (`FormalChemLabControl`) | **PASS** (`5.4x` headroom) |
| Incremental rebuild wall time *(consecutive runs)* | `<= 20 s` | `6.58 s` (run 1) / `2.98 s` (run 2) | **PASS** (`3.0x`–`6.7x` headroom) |
| Peak RSS *(fallback triggered at `>= 8 GB`)* | `< 8,000 MB` (`< 8 GB`) | `2,218.26 MB` (`2,218,262,528 B`) | **PASS** (`3.6x` headroom) |
| Compiler warnings (`mathlibStandardSet`, `warningAsError`) | `0` warnings | `0` warnings (both targets) | **PASS** |
| Axiom & escape audit (`112 / 112` public theorems) | Standard axioms only, `0` escapes | `112 / 112` standard only, `0` escapes | **PASS** |

---

## 2. Test Environment & Empirical Build Measurements

All timings and peak RSS figures were collected on an **arm64 macOS workstation (8 GiB RAM)** running **Lean `v4.36.0`** ([lean/lean-toolchain](../lean/lean-toolchain)) and **Lake `5.0.0`** with `LEAN_NUM_THREADS=2`, measured via `/usr/bin/time -l`. Memory values below are reported in decimal MB (`1 MB = 1,000,000 B`) alongside raw byte counts from `maximum resident set size`.

| Run | Target / Command | Jobs | Wall Time (`real`) | User / Sys | Peak RSS (Decimal MB) | Peak RSS (Bytes) | Exit |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Default first build *(clean pkg build dir)* | `lake build` (`FormalChemLab`) | `7,713` | `111.56 s` | `29.18 s / 25.45 s` | `2,056.63 MB` | `2,056,634,368` | `0` |
| Default incremental 1 | `lake build` | `7,713` | `6.58 s` | `1.28 s / 2.37 s` | `744.26 MB` | `744,259,584` | `0` |
| Default incremental 2 | `lake build` | `7,713` | `1.96 s` | `1.21 s / 1.73 s` | `748.40 MB` | `748,404,736` | `0` |
| Control first build *(incl. 12 `ControlPaperLib` modules)* | `lake build FormalChemLabControl` | `7,744` | `167.26 s` | `32.25 s / 37.72 s` | `2,218.26 MB` | `2,218,262,528` | `0` |
| Control incremental 1 | `lake build FormalChemLabControl` | `7,744` | `6.57 s` | `1.33 s / 2.45 s` | `722.40 MB` | `722,403,328` | `0` |
| Control incremental 2 | `lake build FormalChemLabControl` | `7,744` | `2.98 s` | `1.23 s / 1.82 s` | `743.41 MB` | `743,407,616` | `0` |
| Builtin lint (default target) | `lake lint` | — | `81.71 s` | `3.45 s / 12.28 s` | `1,766.87 MB` | `1,766,866,944` | `0` |
| Builtin lint (explicit 11 modules) | `lake lint <all 11 modules>` | — | `184.22 s` | `20.16 s / 36.89 s` | `1,931.95 MB` | `1,931,952,128` | `0` |

**Per-module first-build highlights**:
- `FormalChemLab`: foundations compiled in `1.7 s`–`10 s` each (`RatInterval` `2.4 s`, `CertFoundations` `4.2 s`, `GuardrailFoundations` `2.2 s`, `DiscriminationFoundations` `1.7 s`, `ProtocolFoundations` `3.1 s`, `SafetyFilterFoundations` `10 s`); bridge modules took `45 s` each (`ChemlibElectrochemBridge`, `ChemlibKineticsThermoBridge`), and root `FormalChemLab` took `38 s`.
- `FormalChemLabControl`: compiled `12` upstream `ControlPaperLib` modules (`8.3 s`–`21 s` each) plus `FormalControlBridge` (`38 s`) and root `FormalChemLabControl` (`38 s`).

**Build-history disclosure**: An earlier timed default-target attempt failed at `67.98 s` (`2,120.01 MB` peak RSS) on `ChemlibKineticsThermoBridge.lean:55:28` with `Unknown constant 'Int.ofNat_pos.mpr'`, followed by an intermediate timed failure at `43.49 s` (`1,912.88 MB` peak RSS) on `ChemlibKineticsThermoBridge.lean:55:31` (`exact_mod_cast` typing `(0 : ℕ) < k j` vs. `(0 : ℤ)`). After the final cast fix, the package build directory was cleared, and the clean first build (`111.56 s`) and subsequent incremental runs were re-timed from scratch.

---

## 3. Upstream Dependency Manifest & Diamond-Freedom Verification

Running `lake update` resolved all `11` packages in [lean/lake-manifest.json](../lean/lake-manifest.json) with **zero diamond conflict** across `FormalChemLab`, `chemlib@v0.5.0`, and `FormalControl`: all three resolve `mathlib` identically to `v4.36.0` commit `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`. Mathlib oleans were unpacked directly from the upstream cache (`Using cache from origin: (some leanprover-community/mathlib4)`, `No files to download`, `Already decompressed 9117 file(s)`) rather than compiled from source.

| Package | Role | Input Rev | Pinned Commit SHA (`lean/lake-manifest.json`) |
| :--- | :---: | :--- | :--- |
| **`mathlib`** | Direct | `v4.36.0` | `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` |
| **`chemlib`** | Direct (`v0.5.0`) | `bfd1d9fcc46d67267227fca396dc75a4eaf81e15` | `bfd1d9fcc46d67267227fca396dc75a4eaf81e15` |
| **`FormalControl`** | Direct (spike-gated) | `31578b895c2adef39962ae1d083af10fedde10d7` | `31578b895c2adef39962ae1d083af10fedde10d7` |
| `batteries` | Inherited | `main` | `b4b25a3886a16daacaf6615c2eea7170a6e8f458` |
| `Qq` | Inherited | `master` | `ff055a2fcc835935e0ae607339b455a5f5896b4b` |
| `aesop` | Inherited | `master` | `66ff77cf0c4c898799e4b94d14db55f7a02d0c5a` |
| `proofwidgets` | Inherited | `main` | `2f0f3520daeac2d9310ff25b7a877a0e5cdaa203` |
| `importGraph` | Inherited | `main` | `8370c640afcd1cc3fb1cb9bf1560cc66eafee5e0` |
| `LeanSearchClient` | Inherited | `main` | `4fb58e749ef3fc0395fe274f6cab70c2ea85f1c9` |
| `plausible` | Inherited | `main` | `054b228ce0ac61d767c6e71ba73a24728f191b72` |
| `Cli` | Inherited | `v4.36.0` | `50810f72af7618bee62fe9800dc26e806c188703` |

---

## 4. Consolidated Foundations & Live Upstream Bridge Inventory

The unified Lean package contains **`112` public theorems** and **`31` private helper theorems** (**`143` theorems total**) across `9` implementation modules (plus root umbrella files [FormalChemLab.lean](../lean/FormalChemLab.lean) and [FormalChemLabControl.lean](../lean/FormalChemLabControl.lean)):

| Module | Target | Public | Private | Total | Role |
| :--- | :--- | :---: | :---: | :---: | :--- |
| [Uncertainty/RatInterval.lean](../lean/FormalChemLab/Uncertainty/RatInterval.lean) | `FormalChemLab` | `0` | `0` | `0` | Shared `RatInterval` structures & membership helpers |
| [Uncertainty/CertFoundations.lean](../lean/FormalChemLab/Uncertainty/CertFoundations.lean) | `FormalChemLab` | `15` | `0` | `15` | Consolidated M1 foundations (`v1.0.0` preserved) |
| [Falsification/DiscriminationFoundations.lean](../lean/FormalChemLab/Falsification/DiscriminationFoundations.lean) | `FormalChemLab` | `13` | `1` | `14` | Consolidated M2 foundations (`v1.0.0` preserved) |
| [Guardrails/GuardrailFoundations.lean](../lean/FormalChemLab/Guardrails/GuardrailFoundations.lean) | `FormalChemLab` | `29` | `7` | `36` | Consolidated M3 foundations (`v1.0.0` preserved) |
| [Protocol/ProtocolFoundations.lean](../lean/FormalChemLab/Protocol/ProtocolFoundations.lean) | `FormalChemLab` | `16` | `7` | `23` | Consolidated M4 foundations (`v1.0.0` preserved) |
| [Monitoring/SafetyFilterFoundations.lean](../lean/FormalChemLab/Monitoring/SafetyFilterFoundations.lean) | `FormalChemLab` | `17` | `15` | `32` | Consolidated M5 foundations (`v1.0.0` preserved) |
| [Bridge/ChemlibElectrochemBridge.lean](../lean/FormalChemLab/Bridge/ChemlibElectrochemBridge.lean) | `FormalChemLab` | `11` | `1` | `12` | Live `Chemlib.Electrochemistry.*` bridge |
| [Bridge/ChemlibKineticsThermoBridge.lean](../lean/FormalChemLab/Bridge/ChemlibKineticsThermoBridge.lean) | `FormalChemLab` | `8` | `0` | `8` | Live `Chemlib.{Kinetics,Foundations,Thermodynamics,Reactors}` bridge |
| [FormalChemLabControl/FormalControlBridge.lean](../lean/FormalChemLabControl/FormalControlBridge.lean) | `FormalChemLabControl` | `3` | `0` | `3` | Live `ControlPaperLib.*` bridge |
| **Total** | **Both targets** | **`112`** | **`31`** | **`143`** | `120` preserved legacy + `23` new bridge (`22` public, `1` private) |

All **`120` theorems** (`90` public + `30` private) from the `5` legacy `v1.0.0` foundations are preserved without statement weakening. On top of them, `PR-V2-1` adds **`22` new public bridge theorems** (`21` of which invoke live upstream declarations in `Chemlib.*` and `ControlPaperLib.*`, plus the self-contained `Rat -> ℝ` casting lemma `rat_bracket_lower_le_real`):

- **[ChemlibElectrochemBridge.lean](../lean/FormalChemLab/Bridge/ChemlibElectrochemBridge.lean)** (`11` public): imports `Chemlib.Electrochemistry.TafelIdentifiability.{Foundations, AssumptionLedger, EvidenceBounds, NonUniqueness, ECModel, VHModel, VTModel, FrumkinModel}` and `Chemlib.Electrochemistry.ButlerVolmer`. Transfers exact-rational `AlphaBracket` lower bounds under explicit observed-value enclosure hypotheses (`h_cover`, formalizing the enclosure half of the plan's OLS-to-derivative modeling boundary) into live calls to `EvidenceBounds.falsify_singleStepBVForward_of_alpha_ge_one`, `falsify_ecIrrev2_of_alpha_ge_one`, `falsify_vhIrrev2_of_alpha_ge_two`, `falsify_vtSteady_of_alpha_ge_two`, `reactionOrder_separates_temkinVH_from_ec_and_temkinVT`, `AssumptionLedger.tafel_60_from_ec_assumptions`, `NonUniqueness.exact_{120,60,40}_three_way_collision`, and `NonUniqueness.vhDuality_apparentAlpha_eq`.
- **[ChemlibKineticsThermoBridge.lean](../lean/FormalChemLab/Bridge/ChemlibKineticsThermoBridge.lean)** (`8` public): imports `Chemlib.Kinetics.{ArrheniusLaw, DetailedBalance}`, `Chemlib.Foundations.{Stoichiometry, Farkas}`, `Chemlib.Thermodynamics.OpenThermodynamics`, and `Chemlib.ChemicalEngineering.Reactors`. Connects M1/M3 rational intervals and witnesses directly to `arrhenius_pos`, `arrhenius_strictMonoOn_of_pos`, `elementBalanced_iff_mul_eq_zero`, `stiemke_int`, `exists_balanced_iff_productCycle`, `triangle_product_iff`, `wegscheider_closed_loop`, `tauPFRFirstOrder_lt_tauNCSTRFirstOrder`, and `semenov_no_steady_of_gt`.
- **[FormalControlBridge.lean](../lean/FormalChemLabControl/FormalControlBridge.lean)** (`3` public): imports `FormalChemLab`, `ControlPaperLib.DigitalImplementation.ExactZOHDiscretization`, `ControlPaperLib.Safety.HighOrderCBF`, and `ControlPaperLib.Stability.LyapunovAndISS`, invoking `exact_zoh_step_formula`, `hocbf_chain_nonneg`, and `discrete_iss_ultimate_bound`. Because `ExactZOHDiscretization` formalizes linear matrix discretization, `rat_zoh_local_hold` and `rat_filtered_hocbf` expose explicit nonlinear CSTR proof obligations as theorem hypotheses rather than hiding them: linear-surrogate dynamics (`linear`) separated from plant trajectory `x` (`initial`), Lipschitz trajectory remainder (`remainder`, `lip`), exact-rational hold-period alignment (`dwell`, `period`, `budget`), inter-sample safe-set tube containment (`tube`), and inter-sample HOCBF residual coverage (`cover`).

---

## 5. Axiom, Escape, Linter & Scope Integrity Audit

- **Kernel Axiom Audit (`#print axioms`)**: Executed across **`112 / 112` public theorems** (both `FormalChemLab` and `FormalChemLabControl`). The union of reported axioms is strictly `['Classical.choice', 'Quot.sound', 'propext']`, with **`0` missing** and **`0` unexpected** axioms.
- **Static Escape Scan**: `0` occurrences across all Lean source files under `lean/FormalChemLab/` and `lean/FormalChemLabControl/` of `sorry`, `admit`, custom `axiom`, `native_decide`, `unsafe`, `implemented_by`, or `Lean.ofReduceBool`.
- **Targeted Import Discipline**: `0` bare `import Mathlib`, `import Chemlib`, or `import ControlPaperLib` statements.
- **Honest `lake lint` Coverage Caveat**: Compiler-time options `weak.linter.mathlibStandardSet = true` and `warningAsError = true` in [lean/lakefile.toml](../lean/lakefile.toml) ran during compilation of both targets and passed with zero warnings. Both `lake lint` (default) and the explicit 11-module `lake lint` invocation exited `0`, but Lake's builtin lint driver emitted verbatim:
  ```text
  -- No environment linters were run for FormalChemLab.
  ```
  (and the matching `-- No environment linters were run for <Module>.` line for each of the 11 modules). Accordingly, `lake lint` exit `0` verifies clean environment loading and driver execution, and **must not** be represented as having executed custom `@[env_linter]` suites.
- **Legacy Module Integrity**: `git diff --stat modules/` confirms **`0` modifications** to legacy `modules/m1..m5`. Standalone legacy module regressions were **`not_run`** in `PR-V2-1` because those directories were untouched.

---

## 6. Downstream Implications for `PR-V2-2`–`PR-V2-5`

Per [v2_refactor_architecture_plan.md](./v2_refactor_architecture_plan.md) §5.1, this spike locks the **co-hosted dual-target branch** for all subsequent v2.0 PRs (`PR-V2-2` through `PR-V2-5`):

- **Default chemistry verification**: `(cd lean && lake build && lake build && lake lint)`
- **Optional control verification**: `(cd lean && lake build FormalChemLabControl && lake build FormalChemLabControl)`
- **No isolated `lean/control_bridge/` package** is needed; `PR-V2-4` (`benchmarks/e2e_cstr_control/`) and `PR-V2-5` release audits target the co-hosted `FormalChemLabControl` library directly.
