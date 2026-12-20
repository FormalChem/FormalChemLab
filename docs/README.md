# FormalChemLab Documentation

This hub organizes the FormalChemLab `v2.0.0` documentation following the Diátaxis structure: tutorials for learning the workflow, reference material for architecture and contracts, and preserved `v1.0.0` module archives kept in place so existing links remain valid.

## Active `v2.0.0` Guides & Reference

| Goal | Document | Role |
| --- | --- | --- |
| Install the package and run the CLI and Python API | [Quickstart: CLI & Python API](quickstart.md) | Tutorial / how-to |
| Understand package layers, the 25-schema registry, protocol compilers, the `FormalChemGen` bridge, and the verification contract | [Architecture Reference `v2.0.0`](architecture_v2.0.md) | Reference |
| Track completed `v2.0.0` capabilities alongside the `v1.0` modules | [ROADMAP.md](../ROADMAP.md) | Roadmap |
| Browse the thematic research tracks | [roadmap/README.md](../roadmap/README.md) | Research roadmap |
| Read the Chinese homepage | [README.zh-CN.md](../README.zh-CN.md) | Overview |

## Completed `v1.0` Benchmark Suite (Modules 1–5)

The five modules below are reproducible, end-to-end formally verified feasibility prototypes preserved unchanged since tag `v1.0.0`. Module 0 defines the baseline landscape and the six immutable `@1` schemas in [m0_baseline.md](m0_baseline.md).

| Module | Benchmark domains | Audited Lean 4 theorems | Documentation | Reproduction |
| --- | --- | :---: | --- | --- |
| Module 1 | ReSpecTh Arrhenius kinetics, PEM/AEM electrolysis, exothermic CSTR | `36` | [README](../modules/m1_uncertainty/README.md) · [Fidelity Review](../modules/m1_uncertainty/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m1_uncertainty/scripts/reproduce.py) |
| Module 2 | MoVTeNb ODHE, PEMWE/NiFe LDH OER, BFF83 sequential OED | `50` | [README](../modules/m2_falsification_oed/README.md) · [Fidelity Review](../modules/m2_falsification_oed/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m2_falsification_oed/scripts/reproduce.py) |
| Module 3 | Grambow DFT reactions, RMG Wegscheider/Hess cycles, rMD17 uracil MLIP | `64` | [README](../modules/m3_physics_guardrails/README.md) · [Fidelity Review](../modules/m3_physics_guardrails/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m3_physics_guardrails/scripts/reproduce.py) |
| Module 4 | Zenodo XDL synthesis, CAMEO/PubChem incompatibility, exothermic CSTR SOP | `59` | [README](../modules/m4_protocol_as_proof/README.md) · [Fidelity Review](../modules/m4_protocol_as_proof/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m4_protocol_as_proof/scripts/reproduce.py) |
| Module 5 | Exothermic CSTR filter, 20-h AEM durability, distillation mini-plant | `36` | [README](../modules/m5_online_safety_filters/README.md) · [Fidelity Review](../modules/m5_online_safety_filters/FIDELITY_REVIEW.md) | [reproduce.py](../modules/m5_online_safety_filters/scripts/reproduce.py) |

Total audited Lean 4 `v4.36.0` theorems: `36 + 50 + 64 + 59 + 36 = 245`. Each module reproduces end to end on CPU from tracked data slices (`<= 300 KB` per file):

```bash
cd modules/<module_dir>
uv sync
uv run python scripts/reproduce.py
```

Add `--skip-lean` to run only the Python pipelines and JSON contract checks. For a standalone kernel build, run `cd lean && lake build` inside the module directory with Lean `v4.36.0` on `PATH`.

## Governance & Review

- [GOVERNANCE.md](../GOVERNANCE.md) — repository stewardship, two-tier quality and promotion model, and ecosystem boundaries.
- [DECISION_MAKING.md](../DECISION_MAKING.md) — Tier 1–3 change-control gates, anti-weakening invariant, and versioning policy.
- [CONTRIBUTING.md](../CONTRIBUTING.md) — contribution workflow, clean-room provenance, and review expectations.
- [AI-POLICY.md](../AI-POLICY.md) — immutable statements, evidence-versus-proof separation, and zero-fabrication policy.
- [review/rubrics/README.md](../review/rubrics/README.md) — short-circuiting adversarial review rubrics.

## Historical Design & Milestone Plans

The documents below are preserved as planning and baseline archives for provenance. For current `v2.0.0` behavior, use [architecture_v2.0.md](architecture_v2.0.md) and [quickstart.md](quickstart.md).

| Document | Role |
| --- | --- |
| [m0_baseline.md](m0_baseline.md) | Module 0 landscape audit and immutable core `@1` schema baseline |
| [m1_uncertainty_plan.md](m1_uncertainty_plan.md) | Module 1 research plan (uncertainty, intervals, discrepancy) |
| [m2_falsification_oed_plan.md](m2_falsification_oed_plan.md) | Module 2 research plan (falsification and OED) |
| [m3_physics_guardrails_plan.md](m3_physics_guardrails_plan.md) | Module 3 research plan (physics guardrails) |
| [m4_protocol_as_proof_plan.md](m4_protocol_as_proof_plan.md) | Module 4 research plan (protocol-as-proof) |
| [m5_online_safety_filters_plan.md](m5_online_safety_filters_plan.md) | Module 5 research plan (online safety filters) |
| [v2_refactor_architecture_plan.md](v2_refactor_architecture_plan.md) | `v2.0` refactoring design plan superseded by the implemented package |
| [v2_spike_report.md](v2_spike_report.md) | `PR-V2-1` Lean 4 dual-target build spike report |

## Reading Paths

| If you want to... | Start with | Then read |
| --- | --- | --- |
| Run FormalChemLab in five minutes | [Quickstart](quickstart.md) | [Architecture Reference](architecture_v2.0.md) |
| Audit contracts and compiler invariants | [Architecture Reference](architecture_v2.0.md) | [GOVERNANCE.md](../GOVERNANCE.md), [Review Rubrics](../review/rubrics/README.md) |
| Reproduce the `v1.0` benchmarks | Module 1–5 table above | [ROADMAP.md](../ROADMAP.md) |
| Propose a new capability | [roadmap/README.md](../roadmap/README.md) | [DECISION_MAKING.md](../DECISION_MAKING.md) |

## Command-Line Quick Reference

| Command | Purpose |
| --- | --- |
| `formalchemlab info` | Show version, schema counts, pinned Chemlib module count, and protocol domains |
| `formalchemlab demo-protocol --domain {electrochem,pulsed,fixed-bed} [--out DIR]` | Compile a simulated protocol, validate all three `@2` contracts, and confirm fault rejection |
| `formalchemlab validate PATH [--system-id ID]` | Validate a FormalChemLab contract or external `FormalChemGen` `system_ref@2` |
| `formalchemlab migrate PATH --system-id ID --provenance-tier TIER [--out FILE]` | Upgrade a frozen `@1` contract to `@2` with explicit provenance and linked digests |
| `formalchemlab reconcile SYSTEM_REF PROTOCOL [--out FILE]` | Compare a `FormalChemGen` `system_ref@2` with a `protocol_ag_contract@2` |

Return to the [project README](../README.md).
