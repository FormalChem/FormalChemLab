# Track: Upstream `Chemlib` `v0.5` Integration

- **Status**: `staged-awaiting-upstream-v0.5`
- **Governance**: Human-steered under [GOVERNANCE.md](../GOVERNANCE.md) and [DECISION_MAKING.md](../DECISION_MAKING.md)
- **Review Gates**: [correctness-and-axioms.md](../review/rubrics/correctness-and-axioms.md), [feasibility-scope-and-honesty.md](../review/rubrics/feasibility-scope-and-honesty.md)

---

## 1. Purpose & Staged Scope

Upstream [FormalChem](https://github.com/FormalChem/FormalChem) is evolving from its `v0.4` `ChemPaperLib` layout toward a `v0.5` package architecture separating the audited **`Chemlib`** core, the **`ChemlibAlpha`** incubator, and a Lean Reservoir package (**`@FormalChem/chemlib`**).

This document defines FormalChemLab's staged **Phase 2 integration plan** so that:
1. All published v1.0 FormalChemLab modules (`Modules 0–5`) remain **100% standalone, reproducible, and audit-traceable** against their recorded `v0.4` (`ChemPaperLib`) provenance.
2. Post-v1.0 FormalChemLab prototypes can cleanly adopt `@FormalChem/chemlib` provenance mappings—and evaluate optional direct Lake imports—once upstream `v0.5` module maps and Reservoir metadata are finalized.

---

## 2. Verified Current Coupling Truth (v1.0 Baseline)

A direct audit of FormalChemLab's Lean packages and documentation establishes two key facts:

1. **Zero Direct External Lake Dependency**: All five Lean 4 packages (`modules/m1_uncertainty/lean/lakefile.toml` through `modules/m5_online_safety_filters/lean/lakefile.toml`) build standalone over `mathlib@v4.36.0` and the local `FormalChemLabM*` chain (`M5 -> M4 -> M3 -> M1` and `M2 -> M1`). There is **zero** direct Lake import of `ChemPaperLib` anywhere in v1.0.
2. **25 Cross-Referenced Upstream Theoretical Provenance Files**: FormalChemLab currently cross-references **25 specific `ChemPaperLib/*.lean` files across 6 namespaces** as upstream theoretical provenance across `docs/`, `modules/*/FIDELITY_REVIEW.md`, [CONTRIBUTING.md](../CONTRIBUTING.md), and [modules/m2_falsification_oed/src/case_2b_electrochem.py](../modules/m2_falsification_oed/src/case_2b_electrochem.py):

| Upstream `ChemPaperLib` Namespace (`v0.4`) | Count | Verified Cross-Referenced Files |
| :--- | :---: | :--- |
| `Foundations/` | `5` | `Farkas.lean`, `KKTDuality.lean`, `ReactionBalancing.lean`, `Stoichiometry.lean`, `Units.lean` |
| `Kinetics/` | `5` | `ArrheniusLaw.lean`, `DetailedBalance.lean`, `MassAction.lean`, `Network.lean`, `TransitionStateTheory.lean` |
| `Thermodynamics/` | `4` | `ChemicalEquilibrium.lean`, `OpenThermodynamics.lean`, `StoichiometryBridge.lean`, `Thermochemistry.lean` |
| `Electrochemistry/` | `6` | `ButlerVolmer.lean`, `NernstEquation.lean`, `TafelIdentifiability/AssumptionLedger.lean`, `TafelIdentifiability/EvidenceBounds.lean`, `TafelIdentifiability/Foundations.lean`, `TafelIdentifiability/NonUniqueness.lean` |
| `ChemicalEngineering/` | `2` | `AdiabaticReactor.lean`, `Reactors.lean` |
| `ComputationalChemistry/` | `3` | `Equivariance.lean`, `MolecularMechanicsForceField.lean`, `NormalModesThermochemistry.lean` |
| **Total** | **`25`** | **All `25` tracked as theoretical provenance; zero direct Lake imports in v1.0** |

---

## 3. Dual-Version Compatibility & Traceability Policy

FormalChemLab enforces a strict **Dual-Version Compatibility & Traceability Policy** across the `v0.4` -> `v0.5` transition:

1. **Immutable v1.0 Historical Provenance (`Modules 0–5`)**:
   - All existing `Modules 0–5` documentation, `FIDELITY_REVIEW.md` records, SHA-256 manifests, and commit-pinned `ChemPaperLib` references (such as Module 2's pin to `FormalChem/FormalChem@93e34e5a926e40d3750dcba853da72cecb1233c1`) are retained **verbatim**.
   - Historical v1.0 modules will **not** be retroactively rewritten to require an external `@FormalChem/chemlib` Lake dependency, ensuring that published v1.0 baselines remain reproducible without upstream breakage.
2. **Versioned Provenance Mapping (`ChemPaperLib` `v0.4` -> `Chemlib` / `ChemlibAlpha` `v0.5`)**:
   - Once upstream `FormalChem` publishes its finalized `v0.5` module map, FormalChemLab will add a versioned crosswalk table mapping each of the `25` `ChemPaperLib` files to its `v0.5` target (`Chemlib` audited core vs. `ChemlibAlpha` incubator, or deprecated/merged equivalent), with pinned upstream commit/tag identifiers.
3. **Opt-In Direct Lake Imports for Post-v1.0 Prototypes Only**:
   - New post-v1.0 modules (e.g., under [observability-and-non-identifiability.md](./observability-and-non-identifiability.md) or [verified-feasibility-prototypes.md](./verified-feasibility-prototypes.md)) may evaluate direct `@FormalChem/chemlib` Lake imports **only** after verifying toolchain compatibility, standard-axiom purity, and clean offline/CI build behavior.
   - Any dependency on `ChemlibAlpha` must be explicitly labeled as experimental/incubator provenance and must never be presented as audited core coverage.

---

## 4. Staged Phase 2 Execution Checklist

Execution of Phase 2 begins **only** after upstream `FormalChem` finalizes its `v0.5` release tag, module map, and Lean Reservoir package metadata:

| Step | Gate | Deliverable & Verification Condition |
| :--- | :--- | :--- |
| **1. Upstream Freeze Verification** | Upstream `v0.5` tag published | Confirm `@FormalChem/chemlib` Reservoir package name, Lean 4 toolchain version, `Apache-2.0` license metadata, and `#print axioms` purity of every target theorem. |
| **2. 25-File Provenance Crosswalk** | Upstream module map finalized | Publish the versioned `v0.4` -> `v0.5` crosswalk covering all `25` files across the `6` namespaces above, separating `Chemlib` (audited core) from `ChemlibAlpha` (incubator). |
| **3. Sidecar Schema Compatibility Check** | Crosswalk reviewed | Confirm `mechanism_ref@1` and downstream `@1` schemas can carry versioned `Chemlib` module identifiers without mutating the six immutable Module 0 schemas. |
| **4. Pilot Direct-Import Evaluation** | Toolchain aligned | Prototype a single post-v1.0 Lean 4 package importing `@FormalChem/chemlib` via Lake (targeting `TafelIdentifiability/NonUniqueness` or `Farkas`/`KKTDuality`), measuring build time, cache behavior, and axiom cleanliness while keeping `Modules 1–5` standalone builds untouched. |

### Entry Gates Before Leaving `staged-awaiting-upstream-v0.5`

Phase 2 will not move from `staged-awaiting-upstream-v0.5` to active implementation until all four conditions hold:
- Upstream `FormalChem` publishes a tagged `v0.5` release with a stable `Chemlib` vs. `ChemlibAlpha` split.
- The Lean Reservoir package `@FormalChem/chemlib` builds cleanly on a documented Lean 4 / Mathlib toolchain compatible with FormalChemLab's CI environment.
- Human maintainers approve the crosswalk scope and toolchain alignment plan under [DECISION_MAKING.md](../DECISION_MAKING.md).
- Regression verification confirms that `modules/m1_uncertainty` through `modules/m5_online_safety_filters` continue to pass `lake build` and `reproduce.py` without requiring external sibling checkouts.

---

## 5. Non-Goals

- Modifying, patching, or mutating upstream `FormalChem`, `FormalChemGen`, or `FormalControl` from within FormalChemLab.
- Guessing or pre-committing to unfinalized `Chemlib` `v0.5` module paths before upstream release tags exist.
- Breaking standalone `lake build` reproducibility of `Modules 1–5`.
- Treating `ChemlibAlpha` incubator declarations as equivalent to audited `Chemlib` core theorems.
