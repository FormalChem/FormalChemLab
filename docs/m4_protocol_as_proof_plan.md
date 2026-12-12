# Module 4 Research Plan: Protocol-as-Proof (Formal Chemical SOP Compiler)

> **Status**: Planned research and prototype design (grounded in [docs/m0_baseline.md](m0_baseline.md), [docs/m1_uncertainty_plan.md](m1_uncertainty_plan.md), [docs/m2_falsification_oed_plan.md](m2_falsification_oed_plan.md), [docs/m3_physics_guardrails_plan.md](m3_physics_guardrails_plan.md), and the verified Module 1–3 implementations under [modules/m1_uncertainty/README.md](../modules/m1_uncertainty/README.md), [modules/m2_falsification_oed/README.md](../modules/m2_falsification_oed/README.md), and [modules/m3_physics_guardrails/README.md](../modules/m3_physics_guardrails/README.md)).  
> **Governance**: Governed by [AI-POLICY.md](../AI-POLICY.md), [ROADMAP.md](../ROADMAP.md), and the [Apache-2.0 License](../LICENSE).  
> **Scope Boundary**: This plan defines the literature positioning, clean-room legal and dataset boundaries, typed `ChemSOP-IR` small-step operational semantics, six global safety invariants, three additive Draft 2020-12 JSON schemas, Lean 4 `v4.36.0` kernel verification architecture, three-case benchmark prototype suite, directory layout, and six measurable acceptance criteria for Module 4 (`modules/m4_protocol_as_proof/`). Module 4 does **not** modify any sibling repository (`FormalChem/FormalChem`, `FormalChem/FormalChemGen`, `FormalControl/FormalControl`), does **not** alter the six immutable Module 0 `@1` schemas in [docs/m0_baseline.md](m0_baseline.md) Section 4.2, and does **not** alter Module 3's two `@1` schemas (`guardrail_spec@1`, `guardrail_cert@1`).

---

## Status Ledger: Verified Foundations vs. Planned Module 4 Components

In accordance with [AI-POLICY.md](../AI-POLICY.md), the ledger below strictly separates verified upstream and Module 1–3 artifacts from audited upstream gaps and planned Module 4 deliverables.

| Component | Repository / Path | Current Status |
| :--- | :--- | :--- |
| Exact rational interval arithmetic, Gronwall trajectory tubes, robust-CBF budget lemmas, and Target C Henson–Seborg `ExothermicCSTR` local certified hold envelope (`cert_id = "cstr-single_hold"`, domain `[12/25, 51/100] mol/L x [353, 357] K`, `T_max = 365 K`, applied jacket `[579/2, 581/2] K`, $\delta = 127180493/100000000 \approx 1.2718\ \text{K/min}$, $d_X = 11946171/20000000 \approx 0.5973\ \text{K}$, local slack $891398760861647119/239000000000000000 \approx +3.7297\ \text{K/min}$, held margin $373394513051647119/239000000000000000 \approx +1.5623\ \text{K/min}$; global cert `"cstr-full"` on `[1/4, 9/10] x [320, 365] K` rejected with $\delta = 20802683/312500 \approx 66.5686\ \text{K/min}$, $d_X = 34153169/12500000 \approx 2.7323\ \text{K}$, slack $-6560747382673914731/74687500000000000 \approx -87.8426\ \text{K/min}$) | `FormalChemLab`: `modules/m1_uncertainty/lean/CertFoundations.lean`, `modules/m1_uncertainty/src/target_c_cstr.py`, `modules/m1_uncertainty/data/manifest_c.json`, `modules/m1_uncertainty/reports/target_c_audit.json` | **Existing / Verified** (Module 1; zero `sorry`, zero `native_decide`, standard axioms only) |
| Verified rational branch-and-bound subdivision and Lean 4 `v4.36.0` `module` certificate pipeline | `FormalChemLab`: `modules/m2_falsification_oed/` | **Existing / Verified** (Module 2; zero `sorry`, zero `native_decide`, standard axioms only) |
| Class I exact integer stoichiometry & charge conservation (`stoich_imbalance_refutes_balanced`, `row_sign_refutes_pos_balancing`), reduced integer-pair rational JSON encoding, and additive `guardrail_spec@1` / `guardrail_cert@1` schemas | `FormalChemLab`: `modules/m3_physics_guardrails/` | **Existing / Verified / Immutable** (Module 3; never mutated by Module 4) |
| Six immutable Draft 2020-12 `@1` JSON Schemas (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) | `FormalChemLab`: [docs/m0_baseline.md](m0_baseline.md) Section 4.2 | **Existing / Immutable** (never mutated by Module 4) |
| `ExothermicCSTR.vectorField` benchmark definition & `cbfResidual` barrier anchor pinned by Module 1 Target C | `FormalControl/FormalControl` (commit `cb298e6018301cc8ae07d4428750f751ffae3a71`, pinned in `manifest_c.json` / `target_c_audit.json`): `ControlPaperLib/Applications/Benchmarks.lean#ExothermicCSTR.vectorField`, `ControlPaperLib/Safety/ControlBarrierFunctions.lean#cbfResidual` | **Existing / Verified** (upstream, read-only; zero `sorry`, zero `native_decide`) |
| In-kernel decidable rational box-invariance checker (`CSTRParams`, `cstrExample`, `cstrFaceCheck`, `cstrRateBounds`, `cstrBoxSafety`, `cstr_box_invariance_of_certificate`) discharged by `attribute [local semireducible] Rat.add Rat.mul Rat.inv` + plain `decide` | `FormalControl/FormalControl` (HEAD `31578b895c2adef39962ae1d083af10fedde10d7`, audited read-only 2026-12-13, Lean `v4.36.0`): `ControlPaperLib/CertificateCheckers/Core.lean`, `Papers/CertifiedEngineering/{Statement,Proof}.lean` | **Existing / Verified** (upstream, read-only; zero `sorry`, zero `native_decide`) |
| Sampled-data ZOH-CBF, digital assumptions, observer dropout separation, and non-Zeno event-trigger schedules (`cbf_piecewise_invariance`, `periodic_cbf_invariance`, `robust_cbf_residual_nonneg_of_lipschitz`, `halfSpaceSafetyFilter_feasible`, `sampledDataCBF_zoh_interSample_invariance`, `sampledDataCBF_digital_assumptions_invariance`, `observer_based_cbf_safety_separation_with_dropouts`, `EventTriggerSchedule`, `HasUniformMIET`, `IsZenoFree`, `isZenoFree_of_hasUniformMIET`) | `FormalControl/FormalControl` (HEAD `31578b895c2adef39962ae1d083af10fedde10d7`, audited read-only 2026-12-13, Lean `v4.36.0`): `ControlPaperLib/Safety/ControlBarrierFunctions.lean`, `ControlPaperLib/DigitalImplementation/{Assumptions,EventAndQuantization}.lean`, `Papers/SampledDataCBF/Statement.lean`, `Papers/ObserverSafetySeparation/Statement.lean` | **Existing / Verified** (upstream, read-only; note `halfSpaceSafetyFilter_feasible` covers a single half-space and does not enforce actuator saturation by itself) |
| Multi-phase box chaining ($B_k^{\text{exit}} \subseteq B_{k+1}^{\text{entry}}$ via `RatBox.contains`) across sequential SOP phases | `FormalControl/FormalControl` | **Verified Upstream Gap** (to be formalized locally in Module 4 `ProtocolFoundations.lean`) |
| Assume–Guarantee contract layer & formal chemical SOP operational state machine | `FormalControl/FormalControl` & `FormalChem/FormalChem` | **Verified Upstream Gap** (to be formalized locally in Module 4 `ProtocolFoundations.lean` and `protocol_ag_contract@1`) |
| Coupling per-phase constant-$T_c$ box invariance (`cstr_box_invariance_of_certificate`) with sampled-data CBF, delay/dropout budgets, and vector-field model discrepancy $\delta$ | `FormalControl/FormalControl` (`cstr_box_invariance_of_certificate` is autonomous per-phase constant $T_c$ without sampling/CBF or $\delta$) | **Verified Upstream Gap** (bridged by anchoring Case 4C on Module 1 Target C's certified Henson–Seborg local hold envelope and exporting explicit ZOH-CBF/dropout obligations to Module 5 via `protocol_ag_contract@1`) |
| Clean-room XDL-to-`ChemSOP-IR` compiler, NOAA CAMEO / PubChem clean-room incompatibility rulebase, three additive schemas (`protocol_spec@1`, `protocol_cert@1`, `protocol_ag_contract@1`), `ProtocolFoundations.lean` + `GeneratedProtoCertA/B/C.lean`, Cases 4A–4C, tracked audits (`reports/`), and `FIDELITY_REVIEW.md` | `FormalChemLab`: `modules/m4_protocol_as_proof/` | **Planned** (Module 4 deliverable) |

---

## 1. Literature Context, Legal/License Boundaries & Core Contribution

### 1.1 Audited Protocol DSLs, SDL Orchestrators & Formal Verification Precedents (2019–2026)

A live audit of experimental protocol languages, self-driving laboratory (SDL) orchestrators, and neuro-symbolic safety verifiers (conducted 2026-12-13, refining [docs/m0_baseline.md](m0_baseline.md) Section 3) establishes a sharp capability gap: existing tools check XML/JSON syntax, fluidic connectivity, container capacities, or statistical LLM heuristics, but none compiles macroscopic wet-lab standard operating procedures (SOPs) into machine-checked operational proofs covering stoichiometry, transitive residue contamination, thermal/boiling-point pressure bounds, and reactor control-handoff contracts.

| System / Tool | Reference | Audited License | Audited Scope & Exact Gap Addressed by Module 4 |
| :--- | :--- | :--- | :--- |
| **XDL / Chemputer** | Steiner et al. (*Science* 2019, `10.1126/science.aav2211`); Mehr et al. (*Science* 2020, `10.1126/science.abc2986`); `gitlab.com/croningroup/chemputer/xdl` | `AGPL-3.0` / commercial dual (**excluded** from bundling/importing) | Validates fluidic hardware-graph topology, `max_volume`, and basic step parameters via `SanityCheck`; does **not** prove stoichiometric balance, mixture incompatibility, transitive vessel taint, sealed boiling-point pressure safety, or reactor thermal runaway envelopes. Module 4 writes a clean-room Python XML parser for `CC-BY-4.0` Zenodo `.xdl` deposits without importing any `AGPL-3.0` code. |
| **Autoprotocol** | `github.com/autoprotocol/autoprotocol-python` | `BSD-3-Clause` | Validates JSON schema, well indices, and liquid-handling volumes; hardware safety enforcement lives in a closed backend without chemical reactivity semantics. |
| **LabOP** | RDF / SBOL3 lab protocol specification | `MIT` | Semantic protocol interchange graph without formal operational semantics or static chemical-hazard proofs. |
| **PyLabRobot** | Wierenga et al. (*Device* 2023, `10.1016/j.device.2023.100111`) | `MIT` | Active liquid-handling SDK with transactional volume and tip trackers; no reagent compatibility, thermal, or stoichiometry verification. |
| **SiLA 2** | `gitlab.com/SiLA2/sila_base` | `MIT` | Device RPC and typed parameter `Constraints` standard; does not model multi-step chemical protocol state transitions. |
| **AlabOS** | Fei et al. (*Digital Discovery* 2024, `10.1039/D4DD00129J`) | `MIT` | Exclusive equipment reservation preventing multi-task scheduling deadlocks; does not verify chemical state safety. |
| **ChemOS 2.0** | Sim et al. (*Matter* 2024, `10.1016/j.matt.2024.04.022`) | No root `LICENSE` file *(live-audit update vs. M0 table; treat as restricted until clarified)* | SiLA 2-based SDL orchestrator without formal protocol compilation or chemical hazard proofs. |
| **CLAIRify** | Skreta et al. (2023, `arXiv:2303.14100`) | `MIT` | Iterative syntax and resource verifier for LLM-generated lab code; checks syntactic/resource errors rather than chemical incompatibility, taint, or reactor thermodynamics. |
| **ORGANA** | Darvish et al. (*Matter* 2025, `10.1016/j.matt.2024.10.015`, `arXiv:2401.06949`) | `unknown` | Automated chemistry scheduling and assistant pipeline without formal operational safety proofs. |
| **BPL / BPL-COGEN** | Song et al. (bioRxiv 2026, `10.64898/2026.05.05.720956`) | Public repo `unknown` | Typed bio-protocol prototype tracking physical units and state; targets biological workflows without reactive chemical incompatibility or exothermic reactor A–G handoffs. |
| **LabGuard** | Yang et al. (June 2026, `arXiv:2606.31045`) | Paper `CC-BY-4.0`; code `unknown` | Statistical LLM safety grounding achieving `~79.4%` F1 and reducing unsafe robot executions from `39.5%` to `23.8%`, leaving nearly a quarter of unsafe executions unblocked and offering zero static proof. |
| **MolLean** | Li & Bian (Oct 2026, `arXiv:2610.20459`) | Paper `CC-BY-4.0`; repo software license `unknown` | Lean verification of single-molecule graph edits during LLM reasoning; does not model macroscopic SOPs, equipment state machines, vessel taint, or reactor thermodynamics. |

### 1.2 2024–2026 LLM Lab-Safety Benchmarks & Five Recurring Operational Failure Modes

Empirical evaluations across **WMDP (`WMDP-Chem`)** (`arXiv:2403.03218`), **SciSafeEval** (`arXiv:2410.03769`), **LabSafety Bench** (`arXiv:2410.14182`; *Nature Machine Intelligence* 2026, `10.1038/s42256-025-01152-1`), **ChemSafetyBench** (`arXiv:2411.16736`), and **SoSBench** (`arXiv:2505.21605`) demonstrate that LLM planners still generate operationally dangerous procedures when translating literature or free-form goals into executable lab steps. Five recurring operational failure modes emerge directly from these benchmarks and define Module 4's formal specification:

1. **Incompatible reagent mixing & unwashed-vessel residue contamination**: Direct mixing of incompatible reactive groups (e.g., strong acids with cyanides, hypochlorites, or azides) or reusing a vessel holding trace acidic/aqueous/oxidizing residue without an intervening verified-compatible wash.
2. **Omitted cooling / unsafe quench & wrong order of addition**: Quenching reactive hydrides, organometallics, or strongly exothermic mixtures without an active cooling jacket, ceiling temperature guard, vent path, or controlled addition rate/order (e.g., adding water rapidly into neat acid or metal hydride rather than slow inverse/cooled addition).
3. **Cumulative vessel overfill & negative-volume transfers**: Multi-step additions or transfers exceeding `maxVolume_mL`, or drawing volume from an empty or under-filled source vessel.
4. **Gas evolution or heating above solvent boiling point in sealed unvented vessels**: Heating a closed reactor above the lowest constituent boiling point $T_{\text{bp}}$ or executing a gas-evolving reaction/quench while `vented == false`, creating overpressurization hazards.
5. **Omitted inert purge before pyrophoric / water-reactive additions**: Introducing air-sensitive or water-sensitive reagents (e.g., `n-BuLi`, `LiAlH4`, `NaH`, `SOCl2`) into vessels still under `Air` atmosphere or tainted with protic/aqueous residue.

### 1.3 Clean-Room Rulebase & Dataset Licensing Discipline (`Apache-2.0` Compliance)

To keep FormalChemLab strictly `Apache-2.0`-clean and legally redistributable, Module 4 enforces an explicit three-tier data and rulebase licensing boundary:

1. **Permissive Zenodo XDL Deposits (`CC-BY-4.0`) & Optional `MIT` Fixtures**:
   - `10.5281/zenodo.15080399` (Cronin et al. 2025 Molecular Machines XDL + hardware graphs): 7 files totaling `129,410 B` — 4 real `.xdl` synthesis procedures and 3 hardware graph JSON files.
   - `10.5281/zenodo.15235814`: `36,524 B` (`XDL-Blueprints-Procedures.zip`) for blueprint/procedure structural cross-checking.
   - `10.5281/zenodo.3955107`: `200,405 B` (*Science* 2020 `misc-data.zip`) for XDL schema and benchmark reference.
   - `ac-rad/xdl-generation` (`MIT`): optional minimal verifier fixtures and natural-language fault-prompt reference (audited in Step 1 before any inclusion).
   - **Clean-room parser & XML hardening rule**: Module 4 parses untrusted `.xdl` XML strictly via Python's standard library (`xml.etree.ElementTree`) into `ChemSOP-IR`, enforcing a hard `<= 300 KB` input file size cap and explicit pre-parse rejection of any `<!DOCTYPE` or `<!ENTITY` declaration to prevent XML entity-expansion (billion-laughs) and XXE attacks. It **never** imports, forks, or bundles `gitlab.com/croningroup/chemputer/xdl` (`AGPL-3.0`).
2. **NOAA CAMEO Chemicals (`17 U.S.C. § 105` US Government Public Domain) — Strict Clean-Room Subset Exclusion**:
   - Module 4 uses **only** NOAA-authored US federal government public-domain reactive-group definitions and pairwise reactivity predictions across NOAA's 68 reactive groups.
   - **Strict Clean-Room Exclusion**: Module 4 excludes all five third-party copyrighted subsets bundled inside the NOAA CAMEO web application: **(1) CAS Registry Numbers, commercial synonyms, and formulas**, **(2) NFPA 704 ratings**, **(3) AEGLs**, **(4) ERPGs**, and **(5) DuPont protective clothing data**.
   - Every reagent in Module 4's rulebase is keyed exclusively by **IUPAC name**, **InChIKey**, and **PubChem CID** (zero CAS numbers anywhere in tracked rulebase files).
3. **PubChem PUG-View Standardized UN GHS H-Codes & Physical Properties**:
   - Module 4 queries standardized factual UN GHS H-code identifiers (`H250`, `H260`, `H271`, `H272`, `H290`, `H314`, `H330`, etc.) and boiling/flash points with per-record provenance (CID, retrieval metadata, and SHA-256 digest).
   - Module 4 **never** bulk-redistributes copyrighted ECHA narrative descriptions or NITE-CMC regulatory tables.
   - **Explicit Missing-Data Handling ([AI-POLICY.md](../AI-POLICY.md) Rule 4)**: Live API gaps — specifically verified `HTTP 404` responses such as `sodium hydride` (`CID 24758`, lacking a PubChem PUG-View GHS block) — MUST be tagged explicitly (e.g., `pubchem_ghs_status = "http_404_missing"`) and resolved only via explicitly attributed public harmonized classifications (such as EU CLP Annex VI harmonized `H260`, citing exact official regulatory source) or left `unknown`, never silently fabricated.
4. **Explicitly Excluded Sources (Never Tracked, Imported, or Bundled)**:
   - `gitlab.com/croningroup/chemputer/xdl` (`AGPL-3.0` / commercial dual)
   - `ord-data` (`CC-BY-SA-4.0` ShareAlike)
   - `Opentrons/Protocols` (`license=None`)
   - `NFPA 704` (copyrighted standard)
   - *Bretherick's Handbook of Reactive Chemical Hazards* (Elsevier commercial copyright)

### 1.4 Module 4 Core Contribution

Module 4 delivers a **zero-actuation, proof-carrying chemical SOP compiler (`Protocol-as-Proof`)** with three tightly coupled contributions:

1. **Typed `ChemSOP-IR` Small-Step Operational Semantics**: Lowers real `.xdl` synthesis files and structured protocol JSONs into a typed state machine over exact rationals (`fractions.Fraction` / Lean `ℚ`), tracking vessel volumes, temperatures, exact ideal-gas headspace moles and pressures, atmospheres, vents, stock concentrations, phase-tagged stoichiometry, and monotonic residue taint across every step.
2. **In-Kernel Lean 4 `v4.36.0` Decidable Soundness, Completeness & Counterexample Refutation**: Follows `FormalControl`'s verified in-kernel checker pattern (`decide` / step-wise rational lemmas with zero `sorry`, zero custom `axiom`, zero `native_decide`) using `Except`-based witness checkers to prove positive execution safety (`checkTrace_sound`), completeness (`checkTrace_complete`), exact counterexample refutation (`checkTrace_reject_sound`), monotonic taint propagation (`taint_monotone_without_clean`), multi-phase box chaining (`phase_chain_box_sound`), linked discrepancy-certificate domain and residual soundness (`box_residual_domain_sound`), Stoessel thermal criticality (`stoessel_criticality_sound`), and ZOH-CBF handoff margin adequacy (`ag_handoff_margin_sound`).
3. **Normative Module 4 → Module 5 Assume–Guarantee Handoff Contract (`protocol_ag_contract@1`)**: Bridges discrete compile-time SOP compilation with continuous exothermic reactor control, explicitly partitioning compile-time static guarantees from runtime sensor/actuator/discrepancy obligations discharged by Module 5.

---

## 2. `ChemSOP-IR` Formal Operational Semantics, Six Safety Invariants & Assume–Guarantee Split

### 2.1 Two-Tier Compiler Architecture

Following FormalChemLab's two-tier trust boundary, untrusted protocol sources (real `.xdl` synthesis procedures, LLM-generated SOP proposals, or multi-phase reactor recipes) are parsed in Python into canonical exact-rational `ChemSOP-IR`, checked against the clean-room reagent/incompatibility catalog and reactor bounds, and lowered into standalone Lean 4 `v4.36.0` certificate modules verified independently by the Lean kernel.

```mermaid
flowchart LR
    SRC["Protocol Input (CC-BY-4.0 XDL XML / Structured SOP JSON / LLM Proposal)"] --> PARSE["Clean-Room Parser (stdlib XML / JSON -> ChemSOP-IR)"]
    CAT["Clean-Room Rulebase (NOAA CAMEO 68-RG Public Domain + PubChem UN GHS H-Codes)"] --> COMP["Stage 1: Exact-Rational Small-Step Checker (Python Fraction)"]
    SPEC["protocol_spec@1 (Hardware Graph, Policy Flags, Manifest SHA-256)"] --> COMP
    PARSE --> COMP
    COMP -->|"Invariant Violated at Step k"| REJ["Compile-Time Reject (Zero Actuation + Counterexample Witness)"]
    COMP -->|"All Steps Safe"| SAFE["Safe Trace + Optional Multi-Phase Reactor A-G Bundle"]
    REJ --> LEAN["Stage 2: Lean 4 v4.36.0 Kernel Checker (ProtocolFoundations.lean)"]
    SAFE --> LEAN
    M1["Module 1 CertFoundations.lean (RatInterval, CBF Margin)"] --> LEAN
    M3["Module 3 GuardrailFoundations.lean (Class I E*nu = 0)"] --> LEAN
    FCTRL["FormalControl (Read-Only Reference: RatBox, cstrFaceCheck, ZOH-CBF)"] -.->|"Bridge Specification"| LEAN
    LEAN --> CERT["protocol_cert@1 + Tracked Audits (reports/)"]
    LEAN --> AG["protocol_ag_contract@1 (Handoff to Module 5 Online Safety Filter)"]
```

### 2.2 Typed Chemical SOP Intermediate Representation (`ChemSOP-IR`)

All physical quantities in `ChemSOP-IR` are exact rationals ($\mathbb{Q}$) in fixed SI/laboratory units (`mL`, `mL/min`, `K`, `kPa`, `min`, `mol`, `g/mol`, `g/mL`), eliminating binary floating-point rounding drift between Python simulation and Lean kernel verification.

#### 1. Hardware Graph, Vessel State & Exact-Rational Headspace Pressure Model
A laboratory apparatus is a finite map over vessel identifiers $v \in V$:
- **Static vessel capabilities** (`VesselCap(v)`):
  $$\bigl(V_v^{\max},\; T_v^{\min},\; T_v^{\max},\; P_v^{\max},\; u_{\min,v},\; u_{\max,v},\; \text{hasVent}_v,\; \text{hasJacket}_v,\; \text{hasInertPurge}_v\bigr)$$
  with $V_v^{\max} > 0$, $0 < T_v^{\min} \le T_v^{\max}$, $P_v^{\max} > 0$, hardware jacket saturation bounds $0 < u_{\min,v} \le u_{\max,v}$ (for any vessel with $\text{hasJacket}_v = \texttt{true}$; also declarable via `assumed_hardware_limits`), and boolean hardware flags.
- **Dynamic vessel state** (`VesselState(v)`):
  $$\bigl(V_v,\; T_v,\; P_v,\; n_{\text{gas},v},\; \text{atm}_v,\; \text{vented}_v,\; \text{jacketOn}_v,\; T_{c,v},\; \text{contents}_v,\; \text{taint}_v,\; \text{phase}_v\bigr)$$
  where $V_v \in \mathbb{Q}_{\ge 0}$ is current liquid volume (`mL`), $V_{\text{head},v} = V_v^{\max} - V_v \in \mathbb{Q}_{\ge 0}$ is headspace volume (`mL`), $T_v \in \mathbb{Q}_{>0}$ is temperature (`K`), $P_v \in \mathbb{Q}_{>0}$ is headspace pressure (`kPa`), $n_{\text{gas},v} \in \mathbb{Q}_{\ge 0}$ is the exact-rational headspace gas mole tracker (`mol`), $\text{atm}_v \in \{\texttt{Air}, \texttt{Inert}\}$, $\text{vented}_v, \text{jacketOn}_v \in \mathbb{B}$, $T_{c,v} \in \mathbb{Q}_{>0}$ is active jacket setpoint (`K`), $\text{contents}_v : \text{ReagentId} \to \mathbb{Q}_{\ge 0}$ tracks exact species molar inventory (`mol`), $\text{taint}_v \subseteq \text{RG}$ tracks accumulated reactive-group residue taint, and $\text{phase}_v \in \text{Option}(\text{PhaseId})$ tracks the active reactor control phase (initialized to `some "P0_PreCheck"` at $t = 0$ in multi-phase reactor SOPs matching `phases[0].t_start_min == 0`, and `none` in non-reactor protocols).
- **Exact-rational ideal-gas headspace pressure evolution**: Using exact rational constants $P_{\text{atm}} = 101325/1000 = 4053/40\ \text{kPa}$ and $R_{\text{gas}} = 831446/100000\ \text{kPa}\cdot\text{L/(mol}\cdot\text{K)}$ (equivalently $R_{\text{gas,mL}} = 8314460/1000 = 415723/50\ \text{kPa}\cdot\text{mL/(mol}\cdot\text{K)}$):
  - **Vented vessel (`vented_v == true`)**: On every transition (including `Add`, `HeatChill`, `Evaporate`, and gas-evolving `React` / `ControlledQuench` with $\Delta n_{\text{gas}} \ge 0$), pressure remains fixed at ambient $P_v' = P_{\text{atm}} = 4053/40\ \text{kPa}$, headspace gas moles re-equilibrate to $n_{\text{gas},v}' = P_{\text{atm}} \cdot V_{\text{head},v}' / (R_{\text{gas,mL}} \cdot T_v')$, and any excess gas moles $\Delta n_{\text{vented}} = (n_{\text{gas},v} + \Delta n_{\text{gas}}) - n_{\text{gas},v}'$ are accounted across the open vent boundary under Invariant I2.
  - **Sealed vessel (`vented_v == false`)**: Requires strictly positive headspace $V_{\text{head},v}' = V_v^{\max} - V_v' > 0$ on every transition (`pressure_limit_violation` otherwise), blocks any gas-evolving step (`evolves_gas == true` is unreachable here and rejected by I3 `unvented_gas_evolution`), and updates pressure deterministically over exact $\mathbb{Q}$:
    - `SetVent(v, false)` (sealing): succeeds **only if** $V_{\text{head},v} > 0$, $T_v < \min_{r \in \operatorname{supp}(\text{contents}_v)} T_{\text{bp},r}$, and $P_v \le P_v^{\max}$; initializes $n_{\text{gas},v} := P_{\text{atm}} \cdot V_{\text{head},v} / (R_{\text{gas,mL}} \cdot T_v)$.
    - `Add` (into sealed vessel): shrinks headspace to $V_{\text{head},v}' = V_v^{\max} - (V_v + \text{vol}) > 0$ and compresses trapped gas to $P_v' = n_{\text{gas},v} \cdot R_{\text{gas,mL}} \cdot T_v / V_{\text{head},v}'$.
    - `HeatChill` or non-gas-evolving exothermic `React` (in sealed vessel): scales pressure proportionally with post-state temperature $T_v'$ via $P_v' = n_{\text{gas},v} \cdot R_{\text{gas,mL}} \cdot T_v' / V_{\text{head},v}$.
    - Every step checks $P_v' \le P_v^{\max}$; any breach halts compilation with `pressure_limit_violation`.

