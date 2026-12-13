# FormalChemLab Decision-Making and Change-Control Protocol

This document defines how technical, interface, assumption, and governance changes are proposed, reviewed, and approved in **FormalChemLab**, complementing [GOVERNANCE.md](./GOVERNANCE.md) and [AI-POLICY.md](./AI-POLICY.md).

---

## 1. Decision Tiers and Required Gates

Every proposed change is classified into the highest applicable tier below. A pull request spanning multiple categories must satisfy the strictest tier's gates.

| Tier | Scope | Mandatory Pre-Merge Gates |
| :--- | :--- | :--- |
| **Tier 1** | Routine maintenance | Automated hygiene/link checks; local reproduction if code changes; human maintainer review |
| **Tier 2** | New benchmarks, modules, or additive `@1` schemas | Written design plan in `docs/`; pre-implementation cross-model design review; post-implementation rubric clearance; human maintainer approval |
| **Tier 3** | Breaking interface, schema, assumption, toolchain, or governance changes | Written rationale and migration impact analysis; cross-model blind review; documented backward-traceability guarantee; explicit human maintainer sign-off |

### Tier 1 — Routine Maintenance

Covers documentation clarifications, broken-link fixes, non-semantic formatting, and deterministic reproduction fixes that do **not** alter JSON schemas, Lean theorem statements, `ModelAssumptions`, or rubric criteria.

- **Required Gates**: Passing automated hygiene and link verification, passing `scripts/reproduce.py` when executable scripts are touched, and review by a human maintainer.

### Tier 2 — New Benchmarks, Modules, or Additive `@1` Schemas

Covers new experimental or simulated benchmarks, new incubator or core modules, promotion from incubator to audited core, and backward-compatible additive `@1` JSON schemas that leave all existing schemas unchanged.

- **Required Gates**:
  1. A written design plan under `docs/` specifying primary data provenance, `ModelAssumptions`, sidecar contracts, and Lean verification targets.
  2. Independent cross-model design review before implementation begins.
  3. Post-implementation clearance of all short-circuiting rubrics in [review/rubrics/README.md](./review/rubrics/README.md): [correctness-and-axioms.md](./review/rubrics/correctness-and-axioms.md), [physical-and-experimental-fidelity.md](./review/rubrics/physical-and-experimental-fidelity.md), and [feasibility-scope-and-honesty.md](./review/rubrics/feasibility-scope-and-honesty.md).
  4. Explicit human maintainer approval prior to merge.

### Tier 3 — Breaking Interface, Schema, Assumption, Toolchain, or Governance Changes

Covers any proposal that alters existing `@1` schemas, upgrades the Lean 4 or Mathlib toolchain, migrates upstream dependencies (for example, aligning new modules with `FormalChem` `v0.5` `@FormalChem/chemlib` while preserving historical `v0.4` `ChemPaperLib` provenance; see [roadmap/chemlib-v05-integration.md](./roadmap/chemlib-v05-integration.md)), relaxes physical assumptions, or modifies [GOVERNANCE.md](./GOVERNANCE.md), `DECISION_MAKING.md`, [AI-POLICY.md](./AI-POLICY.md), or rubric thresholds.

- **Schema Immutability Rule**: Published `@1` schemas are immutable and must never be mutated in place. Breaking contract changes require a version bump (e.g., `@2`) with explicit coexistence or migration rules.
- **Required Gates**: Written design rationale and impact analysis, independent cross-model blind review, documented backward-traceability guarantees for completed milestones, and explicit human maintainer sign-off.

---

## 2. Non-Negotiable Anti-Weakening Invariant

Consistent with [AI-POLICY.md](./AI-POLICY.md), no automated synthesis/repair loop, pull request, or reviewer compromise may achieve a green build or passing certificate by weakening formal or empirical rigor. Specifically, it is strictly prohibited to:

1. Silently weaken declared `ModelAssumptions` or widen uncertainty intervals without primary-source justification and Tier 3 review.
2. Expand model-discrepancy bounds ($\delta$) without explicit empirical attribution and human maintainer sign-off.
3. Omit, suppress, or relabel failed or non-identifiable empirical cases (see [roadmap/observability-and-non-identifiability.md](./roadmap/observability-and-non-identifiability.md)).
4. Introduce `sorry`, custom `axiom`, or `native_decide` into verified Lean 4 artifacts.
5. Modify certificate checker verdicts, tamper-detection tests, or audit outputs to mask failures.

Any violation of this invariant immediately rejects the change regardless of downstream test or build status.

---

## 3. Review Independence and Dispute Resolution

- **Independent Blind Review**: Tier 2 and Tier 3 design and post-implementation reviews must be conducted without shared authoring bias, using an independent reviewer or non-authoring model family with zero shared authoring context.
- **No Automated Overrides**: Supervisory or orchestration agents may restart deterministic runs, but may never override failed rubric verdicts, suppress negative fault-injection results, or edit verification outputs.
- **Evidence Package for Escalation**: Unresolved technical disagreements escalate to human repository maintainers with complete, unaltered evidence attached:
  1. Raw audit JSON artifacts and exact per-certificate `lean_status` reports.
  2. Unedited Lean 4 kernel build logs, `#print axioms` outputs, and exit codes.
  3. Negative fault-injection and certificate-tampering logs (`exit 1`).
  4. Primary experimental data citations, DOI/URL provenance, and SPDX licenses.
- **Resolution Record**: Maintainer decisions on escalated disputes are recorded in repository history alongside the technical rationale.

---

## 4. Versioning and Historical Traceability

Completed milestones remain reproducible and auditable in place as FormalChemLab and its upstream dependencies evolve:

- **v1.0 Baseline Preservation**: The completed `v1.0` milestone (`Modules 0–5`, targeting Lean 4 `v4.36.0`, the 14 `@1` JSON schemas, and `FormalChem` `v0.4` `ChemPaperLib` snapshots documented in [README.md](./README.md) and [docs/m0_baseline.md](./docs/m0_baseline.md)) is preserved intact and never retroactively rewritten when new ecosystem releases arrive.
- **Side-by-Side Evolution**: Future milestones — including `FormalChem` `v0.5` `@FormalChem/chemlib` integration ([roadmap/chemlib-v05-integration.md](./roadmap/chemlib-v05-integration.md)) and subsequent prototype tracks ([ROADMAP.md](./ROADMAP.md), [roadmap/README.md](./roadmap/README.md), [roadmap/verified-feasibility-prototypes.md](./roadmap/verified-feasibility-prototypes.md)) — must declare their exact upstream dependency version, Lean toolchain, and schema version (`@1` additive or `@2` bumped) so historical and new milestones remain independently reproducible.

| Artifact Class | Versioning Policy | Backward-Traceability Requirement |
| :--- | :--- | :--- |
| Published `@1` JSON Schemas | Immutable; breaking changes require `@2` | Existing `@1` validators and `Modules 0–5` artifacts remain valid |
| Lean 4 / Mathlib Toolchain | Pinned per module (`v4.36.0` for `v1.0`) | Upgrades must not break reproduction of archived `v1.0` modules |
| Upstream `FormalChem` Dependency | Recorded per module (`v0.4` vs. `v0.5`) | Historical `v0.4` `ChemPaperLib` provenance remains explicitly cited |
| Governance & Review Rubrics | Tier 3 maintainer-signed revisions | Active rubric version applies to new promotions without erasing prior audit logs |

