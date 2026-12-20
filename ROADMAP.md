# FormalChemLab Roadmap

FormalChemLab is developed sequentially — one foundational module at a time. Each module combines (a) a source-verified technical baseline and (b) a minimal, reproducible prototype grounded in real experimental or physical benchmark data before advancing to the next module.

All six foundational stages below (`Module 0` through `Module 5`) are **completed (v1.0 milestone)**, and the unified package release **`v2.0.0`** is also complete. Audited theorem counts, the 25-schema contract surface, and CPU reproduction commands are summarized in [README.md](./README.md). Post-v1.0 and `v2.0.0` research and engineering tracks are maintained under [roadmap/README.md](./roadmap/README.md).

## v2.0.0: Unified Package & Cross-Domain Protocols (Completed)

The `v2.0.0` release packages the experimental verification bridge into a single installable distribution (`formalchemlab`) while keeping the frozen `v1.0.0` module suite and its `@1` schemas unchanged:

- **Unified Python package and CLI** — `44` modules across `core`, `contracts`, `assumptions`, `bridge`, `engines`, `adapters`, and the `cli` facade (stdlib-only outside `contracts`, which imports `jsonschema`); the `formalchemlab` command provides `info`, `validate`, `migrate`, `demo-protocol`, and `reconcile`.
- **Contract registry** — `25` Draft 2020-12 JSON schemas: `14` frozen `@1` schemas byte-identical to `v1.0.0` plus `11` additive `@2` schemas with canonical reduced-integer rational encoding and lossless `migrate_v1_to_v2` / `recover_v1`.
- **Protocol-as-proof compilers** — `electrochem_cell` including dual-potential `pulsed_chronoamperometry`, `reactor_thermal` including `compile_fixed_bed_protocol` with symmetric `max_thermal_drive_K` and `catalyst_material_ids`, and `synthesis_xdl`.
- **`FormalChemGen` sidecar bridge** — validation of `system_ref@2`, `experiment_observation@2`, `discovery_feedback@2`, and `protocol_ag_contract@2`; structural reconciliation via `reconcile_system_ref_with_protocol`; OpenAlex pair counter-evidence collection; and the pinned `521`-module `ChemlibCatalog`.
- **Lean 4 `v4.36.0` bridge and verification** — dual-target `lean/` package (`FormalChemLab` and `FormalChemLabControl`), Lean instance verifier, and the repository verification entry point `uv run python -B -m formalchemlab.contracts.verify_contracts`.
- **Status**: Completed (`v2.0.0`) — see [README.md](./README.md), [docs/quickstart.md](./docs/quickstart.md), and [docs/architecture_v2.0.md](./docs/architecture_v2.0.md).

## v1.0.0 Foundation Modules (Completed)

## Module 0: Focused Baseline Landscape
- Audit existing work across formal methods for experimental chemistry, self-driving labs (SDLs), verified interval arithmetic / validated numerics (Lean 4, Coq, KeYmaera X, SymLean), and formal experimental protocol languages (e.g., XDL, Autoprotocol).
- Define minimal, clean interfaces with `FormalChem`, `FormalChemGen`, and `FormalControl`.
- **Status**: Completed (v1.0 milestone) — see [docs/m0_baseline.md](./docs/m0_baseline.md).

## Module 1: Measurement Uncertainty, Interval Arithmetic & Model Discrepancy ($\delta$)
- Formalize how real experimental error bars (rate constants, activation energies, temperature drift, concentration noise) and explicit model-discrepancy bounds enter verifiable statements to certify a physical **operating envelope**.
- Minimal prototype: literature-grounded kinetic, electrochemical, and exothermic reactor benchmarks demonstrating uncertainty quantification -> rational/interval certificate -> verifiable check.
- **Status**: Completed (v1.0 milestone) — see [modules/m1_uncertainty/README.md](./modules/m1_uncertainty/README.md).

## Module 2: Contrapositive Falsification & Discriminative Experimental Design (OED)
- Given competing chemical mechanisms $M_1, \dots, M_k$ with proven observable bounds $M_i \implies Y_i$, identify experimental conditions where $Y_i$ and $Y_j$ are mutually exclusive so minimal experiments falsify wrong hypotheses.
- Minimal prototype: competing catalytic/kinetic mechanism discrimination case study grounded in experimental data.
- **Status**: Completed (v1.0 milestone) — see [modules/m2_falsification_oed/README.md](./modules/m2_falsification_oed/README.md).

## Module 3: Physics Guardrails for Chemical Foundation Models
- Interface formal conservation laws, detailed balance, and thermodynamic cycle invariants as automated screening and guidance layers for chemical reaction foundation models and MLIPs.
- Minimal prototype: verification and filtering pipeline over predicted reaction pathways or kinetic parameters.
- **Status**: Completed (v1.0 milestone) — see [modules/m3_physics_guardrails/README.md](./modules/m3_physics_guardrails/README.md).

## Module 4: Protocol-as-Proof (Formal Chemical SOP Compiler)
- Represent experimental procedures with typed constraints for mass/stoichiometric balance, chemical incompatibility, temperature/pressure bounds, and equipment state machines.
- Minimal prototype: typed procedure checker with fault-injection negative cases.
- **Status**: Completed (v1.0 milestone) — see [modules/m4_protocol_as_proof/README.md](./modules/m4_protocol_as_proof/README.md).

## Module 5: Online Safety Filters & Residual Monitoring for Automated Labs
- Pair `FormalControl` safety certificates (ZOH-CBF / Lyapunov / LMI) with online sensor-residual monitors that detect when physical equipment drifts outside the certified model-discrepancy bound $\delta$.
- Minimal prototype: closed-loop safety filter connecting `FormalControl` and `FormalChem` process benchmarks.
- **Status**: Completed (v1.0 milestone) — see [modules/m5_online_safety_filters/README.md](./modules/m5_online_safety_filters/README.md).

---

## Post-v1.0 Thematic Roadmap

Following completion of the v1.0 foundation (`Module 0` through `Module 5`), ongoing research directions, benchmark expansions, and upstream ecosystem alignment are organized into human-steered thematic tracks under `./roadmap/`:

- [roadmap/README.md](./roadmap/README.md) — Thematic roadmap index and status conventions
- [roadmap/observability-and-non-identifiability.md](./roadmap/observability-and-non-identifiability.md) — Formal observability & fault non-identifiability lower bounds
- [roadmap/verified-feasibility-prototypes.md](./roadmap/verified-feasibility-prototypes.md) — Post-v1.0 verified feasibility prototypes, toolchain standardization, and multi-module benchmarks
- [roadmap/chemlib-v05-integration.md](./roadmap/chemlib-v05-integration.md) — Staged Phase 2 alignment with `FormalChem` `v0.5` (`Chemlib` / `ChemlibAlpha` / Reservoir `@FormalChem/chemlib`) while preserving historical `v0.4` `ChemPaperLib` provenance