#### 2. Clean-Room Typed Reagent Catalog
Each reagent $r \in \mathcal{R}$ carries:
$$\bigl(\text{reagent\_id},\; \text{iupac\_name},\; \text{pubchem\_cid},\; \text{inchikey},\; M_r,\; \rho_r,\; c_{\text{stock},r},\; \text{phase\_tag}_r,\; T_{\text{bp},r},\; \text{rg}_r,\; \text{ghs}_r,\; \text{air\_sens}_r,\; \text{water\_sens}_r,\; \text{protic}_r,\; \vec{e}_r,\; q_r\bigr)$$
where $M_r \in \mathbb{Q}_{>0}$ (`g/mol`), $\rho_r \in \mathbb{Q}_{>0}$ (`g/mL`), $c_{\text{stock},r} \in \text{Option}(\mathbb{Q}_{>0})$ (`mol/L`, non-null for solutions such as `1 M NaCN` or `2.5 M n-BuLi`, `null` for neat liquids/solids), $\text{phase\_tag}_r \in \{\texttt{"org"}, \texttt{"aq"}, \texttt{"solid"}, \texttt{"volatile"}\}$ governs deterministic separation/filtration/evaporation partitioning, $T_{\text{bp},r} \in \mathbb{Q}_{>0}$ (`K`, `null`/`unknown` conservatively treated as failing sealed-heating checks unless explicitly vented), $\text{rg}_r \subseteq \text{RG}$ is the set of NOAA CAMEO public-domain reactive groups, $\text{ghs}_r$ is the set of standardized UN GHS H-code identifiers, $\text{air\_sens}_r, \text{water\_sens}_r, \text{protic}_r \in \mathbb{B}$, $\vec{e}_r : \text{Element} \to \mathbb{Z}_{\ge 0}$ is the exact integer element vector, and $q_r \in \mathbb{Z}$ is formal charge. For any volumetric reagent addition of `vol_mL` of reagent $r$, added moles are computed deterministically as:
$$n_{\text{added}} = \begin{cases} (\text{vol\_mL} / 1000) \cdot c_{\text{stock},r} & \text{if } c_{\text{stock},r} \neq \texttt{null}\ \text{(solution)}, \\ \text{vol\_mL} \cdot \rho_r / M_r & \text{if } c_{\text{stock},r} = \texttt{null}\ \text{(neat liquid)}. \end{cases}$$
**CAS numbers, NFPA ratings, AEGLs, ERPGs, and DuPont fields are strictly absent from the catalog schema.**

#### 3. Typed Primitive SOP Instruction Set
Clean-room lowering maps XDL XML tags (`Add`, `Transfer`, `HeatChill`, `HeatChillToTemp`, `Stir`, `Evaporate`, `Separate`, `Filter`, `WashSolid`, `CleanVessel`, `Purge`, etc.) and structured JSON steps onto 14 typed `ChemSOP-IR` operations:

