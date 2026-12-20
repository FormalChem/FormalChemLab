# FormalChemLab Thematic Research Roadmap

This directory maintains the **human-steered thematic research roadmap** of **FormalChemLab**. It complements the sequential `Module 0` through `Module 5` foundation overview and the `v2.0.0` release record in [ROADMAP.md](../ROADMAP.md) by organizing post-v1.0 research directions, empirical limits, engineering evaluations, and upstream integration tracks into durable thematic documents.

Where [ROADMAP.md](../ROADMAP.md) records the linear construction of the six v1.0 foundational stages and the completed `v2.0.0` package release, `roadmap/` tracks the open scientific and verification questions exposed by those prototypes and defines concrete acceptance gates for subsequent work.

## Current Release Status

- **`v2.0.0` (current)** — The unified `formalchemlab` package, `25` JSON schemas (`14` frozen `@1` + `11` additive `@2`), the `formalchemlab` CLI, cross-domain protocol compilers (`electrochem_cell` including pulsed operation, `reactor_thermal` including fixed-bed protocols, `synthesis_xdl`), and zero-coupling `FormalChemGen` sidecar reconciliation have landed. See [docs/architecture_v2.0.md](../docs/architecture_v2.0.md) and [docs/quickstart.md](../docs/quickstart.md).
- **`v1.0.0`** — The six foundational modules (`Module 0` through `Module 5`) are complete, audited, and reproducible on CPU. See [ROADMAP.md](../ROADMAP.md) and [docs/README.md](../docs/README.md).

---

## Thematic Tracks Overview

| Track | Status | Target Milestones | Document |
| :--- | :--- | :--- | :--- |
| **Verified Feasibility Prototypes & Composition** | `completed-v1.0 + active-post-v1.0` | Lakefile/toolchain standardization evaluation; expanded open-license wet-lab benchmarks (`<= 300 KB`); end-to-end M1–M5 sidecar composition; `v2.0.0` unified package, CLI, `@2` contracts, and cross-domain protocol compilers delivered | [verified-feasibility-prototypes.md](./verified-feasibility-prototypes.md) |
| **Observability & Non-Identifiability** | `active-planning` | Machine-checked impossibility witnesses in Lean 4; sparse exact-rational Farkas infeasibility certificates; finite-sample anytime-valid detection lower bounds | [observability-and-non-identifiability.md](./observability-and-non-identifiability.md) |
| **Upstream `Chemlib` `v0.5` Integration** | `staged-awaiting-upstream-v0.5` | Dual-version provenance mapping (`ChemPaperLib` `v0.4` -> `Chemlib` / `ChemlibAlpha` `v0.5`); optional `@FormalChem/chemlib` Lake evaluation for new prototypes | [chemlib-v05-integration.md](./chemlib-v05-integration.md) |

### Status Badge Definitions

- **`completed-v1.0 + active-post-v1.0`**: The foundational v1.0 baseline is complete, audited, and reproducible on CPU; post-v1.0 extensions and engineering evaluations are actively scoped.
- **`active-planning`**: Grounded directly in verified v1.0 empirical findings and fidelity reviews; formal theorem specifications and benchmark targets are being defined for post-v1.0 implementation.
- **`staged-awaiting-upstream-v0.5`**: Pre-staged against verified current coupling boundaries; execution of Phase 2 Lake and provenance mappings waits for upstream `FormalChem` `v0.5` module maps and Lean Reservoir metadata to stabilize.

---

## Stewardship & Governance

All roadmap tracks are owned and stewarded by **human maintainers** under the repository's governance and decision-making processes:

- **Project Governance**: Maintainer roles, scope boundaries, and repository stewardship are defined in [GOVERNANCE.md](../GOVERNANCE.md).
- **Decision Making**: Milestone promotion, breaking-change policies, and track prioritization follow [DECISION_MAKING.md](../DECISION_MAKING.md).
- **Epistemic & Provenance Policy**: All roadmap deliverables—whether authored by humans or with AI assistance—must comply with [AI-POLICY.md](../AI-POLICY.md) and [CONTRIBUTING.md](../CONTRIBUTING.md).

AI-assisted contributors may draft prototypes, proofs, or documentation aligned with an existing track, but **cannot** unilaterally add roadmap tracks, relax scope disclaimers, or promote staged milestones without human maintainer approval.

### How Thematic Tracks Relate to `ROADMAP.md`

- [ROADMAP.md](../ROADMAP.md) is the chronological record of the completed v1.0 foundation (`Module 0` through `Module 5`) and the completed `v2.0.0` unified package release, documenting how FormalChemLab built its decoupled Python-rational / Lean 4 kernel architecture one module at a time.
- `roadmap/` is the living, human-owned post-v1.0 planning layer. Each track synthesizes verified empirical boundaries from existing `FIDELITY_REVIEW.md` audits into scoped engineering and research milestones with explicit acceptance criteria and non-goals.
- When a post-v1.0 milestone is approved for implementation under [DECISION_MAKING.md](../DECISION_MAKING.md), it must preserve backward compatibility with the six immutable Module 0 `@1` schemas and the standalone reproducibility of `Modules 1–5`.

---

## Review Rubrics & Contribution Gates

Any pull request or technical proposal targeting a track in this directory must pass the repository review rubrics in [review/rubrics/README.md](../review/rubrics/README.md):

1. **Correctness & Axioms** ([correctness-and-axioms.md](../review/rubrics/correctness-and-axioms.md)): Standard Lean 4 axioms `[propext, Classical.choice, Quot.sound]` only, zero `sorry` / `admit` / `native_decide`, and explicit kernel vs. Python TCB accounting.
2. **Physical & Experimental Fidelity** ([physical-and-experimental-fidelity.md](../review/rubrics/physical-and-experimental-fidelity.md)): Verifiable open-license dataset provenance, unmodified raw-slice discipline (`<= 300 KB`), and transparent disclosure of data anomalies, prior sensitivity, and negative results.
3. **Feasibility Scope & Honesty** ([feasibility-scope-and-honesty.md](../review/rubrics/feasibility-scope-and-honesty.md)): Preservation of the feasibility-prototype non-certification boundary, exact `lean_status` reporting (`verified` vs. `not_run`), and zero overclaiming of statistical or safety guarantees.

---

## Related Repository Entry Points

- [README.md](../README.md) — Top-level `v2.0.0` overview, quickstart, contract surface, and `v1.0` module summary
- [ROADMAP.md](../ROADMAP.md) — `v2.0.0` release record and sequential `Module 0` through `Module 5` foundation roadmap
- [docs/README.md](../docs/README.md) — Documentation hub and `v1.0` milestone archive
- [docs/architecture_v2.0.md](../docs/architecture_v2.0.md) — `v2.0.0` package layering, 25-schema registry, protocol compilers, and verification contract
- [docs/quickstart.md](../docs/quickstart.md) — CLI and Python API walkthrough
- [docs/m0_baseline.md](../docs/m0_baseline.md) — Module 0 landscape audit and immutable core sidecar schemas
