# Contributing to FormalChemLab

Thank you for your interest in **FormalChemLab**!

## Repository Boundaries

- Pure Lean 4 chemical theorems belong in [FormalChem/FormalChem](https://github.com/FormalChem/FormalChem) (historically `v0.4` `ChemPaperLib`, evolving toward `v0.5` `Chemlib` / `ChemlibAlpha` and Reservoir `@FormalChem/chemlib`).
- Compositional mechanism synthesis, Z3 port screening, mutation, and microkinetic simulation belong in [FormalChem/FormalChemGen](https://github.com/FormalChem/FormalChemGen).
- Formal control theory, digital-implementation assumptions, and control safety certificates belong in [FormalControl/FormalControl](https://github.com/FormalControl/FormalControl).
- **FormalChemLab** focuses on the foundational bridge between formal theory and **real experimental chemistry**: uncertainty/interval certificates, model discrepancy ($\delta$), contrapositive hypothesis falsification & optimal experimental design (OED), physics guardrails for chemical foundation models, formal experimental protocol compilers (Protocol-as-Proof), and online safety filters for automated laboratories.

## Review & Governance Gates

All contributions to FormalChemLab must:

- Comply with [GOVERNANCE.md](./GOVERNANCE.md), [DECISION_MAKING.md](./DECISION_MAKING.md), [AI-POLICY.md](./AI-POLICY.md), and [LICENSE](./LICENSE) (Apache-2.0), including clean-room data provenance and `<= 300 KB` raw-slice limits.
- Align with the completed v1.0 contracts in [ROADMAP.md](./ROADMAP.md) and the human-steered post-v1.0 tracks in [roadmap/README.md](./roadmap/README.md).
- Pass all stages of the short-circuiting adversarial review rubrics in [review/rubrics/README.md](./review/rubrics/README.md) (correctness & axioms, physical/experimental fidelity, and feasibility scope & honesty) before merge or promotion.