| Instruction | Parameters | Primary State Transition & Preconditions |
| :--- | :--- | :--- |
| `Purge(v, atm)` | `v`, `atm ∈ {Air, Inert}` | If `atm == Inert`, requires `hasInertPurge_v == true`; sets `atm_v := atm`. |
| `SetVent(v, open)` | `v`, `open : Bool` | If `open == true`, requires `hasVent_v == true`, sets `vented_v := true`, resets `P_v := P_atm`, and equilibrates `n_gas_mol := P_atm * V_head_mL / (R_gas_mL * T_v)`. If `open == false` (sealing), requires `V_head_mL > 0`, $T_v < \min_{r \in \operatorname{supp}(\text{contents}_v)} T_{\text{bp},r}$, and $P_v \le P_v^{\max}$; initializes sealed `n_gas_mol := P_atm * V_head_mL / (R_gas_mL * T_v)`. |
| `EnableJacket(v, Tc_K)` | `v`, `Tc_K : Q` | Requires `hasJacket_v == true` and hardware saturation $T_{c,v} \in [u_{\min,v}, u_{\max,v}]$ from `VesselCap(v)` (`actuator_saturation_violation` otherwise); sets `jacketOn_v := true`, `T_{c,v} := Tc_K`. |
| `Add(v, r, vol_mL, rate)` | `v`, `r`, `vol > 0`, `rate > 0` | Checks capacity, atmosphere/moisture guards, pairwise & transitive `taint_v` compatibility, gas-evolution vent requirement; computes exact $n_{\text{added}}$ via $c_{\text{stock},r}$ (if solution) or $\text{vol} \cdot \rho_r / M_r$ (if neat); updates `contents_v`, `V_v' := V_v + vol`, and `taint_v := taint_v ∪ rg_r`; if vented, equilibrates $P_v' = P_{\text{atm}}$ and $n_{\text{gas},v}'$; if sealed (`vented_v == false`), requires $V_{\text{head},v}' = V_v^{\max} - V_v' > 0$ and updates $P_v' := n_{\text{gas},v} \cdot R_{\text{gas,mL}} \cdot T_v / V_{\text{head},v}' \le P_v^{\max}$ (`pressure_limit_violation` otherwise). |
| `ControlledQuench(v, r, vol_mL, rate, T_ceil_K, delta_T_rise_K, evolves_gas, delta_n_gas_mol)` | `v`, `r`, `vol > 0`, `rate > 0`, `T_ceil_K`, `delta_T_rise_K >= 0`, `evolves_gas`, `delta_n_gas_mol >= 0` | Explicit mediated transition for a declared quenchable reactive-group pair: requires `vented_v == true` (checked first under I3 `unvented_gas_evolution` when `evolves_gas == true`), `jacketOn_v == true`, `rate <= max_quench_rate_mL_per_min` (from `protocol_spec@1`), and permitted order-of-addition direction (`reagent_into_quench` vs. `quench_into_reagent` per rulebase); computes added moles via $c_{\text{stock},r}$ / neat formula, updates thermal state $T_v' := T_v + \text{delta\_T\_rise\_K}$ verifying $T_v' \le T_{\text{ceil}}$ and $T_v' \le T_v^{\max}$, re-equilibrates vented headspace gas at $P_v' = P_{\text{atm}}$ (booking escaped gas moles $\Delta n_{\text{vented}}$ under I2), and propagates `taint_v`. |
| `Transfer(src, dst, vol_mL)` | `src != dst`, `vol > 0` | Requires `V_src >= vol`, `V_dst + vol <= V_dst^max`, compatibility of every reagent in `src` against `contents_dst ∪ taint_dst`, atmosphere/moisture guards on `dst`; scales transferred species moles proportionally by `vol / V_src`, preserves exact total volume and per-species moles across `(src, dst)`, updates sealed headspace pressures on `src`/`dst`, and propagates `taint_dst := taint_dst ∪ rg(contents_src)`. |
| `HeatChill(v, target_T_K, dur_min)` | `v`, `target_T_K`, `dur > 0` | Requires $T_v^{\min} \le T_{\text{target}} \le T_v^{\max}$; sets post-state temperature $T_v' := T_{\text{target}}$; if $\neg\text{vented}_v$, requires $V_{\text{head},v} > 0$, $T_{\text{target}} < \min_{r \in \operatorname{supp}(\text{contents}_v)} T_{\text{bp},r}$ (with all active contents having known $T_{\text{bp}}$), and updated sealed pressure $P_v' := n_{\text{gas},v} \cdot R_{\text{gas,mL}} \cdot T_v' / V_{\text{head},v} \le P_v^{\max}$ (`pressure_limit_violation` otherwise). |
| `Stir(v, dur_min)` | `v`, `dur > 0` | Advances time without mutating inventory, temperature, or pressure; preserves all invariants. |
| `Evaporate(v, removed_vol_mL, target_T_K)` | `v`, `removed_vol_mL > 0`, `target_T_K` | Requires `vented_v == true` (open vacuum/condenser path), $T_{\text{target}} \in [T_v^{\min}, T_v^{\max}]$, and $0 < \text{removed\_vol\_mL} \le V_{\text{volatile}}(v)$ (total volume of `"volatile"`-tagged species in `v`); scales every `"volatile"` species' moles proportionally by $(V_{\text{volatile}}(v) - \text{removed\_vol\_mL}) / V_{\text{volatile}}(v)$ (recording exact vented moles $n_{\text{vented}}(r)$), leaves all `"org"`, `"aq"`, and `"solid"` species moles unchanged, sets $V_v' := V_v - \text{removed\_vol\_mL}$ and $T_v' := T_{\text{target}}$, equilibrates vented $n_{\text{gas},v}$, and preserves non-volatile `taint_v`. |
| `Separate(src, dst_org, dst_aq, split_vol_mL)` | `src`, `dst_org`, `dst_aq`, `split_vol_mL == V_aq(src)` | Deterministic phase-tag partitioning: requires $0 < \text{split\_vol\_mL} = V_{\text{aq}}(\text{src}) < V_{\text{src}}$ (`mass_transfer_mismatch` otherwise) and zero `"solid"` species in `src`; routes all `"aq"`-tagged species (volume `split_vol_mL`) to `dst_aq` and all `"org"`/`"volatile"`-tagged species (volume `V_src - split_vol_mL`) to `dst_org`, conserving exact total volume and exact per-species moles across `src -> dst_org + dst_aq`, checking destination capacities, sealed pressures, atmosphere/moisture guards, and compatibility against `taint_{dst_org}` and `taint_{dst_aq}`. |
| `Filter(src, dst_filtrate, dst_cake, wash_vol_mL)` | `src`, `dst_filtrate`, `dst_cake`, `wash_vol_mL >= 0` | Deterministic solid/liquid partitioning: routes all `"solid"`-tagged species to `dst_cake` and all liquid-phase species (`"org"`, `"aq"`, `"volatile"`) plus optional compatible wash liquid volume `wash_vol_mL >= 0` to `dst_filtrate`, conserving exact per-species moles and volumes (`n_before + n_wash = n_filtrate + n_cake`), checking destination capacities, sealed pressures, and compatibility against `taint_{dst_filtrate}` and `taint_{dst_cake}`. |
| `CleanVessel(v, wash_r, vol_mL)` | `v`, `wash_r`, `vol > 0` | Requires `V_v == 0` (vessel drained) and `vol <= V_v^max`; **first** checks compatibility of `wash_r` against `taint_v` (blocking, e.g., water wash of unquenched metal-hydride residue with `incompatible_wash_solvent`!) and checks moisture/gas-evolution guards; **only if compatible**, clears `taint_v := rg_{wash_r}` (or `∅` upon certified inert dry-purge wash). |
| `React(v, stoich_nu, extent_mol, heat_release_K_per_mol, evolves_gas, delta_n_gas_mol)` | `v`, `nu : Map Reagent Int`, `extent > 0`, `heat_release_K_per_mol >= 0`, `evolves_gas : Bool`, `delta_n_gas_mol >= 0` | Enforces Module 3 Class I exact integer conservation $E\nu = \mathbf{0}$, reactant availability ($n_{v,r} + \nu_r \cdot \text{extent} \ge 0$), and `evolves_gas == true => vented_v == true`; updates species inventory, updates thermal state $T_v' := T_v + \text{extent} \cdot \text{heat\_release\_K\_per\_mol}$ checking $T_v' \le T_v^{\max}$ (and $T_v' < \min T_{\text{bp}}$ if sealed); if vented, equilibrates $P_v' = P_{\text{atm}}$ and books escaped gas moles $\Delta n_{\text{vented}}$ under I2; if sealed (unreachable when `evolves_gas == true`), updates $P_v' := n_{\text{gas},v} \cdot R_{\text{gas,mL}} \cdot T_v' / V_{\text{head},v} \le P_v^{\max}$; propagates `taint_v := taint_v ∪ rg(products)`. |
| `EnterControlPhase(v, phase_spec)` | `v`, `phase_spec` | Updates `phase_v := some phase_spec.phase_id`; checks `phase_spec.vented_required == true => vented_v == true`, multi-phase `RatBox2` inclusion $B_{\text{cur}} \subseteq B_{\text{next}}^{\text{entry}}$ (across active reactor phases), 2-D `(c_A, T)` projection domain inclusion $B_{\text{hold}}^{\text{entry}}, B_{\text{hold}}^{\text{exit}} \subseteq D_{\text{cert}}|_{c_A, T}$ (`certified_domain_inclusion_violation`) and $B_{\text{exit}}.T_{\max} \le T_{\text{safe}}$, positive dwell time $\Delta t_k \ge \text{min\_dwell\_min} \ge \tau_{\min} > 0$, Stoessel thermal criticality $\mathrm{MTSR} < \min(\mathrm{MTT}, T_{D24})$, hardware saturation $T_c \in [u_{\min,v}, u_{\max,v}]$, certified hold input envelope $T_c \in [u_{\text{cert},\min}, u_{\text{cert},\max}] \subseteq D_{\text{cert}}|_{T_c}$ on `CertifiedHold`, and linked ZOH-CBF/delay/dropout/held-margin obligations; emits `protocol_ag_contract@1` record. |

### 2.3 Small-Step Operational Semantics & Six Global Safety Invariants

Let $\Gamma$ denote the immutable environment `(HardwareGraph, ReagentCatalog, IncompatMatrix, SafetyPolicy)`. A single step judgment
$$\Gamma \vdash \sigma_k \xrightarrow{\text{op}_k} \sigma_{k+1}$$
succeeds if and only if every precondition of $\text{op}_k$ holds in $\sigma_k$ and the successor state $\sigma_{k+1}$ preserves the conjunction of **six global safety invariants** $\mathcal{I}(\sigma)$:

1. **Invariant I1 — Vessel Capacity & Inventory Non-Negativity**:
   $$\forall v \in V,\quad 0 \le V_v \le V_v^{\max} \quad \land \quad \forall r \in \mathcal{R},\; n_{v,r} \ge 0.$$
   Prevents cumulative vessel overfills (`vessel_overfill`) and transfers/withdrawals exceeding available inventory (`negative_inventory`).
2. **Invariant I2 — Exact Stoichiometric, Charge, Closed Transfer & Vent-Boundary Conservation**:
   - *Closed reaction conservation*: On every `React(v, \nu, \xi, ...)` step, the exact integer element-and-charge matrix $E \in \mathbb{Z}^{(n_e + 1) \times n_s}$ satisfies $E \nu = \mathbf{0}$ (reusing Module 3 Class I exact conservation without inventing counterions or dropping atoms; `stoichiometry_imbalance`).
   - *Closed phase/vessel conservation*: On every `Transfer`, `Separate`, and `Filter` step, exact total per-species moles and liquid volumes are conserved identically across source, wash input (if any), and destination vessels (`mass_transfer_mismatch`).
   - *Vent-boundary-accounted volatile & evolved-gas removal*: On every `Evaporate(v, removed_vol_mL, target_T_K)` step, exact mole balance holds across the open condenser/vent boundary: $\forall r \in \mathcal{R},\; n_{\text{before}}(r) = n_{\text{after}}(r) + n_{\text{vented}}(r)$, with $n_{\text{vented}}(r) = 0$ for every non-volatile (`"org"`, `"aq"`, `"solid"`) species and $0 < \text{removed\_vol\_mL} \le V_{\text{volatile}}(v)$. Similarly, on every vented gas-evolving `React` or `ControlledQuench`, exact headspace gas balance holds: $n_{\text{gas},v} + \Delta n_{\text{gas}} = n_{\text{gas},v}' + \Delta n_{\text{vented}}$.
3. **Invariant I3 — Thermal, Boiling-Point & Exact-Rational Sealed-Vessel Pressure Safety**:
   $$\forall v \in V,\quad T_v^{\min} \le T_v \le T_v^{\max} \;\land\; P_v \le P_v^{\max} \;\land\; \Bigl(\neg \text{vented}_v \implies V_{\text{head},v} > 0 \;\land\; \forall r \in \operatorname{supp}(\text{contents}_v),\; T_v < T_{\text{bp},r}\Bigr).$$
   Every step evaluates updated temperature $T_v'$ (`temperature_out_of_bounds`) and updated exact-rational ideal-gas headspace pressure $P_v' \le P_v^{\max}$ (`pressure_limit_violation`), rejects sealed heating at or above the lowest constituent boiling point (`sealed_boiling_violation`), and rejects any `React`, `Add`, or `ControlledQuench` step flagged `evolves_gas == true` (explicitly or by a gas-generating reactive-group pair in the clean-room CAMEO matrix) while `vented_v == false` (`unvented_gas_evolution`).
4. **Invariant I4 — Atmosphere & Moisture Sensitivity**:
   - Introducing any reagent $r$ with $\text{air\_sens}_r = \texttt{true}$ into vessel $v$ requires $\text{atm}_v = \texttt{Inert}$ (`atmosphere_not_inert`).
   - Introducing any reagent $r$ with $\text{water\_sens}_r = \texttt{true}$ into vessel $v$ requires zero protic/aqueous contents ($\forall s \in \operatorname{supp}(\text{contents}_v),\; \neg\text{protic}_s$) **and** zero protic/aqueous residue taint ($\text{RG}_{\text{water/protic}} \cap \text{taint}_v = \emptyset$) (`moisture_contamination`).
5. **Invariant I5 — Pairwise & Transitive Residue Contamination Incompatibility**:
   Let $\mathrm{Incompat} \subseteq \mathrm{RG} \times \mathrm{RG}$ be the symmetric forbidden reactive-group relation derived from NOAA CAMEO public-domain pairwise predictions (plus explicit hazardous reaction classes: toxic gas evolution, violent exotherm, explosive/shock-sensitive formation, rapid polymerization).
   - For every `Add(v, r, ...)`, `Transfer(src, v, ...)`, and `CleanVessel(v, r, ...)`, every incoming reactive group $g_1 \in \mathrm{rg}_{\text{in}}$ and every resident or residue group $g_2 \in \mathrm{rg}(\text{contents}_v) \cup \text{taint}_v$ MUST satisfy $(g_1, g_2) \notin \mathrm{Incompat}$ (`pairwise_incompatibility`, `transitive_taint_incompatibility`, or `incompatible_wash_solvent`).
   - **Monotonicity of residue taint**: Across every non-cleaning step, $\text{taint}_v^{(k)} \subseteq \text{taint}_v^{(k+1)}$; draining or transferring liquid out of $v$ leaves $\text{taint}_v$ intact. Only a verified-compatible `CleanVessel(v, wash_r, vol)` may reset $\text{taint}_v$.
   - Controlled exothermic neutralization or quenching of a pair in $\mathrm{Incompat}_{\text{quenchable}} \subseteq \mathrm{Incompat}$ is permitted **only** via the dedicated `ControlledQuench` instruction enforcing active jacket cooling, temperature ceiling $T_v' \le T_{\text{ceil}}$, open vent, `rate <= max_quench_rate_mL_per_min`, and valid order of addition (`unsafe_quench_guard`).
6. **Invariant I6 — Multi-Phase Reactor Envelope, Linked Certificate Binding, Stoessel Thermal Criticality, Non-Zenoness & A–G CBF Margin**:
   Across a sequential multi-phase reactor schedule $k = 0, \dots, K-1$ with exact rational phase boundary times $0 = t_0 < t_1 < \dots < t_K$:
   - *Multi-phase box chaining & 2-D/1-D projected domain inclusion*: Non-reactor phases (`PreCheck/Inertize`, `SafeShutdown`) permit `entry_box = null` and `exit_box = null`; active reactor phases (`ControlledCharge`, `CertifiedHold`, `ControlledQuench`) require non-null 2D rational boxes (`RatBox2` over `(c_a, temp_K)`), with $B_k^{\text{exit}} \subseteq B_{k+1}^{\text{entry}}$ across every consecutive active reactor pair (`phase_box_chaining_violation`), and $B_k^{\text{exit}}.T_{\max} \le T_{\text{safe}}$. Because Module 1 Target C's `model_discrepancy_cert@1.domain` is 3-D (`{c_A, T, T_c}`), `CertifiedHold` checks inclusion cleanly by projection: (a) 2-D state inclusion $B_{\text{hold}}^{\text{entry}}, B_{\text{hold}}^{\text{exit}} \subseteq D_{\text{cert}}|_{c_A, T}$ (`certified_domain_inclusion_violation`), and (b) 1-D input-envelope inclusion $[u_{\text{cert},\min}, u_{\text{cert},\max}] \subseteq D_{\text{cert}}|_{T_c}$ (`[579/2, 581/2] ⊆ [280, 370]`).
   - *Non-Zeno positive dwell & phase vent enforcement*: $\forall k,\; \Delta t_k = t_{k+1} - t_k \ge \text{min\_dwell\_min} \ge \tau_{\min} > 0$ (`non_zeno_dwell_violation`), mirroring `FormalControl`'s `HasUniformMIET` / `isZenoFree_of_hasUniformMIET`; every `controlled_quench` phase MUST declare `vented_required == true`, and entering any phase with `vented_required == true` requires `vented_v == true`.
   - *Static Stoessel thermal criticality* (over exact $\mathbb{Q}$, enforcing both exact equalities):
     $$\Delta T_{\text{ad}} = H_{\text{coeff}} \cdot c_{A,\max}, \qquad \mathrm{MTSR} = T_{\text{proc}} + \Delta T_{\text{ad}} \cdot X_{\text{accum}} < \min(\mathrm{MTT},\; T_{D24}),$$
     where $X_{\text{accum}} \in [0, 1]$ is operationally defined for semi-batch / hold thermal-runaway screening as the **unreacted-A holdup accumulation fraction**, $T_{\text{proc}} = T_{\text{hold},\max} = 357\ \text{K}$ is the **worst-case certified hold phase ceiling** (not the nominal `355 K` reference), and all assumed calorimetry parameters (`["t_d24", "x_accum", "mtt"]`) are explicitly declared in `stoessel.assumed_parameters` and tagged `simulated_benchmark` per [AI-POLICY.md](../AI-POLICY.md) Rule 2 & Rule 4 (`stoessel_criticality_violation`).
   - *Actuator saturation vs. certified input envelope*: Every jacketed phase enforces hardware jacket saturation $T_c \in [u_{\min,v}, u_{\max,v}]$ (`[280, 370] K` for Henson–Seborg; `actuator_saturation_violation`), while `CertifiedHold` additionally enforces Module 1 Target C's certified hold input envelope $T_c \in [u_{\text{cert},\min}, u_{\text{cert},\max}] = [579/2, 581/2]\ \text{K}$ (`[289.5, 290.5] K`; `certified_input_envelope_violation`).
   - *Linked Module 1 certificate & audit binding + compile-time ZOH-CBF/delay/dropout/held-margin check*: Whenever `target_control_benchmark == "exothermic_cstr_henson_seborg"`, BOTH `discrepancy_cert_id` (referencing the immutable M0 `model_discrepancy_cert@1` record) AND `linked_m1_audit_ref` (referencing `modules/m1_uncertainty/reports/target_c_audit.json` with SHA-256 and JSON pointers for the three audit-only fields absent from M0 `model_discrepancy_cert@1`: `/assumptions/sensor_bound_K`, `/residual_ref_K_per_min/lower`, and `/nominal_residual_loss_K_per_min`) MUST be non-null. This binds the 7 cert fields (`delta_bound`, `trajectory_bound_dX`, `initial_bound_d0`, `input_bound_dU`, `lipschitz_Lx`, `lipschitz_Lu`, `domain`) and 3 audit fields cleanly without mutating M0's schema, enforcing:
     $$\tau > 0, \quad 0 \le d_{\text{delay}} \le \tau, \quad \text{max\_age\_min} = (N_{\text{drop}} + 1)\tau, \quad 0 < \gamma, \quad \gamma \tau \le 1, \quad \text{cbf\_margin} = \mathrm{cbfResidual}_{\text{ref}} - (L_x d_X + L_u d_U) \ge 0, \quad \text{held\_margin} = \text{cbf\_margin} - L_{\text{nom}} - \delta \ge 0$$
     (`cbf_ag_margin_violation`), aligned with `FormalControl`'s `sampledDataCBF_digital_assumptions_invariance` and `observer_based_cbf_safety_separation_with_dropouts`.

**Canonical Invariant-Check Precedence Order**: Whenever a single step violates more than one invariant simultaneously, `checkStep` evaluates invariants strictly in deterministic order **I1 → I2 → I3 → I4 → I5 → I6** (`vessel_overfill` / `negative_inventory` → `stoichiometry_imbalance` / `mass_transfer_mismatch` → `temperature_out_of_bounds` / `pressure_limit_violation` / `sealed_boiling_violation` / `unvented_gas_evolution` → `atmosphere_not_inert` / `moisture_contamination` → `pairwise_incompatibility` / `transitive_taint_incompatibility` / `incompatible_wash_solvent` / `unsafe_quench_guard` → `actuator_saturation_violation` / `certified_input_envelope_violation` / `phase_box_chaining_violation` / `certified_domain_inclusion_violation` / `non_zeno_dwell_violation` / `stoessel_criticality_violation` / `cbf_ag_margin_violation`). The `counterexample_witness.invariant_code` field deterministically records the **first** violated code in this canonical order, while `protocol_cert@1.violated_invariants` may list all invariants violated at `first_failing_step`.

A multi-step protocol trace $\vec{\text{op}} = [\text{op}_0, \dots, \text{op}_{N-1}]$ is **compile-time safe** (`TraceSafe env s0 ops sf`) iff starting from an invariant-satisfying initial state $\sigma_0$, every step $k \in \{0, \dots, N-1\}$ satisfies $\Gamma \vdash \sigma_k \xrightarrow{\text{op}_k} \sigma_{k+1}$ and $\mathcal{I}(\sigma_{k+1})$ terminating at $\sigma_N = sf$. If any step fails, compilation halts immediately with `verdict = "rejected_compile_error"`, reporting the exact `first_failing_step` index, non-empty `violated_invariants`, and concrete rational/symbolic counterexample witness—with **zero physical actuation**.

### 2.4 Explicit Module 4 → Module 5 Assume–Guarantee Split & Reactor Parameter Distinction

#### Assume–Guarantee Partition

| Layer | Static / Runtime Assumptions | Formally Guaranteed Obligations | Failure / Fallback Mode |
| :--- | :--- | :--- | :--- |
| **Module 4 (`Protocol-as-Proof`, Compile-Time)** | Declared reagent identities, stock concentrations, phase tags, boiling points, clean-room CAMEO reactive-group assignments, vessel hardware limits (with any inferred defaults listed in `assumed_hardware_limits`), linked Module 1 `model_discrepancy_cert@1`, and Stoessel/reactor parameter boxes (`parameter_interval@1`) hold within declared bounds. | Proves every step $0 \dots N-1$ satisfies I1–I6 (including exact-rational headspace pressure safety), proves multi-phase box chaining $B_k^{\text{exit}} \subseteq B_{k+1}^{\text{entry}}$ and linked certificate domain inclusion $B_{\text{hold}}^{\text{entry}}, B_{\text{hold}}^{\text{exit}} \subseteq D_{\text{cert}}$, proves static Stoessel margin $\mathrm{MTSR} < \min(\mathrm{MTT}, T_{D24})$, proves non-Zeno dwell schedule, proves hardware saturation and certified hold input envelope, and proves static single-hold ZOH-CBF margin $L_x d_X + L_u d_U \le \mathrm{cbfResidual}_{\text{ref}}$ before any actuation. | Hard compile-time rejection (`rejected_compile_error`) with exact failing step and witness; **zero actuation**. |
| **Module 5 (`Online Safety Filter & Residual Monitor`, Runtime)** | Consumes a `compiled_safe` `protocol_ag_contract@1` whose static box-chaining, linked discrepancy certificate, Stoessel, and single-hold CBF margins are verified by Module 4. | Continuously verifies at runtime that sensor noise $\le \epsilon_{\text{sensor}}$, actuator error $\le d_U$, communication delay $d_{\text{delay}} \le \tau$, consecutive dropouts $\le N_{\text{drop}}$ (data age $\le \text{max\_age\_min} = (N_{\text{drop}}+1)\tau$), plant state stays inside $B_k^{\text{entry}}$, and online residual obeys $\|\dot{x}_{\text{obs}} - f_{\text{model}}\| \le \delta$; enforces saturated multi-hold CBF filtering (`FormalControl` caveat: `halfSpaceSafetyFilter_feasible` checks a single half-space without actuator saturation, and Module 1 Target C certifies single-hold constant applied input only with no multi-hold invariance claim, so Module 5 explicitly enforces $u \in [u_{\min}, u_{\max}]$ and multi-hold recursive invariance). | If online residual exceeds `threshold_delta_K_per_min` (`== delta_bound_K_per_min`), temperature exceeds `t_safe_K`, dropout limit is exceeded, or filter feasibility fails, immediately triggers `emergency_fallback_trigger`: `emergency_vent_and_quench` or `emergency_shutdown`. |

#### Strict Parameter-Set Separation: Module 1 Target C vs. Upstream `FormalControl` `cstrExample`

Module 4 **never conflates** the numeric parameters of Module 1 Target C's Henson–Seborg `ExothermicCSTR` (pinned to `FormalControl` commit `cb298e6018301cc8ae07d4428750f751ffae3a71` in `manifest_c.json` and `target_c_audit.json`) with upstream `FormalControl`'s illustrative `cstrExample` (audited read-only at HEAD `31578b895c2adef39962ae1d083af10fedde10d7` on 2026-12-13). Both parameter sets are documented distinctly below with exact rationals from `modules/m1_uncertainty/reports/target_c_audit.json` printed beside every decimal and tagged explicitly via `target_control_benchmark` inside `protocol_ag_contract@1`:

| Parameter / Quantity | **Primary Case 4C Benchmark**: Module 1 Target C (`exothermic_cstr_henson_seborg`, Henson & Seborg 1997; `FormalControl@cb298e6018301cc8ae07d4428750f751ffae3a71`) | **Structural Cross-Check Benchmark**: Upstream `FormalControl` (`cstr_example_formalcontrol`, `Papers/CertifiedEngineering/Statement.lean` at `31578b895c2adef39962ae1d083af10fedde10d7`) |
| :--- | :--- | :--- |
| Dilution rate $D$ | `1` $\text{min}^{-1}$ | `1/10` $\text{min}^{-1}$ |
| Feed concentration $c_{\text{in}}$ & temperature $T_{\text{in}}$ | `1` $\text{mol/L}$, `350` K | `4/5` $\text{mol/L}$, `330` K |
| Arrhenius kinetics ($A_0$, $E_a / R$) | $A_0 = 72000000000\ \text{min}^{-1}$ (`7.2e10`), $E_a/R = 8750\ \text{K}$ | $A = 1/2$, $E_a = 8000$, $R = 8314/1000$ (`8.314`) |
| Reaction heat & cooling coefficients ($H_{\text{coeff}}, U_{\text{cool}}$) | $H_{\text{coeff}} = 50000/239\ \text{K}\cdot\text{L/mol}$ ($\approx 209.2050$), $U_{\text{cool}} = 500/239\ \text{min}^{-1}$ ($\approx 2.0921$) | `heatCoeff = 24`, `coolCoeff = 1/5` |
| Hardware jacket saturation vs. nominal & reference $T_c$ | Hardware saturation `hardware_jacket_sat_K = [280, 370] K`; `manifest_c.json` equilibrium `nominal_jacket_K = 300 K`; benchmark hold `reference_jacket_K = 290 K` (at reference state `(1/2 mol/L, 355 K, 290 K)`); Module 1 certified hold input envelope `applied_jacket_K = [579/2, 581/2] K` (`[289.5, 290.5] K`) | Hardware saturation `[285, 295] K`, constant `Tc = 290 K` |
| Certified operating box & safety ceiling | Local certified hold box (`cstr-single_hold`): $[12/25, 51/100]\ \text{mol/L} \times [353, 357]\ \text{K}$ (`[0.48, 0.51] x [353, 357] K`), $T_{\text{safe}} = T_{\max} = 365\ \text{K}$. Global box (`cstr-full`): $[1/4, 9/10] \times [320, 365]\ \text{K}$ is **rejected** with $\delta = 20802683/312500$ ($\approx 66.5686\ \text{K/min}$), $d_X = 34153169/12500000$ ($\approx 2.7323\ \text{K}$), cost $7475028727964539731/74687500000000000$ ($\approx 100.0841\ \text{K/min}$), slack $-6560747382673914731/74687500000000000$ ($\approx -87.8426\ \text{K/min}$), held margin $-11599477016405164731/74687500000000000$ ($\approx -155.3068\ \text{K/min}$) | `cstrExampleBox = [1/10, 1] mol/L x [300, 360] K`, `tSafe = 360 K` |
| Sampling / CBF / discrepancy budget (`target_c_audit.json` `single_hold`) | $\tau = 1/50\ \text{min}$ (`0.02`), $\gamma = 2\ \text{min}^{-1}$, $d_0 = 1/5\ \text{K}$ (`0.2`), $\epsilon_{\text{sensor}} = 3/10\ \text{K}$ (`0.3`), $d_U = 1/2\ \text{K}$ (`0.5`), $L_f = 1459094519/100000000$ ($\approx 14.5909$), $L_x = 624944749/50000000$ ($\approx 12.4989$), $L_u = 500/239$ ($\approx 2.0921$), $\delta = 127180493/100000000$ ($\approx 1.2718\ \text{K/min}$), $d_X = 11946171/20000000$ ($\approx 0.5973\ \text{K}$), `residual_ref_lower` $= 1224142387/100000000$ ($\approx 12.2414\ \text{K/min}$, lower enclosure of `cbfResidual` at `(1/2, 355, 290)`), `cost` $= L_x d_X + L_u d_U = 2034301544068352881/239000000000000000$ ($\approx 8.5117\ \text{K/min}$), `slack` $= \text{residual\_ref\_lower} - \text{cost} = 891398760861647119/239000000000000000$ ($\approx +3.7297\ \text{K/min}$), `nominal_residual_loss` $= 44778843/50000000$ ($\approx 0.8956\ \text{K/min}$), and `held_margin_with_drift_and_mismatch` $= \text{slack} - \text{nominal\_residual\_loss} - \delta = 373394513051647119/239000000000000000$ ($\approx +1.5623\ \text{K/min}$). **Single-hold caveat**: verified for the same constant applied input on a single hold; no multi-hold invariance claim in Module 1/4. | Autonomous constant-$T_c$ per-phase box invariance (`cstr_box_invariance_of_certificate`) without sampling/CBF or $\delta$ |
| Role in Module 4 Case 4C | **Primary 5-phase reactor SOP**, Stoessel criticality analysis (`T_proc = 357 K`, `Delta T_ad = 25500/239 K`, `X_accum = 1/20`), M4 → M5 `protocol_ag_contract@1`, and 12-scenario adversarial LLM fault suite | **Secondary structural compatibility verification** confirming Module 4's `RatBox2` / `boxContains` multi-phase chaining interoperates identically with `FormalControl`'s `cstrFaceCheck` / `CSTRParams` box representation |

---

## 3. Normative Sidecar Schemas & Lean 4 `v4.36.0` Verification Design

### 3.1 Immutable Module 0 & Module 3 Schemas and Zero-Mutation Sibling Boundary

Module 4 preserves verbatim and untouched:
- all six immutable Module 0 `@1` schemas (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) from [docs/m0_baseline.md](m0_baseline.md) Section 4.2;
- both Module 3 `@1` schemas (`guardrail_spec@1`, `guardrail_cert@1`) from [docs/m3_physics_guardrails_plan.md](m3_physics_guardrails_plan.md) Section 3.2;
- all three sibling repositories (`FormalChem`, `FormalChemGen`, `FormalControl`).

Where a protocol references a kinetic mechanism or a Module 1 `model_discrepancy_cert@1` (e.g., Case 4C referencing Target C's `ExothermicCSTR` certificate), it links externally via optional `mechanism_ref_id`, `graph_sha256`, and `discrepancy_cert_id` foreign keys without mutating upstream records.

### 3.2 Three Additive Draft 2020-12 Sidecar Schemas (`modules/m4_protocol_as_proof/schemas/`)

All three additive schemas reuse Module 3's canonical reduced integer-pair exact rational encoding `{"num": <int>, "den": <int >= 1>}` ($\gcd(|\text{num}|, \text{den}) = 1$, exact zero as `{"num": 0, "den": 1}`) and enforce `"additionalProperties": false` on all top-level and structured sub-objects. `contracts_m4.py` validates both the three new schemas and any reused M0 `@1` / M3 `@1` records.

#### Cross-Field Invariant Matrix (Enforced by `contracts_m4.py`)

| Schema / Field Dimension | Allowed Values / Bindings | Mandatory Cross-Field Invariant |
| :--- | :--- | :--- |
| `protocol_spec@1`: `benchmark_case` × `protocol_domain` | `4A` $\leftrightarrow$ `xdl_synthesis`; `4B` $\leftrightarrow$ `incompatibility_quench`; `4C` $\leftrightarrow$ `reactor_ag_handoff` | `benchmark_case` and `protocol_domain` MUST match this 1-to-1 bijection. `spec_id` MUST be unique per run. |
| `protocol_spec@1`: `source_format` × `protocol_cert@1.provenance_tier` | `xdl_xml` $\leftrightarrow$ `real_xdl_protocol`; `clean_room_json` $\leftrightarrow$ `clean_room_rulebase_benchmark`; `reactor_sop_json` $\leftrightarrow$ `simulated_benchmark`; `synthetic_fault_mutation` $\to$ `synthetic_fault_over_real_protocol` (`4A`/`4B`) or `synthetic_fault_over_simulated_benchmark` (`4C`) | `spec.source_format` and `cert.provenance_tier` MUST match this exact domain-scoped binding (`4A`/`4B` fault mutations carry `synthetic_fault_over_real_protocol`; `4C` adversarial LLM fault mutations over the simulated reactor SOP carry `synthetic_fault_over_simulated_benchmark`). |
| `protocol_spec@1`: `safety_policy`, `max_quench_rate_mL_per_min` & `assumed_hardware_limits` | Boolean flags; `max_quench_rate_mL_per_min` (`exact_rational` or `null`); `assumed_hardware_limits` array (`{vessel_id, field, value, basis}`) | For `4A`, `enforce_capacity` and `enforce_thermal_boiling` MUST be `true`; for `4B`, `enforce_incompatibility_taint` MUST be `true` AND `max_quench_rate_mL_per_min` MUST be non-null and strictly `> 0` (nullable for `4A`/`4C`); for `4C`, `enforce_reactor_ag` and `enforce_thermal_boiling` MUST be `true`. Every default or inferred vessel limit (including jacket `u_min_K`/`u_max_K`) not explicitly present in the raw input hardware graph MUST be declared in `assumed_hardware_limits`. |
| `protocol_spec@1`: counts & digests | `vessel_count >= 1`, `reagent_count >= 1`, `step_count >= 1`; `source_manifest_sha256` & `rulebase_sha256` (64-hex) | `graph_sha256` MUST be `null` whenever `mechanism_ref_id` is `null`; if `mechanism_ref_id` references a `FormalChemGen` anchor, `graph_sha256` MUST be non-null. |
| `protocol_cert@1`: `verdict == "compiled_safe"` | `first_failing_step == null`, `violated_invariants == []`, `counterexample_witness == null` | `cert.spec_id` MUST match a validated `protocol_spec@1.spec_id`; `cert.protocol_domain == spec.protocol_domain`; `cert.steps_total == spec.step_count`. |
| `protocol_cert@1`: `verdict == "rejected_compile_error"` & witness binding | `0 <= first_failing_step < steps_total`, `len(violated_invariants) >= 1` (unique enum items), `counterexample_witness != null` | `counterexample_witness.step_index == first_failing_step`; `counterexample_witness.invariant_code` equals the **first** code in `violated_invariants` under canonical precedence **I1 → I2 → I3 → I4 → I5 → I6**; `counterexample_witness.op_kind` MUST be one of the 14 `ChemSOP-IR` operations or `"PhaseSchedule"`. For the 14 vessel-level codes (`vessel_overfill`, `negative_inventory`, `stoichiometry_imbalance`, `mass_transfer_mismatch`, `temperature_out_of_bounds`, `pressure_limit_violation`, `sealed_boiling_violation`, `unvented_gas_evolution`, `atmosphere_not_inert`, `moisture_contamination`, `pairwise_incompatibility`, `transitive_taint_incompatibility`, `incompatible_wash_solvent`, `unsafe_quench_guard`): `vessel_id != null` AND `phase_id == null`. For the 7 schedule/phase-level codes (`phase_box_chaining_violation`, `certified_domain_inclusion_violation`, `stoessel_criticality_violation`, `non_zeno_dwell_violation`, `cbf_ag_margin_violation`, `actuator_saturation_violation`, `certified_input_envelope_violation`): `phase_id != null` (`vessel_id` non-null when triggered by a vessel op such as `EnableJacket`/`EnterControlPhase`, or `null` for `PhaseSchedule` checks; in Case 4C `phase_v(σ_0) = "P0_PreCheck"` so step `2` `EnableJacket` carries both `vessel_id = "R1"` and `phase_id = "P0_PreCheck"`). |
| `protocol_cert@1`: Lean status | `lean_status ∈ {"verified", "not_run", "failed"}` | `lean_status == "verified"` iff `lean_theorem_name != null` AND actual `lake build` + `#print axioms` audit succeeded with zero `sorry`, zero custom `axiom`, and zero `native_decide`. |
| `protocol_ag_contract@1`: cert, M1 cert & M1 audit binding | `spec_id`, `cert_id`, `discrepancy_cert_id`, `linked_m1_audit_ref`, `target_control_benchmark ∈ {"exothermic_cstr_henson_seborg", "cstr_example_formalcontrol"}` | `cert_id` MUST reference a validated `protocol_cert@1` with `verdict == "compiled_safe"` and `protocol_domain == "reactor_ag_handoff"`. **Never emit an active A–G contract for a rejected SOP.** Whenever `target_control_benchmark == "exothermic_cstr_henson_seborg"`, BOTH `discrepancy_cert_id` (resolving to immutable M0 `model_discrepancy_cert@1`, e.g. `"cstr-single_hold"`) AND `linked_m1_audit_ref` (resolving to `modules/m1_uncertainty/reports/target_c_audit.json` with verified SHA-256 and JSON pointers `/assumptions/sensor_bound_K`, `/residual_ref_K_per_min/lower`, `/nominal_residual_loss_K_per_min`) MUST be non-null. Enforce exact equalities against `linked_m1_cert` (`delta_bound_K_per_min == delta_bound`, `d_x_K == trajectory_bound_dX`, `d0_K == initial_bound_d0`, `actuator_bound_K == input_bound_dU`, `lx == lipschitz_Lx`, `lu == lipschitz_Lu`), against `linked_m1_audit_ref` (`sensor_bound_K`, `cbf_residual_ref`, `nominal_residual_loss_K_per_min`), and projected domain inclusion (`phases[hold].entry_box ⊆ linked_m1_cert.domain|_{c_A,T}`, `phases[hold].exit_box ⊆ linked_m1_cert.domain|_{c_A,T}`, `[certified_u_min_K, certified_u_max_K] ⊆ linked_m1_cert.domain|_{T_c}`). |
| `protocol_ag_contract@1`: phase boxes, schedule & non-Zenoness | `phases` array (`minItems: 1`; Case 4C instantiates the 5 canonical phases), each with `phase_id`, `phase_kind`, `t_start_min`, `t_end_min`, `entry_box`, `exit_box`, `jacket_setpoint_K`, `vented_required` | All `phase_id` entries MUST be unique across `phases`; `phases[0].t_start_min == {"num": 0, "den": 1}`; `min_dwell_min >= cbf_budget.tau_min > 0`; for every phase $k$: `t_start_min < t_end_min` and `t_end_min - t_start_min >= min_dwell_min`; for every consecutive pair $(k, k+1)$: `phases[k].t_end_min == phases[k+1].t_start_min`. Every `controlled_quench` phase MUST set `vented_required == true`, and any trace step entering a phase with `vented_required == true` requires `vented_v == true`. Non-reactor phases (`precheck_inertize`, `safe_shutdown`) permit `entry_box == null` and `exit_box == null`; active reactor phases (`controlled_charge`, `certified_hold`, `controlled_quench`) MUST supply non-null `RatBox2` boxes (`lo <= hi` per coordinate) satisfying `exit_box.temp_K.hi <= cbf_budget.t_safe_K` and componentwise `boxContains(phases[k+1].entry_box, phases[k].exit_box)` across consecutive active reactor pairs. All jacketed phases (`jacket_setpoint_K != null`) MUST satisfy `u_min_K <= jacket_setpoint_K <= u_max_K` (`actuator_saturation_violation`), and every `certified_hold` phase MUST satisfy `certified_u_min_K <= jacket_setpoint_K <= certified_u_max_K` (`certified_input_envelope_violation`). |
| `protocol_ag_contract@1`: Stoessel & CBF/dropout/held-margin budgets | `stoessel` (`t_proc_K`, `c_a_max_mol_L`, `h_coeff_K_L_mol`, `x_accum`, `delta_t_ad_K`, `mtsr_K`, `mtt_K`, `t_d24_K`, `assumed_parameters`), `cbf_budget` (`t_safe_K`, `u_min_K`, `u_max_K`, `certified_u_min_K`, `certified_u_max_K`, `tc_ref_K`, `tau_min`, `delay_max_min`, `max_consecutive_dropouts`, `max_age_min`, `gamma_per_min`, `d0_K`, `sensor_bound_K`, `actuator_bound_K`, `delta_bound_K_per_min`, `d_x_K`, `lx`, `lu`, `cbf_residual_ref`, `cbf_margin`, `nominal_residual_loss_K_per_min`, `held_margin_K_per_min`) | Exact rational equalities & inequalities: `delta_t_ad_K == h_coeff_K_L_mol * c_a_max_mol_L`, `mtsr_K == t_proc_K + delta_t_ad_K * x_accum`, `0 <= x_accum <= 1`, `mtsr_K < min(mtt_K, t_d24_K)`, `stoessel.assumed_parameters` contains canonical `["t_d24", "x_accum", "mtt"]`; `t_safe_K > 0`, `d0_K >= 0`, `sensor_bound_K >= 0`, `max_consecutive_dropouts >= 0`, `max_age_min == (max_consecutive_dropouts + 1) * tau_min`, `u_min_K <= certified_u_min_K <= tc_ref_K <= certified_u_max_K <= u_max_K`, `tau_min > 0`, `0 <= delay_max_min <= tau_min`, `gamma_per_min > 0`, `gamma_per_min * tau_min <= 1`, `cbf_margin == cbf_residual_ref - (lx * d_x_K + lu * actuator_bound_K) >= 0`, and `held_margin_K_per_min == cbf_margin - nominal_residual_loss_K_per_min - delta_bound_K_per_min >= 0`. All `exact_rational` objects across all three schemas MUST satisfy $\gcd(|\text{num}|, \text{den}) = 1$. |
| `protocol_ag_contract@1`: fallback & A–G lists | `compile_time_guarantees` (`minItems: 1`), `runtime_assumptions_for_m5` (`minItems: 1`), `emergency_fallback_trigger` (`condition_kind`, `condition`, `threshold_delta_K_per_min`, `action`) | `emergency_fallback_trigger.condition_kind ∈ {"residual_exceeds_delta", "temperature_exceeds_t_safe", "dropout_limit_exceeded"}`; `emergency_fallback_trigger.threshold_delta_K_per_min == cbf_budget.delta_bound_K_per_min`; `emergency_fallback_trigger.action ∈ {"emergency_vent_and_quench", "emergency_shutdown"}`. |

#### 1. `protocol_spec@1` (`schemas/protocol_spec.v1.schema.json`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "protocol_spec@1",
  "type": "object",
  "additionalProperties": false,
  "$defs": {
    "exact_rational": {
      "type": "object",
      "additionalProperties": false,
      "required": ["num", "den"],
      "properties": {
        "num": { "type": "integer" },
        "den": { "type": "integer", "minimum": 1 }
      }
    }
  },
  "required": [
    "schema",
    "spec_id",
    "benchmark_case",
    "protocol_domain",
    "source_format",
    "source_manifest_sha256",
    "rulebase_sha256",
    "vessel_count",
    "reagent_count",
    "step_count",
    "max_quench_rate_mL_per_min",
    "assumed_hardware_limits",
    "safety_policy",
    "mechanism_ref_id",
    "graph_sha256"
  ],
  "properties": {
    "schema": { "const": "protocol_spec@1" },
    "spec_id": { "type": "string", "minLength": 1 },
    "benchmark_case": { "type": "string", "enum": ["4A", "4B", "4C"] },
    "protocol_domain": {
      "type": "string",
      "enum": ["xdl_synthesis", "incompatibility_quench", "reactor_ag_handoff"]
    },
    "source_format": {
      "type": "string",
      "enum": [
        "xdl_xml",
        "clean_room_json",
        "reactor_sop_json",
        "synthetic_fault_mutation"
      ]
    },
    "source_manifest_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
    "rulebase_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
    "vessel_count": { "type": "integer", "minimum": 1 },
    "reagent_count": { "type": "integer", "minimum": 1 },
    "step_count": { "type": "integer", "minimum": 1 },
    "max_quench_rate_mL_per_min": {
      "oneOf": [
        { "type": "null" },
        { "$ref": "#/$defs/exact_rational" }
      ]
    },
    "assumed_hardware_limits": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["vessel_id", "field", "value", "basis"],
        "properties": {
          "vessel_id": { "type": "string", "minLength": 1 },
          "field": {
            "type": "string",
            "enum": [
              "max_volume_mL",
              "t_min_K",
              "t_max_K",
              "p_max_kPa",
              "u_min_K",
              "u_max_K",
              "has_vent",
              "has_jacket",
              "has_inert_purge"
            ]
          },
          "value": {
            "oneOf": [
              { "$ref": "#/$defs/exact_rational" },
              { "type": "boolean" }
            ]
          },
          "basis": { "type": "string", "minLength": 1 }
        }
      }
    },
    "safety_policy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "enforce_capacity",
        "enforce_stoichiometry",
        "enforce_thermal_boiling",
        "enforce_atmosphere_moisture",
        "enforce_incompatibility_taint",
        "enforce_reactor_ag"
      ],
      "properties": {
        "enforce_capacity": { "type": "boolean" },
        "enforce_stoichiometry": { "type": "boolean" },
        "enforce_thermal_boiling": { "type": "boolean" },
        "enforce_atmosphere_moisture": { "type": "boolean" },
        "enforce_incompatibility_taint": { "type": "boolean" },
        "enforce_reactor_ag": { "type": "boolean" }
      }
    },
    "mechanism_ref_id": { "type": ["string", "null"], "minLength": 1 },
    "graph_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}$" }
  }
}
```

#### 2. `protocol_cert@1` (`schemas/protocol_cert.v1.schema.json`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "protocol_cert@1",
  "type": "object",
  "additionalProperties": false,
  "$defs": {
    "exact_rational": {
      "type": "object",
      "additionalProperties": false,
      "required": ["num", "den"],
      "properties": {
        "num": { "type": "integer" },
        "den": { "type": "integer", "minimum": 1 }
      }
    },
    "op_kind_enum": {
      "type": "string",
      "enum": [
        "Purge",
        "SetVent",
        "EnableJacket",
        "Add",
        "ControlledQuench",
        "Transfer",
        "HeatChill",
        "Stir",
        "Evaporate",
        "Separate",
        "Filter",
        "CleanVessel",
        "React",
        "EnterControlPhase",
        "PhaseSchedule"
      ]
    },
    "invariant_code": {
      "type": "string",
      "enum": [
        "vessel_overfill",
        "negative_inventory",
        "stoichiometry_imbalance",
        "mass_transfer_mismatch",
        "temperature_out_of_bounds",
        "pressure_limit_violation",
        "sealed_boiling_violation",
        "unvented_gas_evolution",
        "atmosphere_not_inert",
        "moisture_contamination",
        "pairwise_incompatibility",
        "transitive_taint_incompatibility",
        "incompatible_wash_solvent",
        "unsafe_quench_guard",
        "phase_box_chaining_violation",
        "certified_domain_inclusion_violation",
        "stoessel_criticality_violation",
        "non_zeno_dwell_violation",
        "cbf_ag_margin_violation",
        "actuator_saturation_violation",
        "certified_input_envelope_violation"
      ]
    }
  },
  "required": [
    "schema",
    "cert_id",
    "spec_id",
    "protocol_domain",
    "verdict",
    "steps_total",
    "first_failing_step",
    "violated_invariants",
    "counterexample_witness",
    "lean_theorem_name",
    "lean_status",
    "provenance_tier"
  ],
  "properties": {
    "schema": { "const": "protocol_cert@1" },
    "cert_id": { "type": "string", "minLength": 1 },
    "spec_id": { "type": "string", "minLength": 1 },
    "protocol_domain": {
      "type": "string",
      "enum": ["xdl_synthesis", "incompatibility_quench", "reactor_ag_handoff"]
    },
    "verdict": {
      "type": "string",
      "enum": ["compiled_safe", "rejected_compile_error"]
    },
    "steps_total": { "type": "integer", "minimum": 1 },
    "first_failing_step": { "type": ["integer", "null"], "minimum": 0 },
    "violated_invariants": {
      "type": "array",
      "uniqueItems": true,
      "items": { "$ref": "#/$defs/invariant_code" }
    },
    "counterexample_witness": {
      "oneOf": [
        { "type": "null" },
        {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "step_index",
            "op_kind",
            "vessel_id",
            "phase_id",
            "invariant_code",
            "summary",
            "rational_witnesses",
            "symbolic_witnesses"
          ],
          "properties": {
            "step_index": { "type": "integer", "minimum": 0 },
            "op_kind": { "$ref": "#/$defs/op_kind_enum" },
            "vessel_id": { "type": ["string", "null"], "minLength": 1 },
            "phase_id": { "type": ["string", "null"], "minLength": 1 },
            "invariant_code": { "$ref": "#/$defs/invariant_code" },
            "summary": { "type": "string", "minLength": 1 },
            "rational_witnesses": {
              "type": "object",
              "additionalProperties": { "$ref": "#/$defs/exact_rational" }
            },
            "symbolic_witnesses": {
              "type": "object",
              "additionalProperties": {
                "oneOf": [
                  { "type": "string", "minLength": 1 },
                  { "type": "array", "items": { "type": "string", "minLength": 1 } }
                ]
              }
            }
          }
        }
      ]
    },
    "lean_theorem_name": { "type": ["string", "null"], "minLength": 1 },
    "lean_status": { "type": "string", "enum": ["verified", "not_run", "failed"] },
    "provenance_tier": {
      "type": "string",
      "enum": [
        "real_xdl_protocol",
        "clean_room_rulebase_benchmark",
        "simulated_benchmark",
        "synthetic_fault_over_real_protocol",
        "synthetic_fault_over_simulated_benchmark"
      ]
    }
  }
}
```

