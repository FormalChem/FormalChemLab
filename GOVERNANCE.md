# FormalChemLab Governance

This document defines the mission boundaries, stewardship model, quality tiers, and public hygiene standards of **FormalChemLab**. Operational change-control procedures and approval tiers are specified in [DECISION_MAKING.md](./DECISION_MAKING.md).

---

## 1. Mission and Ecosystem Boundaries

FormalChemLab serves as the experimental-chemistry and verification bridge inside the FormalChem open-source ecosystem (see [README.md](./README.md) and [CONTRIBUTING.md](./CONTRIBUTING.md)):

| Repository | Primary Responsibility | Boundary with FormalChemLab |
| :--- | :--- | :--- |
| **[FormalChem](https://github.com/FormalChem/FormalChem)** | Pure Lean 4 chemical foundations, evolving from `v0.4` `ChemPaperLib` toward `v0.5` `Chemlib` / `ChemlibAlpha` and Reservoir `@FormalChem/chemlib` | Read-only upstream reference; integration tracked in [roadmap/chemlib-v05-integration.md](./roadmap/chemlib-v05-integration.md) |
| **[FormalChemGen](https://github.com/FormalChem/FormalChemGen)** | Compositional mechanism synthesis, Z3 port screening, mutation, and microkinetic simulation | Consumed via sidecar contracts only; zero direct mutation |
| **[FormalControl](https://github.com/FormalControl/FormalControl)** | Formal control theory, digital-implementation assumptions, and control safety certificates | Consumed via sidecar contracts only; zero direct mutation |
| **FormalChemLab** | Uncertainty and model-discrepancy ($\delta$) certificates, contrapositive falsification and discriminative optimal experimental design (OED), physics guardrails for chemical foundation models, formal experimental protocol compilers (Protocol-as-Proof), and online safety filters for automated laboratories | Owns experimental benchmarks, exact-rational certificate generators, Lean 4 `v4.36.0` checkers, and normative sidecar schemas |

**Zero-Mutation Sidecar Architecture**: FormalChemLab never mutates sibling repositories. All inter-module and cross-repository exchange occurs exclusively through **14 versioned Draft 2020-12 JSON Schemas** enforcing `additionalProperties: false` and exact rational encodings:

- **Module 0 Immutable Core (`6` schemas)**: Exact rational strings (`"p/q"`), specified in [docs/m0_baseline.md](./docs/m0_baseline.md).
- **Modules 3–5 Additive Contracts (`8` schemas)**: Reduced integer pairs `{"num", "den"}` covering physics guardrails (`2`), Protocol-as-Proof and assume–guarantee handoffs (`3`), and online safety filters (`3`).

---

## 2. Stewardship and Human-Owned Artifacts

Human repository maintainers retain exclusive authority over:

- Governance and policy documents: `GOVERNANCE.md`, [DECISION_MAKING.md](./DECISION_MAKING.md), and [AI-POLICY.md](./AI-POLICY.md).
- Strategic roadmaps: [ROADMAP.md](./ROADMAP.md) and the active tracks under [roadmap/README.md](./roadmap/README.md).
- Review gates: all short-circuiting rubrics under [review/rubrics/README.md](./review/rubrics/README.md).
- Normative contracts and releases: immutable `@1` JSON schemas, release tags, and repository merge gates.

**AI-Assisted Contributors**: Language models, coding agents, and automated proof or synthesis loops operate strictly under [AI-POLICY.md](./AI-POLICY.md). Automated contributors may draft benchmarks, scripts, proofs, and documentation, but may never self-approve merges, weaken `ModelAssumptions`, edit verification outputs or audit logs, or alter rubric, schema, or merge gates.

---

## 3. Two-Tier Quality and Promotion Model

Mirroring the ecosystem's distinction between stable core libraries and incubator work, FormalChemLab organizes technical contributions into two explicit quality tiers (see [roadmap/verified-feasibility-prototypes.md](./roadmap/verified-feasibility-prototypes.md)):

### Tier A — Exploratory / Incubator Prototypes

Covers early benchmark adapters, experimental models, negative-identifiability analyses ([roadmap/observability-and-non-identifiability.md](./roadmap/observability-and-non-identifiability.md)), and proposed sidecar schemas. Every incubator prototype must:

1. Declare explicit `ModelAssumptions`, physical units, and valid operating windows.
2. Strictly separate `wet_lab` experimental provenance from `simulated_benchmark` provenance.
3. Keep every tracked raw data slice `<= 300 KB` with complete source and license attribution.
4. Execute reproducibly on CPU without proprietary hardware or undocumented external services.
5. Report exact per-certificate `lean_status` (`verified` vs. `not_run`) rather than implying kernel coverage.

### Tier B — Audited Feasibility-Prototype Core

This is the `v1.0` standard satisfied by `Modules 1–5` (`245` audited public and generated certificate theorems across Lean 4 `v4.36.0` packages; see [README.md](./README.md) for per-module accounting). Promotion from incubator to audited core additionally requires:

1. **Decoupled Exact-Rational Verification**: Exact rational computation (`fractions.Fraction`) outside in Python paired with independent Lean 4 `v4.36.0` kernel checking over `Rat`, using standard axioms `[propext, Classical.choice, Quot.sound]` only — zero `sorry`, zero custom `axiom`, and zero `native_decide` ([correctness-and-axioms.md](./review/rubrics/correctness-and-axioms.md)).
2. **Validated `@1` Sidecar Contracts**: Strict validation against Draft 2020-12 JSON Schemas with `additionalProperties: false`.
3. **Physical-to-Mathematical Audit**: A dedicated `FIDELITY_REVIEW.md` auditing unit conversions, regime assumptions, and physical transcription fidelity ([physical-and-experimental-fidelity.md](./review/rubrics/physical-and-experimental-fidelity.md)).
4. **Negative Fault-Injection Verification**: Automated negative test cases demonstrating rejection of invalid inputs and tampered certificates (`exit 1`).
5. **Deterministic Reproduction**: A self-contained CPU entrypoint `scripts/reproduce.py` regenerating certificates and verification summaries from tracked data slices.
6. **Independent Cross-Model Blind Review**: Full clearance of every short-circuiting rubric in [review/rubrics/README.md](./review/rubrics/README.md), including scope and honesty checks ([feasibility-scope-and-honesty.md](./review/rubrics/feasibility-scope-and-honesty.md)).

Promotion from Tier A to Tier B follows the Tier 2 approval workflow in [DECISION_MAKING.md](./DECISION_MAKING.md).

---

## 4. Honest Scope Boundary

Formal proof establishes logical implication ($M \implies Y$), never the empirical truth of a physical model $M$. Accordingly:

- Audited FormalChemLab modules are **reproducible, end-to-end formally verified feasibility prototypes** valid only within their declared `ModelAssumptions`, operating windows, sensor noise models, and dataset slices.
- FormalChemLab artifacts **never** constitute all-regime industrial safety certification and **never** replace hardware interlocks, physical relief systems, or site Environmental Health and Safety (EHS) qualification.
- Negative or unseparated experimental outcomes (such as non-identifiable catalytic regimes) are first-class scientific results and must be reported transparently rather than suppressed.

---

## 5. Licensing, Clean-Room Provenance, and Public Hygiene

- **License and Citation**: FormalChemLab is licensed under the Apache License 2.0 ([LICENSE](./LICENSE)). Citation metadata is maintained in [CITATION.cff](./CITATION.cff).
- **Clean-Room Data and Rulebases**: External datasets, kinetic mechanisms, and chemical incompatibility rulebases follow a strict clean-room policy. Only primary slices with open or verified compatible licenses may be tracked, each file `<= 300 KB`, accompanied by exact DOI, URL, and SPDX license metadata.
- **Public Repository Hygiene**: All tracked documentation, schemas, and code comments must be pure English, contain zero local filesystem paths, and exclude transient outputs, caches, credentials, and run logs.

---

## 6. Related Governance and Specification Documents

- [DECISION_MAKING.md](./DECISION_MAKING.md) — Tiered change-control, anti-weakening invariant, and dispute escalation.
- [AI-POLICY.md](./AI-POLICY.md) — Epistemic rigor, provenance, and tamper-proof audit requirements for AI-assisted work.
- [CONTRIBUTING.md](./CONTRIBUTING.md) — Repository scope and contribution entry points across the FormalChem ecosystem.
- [ROADMAP.md](./ROADMAP.md) and [roadmap/README.md](./roadmap/README.md) — Completed `v1.0` modules and forward technical tracks.
- [review/rubrics/README.md](./review/rubrics/README.md) — Short-circuiting review rubrics governing audited core promotion.

