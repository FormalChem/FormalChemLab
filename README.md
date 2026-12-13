# FormalChemLab

**FormalChemLab** is an open research and prototyping repository bridging **formal chemical and control theory** ([FormalChem](https://github.com/FormalChem/FormalChem), [FormalChemGen](https://github.com/FormalChem/FormalChemGen), [FormalControl](https://github.com/FormalControl/FormalControl)) with **real-world experimental chemistry**. All six foundational roadmap stages (`Module 0` through `Module 5`, v1.0 milestone) are complete as reproducible, end-to-end formally verified feasibility prototypes evaluated under declared physical assumptions, operating windows, and uncertainty models.

---

## Core Principle

Formal proof establishes logical implication ($M \implies Y$), never empirical truth of $M$. Connecting formal verification to wet-lab and process chemistry therefore relies on a decoupled two-tier architecture—**exact rational computation (`fractions.Fraction`) outside in Python, independent kernel checking inside Lean 4 `v4.36.0` over `Rat`** with standard axioms `[propext, Classical.choice, Quot.sound]` only (zero `sorry`, zero custom axioms, zero `native_decide`)—turning formal guarantees into five operational layers:

1. **Interval & Model-Discrepancy Certificates** — propagating real experimental error bars and explicit model-discrepancy bounds ($\delta$) into verifiable operating envelopes.
2. **Contrapositive Falsification & Optimal Experimental Design (OED)** — using proven observable inequalities ($M_i \implies Y_i$) to design minimally costly experiments that falsify incorrect mechanisms ($\neg Y_i \implies \neg M_i$).
3. **Physics Guardrails for Chemical Foundation Models** — screening neural potentials and reaction foundation models against conservation laws, detailed balance, and thermodynamic consistency.
4. **Protocol-as-Proof (Formal Experimental SOP Compiler)** — statically checking stoichiometry, chemical incompatibility, and equipment limits before execution, and emitting assume–guarantee handoffs.
5. **Online Safety Filters for Automated Laboratories** — coupling verified control barrier certificates with dual-layer runtime sensor-residual monitors and fallback automata.

---

## Completed Roadmap & Module Matrix (v1.0 Milestone)

| Module & Scope | Primary Benchmarks (Experimental & Simulated) | Verified Lean 4 `v4.36.0` Artifacts & Audited Counts | Links & Reproduction |
| :--- | :--- | :--- | :--- |
| **Module 0**: Baseline Landscape & Minimal Interface Contract | Ecosystem audit across Lean 4, Coq/Rocq, Isabelle/HOL, KeYmaera X, validated numerics, and protocol languages (`Apache-2.0` license matrix) | Specification & contract baseline (`6` immutable `@1` JSON schemas; no Lean package) | [Baseline](./docs/m0_baseline.md) |
| **Module 1**: Measurement Uncertainty, Interval Arithmetic & Model Discrepancy ($\delta$) | ReSpecTh v2.1 Arrhenius kinetics (`wet_lab`); PEMWE & 20-h AEM electrolysis (`wet_lab`); exothermic CSTR (`simulated_benchmark`) | `CertFoundations` + `GeneratedCertA/B/C`; **`36`** audited certificate theorems (`6` + `20` + `10`), `9/9` fault injections rejected, standard axioms only | [README](./modules/m1_uncertainty/README.md) · [Fidelity](./modules/m1_uncertainty/FIDELITY_REVIEW.md) · [Plan](./docs/m1_uncertainty_plan.md) · [reproduce.py](./modules/m1_uncertainty/scripts/reproduce.py) |
| **Module 2**: Contrapositive Mechanism Falsification & Discriminative OED | MoVTeNb ODHE catalysis (`wet_lab`, honest negative separation); 60 °C PEMWE & NiFe LDH OER (`wet_lab`); BFF83 sequential OED (`simulated_benchmark`) | `DiscriminationFoundations` + `GeneratedDiscCertA/B/C`; **`50`** audited certificate theorems (`19` + `18` + `13`), `9/9` fault injections rejected, standard axioms only | [README](./modules/m2_falsification_oed/README.md) · [Fidelity](./modules/m2_falsification_oed/FIDELITY_REVIEW.md) · [Plan](./docs/m2_falsification_oed_plan.md) · [reproduce.py](./modules/m2_falsification_oed/scripts/reproduce.py) |
| **Module 3**: Physics Guardrails for Chemical Foundation Models & MLIPs | Grambow `wb97xd3` reactions (stoichiometry & barrier–enthalpy); RMG `BurkeH2O2` Wegscheider/Hess cycles; rMD17 `uracil` MLIP momentum & path-work | `GuardrailFoundations` + `GeneratedGuardCertA/B/C`; **`64`** audited public theorems (`29` foundations + `35` generated: `11` + `12` + `12`), `9/9` fault injections rejected, standard axioms only | [README](./modules/m3_physics_guardrails/README.md) · [Fidelity](./modules/m3_physics_guardrails/FIDELITY_REVIEW.md) · [Plan](./docs/m3_physics_guardrails_plan.md) · [reproduce.py](./modules/m3_physics_guardrails/scripts/reproduce.py) |
| **Module 4**: Protocol-as-Proof (Formal Chemical SOP Compiler & A–G Handoff) | Real Zenodo XDL synthesis (`CC-BY-4.0`); clean-room NOAA CAMEO / PubChem incompatibility & transitive taint; exothermic CSTR multi-phase SOP & `12`-fault LLM suite | `ProtocolFoundations` + `GeneratedProtoCertA/B/C`; **`59`** audited public theorems (`16` foundations + `43` generated: `6` + `16` + `21`), `9/9` fault injections rejected, `10/10` differential checks, standard axioms only | [README](./modules/m4_protocol_as_proof/README.md) · [Fidelity](./modules/m4_protocol_as_proof/FIDELITY_REVIEW.md) · [Plan](./docs/m4_protocol_as_proof_plan.md) · [reproduce.py](./modules/m4_protocol_as_proof/scripts/reproduce.py) |
| **Module 5**: Online Safety Filters & Residual Monitoring for Automated Labs | Closed-loop exothermic CSTR filter (with Manipal pilot RTD noise); 20-h AEM electrolyzer durability drift (`wet_lab`); continuous distillation mini-plant (`wet_lab`) | `SafetyFilterFoundations` + `GeneratedFilterCertA/B/C`; **`36`** audited public theorems (`17` foundations + `19` generated: `10` + `5` + `4`), `9/9` fault injections rejected, `16/16` differential checks, standard axioms only | [README](./modules/m5_online_safety_filters/README.md) · [Fidelity](./modules/m5_online_safety_filters/FIDELITY_REVIEW.md) · [Plan](./docs/m5_online_safety_filters_plan.md) · [reproduce.py](./modules/m5_online_safety_filters/scripts/reproduce.py) |

*Audited theorem accounting:* Modules 1 and 2 record `#print axioms` audits over their generated certificate theorems (`36` and `50`, respectively), whereas Modules 3, 4, and 5 record `#print axioms` audits over both foundation and generated public theorems (`64`, `59`, and `36`, respectively). Every module reports exact `lean_status` (`verified` vs. `not_run`) per emitted certificate rather than overclaiming kernel coverage.

---

## Normative Sidecar Contract Architecture

FormalChemLab communicates across modules and sibling repositories exclusively through **`14` Draft 2020-12 JSON Schemas** with strict `additionalProperties: false`, exact rational encodings, and **zero mutation** of `FormalChem`, `FormalChemGen`, or `FormalControl`:

| Layer | Count | Exact Rational Encoding | Normative `@1` Schemas |
| :--- | :---: | :--- | :--- |
| **Module 0 (Immutable Core)** | `6` | Exact rational strings (`"p/q"`) | [`mechanism_ref@1`](./modules/m2_falsification_oed/schemas/mechanism_ref.v1.schema.json), [`parameter_interval@1`](./modules/m2_falsification_oed/schemas/parameter_interval.v1.schema.json), [`observable_observation@1`](./modules/m2_falsification_oed/schemas/observable_observation.v1.schema.json), [`model_discrepancy_cert@1`](./modules/m2_falsification_oed/schemas/model_discrepancy_cert.v1.schema.json), [`discrimination_task@1`](./modules/m2_falsification_oed/schemas/discrimination_task.v1.schema.json), [`discrimination_result@1`](./modules/m2_falsification_oed/schemas/discrimination_result.v1.schema.json) |
| **Module 3 (Additive)** | `2` | Reduced integer pairs `{"num", "den"}` | [`guardrail_spec@1`](./modules/m3_physics_guardrails/schemas/guardrail_spec.v1.schema.json), [`guardrail_cert@1`](./modules/m3_physics_guardrails/schemas/guardrail_cert.v1.schema.json) |
| **Module 4 (Additive)** | `3` | Reduced integer pairs `{"num", "den"}` | [`protocol_spec@1`](./modules/m4_protocol_as_proof/schemas/protocol_spec.v1.schema.json), [`protocol_cert@1`](./modules/m4_protocol_as_proof/schemas/protocol_cert.v1.schema.json), [`protocol_ag_contract@1`](./modules/m4_protocol_as_proof/schemas/protocol_ag_contract.v1.schema.json) |
| **Module 5 (Additive)** | `3` | Reduced integer pairs `{"num", "den"}` | [`safety_filter_spec@1`](./modules/m5_online_safety_filters/schemas/safety_filter_spec.v1.schema.json), [`runtime_monitor_cert@1`](./modules/m5_online_safety_filters/schemas/runtime_monitor_cert.v1.schema.json), [`fallback_event@1`](./modules/m5_online_safety_filters/schemas/fallback_event.v1.schema.json) |

All six immutable Module 0 schemas defined in [docs/m0_baseline.md](./docs/m0_baseline.md) (Section 4.2) remain unchanged across downstream modules. Module 4's `protocol_ag_contract@1` provides the explicit compile-time-to-runtime assume–guarantee handoff consumed directly by Module 5 alongside Module 1's `model_discrepancy_cert@1`.

---

## Reproducibility & Scope Note

Each module reproduces end-to-end on CPU from its tracked data slices (`<= 300 KB` per file) using `uv` and Lean 4 `v4.36.0`:

```bash
# Choose any module directory:
#   modules/m1_uncertainty
#   modules/m2_falsification_oed
#   modules/m3_physics_guardrails
#   modules/m4_protocol_as_proof
#   modules/m5_online_safety_filters
cd modules/<module_dir>
uv sync
uv run python scripts/reproduce.py

# Optional standalone Lean 4 v4.36.0 kernel build inside any module:
cd lean && lake build
```

> **Feasibility-Prototype Scope**: Modules 1–5 are **reproducible, end-to-end formally verified feasibility prototypes** validated within declared physical assumptions, operating windows, sensor noise models, and dataset slices. They do **not** constitute all-regime industrial safety certification and never replace physical relief devices, hardware interlocks, or site Environmental Health and Safety (EHS) qualification.

---

## Governance, Review & License

- [GOVERNANCE.md](./GOVERNANCE.md) — Repository stewardship, two-tier quality/promotion model, and ecosystem boundaries
- [DECISION_MAKING.md](./DECISION_MAKING.md) — Tiered change-control gates, anti-weakening invariant, and versioning policy
- [roadmap/README.md](./roadmap/README.md) — Human-steered thematic research roadmap (`observability-and-non-identifiability`, `verified-feasibility-prototypes`, and `chemlib-v05-integration`)
- [review/rubrics/README.md](./review/rubrics/README.md) — Short-circuiting adversarial review rubrics (correctness & axioms, physical/experimental fidelity, feasibility scope & honesty)
- [ROADMAP.md](./ROADMAP.md) — Sequential `Module 0` through `Module 5` v1.0 milestone index
- [AI-POLICY.md](./AI-POLICY.md) — Epistemic rigor, provenance, and verification policy
- [CONTRIBUTING.md](./CONTRIBUTING.md) — Contribution, clean-room licensing, and review workflow guidelines
- [LICENSE](./LICENSE) — Licensed under the Apache License 2.0