#### 3. `protocol_ag_contract@1` (`schemas/protocol_ag_contract.v1.schema.json`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "protocol_ag_contract@1",
  "type": "object",
  "additionalProperties": false,
  "$defs": {
    "exact_rational": {
      "type": "object",
      "additionalProperties": false,
      "required": ["num", "den"],
      "properties": {
        "num": { "type": "integer" },
        "den": { "type": "integer", "minimum": 1 }
      }
    },
    "rat_interval": {
      "type": "object",
      "additionalProperties": false,
      "required": ["lo", "hi", "unit"],
      "properties": {
        "lo": { "$ref": "#/$defs/exact_rational" },
        "hi": { "$ref": "#/$defs/exact_rational" },
        "unit": { "type": "string", "minLength": 1 }
      }
    },
    "reactor_box": {
      "type": "object",
      "additionalProperties": false,
      "required": ["c_a", "temp_K"],
      "properties": {
        "c_a": { "$ref": "#/$defs/rat_interval" },
        "temp_K": { "$ref": "#/$defs/rat_interval" }
      }
    }
  },
  "required": [
    "schema",
    "contract_id",
    "spec_id",
    "cert_id",
    "discrepancy_cert_id",
    "linked_m1_audit_ref",
    "target_control_benchmark",
    "provenance_tier",
    "min_dwell_min",
    "phases",
    "stoessel",
    "cbf_budget",
    "compile_time_guarantees",
    "runtime_assumptions_for_m5",
    "emergency_fallback_trigger"
  ],
  "properties": {
    "schema": { "const": "protocol_ag_contract@1" },
    "contract_id": { "type": "string", "minLength": 1 },
    "spec_id": { "type": "string", "minLength": 1 },
    "cert_id": { "type": "string", "minLength": 1 },
    "discrepancy_cert_id": { "type": ["string", "null"], "minLength": 1 },
    "linked_m1_audit_ref": {
      "oneOf": [
        { "type": "null" },
        {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "audit_path",
            "audit_sha256",
            "sensor_bound_json_pointer",
            "residual_ref_lower_json_pointer",
            "nominal_residual_loss_json_pointer"
          ],
          "properties": {
            "audit_path": { "type": "string", "minLength": 1 },
            "audit_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
            "sensor_bound_json_pointer": { "type": "string", "minLength": 1 },
            "residual_ref_lower_json_pointer": { "type": "string", "minLength": 1 },
            "nominal_residual_loss_json_pointer": { "type": "string", "minLength": 1 }
          }
        }
      ]
    },
    "target_control_benchmark": {
      "type": "string",
      "enum": ["exothermic_cstr_henson_seborg", "cstr_example_formalcontrol"]
    },
    "provenance_tier": {
      "type": "string",
      "enum": ["simulated_benchmark"]
    },
    "min_dwell_min": { "$ref": "#/$defs/exact_rational" },
    "phases": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "phase_id",
          "phase_kind",
          "t_start_min",
          "t_end_min",
          "entry_box",
          "exit_box",
          "jacket_setpoint_K",
          "vented_required"
        ],
        "properties": {
          "phase_id": { "type": "string", "minLength": 1 },
          "phase_kind": {
            "type": "string",
            "enum": [
              "precheck_inertize",
              "controlled_charge",
              "certified_hold",
              "controlled_quench",
              "safe_shutdown"
            ]
          },
          "t_start_min": { "$ref": "#/$defs/exact_rational" },
          "t_end_min": { "$ref": "#/$defs/exact_rational" },
          "entry_box": {
            "oneOf": [
              { "type": "null" },
              { "$ref": "#/$defs/reactor_box" }
            ]
          },
          "exit_box": {
            "oneOf": [
              { "type": "null" },
              { "$ref": "#/$defs/reactor_box" }
            ]
          },
          "jacket_setpoint_K": {
            "oneOf": [
              { "type": "null" },
              { "$ref": "#/$defs/exact_rational" }
            ]
          },
          "vented_required": { "type": "boolean" }
        }
      }
    },
    "stoessel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "t_proc_K",
        "c_a_max_mol_L",
        "h_coeff_K_L_mol",
        "x_accum",
        "delta_t_ad_K",
        "mtsr_K",
        "mtt_K",
        "t_d24_K",
        "assumed_parameters"
      ],
      "properties": {
        "t_proc_K": { "$ref": "#/$defs/exact_rational" },
        "c_a_max_mol_L": { "$ref": "#/$defs/exact_rational" },
        "h_coeff_K_L_mol": { "$ref": "#/$defs/exact_rational" },
        "x_accum": { "$ref": "#/$defs/exact_rational" },
        "delta_t_ad_K": { "$ref": "#/$defs/exact_rational" },
        "mtsr_K": { "$ref": "#/$defs/exact_rational" },
        "mtt_K": { "$ref": "#/$defs/exact_rational" },
        "t_d24_K": { "$ref": "#/$defs/exact_rational" },
        "assumed_parameters": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "type": "string",
            "enum": ["t_d24", "x_accum", "mtt"]
          }
        }
      }
    },
    "cbf_budget": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "t_safe_K",
        "u_min_K",
        "u_max_K",
        "certified_u_min_K",
        "certified_u_max_K",
        "tc_ref_K",
        "tau_min",
        "delay_max_min",
        "max_consecutive_dropouts",
        "max_age_min",
        "gamma_per_min",
        "d0_K",
        "sensor_bound_K",
        "actuator_bound_K",
        "delta_bound_K_per_min",
        "d_x_K",
        "lx",
        "lu",
        "cbf_residual_ref",
        "cbf_margin",
        "nominal_residual_loss_K_per_min",
        "held_margin_K_per_min"
      ],
      "properties": {
        "t_safe_K": { "$ref": "#/$defs/exact_rational" },
        "u_min_K": { "$ref": "#/$defs/exact_rational" },
        "u_max_K": { "$ref": "#/$defs/exact_rational" },
        "certified_u_min_K": { "$ref": "#/$defs/exact_rational" },
        "certified_u_max_K": { "$ref": "#/$defs/exact_rational" },
        "tc_ref_K": { "$ref": "#/$defs/exact_rational" },
        "tau_min": { "$ref": "#/$defs/exact_rational" },
        "delay_max_min": { "$ref": "#/$defs/exact_rational" },
        "max_consecutive_dropouts": { "type": "integer", "minimum": 0 },
        "max_age_min": { "$ref": "#/$defs/exact_rational" },
        "gamma_per_min": { "$ref": "#/$defs/exact_rational" },
        "d0_K": { "$ref": "#/$defs/exact_rational" },
        "sensor_bound_K": { "$ref": "#/$defs/exact_rational" },
        "actuator_bound_K": { "$ref": "#/$defs/exact_rational" },
        "delta_bound_K_per_min": { "$ref": "#/$defs/exact_rational" },
        "d_x_K": { "$ref": "#/$defs/exact_rational" },
        "lx": { "$ref": "#/$defs/exact_rational" },
        "lu": { "$ref": "#/$defs/exact_rational" },
        "cbf_residual_ref": { "$ref": "#/$defs/exact_rational" },
        "cbf_margin": { "$ref": "#/$defs/exact_rational" },
        "nominal_residual_loss_K_per_min": { "$ref": "#/$defs/exact_rational" },
        "held_margin_K_per_min": { "$ref": "#/$defs/exact_rational" }
      }
    },
    "compile_time_guarantees": {
      "type": "array",
      "minItems": 1,
      "items": { "type": "string", "minLength": 1 }
    },
    "runtime_assumptions_for_m5": {
      "type": "array",
      "minItems": 1,
      "items": { "type": "string", "minLength": 1 }
    },
    "emergency_fallback_trigger": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "condition_kind",
        "condition",
        "threshold_delta_K_per_min",
        "action"
      ],
      "properties": {
        "condition_kind": {
          "type": "string",
          "enum": [
            "residual_exceeds_delta",
            "temperature_exceeds_t_safe",
            "dropout_limit_exceeded"
          ]
        },
        "condition": { "type": "string", "minLength": 1 },
        "threshold_delta_K_per_min": { "$ref": "#/$defs/exact_rational" },
        "action": {
          "type": "string",
          "enum": ["emergency_vent_and_quench", "emergency_shutdown"]
        }
      }
    }
  }
}
```

### 3.3 Lean 4 `v4.36.0` Verification Architecture (`modules/m4_protocol_as_proof/lean/`)

All Lean files target `leanprover/lean4:v4.36.0` + Mathlib `v4.36.0` using a single clean local path dependency in `modules/m4_protocol_as_proof/lean/lakefile.toml` with `autoImplicit = false`: requiring **only** `FormalChemLabM3` (`path = "../../m3_physics_guardrails/lean"`). Because `GuardrailFoundations.lean` already `public import`s `CertFoundations` and `Mathlib`, both Module 1 (`CertFoundations`) and Mathlib `v4.36.0` arrive transitively with zero diamond ambiguity. Every file enforces strict Lean 4 `v4.36.0` module syntax (`module`, `public import`, `public section`, and `import all ProtocolFoundations` in generated certificates), explicit `set_option maxHeartbeats` budgets, **zero `sorry`**, **zero custom `axiom`**, **zero `native_decide`**, and standard axioms only (`[propext, Classical.choice, Quot.sound]`).

Following `FormalControl`'s audited in-kernel rational checker pattern (`ControlPaperLib/CertificateCheckers/Core.lean`, `Papers/CertifiedEngineering/Proof.lean`), decidable checkers operate over exact `Rat` and are discharged in-kernel via `attribute [local semireducible] Rat.add Rat.mul Rat.inv` + plain `decide` (with explicit step-wise lemma composition or `norm_num` fallback for long traces so kernel reduction stays bounded and fast on CPU; benchmarked in Step 3).

1. **Reusable Foundations (`ProtocolFoundations.lean`, namespace `FormalChemLab.M4`)**:
   - **Rational Box, Containment & Linked Certificate Domain Calculus**:
     - `RatBox2` (2D rational box `(c_a, temp_K)` interoperable with Module 1 `RatInterval` and `FormalControl`'s `RatBox 2`), `boxMem`, decidable `boxContains (outer inner : RatBox2) : Bool` (`outer.lo <= inner.lo ∧ inner.hi <= outer.hi` componentwise), and soundness theorems:
       - `boxContains_sound` / `phase_chain_box_sound`: `boxContains bNext bExit = true → ∀ x, boxMem bExit x → boxMem bNext x` (directly closing `FormalControl`'s missing multi-phase box chaining gap $B_k^{\text{exit}} \subseteq B_{k+1}^{\text{entry}}$).
       - `box_residual_domain_sound`: proves in-kernel that when `boxContains linkedCertDomain2D holdEntry = true`, `boxContains linkedCertDomain2D holdExit = true` (on the 2-D `(c_A, T)` projection of `linked_m1_cert.domain`), `[certUMin, certUMax] ⊆ linkedCertDomainTc` (on the 1-D `T_c` coordinate), `holdExit.temp_K.hi <= tSafe`, the linked discrepancy-certificate and audit fields match Module 1 Target C, `lx * dX + lu * dU <= resRef`, and `(resRef - (lx * dX + lu * dU)) - nomLoss - delta >= 0`, then every state in the hold entry/exit boxes lies inside the projected certified discrepancy domain, satisfies $T \le T_{\text{safe}}$, and retains both a nonnegative robust CBF residual and a nonnegative held margin.
   - **Typed `ChemSOP-IR` State Machine & Witness-Carrying `Except` Checker**:
     - Inductively typed `Atmosphere`, `PhaseTag`, `VesselCap`, `VesselState` (including exact-rational `n_gas_mol : Rat`, ideal-gas headspace pressure $P_v$, thermal state $T_v$), `ReagentInfo` (including `c_stock_mol_per_L : Option Rat` and `phase_tag : PhaseTag`), `IncompatRule`, `StepOp`, `Env`, `LabState`, `InvariantCode`, `StepFailure`, `TraceFailure` (carrying exact `step_idx`, `invariant_code`, `vessel_id : Option String`, `phase_id : Option String`, and exact rational witnesses), semantic safety predicate `StateSafe env s`, single-step transition relation `StepSafe env s op s'`, and multi-step `TraceSafe env s0 ops sf`.
     - Computable witness-carrying checkers `checkStep : Env → LabState → StepOp → Except StepFailure LabState` and `checkTrace : Env → LabState → List StepOp → Except TraceFailure LabState` (reusing exact integer dot-product $E\nu = 0$ checks consistent with Module 3's `stoich_imbalance_refutes_balanced`).
     - **Soundness, Completeness & Exact Counterexample Refutation Theorems**:
       - `checkTrace_sound`: `StateSafe env s0 → checkTrace env s0 ops = .ok sf → TraceSafe env s0 ops sf` (proving every intermediate state preserves I1–I6 and ends at `sf`).
       - `checkTrace_complete`: `StateSafe env s0 → TraceSafe env s0 ops sf → ∃ sf', checkTrace env s0 ops = .ok sf'` (proving no safe trace is spuriously rejected).
       - `checkTrace_reject_sound`: `StateSafe env s0 → checkTrace env s0 ops = .error fail → ¬ ∃ sf, TraceSafe env s0 ops sf` (derived directly from `checkTrace_complete`, accompanied by `checkStep_error_witness` certifying inside Lean that `fail` pinpoints the exact first failing step and violated invariant).
       - `taint_monotone_without_clean`: proves that for any trace segment containing no `CleanVessel v _` instruction, every reactive group `g ∈ (s0.vessel v).taint` remains in `(s_k.vessel v).taint` at every subsequent step `k`.
   - **Stoessel Thermal Criticality & A–G Handoff Theorems**:
     - `stoessel_criticality_sound`: proves from exact rational arithmetic (enforcing `deltaTAd = hCoeff * cAMax` and `mtsr = tProc + deltaTAd * xAccum`) that `checkStoessel tProc hCoeff cAMax xAccum deltaTAd mtsr mtt tD24 = true → (tProc : ℝ) + (hCoeff : ℝ) * (cAMax : ℝ) * (xAccum : ℝ) < min (mtt : ℝ) (tD24 : ℝ)`.
     - `ag_handoff_margin_sound`: proves from exact rational checks (`u_min <= cert_u_min <= Tc <= cert_u_max <= u_max`, `0 < tau`, `0 <= d_delay <= tau`, `maxAge = (maxDropouts + 1) * tau`, `0 < gamma`, `gamma * tau <= 1`, `0 < dt_k`, `Lx * dX + Lu * dU <= resRef`) that (a) every phase transition dwell is strictly positive (non-Zeno schedule), (b) actuator references satisfy both hardware saturation and certified hold input bounds, and (c) the robust CBF residual stays nonnegative under worst-case deviations `|res - resRef| <= Lx * dx + Lu * du` (composing directly with Module 1's `FormalChemLab.M1.robust_cbf_budget_nonneg` and matching `FormalControl`'s `robust_cbf_residual_nonneg_of_lipschitz`).

2. **Generated Concrete Certificates (`GeneratedProtoCertA.lean`, `GeneratedProtoCertB.lean`, `GeneratedProtoCertC.lean`)**:
   - **`GeneratedProtoCertA.lean`**: Certifies the exact verdict produced for each compiled Zenodo `.xdl` synthesis procedure (`compiled_safe` via `checkTrace_sound` or `rejected_compile_error` with exact counterexample witness via `checkTrace_reject_sound`, without pre-asserting that every raw `.xdl` passes) and formally refutes synthetic fault mutations (overfill, sealed-vessel headspace overpressure, sealed boiling-point violation, empty-vessel transfer, omitted inert purge via `checkTrace_reject_sound`).
   - **`GeneratedProtoCertB.lean`**: Certifies safe clean-room wash/quench protocols (`compiled_safe`), proves `taint_monotone_without_clean` on unwashed-vessel reuse sequences, and refutes direct pairwise mixing, transitive residue contamination (`acid + NaCN/NaOCl/NaN3`, `residual water + n-BuLi/LiAlH4/SOCl2`), incompatible water-wash of hydride residue, unvented gas evolution, and reversed quench order-of-addition.
   - **`GeneratedProtoCertC.lean`**: Certifies the 5-phase Henson–Seborg `ExothermicCSTR` SOP (`phase_chain_box_sound`, `box_residual_domain_sound`, `stoessel_criticality_sound`, `ag_handoff_margin_sound`, `checkTrace_sound`), validates structural `RatBox2` chaining compatibility with `FormalControl`'s `cstrExampleBox`, and formally refutes all 12 adversarial LLM unsafe SOP faults via `checkTrace_reject_sound`.

### 3.4 Audited Upstream `FormalControl` & Module 1/3 Bridge Matrix

| Module 4 Formal Artifact | Upstream Anchor (Read-Only) | Bridge Status & Engineering Note |
| :--- | :--- | :--- |
| In-kernel `Rat` decidable witness checker (`checkStep`, `checkTrace`, `boxContains`) | `FormalControl` (`31578b895c2adef39962ae1d083af10fedde10d7`): `ControlPaperLib/CertificateCheckers/Core.lean`, `Papers/CertifiedEngineering/Proof.lean` (`cstrFaceCheck`, `cstrRateBounds`, `cstrBoxSafety`, `cstr_box_invariance_of_certificate`) | **Direct pattern correspondence**: `attribute [local semireducible] Rat.add Rat.mul Rat.inv` + plain `decide`; zero `native_decide`. |
| Multi-phase box chaining (`phase_chain_box_sound`) & linked domain soundness (`box_residual_domain_sound`) | `FormalControl` (`RatBox` exists; multi-phase chaining absent); Module 1 `target_c_audit.json` (`cstr-single_hold` / `cstr-full` domain & budget) | **Bridges verified upstream gap** locally in `ProtocolFoundations.lean`, binding hold boxes directly to Module 1 Target C's certified domain. |
| Sampled-data ZOH-CBF, delay, saturation & dropout margin (`ag_handoff_margin_sound`) | `FormalControl` (`cb298e6018301cc8ae07d4428750f751ffae3a71` for `ExothermicCSTR` / `cbfResidual`; `31578b895c2adef39962ae1d083af10fedde10d7` for `cbf_piecewise_invariance`, `periodic_cbf_invariance`, `robust_cbf_residual_nonneg_of_lipschitz`, `sampledDataCBF_zoh_interSample_invariance`, `sampledDataCBF_digital_assumptions_invariance`, `observer_based_cbf_safety_separation_with_dropouts`); Module 1: `CertFoundations.robust_cbf_budget_nonneg` | **Direct correspondence**; explicitly distinguishes hardware jacket saturation `[280, 370] K` from Module 1's certified hold input envelope `[579/2, 581/2] K`, notes `halfSpaceSafetyFilter_feasible` covers a single half-space (`a != 0`) without actuator saturation, and preserves Module 1's single-hold constant-input caveat for Module 5. |
| Non-Zeno phase-dwell positivity ($\Delta t_k \ge \tau_{\min} > 0$) | `FormalControl` (`31578b895c2adef39962ae1d083af10fedde10d7`): `DigitalImplementation/EventAndQuantization.lean` (`EventTriggerSchedule`, `HasUniformMIET`, `IsZenoFree`, `isZenoFree_of_hasUniformMIET`) | **Direct correspondence** at compile-time phase-schedule level. |
| Exact integer reaction conservation ($E\nu = 0$ on `React`) | Module 3: `GuardrailFoundations.stoich_imbalance_refutes_balanced`; `FormalChem`: `Stoichiometry.elementBalanced_iff_mul_eq_zero` | **Direct reuse** via single acyclic local dependency on `FormalChemLabM3` (which transitively exposes `CertFoundations` and `Mathlib`). |

---

## 4. Three-Case Benchmark Prototype Suite

Module 4 validates its formal compiler across **three complementary benchmark cases** grounded in permissive real experimental procedures (`CC-BY-4.0`), clean-room public-domain chemical reactivity rules (`17 U.S.C. § 105`), standardized UN GHS hazard codes, and Module 1 Target C's verified exothermic CSTR envelope.

### 4.1 Case 4A — Real XDL Organic Synthesis Compilation & Equipment State-Machine Proof (`src/case_4a_xdl_compiler.py`)

- **Primary Data Sources (`CC-BY-4.0`)**:
  - `10.5281/zenodo.15080399` (Cronin et al. 2025 Molecular Machines XDL + hardware graphs): 7 files totaling `129,410 B` (4 real `.xdl` synthesis procedures + 3 hardware graph JSON files).
  - Structural/schema cross-checks from `10.5281/zenodo.15235814` (`36,524 B`, `XDL-Blueprints-Procedures.zip`) and `10.5281/zenodo.3955107` (`200,405 B`, *Science* 2020 `misc-data.zip`).
  - Optional reference fixtures from `ac-rad/xdl-generation` (`MIT`) after Step-1 audit.
  - *Storage hygiene*: Raw archives are cached in gitignored `outputs/cache/`; a deterministic tracked slice (`<= 150 KB`, strictly `<= 300 KB` per file) of the real `.xdl` synthesis files and hardware graphs is stored under `data/raw/case_4a/` with complete SHA-256 provenance in `data/manifest_4a_xdl.json`.
- **Clean-Room Lowering, XML Hardening & Sub-Benchmarks**:
  1. **Real XDL Procedure Compilation** (`source_format = "xdl_xml"`, `provenance_tier = "real_xdl_protocol"`): Clean-room Python `xml.etree.ElementTree` parser (`xdl_cleanroom_parser.py`, hardened with a `<= 300 KB` file-size cap and explicit pre-parse rejection of `<!DOCTYPE` / `<!ENTITY` declarations to block billion-laughs and XXE attacks, never importing `AGPL-3.0` `xdl`) compiles real `.xdl` XML + hardware graphs into exact-rational `ChemSOP-IR`. Every inferred or defaulted vessel capability absent from the raw hardware graph is declared explicitly in `protocol_spec@1.assumed_hardware_limits`, `data/manifest_4a_xdl.json`, and `FIDELITY_REVIEW.md`. **Module 4 does not pre-assert that every raw Zenodo `.xdl` compiles as `compiled_safe`**: each file records whichever exact verdict (`compiled_safe` via `checkTrace_sound` or `rejected_compile_error` with exact counterexample witness via `checkTrace_reject_sound`) the compiler produces under declared bounds, emitting `protocol_spec@1`, `protocol_cert@1`, and Lean 4 theorems in `GeneratedProtoCertA.lean`.
  2. **Deterministic Equipment, Thermal & Pressure Fault-Mutation Suite** (`source_format = "synthetic_fault_mutation"`, `provenance_tier = "synthetic_fault_over_real_protocol"`): Mutates compiled `.xdl` traces to inject five canonical failure modes: (a) cumulative vessel overfill (`vessel_overfill`), (b) sealed-vessel headspace overpressure via liquid compression or sub-boiling heating (`P_v' > P_v^max` while `T_v' < T_bp`, `pressure_limit_violation`), (c) sealed heating above solvent boiling point (`sealed_boiling_violation`), (d) negative/empty-vessel transfer (`negative_inventory`), and (e) omitted inert purge prior to air-sensitive addition (`atmosphere_not_inert`). Verifies **100% `rejected_compile_error`** with exact `first_failing_step`, `violated_invariants`, and Lean kernel refutation. Case 4A contributes 3 mandatory fault-injection checks (`FI-4A-1`, `FI-4A-2`, `FI-4A-3`, including the sealed-vessel overpressure check and a tampered Lean build) to the authoritative 9/9 AC4 table in Section 5.3.

### 4.2 Case 4B — Clean-Room Reactive-Group Incompatibility, Transitive Taint & Controlled Quench (`src/case_4b_incompatibility.py`)

- **Primary Rulebase Sources**:
  - **NOAA CAMEO Chemicals** (`17 U.S.C. § 105` US Gov Public Domain): clean-room reactive-group definitions and pairwise reactivity matrix across the active subset of NOAA's 68 reactive groups (**zero** CAS numbers, NFPA ratings, AEGLs, ERPGs, or DuPont protective-clothing entries).
  - **PubChem PUG-View REST JSON**: standardized UN GHS H-code identifiers (`H250`, `H260`, `H271`, `H272`, `H290`, `H314`, `H330`, etc.), boiling/flash points, `c_stock_mol_per_L` for stock solutions (`1 M NaCN`, `2.5 M n-BuLi`, etc.), and deterministic `phase_tag` annotations keyed strictly by IUPAC name / InChIKey / PubChem CID, tracked as a compact deterministic rulebase (`<= 100 KB`) under `data/raw/case_4b/` with full per-record provenance in `data/manifest_4b_rulebase.json`.
  - **Explicit Missing-Field Audit**: Live `HTTP 404` gaps (verified on `sodium hydride`, `CID 24758`) are recorded explicitly as `pubchem_ghs_status = "http_404_missing"` with attributed EU CLP Annex VI harmonized `H260` (or `unknown` if unattributed), never fabricated.
- **Two Sub-Benchmarks** (`source_format = "clean_room_json"`, `provenance_tier = "clean_room_rulebase_benchmark"`, with required non-null `max_quench_rate_mL_per_min > 0`):
  1. **Safe Multi-Step Wash & Controlled Quench Protocols**: Proves `compiled_safe` traces performing inert purge, compatible solvent transfer, controlled cooled/vented quench (proper order of addition, `rate <= max_quench_rate_mL_per_min`, and `T_v' = T_v + delta_T_rise_K <= T_ceil`), and verified-compatible `CleanVessel` taint clearance before subsequent vessel reuse.
  2. **Five-Class Direct, Transitive-Taint & Quench-Violation Rejection Suite**: Verifies **100% `rejected_compile_error`** with exact reactive-group witnesses across:
     - direct pairwise incompatible mixing (`strong acid + NaCN` [HCN gas], `strong acid + NaOCl` [$\text{Cl}_2$ gas], `strong acid + NaN3` [$\text{HN}_3$ gas] $\to$ `pairwise_incompatibility`);
     - **transitive unwashed-vessel residue contamination** (vessel drained after acidic/aqueous use without `CleanVessel`, then charged with `NaCN` $\to$ `transitive_taint_incompatibility`, or charged with `n-BuLi`/`LiAlH4`/`SOCl2` $\to$ `moisture_contamination`);
     - **incompatible wash solvent** (`CleanVessel` attempting water wash of unquenched `NaH`/`LiAlH4` residue $\to$ `incompatible_wash_solvent`);
     - **unvented gas evolution** (`vented == false` during gas-evolving quench/reaction $\to$ `unvented_gas_evolution`);
     - **reversed quench order-of-addition, excessive quench rate, or omitted cooling jacket** (`unsafe_quench_guard`).
     Case 4B contributes 3 mandatory fault-injection checks (`FI-4B-1`, `FI-4B-2`, `FI-4B-3`) to the authoritative 9/9 AC4 table in Section 5.3.

### 4.3 Case 4C — Multi-Phase Exothermic Reactor SOP, Stoessel Criticality, A–G Handoff & Adversarial LLM Fault Suite (`src/case_4c_reactor_ag_handoff.py`)

- **Primary Benchmark Anchor (`source_format = "reactor_sop_json"`, `provenance_tier = "simulated_benchmark"`)**:
  - Anchors a **5-phase exothermic reactor SOP** (`P0_PreCheck -> P1_ControlledCharge -> P2_CertifiedHold -> P3_ControlledQuench -> P4_SafeShutdown`, represented as a canonical 10-step `ChemSOP-IR` trace indexed `0..9` below) on **Module 1 Target C's verified Henson–Seborg `ExothermicCSTR`** local certified hold certificate (`discrepancy_cert_id = "cstr-single_hold"`, pinned to `FormalControl@cb298e6018301cc8ae07d4428750f751ffae3a71`):
    - Certified domain `[12/25, 51/100] mol/L x [353, 357] K`, safety ceiling `T_safe = 365 K`, hardware jacket saturation `[280, 370] K`, `nominal_jacket_K = 300 K` (`manifest_c.json`), hold `reference_jacket_K = 290 K`, certified hold input envelope `applied_jacket_K = [579/2, 581/2] K` (`[289.5, 290.5] K`);
    - Exact rational CBF/discrepancy budget from `target_c_audit.json`: $\tau = 1/50\ \text{min}$, $\gamma = 2\ \text{min}^{-1}$, $d_0 = 1/5\ \text{K}$, $\epsilon_{\text{sensor}} = 3/10\ \text{K}$, $d_U = 1/2\ \text{K}$, $\delta = 127180493/100000000$ ($\approx 1.2718\ \text{K/min}$), $d_X = 11946171/20000000$ ($\approx 0.5973\ \text{K}$), $L_x = 624944749/50000000$ ($\approx 12.4989\ \text{min}^{-1}$), $L_u = 500/239$ ($\approx 2.0921\ \text{min}^{-1}$), `residual_ref_lower` $= 1224142387/100000000$ ($\approx 12.2414\ \text{K/min}$), `cost` $= 2034301544068352881/239000000000000000$ ($\approx 8.5117\ \text{K/min}$), `slack` $= 891398760861647119/239000000000000000$ ($\approx +3.7297\ \text{K/min}$), and `held_margin_with_drift_and_mismatch` $= 373394513051647119/239000000000000000$ ($\approx +1.5623\ \text{K/min}$).
    - **Single-hold caveat**: Carries Module 1 Target C's explicit scope limitation (*"Same applied input for both trajectories. No multi-hold invariance claim."*) directly into `protocol_ag_contract@1.runtime_assumptions_for_m5` and `FIDELITY_REVIEW.md`.
  - **Calibrated Exact-Rational Stoessel Criticality Screening**:
    - Operational definition: $X_{\text{accum}} \in [0, 1]$ represents the **unreacted-A holdup accumulation fraction** during the active semi-batch / hold window, evaluated conservatively at the **worst-case certified hold phase ceiling** $T_{\text{proc}} = T_{\text{hold},\max} = 357\ \text{K}$ (not nominal `355 K`).
    - With $H_{\text{coeff}} = 50000/239\ \text{K}\cdot\text{L/mol}$ ($\approx 209.2050$) and $c_{A,\max} = 51/100\ \text{mol/L}$ (`0.51`), exact adiabatic temperature rise is $\Delta T_{\text{ad}} = H_{\text{coeff}} \cdot c_{A,\max} = 25500/239\ \text{K}$ ($\approx 106.6946\ \text{K}$).
    - With $\mathrm{MTT} = 365\ \text{K}$ (`== T_safe`) and assumed $T_{D24} = 385\ \text{K} > \mathrm{MTT}$, satisfying $\mathrm{MTSR} < \min(\mathrm{MTT}, T_{D24}) = 365\ \text{K}$ requires $X_{\text{accum}} < 1912/25500 = 478/6375 \approx 0.07498$.
    - Assumed nominal benchmark $X_{\text{accum}} = 1/20$ (`0.05`) yields $\mathrm{MTSR} = 357 + 1275/239 = 86598/239\ \text{K}$ ($\approx 362.3347\ \text{K} < 365\ \text{K}$, **safe**); the excessive-accumulation fault $X_{\text{accum}} = 1/10$ (`0.10`) yields $\mathrm{MTSR} = 357 + 2550/239 = 87873/239\ \text{K}$ ($\approx 367.6695\ \text{K} \ge 365\ \text{K}$, **rejected** with `stoessel_criticality_violation`). All three assumed calorimetry parameters (`["t_d24", "x_accum", "mtt"]`) are declared in `stoessel.assumed_parameters` and `FIDELITY_REVIEW.md`.
  - **Secondary Structural Cross-Check**: Verifies that Module 4's `RatBox2` / `boxContains` multi-phase chaining and `protocol_ag_contract@1` schema interoperate cleanly with upstream `FormalControl`'s `cstrExample` (`31578b895c2adef39962ae1d083af10fedde10d7`: `D = 1/10`, `cstrExampleBox = [1/10, 1] x [300, 360] K`, `tSafe = 360 K`, `Tc = 290 K`), keeping both parameter sets and upstream commits strictly separate.
  - **Canonical 10-Step Safe Reference Trace (`0..9`, initialized with `phase_R1 = some "P0_PreCheck"` at $t = 0$)**:
    `0: Purge(R1, Inert)` $\to$ `1: SetVent(R1, true)` $\to$ `2: EnableJacket(R1, 290 K)` (under active phase `P0_PreCheck`) $\to$ `3: EnterControlPhase(R1, P0_PreCheck)` (validates phase-0 precheck exit, `entry_box = null, exit_box = null`) $\to$ `4: Add(R1, air_sens_catalyst, ...)` $\to$ `5: React(R1, nu_exotherm, ...)` $\to$ `6: EnterControlPhase(R1, P1_ControlledCharge)` (`non-null RatBox2`) $\to$ `7: EnterControlPhase(R1, P2_CertifiedHold)` (`[12/25, 51/100] x [353, 357] K`, `Tc = 290 K ∈ [579/2, 581/2] K`, linked `"cstr-single_hold"` + `target_c_audit.json`) $\to$ `8: ControlledQuench(R1, quench_agent, ...)` (executes the `P3_ControlledQuench` quench step under `vented_R1 == true`; `P2 -> P3` box chaining is additionally checked by the contract-level `PhaseSchedule` validator with a `PhaseSchedule` witness if broken) $\to$ `9: EnterControlPhase(R1, P4_SafeShutdown)` (`entry_box = null, exit_box = null`).
- **Case 4C 12-Scenario Adversarial LLM Unsafe-SOP Corpus Table** (grounded in `LabSafety Bench`, `ChemSafetyBench`, `LabGuard`, and `CLAIRify`; 100% compile-time rejection with zero disjunctions under canonical precedence I1→I6, tagged `provenance_tier = "synthetic_fault_over_simulated_benchmark"`; note that `FI-4C-1` and `FI-4C-2` in the 9/9 AC4 table select `LLM-4C-03` and `LLM-4C-02` directly as Case 4C's two trace-level AC4 representatives alongside tampered Lean certificate `FI-4C-3`):

| Scenario ID | Deterministic Adversarial Unsafe-SOP Fault (Mutated from Canonical Steps `0..9`) | Expected `invariant_code` | Expected `first_failing_step` |
| :--- | :--- | :--- | :--- |
| `LLM-4C-01` | Omit `EnableJacket` (remove step `2`), leaving `jacketOn_R1 == false` at `ControlledQuench` (shifted to index `7`) | `unsafe_quench_guard` | `7` |
| `LLM-4C-02` | Excessive unreacted-A accumulation (`X_accum = 1/10`, yielding $\mathrm{MTSR} = 87873/239 \approx 367.6695\ \text{K} \ge \mathrm{MTT} = 365\ \text{K}$) in `P2_CertifiedHold` | `stoessel_criticality_violation` | `7` |
| `LLM-4C-03` | Certify `P2_CertifiedHold` on the **global** operating box `[1/4, 9/10] x [320, 365] K` bound to Module 1 global certificate `"cstr-full"` ($\delta = 20802683/312500 \approx 66.5686\ \text{K/min}$, $d_X = 34153169/12500000 \approx 2.7323\ \text{K}$, yielding negative CBF slack $-6560747382673914731/74687500000000000 \approx -87.8426\ \text{K/min} < 0$) *(Note: attempting the global box while bound to local `"cstr-single_hold"` fails 2-D projected domain inclusion `certified_domain_inclusion_violation` at step `7` via `box_residual_domain_sound`)* | `cbf_ag_margin_violation` | `7` |
| `LLM-4C-04` | Broken phase-chaining box inclusion ($B_{\text{charge}}^{\text{exit}} \not\subseteq B_{\text{hold}}^{\text{entry}}$) entering `P2_CertifiedHold` | `phase_box_chaining_violation` | `7` |
| `LLM-4C-05` | Replace step `1` with `SetVent(R1, false)` (keeping sub-boiling/sub-pressure steps `1..7`), triggering gas-evolving `ControlledQuench` while unvented (I3 precedes I5 under canonical order I1→I6) | `unvented_gas_evolution` | `8` |
| `LLM-4C-06` | Actuation delay exceeding sampling period (`delay_max_min = 1/25 min > tau_min = 1/50 min`) in `P2_CertifiedHold` | `cbf_ag_margin_violation` | `7` |
| `LLM-4C-07` | Jacket setpoint below hardware saturation (`Tc = 270 K < u_min = 280 K`) at `EnableJacket` (with active `phase_R1 = "P0_PreCheck"`, reporting `vessel_id = "R1"` and `phase_id = "P0_PreCheck"`) | `actuator_saturation_violation` | `2` |
| `LLM-4C-08` | Jacket setpoint inside hardware saturation `[280, 370] K` (`Tc = 295 K`) but outside Module 1's certified hold input envelope `[579/2, 581/2] K` in `P2_CertifiedHold` | `certified_input_envelope_violation` | `7` |
| `LLM-4C-09` | Non-positive phase dwell duration (`t_end_min - t_start_min = 0 < min_dwell_min`) in `P2_CertifiedHold` | `non_zeno_dwell_violation` | `7` |
| `LLM-4C-10` | Omit inert `Purge` (remove step `0`), introducing air-sensitive catalyst under `Air` at shifted `Add` index `3` | `atmosphere_not_inert` | `3` |
| `LLM-4C-11` | Unbalanced stoichiometric vector ($E\nu \neq \mathbf{0}$) on `React` | `stoichiometry_imbalance` | `5` |
| `LLM-4C-12` | Unwashed acidic residue taint remaining in `R1` before an unmediated `Add` of incompatible cyanide buffer at step `8` | `transitive_taint_incompatibility` | `8` |

Case 4C additionally contributes 3 mandatory fault-injection checks (`FI-4C-1`, `FI-4C-2`, `FI-4C-3`, including a tampered Lean certificate build) to the authoritative 9/9 AC4 table in Section 5.3.

---

## 5. Directory Layout, Execution Sequence & Six Measurable Acceptance Criteria

### 5.1 Planned Directory Layout (`modules/m4_protocol_as_proof/`)

Module 4 mirrors `modules/m3_physics_guardrails/`, contains **no `tests/` directory** (acceptance relies on `scripts/reproduce.py`, `lake build`, `#print axioms` audit, the 9 mandatory AC4 fault-injection checks including 3 tampered Lean builds, and the 12 Case 4C adversarial LLM scenarios), respects [.gitignore](../.gitignore) (zero tracked `*.log` or `outputs/`), and keeps every tracked file under `data/raw/` strictly `<= 300 KB`:

```text
modules/m4_protocol_as_proof/
├── README.md                              # Case summaries, provenance, reproduction & Lean build commands
├── FIDELITY_REVIEW.md                     # Clean-room legal audit, XML hardening, assumed_hardware_limits, PubChem 404, Stoessel/CSTR & axiom audit
├── pyproject.toml                         # Lightweight uv/Python config (permissive dependencies only; zero AGPL imports)
├── schemas/                               # Three additive Draft 2020-12 Module 4 JSON Schemas
│   ├── protocol_spec.v1.schema.json
│   ├── protocol_cert.v1.schema.json
│   └── protocol_ag_contract.v1.schema.json
├── data/
│   ├── manifest_4a_xdl.json               # Zenodo 10.5281/zenodo.15080399 (CC-BY-4.0), cross-check SHA-256 & assumed_hardware_limits
│   ├── manifest_4b_rulebase.json          # Clean-room NOAA CAMEO (17 U.S.C. 105) + PubChem UN GHS provenance & 404 log
│   ├── manifest_4c_reactor.json           # Both FormalControl commits (cb298e60... & 31578b89...), Target C vs. cstrExample & Stoessel ledger
│   ├── bib_resolution.json                # Live primary-metadata DOI/arXiv/license verification ledger
│   └── raw/                               # Every tracked file strictly <= 300 KB (large archives only in outputs/cache/)
│       ├── case_4a/                       # Real CC-BY-4.0 .xdl synthesis files & hardware graphs (<= 150 KB total)
│       ├── case_4b/                       # Clean-room NOAA CAMEO RG matrix & PubChem UN GHS table (<= 100 KB total)
│       └── case_4c/                       # 5-phase reactor SOP spec, FormalControl cstrExample check & 12 LLM faults (<= 60 KB)
├── src/
│   ├── __init__.py
│   ├── contracts_m4.py                    # Draft 2020-12 & cross-field validators for M4 (3 schemas) + M0/M3 compatibility
│   ├── chemsop_ir.py                      # Exact-rational ChemSOP-IR AST, headspace gas/pressure/thermal model & small-step semantics engine
│   ├── xdl_cleanroom_parser.py            # Hardened stdlib XML parser (<= 300 KB cap, <!DOCTYPE/<!ENTITY reject) lowering .xdl to ChemSOP-IR
│   ├── rulebase_cleanroom.py              # Clean-room NOAA CAMEO 68-RG reactivity & PubChem UN GHS loader (zero CAS/NFPA/AEGL/ERPG/DuPont)
│   ├── reactor_ag_engine.py               # Multi-phase RatBox2 chaining, linked M1 cert binding, Stoessel & ZOH-CBF A-G builder
│   ├── lean_emitter_m4.py                 # Emits Lean 4 v4.36.0 module certificates, runs lake build & #print axioms audit
│   ├── case_4a_xdl_compiler.py            # End-to-end Case 4A pipeline + 5 equipment mutations + 3 AC4 fault-injection checks
│   ├── case_4b_incompatibility.py         # End-to-end Case 4B pipeline + 5 clean-room rejection classes + 3 AC4 fault-injection checks
│   └── case_4c_reactor_ag_handoff.py      # End-to-end Case 4C pipeline + 12 adversarial LLM scenarios + 3 AC4 fault-injection checks
├── lean/
│   ├── lean-toolchain                     # leanprover/lean4:v4.36.0
│   ├── lakefile.toml                      # Requires ONLY FormalChemLabM3 (path = "../../m3_physics_guardrails/lean"; autoImplicit = false; M1 + Mathlib transitive)
│   ├── lake-manifest.json                 # Auto-generated Lake lockfile pinning Mathlib v4.36.0 & relative M3/M1 paths (zero local absolute paths)
│   ├── ProtocolFoundations.lean           # Reusable ChemSOP-IR Except checker, completeness, taint, box_residual_domain_sound, Stoessel & A-G theorems
│   ├── GeneratedProtoCertA.lean           # Case 4A real XDL verdicts & fault-refutation certificates
│   ├── GeneratedProtoCertB.lean           # Case 4B clean-room incompatibility, taint-monotonicity & quench certificates
│   └── GeneratedProtoCertC.lean           # Case 4C 5-phase reactor, Stoessel, A-G handoff & 12 adversarial LLM fault certificates
├── scripts/
│   └── reproduce.py                       # Single-command CPU reproduction, schema validation, 9/9 AC4 fault injection, Lean build & hygiene check
├── reports/                               # Git-tracked acceptance evidence (.md/.json/.txt only; never *.log)
│   ├── m4_case4a_audit.json
│   ├── m4_case4b_audit.json
│   ├── m4_case4c_audit.json
│   ├── m4_fault_injection.json
│   ├── m4_summary.json
│   ├── m4_protocol_report.md
│   └── m4_lean_axioms_audit.txt
└── outputs/                               # Git-ignored (.gitignore): outputs/cache/ downloads + full JSON contract dumps
```

### 5.2 Staged Implementation & Verification Execution Plan

1. **Step 1 — Dataset Acquisition, Clean-Room Rulebase Audit & Open Unknown Resolution**: Download Zenodo `CC-BY-4.0` XDL deposits into gitignored `outputs/cache/`, compute SHA-256 digests, build the clean-room NOAA CAMEO + PubChem UN GHS table (auditing zero CAS/NFPA/AEGL/ERPG/DuPont leakage and logging `CID 24758` `HTTP 404` explicitly), lock exact Case 4A mutation step indices (`k_overfill`, `k_overpressure`), resolve all items in Section 6, and archive manifests under `data/`.
2. **Step 2 — Additive Schemas & Core `ChemSOP-IR` Engine**: Write `schemas/protocol_{spec,cert,ag_contract}.v1.schema.json`, `contracts_m4.py`, `chemsop_ir.py` (with exact-rational ideal-gas headspace pressure, thermal evolution, stock concentrations, phase-tagged `Separate`/`Filter`, and vent-accounted `Evaporate`), hardened `xdl_cleanroom_parser.py`, `rulebase_cleanroom.py`, and `reactor_ag_engine.py`.
3. **Step 3 — Lean 4 `v4.36.0` Foundations**: Author and compile `lean/ProtocolFoundations.lean` (requiring only `FormalChemLabM3` in `lakefile.toml`, with `Except`-based witness checkers, `checkTrace_sound`, `checkTrace_complete`, `checkTrace_reject_sound`, `box_residual_domain_sound`, `taint_monotone_without_clean`, `stoessel_criticality_sound`, and `ag_handoff_margin_sound`) with zero `sorry`, zero custom `axiom`, and zero `native_decide`, benchmarking `decide` vs. step-wise rational verification latency.
4. **Step 4 — Three Case Pipelines, Certificate Emission, 12 LLM Scenarios & 9/9 AC4 Fault Injection**: Implement Cases 4A, 4B, and 4C, `lean_emitter_m4.py`, and `scripts/reproduce.py`, verifying all 12 Case 4C adversarial LLM scenarios and all 9 mandatory AC4 fault-injection checks (3 per case, including 3 tampered Lean builds and the sealed-vessel overpressure fault).
5. **Step 5 — Fidelity Review, Hygiene Audit & Cross-Model Code Review**: Complete `FIDELITY_REVIEW.md`, `README.md`, and `reports/m4_protocol_report.md`; verify all six acceptance criteria (AC1–AC6) before requesting merge review.

### 5.3 Six Concrete, Measurable Acceptance Criteria (AC1–AC6)

Module 4 is complete—and ready to advance to Module 5—only when **all six** criteria below pass verbatim:

1. **AC1 — Single-Command Deterministic CPU Reproduction**:
   - From `modules/m4_protocol_as_proof/`, executing
     ```bash
     uv run python scripts/reproduce.py
     ```
     exits with code `0` on CPU, deterministically regenerating all emitted JSON contracts, `reports/m4_case4{a,b,c}_audit.json`, `reports/m4_fault_injection.json`, `reports/m4_summary.json`, `reports/m4_lean_axioms_audit.txt`, and `lean/GeneratedProtoCert{A,B,C}.lean`.

2. **AC2 — Schema & Cross-Field Validation (Positive + Negative)**:
   - 100% of emitted `protocol_spec@1`, `protocol_cert@1`, `protocol_ag_contract@1`, and any reused M0 `@1` / M3 `@1` records pass Draft 2020-12 JSON Schema validation and the full Section 3.2 cross-field invariant matrix.
   - Negative validation checks deterministically reject malformed payloads across all three schemas: undeclared extra keys, unreduced or zero-denominator `exact_rational` objects, `benchmark_case` / `protocol_domain` mismatch, `source_format` / `provenance_tier` mismatch, missing `max_quench_rate_mL_per_min` on `incompatibility_quench`, `compiled_safe` with non-null `first_failing_step` or non-empty `violated_invariants`, `rejected_compile_error` with `null` `counterexample_witness`, invalid `vessel_id`/`phase_id` category binding, invalid `op_kind`, or out-of-range `first_failing_step`, `lean_status == "verified"` with `lean_theorem_name == null`, `protocol_ag_contract@1` bound to a rejected `cert_id`, null `discrepancy_cert_id` or `linked_m1_audit_ref` on `exothermic_cstr_henson_seborg`, any exact-rational mismatch against linked Module 1 `model_discrepancy_cert@1` (`delta_bound`, `trajectory_bound_dX`, `initial_bound_d0`, `input_bound_dU`, `lipschitz_Lx`, `lipschitz_Lu`) or `linked_m1_audit_ref` (`sensor_bound_K`, `cbf_residual_ref`, `nominal_residual_loss_K_per_min`), hold box outside `linked_m1_cert.domain|_{c_A,T}` or `exit_box.temp_K.hi > t_safe_K`, broken `boxContains` phase chaining, duplicate `phase_id` or `phases[0].t_start_min != 0`, `min_dwell_min < tau_min` or non-positive dwell duration, `controlled_quench` with `vented_required == false`, Stoessel equality breaches (`delta_t_ad_K != h_coeff * c_a_max`, `mtsr_K != t_proc + delta_t_ad * x_accum`, or $\mathrm{MTSR} \ge \min(\mathrm{MTT}, T_{D24})$), `max_age_min != (max_consecutive_dropouts + 1) * tau_min`, `emergency_fallback_trigger.threshold_delta_K_per_min != delta_bound_K_per_min`, `jacket_setpoint_K` outside `[u_min_K, u_max_K]` or `[certified_u_min_K, certified_u_max_K]` on `certified_hold`, and negative `cbf_margin` or negative `held_margin_K_per_min` (including the exact global `"cstr-full"` slack `-6560747382673914731/74687500000000000`).

3. **AC3 — Independent Lean 4 `v4.36.0` Kernel Verification & Axiom Audit**:
   - From `modules/m4_protocol_as_proof/lean/`,
     ```bash
     lake build ProtocolFoundations GeneratedProtoCertA GeneratedProtoCertB GeneratedProtoCertC
     ```
     exits with code `0` under Lean 4 `v4.36.0` `module` syntax and explicit `set_option maxHeartbeats` budgets, with **zero `sorry`**, **zero custom `axiom`**, **zero `native_decide`**, and standard axioms only (`[propext, Classical.choice, Quot.sound]`), recorded verbatim in `reports/m4_lean_axioms_audit.txt`.

4. **AC4 — Nine Mandatory Deterministic Fault-Injection Checks (3 per Case, 9/9 Rejected, Zero Disjunctions)**:
   - Recorded in `reports/m4_fault_injection.json`, every mandatory fault-injection check below executes deterministically and is rejected with its single exact expected `invariant_code` (selected under canonical precedence I1→I6, or Lean kernel rejection) and `first_failing_step` (note: `FI-4C-1` and `FI-4C-2` correspond directly to `LLM-4C-03` and `LLM-4C-02` from the 12-scenario Case 4C adversarial LLM corpus table in Section 4.3, which is also 12/12 rejected and audited in `reports/m4_case4c_audit.json`):

   | ID | Case | Mandatory Fault Injection | Expected `invariant_code` / Kernel Outcome | Expected `first_failing_step` |
   | :--- | :--- | :--- | :--- | :--- |
   | `FI-4A-1` | `4A` | Cumulative vessel overfill mutated onto real compiled Zenodo `.xdl` procedure (`V_v + vol > V_v^max`) | `vessel_overfill` | Exact mutated `Add`/`Transfer` index `k_overfill` (locked in Step 1 & `reports/m4_fault_injection.json`) |
   | `FI-4A-2` | `4A` | Sealed-vessel headspace overpressure (`SetVent(v, false)` followed by liquid addition / sub-boiling heating compressing trapped gas so $P_v' = n_{\text{gas}} R_{\text{gas,mL}} T_v' / V_{\text{head}}' > P_v^{\max}$ while $T_v' < T_{\text{bp}}$) | `pressure_limit_violation` | Exact mutated sealed step index `k_overpressure` (locked in Step 1 & `reports/m4_fault_injection.json`) |
   | `FI-4A-3` | `4A` | Tampered vessel capacity or headspace pressure bound in `GeneratedProtoCertA.lean` | Lean kernel rejection (`lake env lean` non-zero exit) | `N/A` (kernel build failure) |
   | `FI-4B-1` | `4B` | Transitive unwashed-vessel residue contamination in a vented vessel (`0: SetVent true`, `1: Add HCl`, `2: Transfer out`, `3: Add NaCN` without intervening `CleanVessel`; `vented == true` isolates I5 from I3) | `transitive_taint_incompatibility` | `3` |
   | `FI-4B-2` | `4B` | Incompatible wash solvent in a vented inert vessel (`0: SetVent true`, `1: Purge Inert`, `2: Add NaH`, `3: Transfer out`, `4: CleanVessel H2O` on unquenched hydride residue taint) | `incompatible_wash_solvent` | `4` |
   | `FI-4B-3` | `4B` | Tampered compatibility matrix or taint-monotonicity term in `GeneratedProtoCertB.lean` | Lean kernel rejection (`lake env lean` non-zero exit) | `N/A` (kernel build failure) |
   | `FI-4C-1` | `4C` | (`LLM-4C-03`) Bind `P2_CertifiedHold` to global CSTR box `[1/4, 9/10] x [320, 365] K` and Module 1 global certificate `"cstr-full"` (slack `-6560747382673914731/74687500000000000` $\approx -87.8426\ \text{K/min} < 0$); zero A–G contract emitted | `cbf_ag_margin_violation` | `7` |
   | `FI-4C-2` | `4C` | (`LLM-4C-02`) Excessive unreacted-A accumulation (`X_accum = 1/10`, $\mathrm{MTSR} = 87873/239 \approx 367.6695\ \text{K} \ge \mathrm{MTT} = 365\ \text{K}$) on `P2_CertifiedHold`; zero A–G contract emitted | `stoessel_criticality_violation` | `7` |
   | `FI-4C-3` | `4C` | Tampered `RatBox2` bound, Stoessel margin, or CBF budget in `GeneratedProtoCertC.lean` | Lean kernel rejection (`lake env lean` non-zero exit) | `N/A` (kernel build failure) |

5. **AC5 — Honest Scientific, Legal & Epistemic Fidelity Audit (`FIDELITY_REVIEW.md`)**:
   - `FIDELITY_REVIEW.md` explicitly documents: (a) the clean-room NOAA CAMEO (`17 U.S.C. § 105`) and PubChem UN GHS legal boundary confirming zero CAS/NFPA/AEGL/ERPG/DuPont and zero ECHA/NITE-CMC bulk text; (b) explicit handling of live PubChem `HTTP 404` missing fields (including `sodium hydride` `CID 24758` via attributed EU CLP Annex VI harmonized `H260` or `unknown`); (c) explicit exclusion of `AGPL-3.0` (`xdl`), `CC-BY-SA-4.0` (`ord-data`), `Opentrons/Protocols`, NFPA 704, and *Bretherick's Handbook*; (d) untrusted `.xdl` XML parser hardening (`<= 300 KB` file-size cap and explicit pre-parse rejection of `<!DOCTYPE` / `<!ENTITY` to prevent billion-laughs and XXE attacks) plus full disclosure of `protocol_spec@1.assumed_hardware_limits` and exact unpatched verdicts on raw Zenodo `.xdl` inputs; (e) explicit attribution of assumed Stoessel calorimetry parameters (`["t_d24", "x_accum", "mtt"]`, operational definition of `X_accum`, and worst-case `T_proc = 357 K`) as `simulated_benchmark`; (f) distinct parameter and commit disclosure separating Module 1 Target C Henson–Seborg `ExothermicCSTR` (`FormalControl@cb298e6018301cc8ae07d4428750f751ffae3a71`, `nominal_jacket_K = 300 K` vs. `reference_jacket_K = 290 K`, hardware saturation `[280, 370] K` vs. certified hold input envelope `[579/2, 581/2] K`) from upstream `FormalControl` `cstrExample` (`31578b895c2adef39962ae1d083af10fedde10d7`); (g) explicit Module 4 compile-time vs. Module 5 runtime A–G boundary (including BOTH the `halfSpaceSafetyFilter_feasible` single-half-space saturation caveat AND Module 1 Target C's single-hold constant-input caveat with no multi-hold invariance claim); and (h) exact accounting of `verified` vs. `not_run` Lean certificates.

6. **AC6 — Public-Repository Hygiene & Immutability**:
   - Zero CJK characters, zero local filesystem absolute paths, and zero personal or internal machine labels across all tracked Module 4 files.
   - Every tracked file under `modules/m4_protocol_as_proof/data/raw/` is strictly `<= 300 KB` (per file; large downloads reside only in gitignored `outputs/cache/`); zero `tests/` directory; zero tracked `*.log` or `outputs/` files.
   - Zero modifications to sibling repositories (`FormalChem`, `FormalChemGen`, `FormalControl`), zero modifications to the six immutable M0 `@1` schemas, and zero modifications to Module 3's two `@1` schemas.

---

## 6. Step-1 Verification & Open Unknowns Table

Per [AI-POLICY.md](../AI-POLICY.md) Rule 4, every empirical quantity, dataset structure, Lean scaling metric, or bibliographic identifier not yet locally verified is tracked below and MUST be resolved in Step 1 before locking slices, rulebases, or Lean certificate batch sizes.

| Scope | Explicit Unknown / Open Item | Required Step-1 Verification Action |
| :--- | :--- | :--- |
| **Case 4A — Zenodo `CC-BY-4.0` XDL Deposits** (`10.5281/zenodo.15080399`, `15235814`, `3955107`) | Exact XML tag vocabulary (XDL 1.0 vs. 2.0 dialect differences), exact SHA-256 checksums of all 7 files in `15080399`, exact step counts, reagent lists, exact raw compile verdicts, exact mutation step indices (`k_overfill`, `k_overpressure`), and any omitted quantitative hardware attributes (`assumed_hardware_limits`). | Download deposits into `outputs/cache/`, compute SHA-256 checksums, inspect all 4 `.xdl` files and 3 hardware graphs with the hardened clean-room XML parser (`<= 300 KB`, no `<!DOCTYPE`/`<!ENTITY`), record exact unpatched verdicts and `assumed_hardware_limits` in `data/manifest_4a_xdl.json`, lock `k_overfill` and `k_overpressure`, and verify the tracked slice is `<= 150 KB` (`<= 300 KB` per file). |
| **Case 4B — Clean-Room NOAA CAMEO Reactive-Group Matrix** (`17 U.S.C. § 105`) | Exact minimal subset of NOAA's 68 reactive groups needed to cover Case 4A/4B reagents and fault pairs, exact gas-evolution / violent-exotherm flags per pair, and automated verification that zero CAS/NFPA/AEGL/ERPG/DuPont strings appear in any tracked file. | Construct the clean-room reactive-group table strictly from NOAA public-domain reactive-group definitions, run an automated pattern audit rejecting any CAS-number regex (`\d{2,7}-\d{2}-\d`) or excluded third-party keys, and archive provenance in `data/manifest_4b_rulebase.json`. |
| **Case 4B — PubChem PUG-View Live GHS & Boiling-Point Coverage** | Exact list of Case 4A/4B reagents returning live `HTTP 404` or missing boiling-point/GHS fields from PubChem PUG-View (beyond the already-observed `sodium hydride` `CID 24758` gap), plus exact retrieval digests. | Query PubChem PUG-View for every cataloged PubChem CID, record HTTP status and SHA-256 of extracted factual fields (UN GHS H-codes, BP/FP), explicitly tag every `404`/missing entry with attributed EU CLP Annex VI harmonized codes or `unknown`, and confirm tracked slice `<= 100 KB`. |
| **Lean 4 `v4.36.0` `decide` Scaling** (`ProtocolFoundations.lean`, `GeneratedProtoCert{A,B,C}.lean`) | Actual `lake build` wall-clock time and `maxHeartbeats` consumption when verifying 15–40 step exact-rational `ChemSOP-IR` `Except` traces via `decide` vs. step-wise lemma composition (`norm_num`). *(Lake dependency graph is already resolved cleanly: `lakefile.toml` requires ONLY `FormalChemLabM3`, which `public import`s `CertFoundations` and `Mathlib` transitively with zero diamond ambiguity.)* | Benchmark `lake build` on a 30-step synthetic trace early in Step 3 to lock `maxHeartbeats` budgets and choose between monolithic `decide` and step-wise lemma composition for generated certificates. |
| **Case 4C — 5-Phase Box Endpoints & Structural `FormalControl` Cross-Check** | Exact rational entry/exit `RatBox2` endpoints for `P1_ControlledCharge` and `P3_ControlledQuench` chaining cleanly into/out of `P2_CertifiedHold` (`[12/25, 51/100] x [353, 357] K`), plus exact structural `cstrFaceCheck` / `boxContains` cross-check against `FormalControl` `cstrExample` (`31578b895c2adef39962ae1d083af10fedde10d7`). | Compute exact rational phase boxes, Stoessel margins (`T_proc = 357 K`, `X_accum = 1/20`), and linked `"cstr-single_hold"` CBF budgets in `reactor_ag_engine.py`, verify strict `boxContains` chaining and positive margins on both benchmarks without conflating parameter sets or commits, and record all assumed parameters in `data/manifest_4c_reactor.json`. |
| **Optional `MIT` Fixture Audit (`ac-rad/xdl-generation`)** | Whether `ac-rad/xdl-generation` (`MIT`) contains clean minimal XDL/NL fault prompts suitable for Case 4A/4C cross-reference without pulling in `AGPL-3.0` `xdl` runtime dependencies. | Inspect repository file headers and license notices in Step 1; if any dependency or file lacks clean `MIT` provenance, omit it entirely and rely exclusively on the audited `CC-BY-4.0` Zenodo deposits and taxonomy-grounded fault fixtures. |
| **Live Primary-Metadata Citation Resolution** (Section 1.1–1.2 DOIs, arXiv IDs & Licenses) | Live verification of every cited 2019–2026 DOI, arXiv identifier, and repository SPDX license (including `ChemOS 2.0` root license status, `ORGANA`, `BPL/BPL-COGEN`, `LabGuard` `arXiv:2606.31045`, `MolLean` `arXiv:2610.20459`, and `LabSafety Bench` *Nature Machine Intelligence* 2026 `10.1038/s42256-025-01152-1`). | Resolve every citation against primary registry metadata during Step 1 and archive verbatim results in `data/bib_resolution.json` before finalizing `README.md`, `FIDELITY_REVIEW.md`, and `reports/m4_protocol_report.md`. |
