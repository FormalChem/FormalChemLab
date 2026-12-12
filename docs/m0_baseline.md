# Module 0: Focused Baseline Landscape and Minimal Interface Contract

> **Scope & Epistemic Policy.** This document establishes the Module 0 technical baseline for **FormalChemLab** (`Apache-2.0`) in compliance with [AI-POLICY.md](../AI-POLICY.md). Every section strictly separates **Verified Facts** (attributed to exact URLs, DOIs, SPDX license identifiers, or audited repo-relative paths), **Technical Assessment & Bottlenecks**, and **Unverified / Unknown Items**. Missing licenses, undocumented schemas, and unbenchmarked performance claims are explicitly marked `unknown` rather than estimated.

---

## 1. Verified Interval Arithmetic, Validated ODEs, and Formal Chemical Kinetics/Thermodynamics

### 1.1 Verified Facts

#### Lean 4 Ecosystem
- **`girving/interval`** (`https://github.com/girving/interval`, `Apache-2.0`): Implements a custom 64+64-bit software `Floating` representation, `Interval`, `Box`, and an `Approx` typeclass with conservative `exp`, `log`, and power bounds without trusting native IEEE `Float` hardware arithmetic.
- **`alerad/leancert` (LeanCert)** (`https://github.com/alerad/leancert`, `Apache-2.0`): Adopts an untrusted-search plus in-kernel-checker architecture for `Set.Icc` enclosures, transcendental functions (`exp`, `sin`, `cos`), root uniqueness / Newton certificates, numerical integration, and global optimization. It has no built-in general nonlinear ODE flowpipe solver.
- **`lean-dojo/FloatLib`** (`https://github.com/lean-dojo/FloatLib`, `MIT`; George, Adkisson & Anandkumar, 2026-09, `arXiv:2609.19352`, targeting Lean `v4.35.0+`): Formalizes IEEE 754 binary/decimal formats, arbitrary-width posits, low-precision formats, and transcendentals, providing tactics `float_decide`, `interval` (interval plus affine arithmetic), and `roundoff`.
- **`lean-dojo/SymLean`** (`https://github.com/lean-dojo/SymLean`, `Apache-2.0`; built on `FloatLib` and Mathlib `v4.36.0`): Verified computer algebra system (CAS) in Lean 4 producing kernel-checked theorems for symbolic calculus, Gröbner bases, `dsolve`, `enclose`, `nintegrate`, `findRoot`, and certified numerical ODE solving (`ndsolve`, using Nedialkov–Jackson–Corliss style local existence/uniqueness plus enclosure).
- **`lecopivo/SciLean`** (`https://github.com/lecopivo/SciLean`, `Apache-2.0`): Early proof-of-concept for `fun_trans` automatic differentiation and scientific code generation; many convergence and error theorems still contain `sorry`, and it is not a strict interval verification library.
- **Radii Polynomial Lean 4 Framework** (Wang, Mischaikow & Gameiro, 2026-10, `arXiv:2610.02335`): Applies Newton–Kantorovich radii polynomials to polynomial initial-value problems (e.g., Lorenz). Public repository URL, SPDX license, and non-polynomial/Arrhenius extensions are `unknown`.
- **Mathlib4** (`Apache-2.0`): Provides `PicardLindelof`, `ExistUnique`, and `Gronwall` as classical noncomputable analysis without built-in validated numerics.
- **SMT / ATP Bridges**:
  - `lean-smt` (`https://github.com/ufmg-smite/lean-smt`, `Apache-2.0`; CAV 2025, `arXiv:2505.15796`) reconstructs `cvc5` proofs for `UF`/`LIA`/`LRA`, with no native `dReal` transcendental proof reconstruction.
  - `lean-auto` and `duper` (`Apache-2.0`) target first-order logic only.

#### Coq/Rocq and Isabelle/HOL
- **Coq/Rocq**: `CoqInterval` (`https://gitlab.inria.fr/coqinterval/interval`, `CeCILL-C`; Martin-Dorel, Melquiond & Roux, *JAR* 2023, DOI `10.1007/s10817-023-09679-x`), `Flocq` (`LGPL-3.0-or-later`), `Gappa` / `gappalib-coq` (`LGPL-3.0-or-later`; standalone Gappa `CeCILL`/`GPL`), and `ValidSDP` (`LGPL-2.1-or-later`). Coq ODE Picard formalization (Makarov & Spitters, ITP 2013, DOI `10.1007/978-3-642-39634-2_34`) lacks practical high-dimensional nonlinear flowpipe solvers.
- **Isabelle/HOL**: `Isabelle/HOL-ODE-Numerics` (AFP `Ordinary_Differential_Equations`, `BSD`; Immler, NFM 2014, DOI `10.1007/978-3-319-06200-6_9`; Immler & Traut, *JAR* 2019, DOI `10.1007/s10817-018-9449-5`) is the most mature in-ITP validated ODE flowpipe solver (affine arithmetic, Runge–Kutta enclosures, and Poincaré sections).

#### Hybrid Systems (`KeYmaera X`) and Formal Chemical Physics
- **`KeYmaera X`** (`https://github.com/LS-Lab/KeYmaeraX-release`, `GPL-2.0`): Differential dynamic logic prover relying on Mathematica or Z3 for real arithmetic.
- **Chemical Case Studies in `KeYmaera X`**:
  - R. Bohrer (FMICS 2022, DOI `10.1007/978-3-031-15008-1_8` / `arXiv:2205.08270`): Arrhenius exothermic runaway safety via differential ghosts and reversible kinetics.
  - P. Feyzishendi, S. Hamer, J. Huang & T. R. Josephson (2025, `arXiv:2509.01130`): Isothermal batch and Michaelis–Menten reactors, explicitly noting that continuous stirred-tank reactor (CSTR) invariants remain hard to construct.
- **Lean Chemical Physics (Josephson Group)**: Bobbin et al. (*Digital Discovery* 2024, DOI `10.1039/D3DD00077J`), dimensional analysis (`arXiv:2509.13142`), `LeanLJ` (`arXiv:2505.09095`), and `LeanBET` (`arXiv:2605.16169`).

#### Validated Numerics, Interval Arithmetic, and SMT Engines (Grouped by License)
- **Permissive (Directly Usable in an `Apache-2.0` Stack)**:
  - `dReal4` (`https://github.com/dreal/dreal4`, `Apache-2.0`; note `dreal3` was `GPL-3.0`): $\delta$-complete nonlinear SMT with transcendentals.
  - `Z3` (`https://github.com/Z3Prover/z3`, `MIT`): Polynomial nonlinear arithmetic only; no native `exp`/`log`.
  - `IntervalArithmetic.jl` / `TaylorModels.jl` / `ReachabilityAnalysis.jl` (`MIT`): IEEE 1788-2015 interval arithmetic and Taylor models; benchmarked in ARCH-COMP on Robertson and Brusselator systems.
  - `inari` (Rust, `MIT`): IEEE 1788-2015 compliant interval arithmetic.
  - `mpmath` (`BSD-3-Clause`, v1.4.0): `mpmath.iv` does **not** guarantee IEEE 1788 strict outward rounding; suitable only for untrusted exploratory prototyping.
- **Weak Copyleft (`LGPL` — Isolated Process or Dynamic-Linking Caveats)**:
  - `FLINT` including merged `Arb` (`LGPL-3.0-or-later`); `python-flint` (`MIT` wrapper over `LGPL-3.0-or-later` binaries).
  - `IBEX` (`LGPL-3.0`, with some ODE plugins under `GPL-3.0`).
  - `MPFI` (`LGPL-2.1-or-later` / `LGPL-3.0-or-later`).
- **Strong Copyleft / Non-OSI (Academic Comparison Baselines Only; Excluded from `Apache-2.0` Distribution)**:
  - `CAPD` (`GPL-3.0`), `Flow*` (`GPL-3.0`), `CORA` (`GPL-3.0` + commercial MATLAB), and `VNODE-LP` (non-OSI academic license).

#### Chemical Process Validated ODE Literature
- Lin & Stadtherr (2007, *Appl. Numer. Math.*, DOI `10.1016/j.apnum.2006.10.006`; *AIChE J.*, DOI `10.1002/aic.11123`): VSPODE Taylor models for parametric kinetic ODEs.
- Enszer et al. (2011, *AIChE J.*, DOI `10.1002/aic.12278`): Probability bounds coupled with VSPODE for non-isothermal CSTRs.
- Scott & Barton (2013, *J. Global Optim.*, DOI `10.1007/s10898-012-9909-0`) and Harwood, Scott & Barton (2016, DOI `10.1093/imamci/dnu054`): Differential inequalities and parametric ODE bounds.
- Rauh & Auer (2011, *Reliable Computing*, DOI `10.1007/s11155-010-9097-3`): ValEncIA-IVP.
- Neher, Jackson & Nedialkov (2007, *SIAM J. Numer. Anal.*, DOI `10.1137/050638448`): Taylor model validated ODE integration.
- ARCH-COMP23 and ARCH-COMP24 nonlinear reachability reports (Geretti et al., DOI `10.29007/93f2` and DOI `10.29007/21ch`).

### 1.2 Technical Assessment & Bottlenecks

Three coupled properties of chemical reaction systems dominate validated ODE verification:
1. **Stiffness**: Multi-timescale kinetics (e.g., the Robertson benchmark) defeat explicit Taylor or naive interval steppers via step-size collapse.
2. **Arrhenius Non-Polynomiality**: Rate laws containing $\exp(-E_a / RT)$ lie outside pure polynomial SMT/SOS solvers (`Z3`, standard polynomial radii methods) and require rigorous transcendental enclosures or conservative polynomial/rational envelopes.
3. **Parameter-Correlation Wrapping Effect**: Naive box propagation of correlated kinetic parameters (e.g., pre-exponential factor $A$ and activation energy $E_a$ compensation) causes exponential interval inflation unless Taylor models, affine forms, or ellipsoidal/zonotopic representations are used.

No published end-to-end Lean 4 kernel-verified stiff or non-isothermal chemical ODE benchmark exists yet. Directly porting `Isabelle/HOL-ODE-Numerics` to Lean 4 carries prohibitive engineering cost; the viable architecture is **decoupled external certificate generation paired with in-kernel Lean 4 certificate checking** (following the LeanCert / `RatLDLT` pattern).

#### Tool-Selection Matrix for FormalChemLab

| Tool / Stack | License Tier | Transcendentals & ODE Support | Role in FormalChemLab |
| --- | --- | --- | --- |
| `FormalChem` / `FormalControl` + Lean 4 `decide` (`Rat`) | `Apache-2.0` | Rational / algebraic inequalities and discrete/Lyapunov/CBF certificates | Primary in-kernel trusted checker |
| `lean-dojo/FloatLib` + `lean-dojo/SymLean` | `MIT` / `Apache-2.0` | IEEE/arbitrary float, interval+affine, `ndsolve` (stiff scalability `unknown`) | Candidate Lean 4 transcendental and ODE certificate backend (audit in Module 1) |
| `alerad/leancert` / `girving/interval` | `Apache-2.0` | Conservative `exp`/`log` bounds (`Set.Icc`, `Interval`); no nonlinear flowpipe solver | Lightweight Lean 4 transcendental bound checking |
| `dReal4` | `Apache-2.0` | $\delta$-complete nonlinear SMT with `exp`/`log` | Permissive external falsification / feasibility witness engine (untrusted until checked) |
| `IntervalArithmetic.jl` / `TaylorModels.jl` / `ReachabilityAnalysis.jl` | `MIT` | IEEE 1788-2015 + Taylor model flowpipes (Robertson/Brusselator) | Permissive external validated ODE flowpipe & certificate generator |
| `inari` (Rust) | `MIT` | IEEE 1788-2015 scalar interval arithmetic | Permissive low-level strict-rounding kernel if native bindings are needed |
| `FLINT` (`Arb`) / `python-flint` | `LGPL-3.0-or-later` (`MIT` wrapper) | Arbitrary-precision ball arithmetic with transcendentals | Optional isolated subprocess prototype solver (respect `LGPL` boundary) |
| `Z3` | `MIT` | `QF_LRA` / polynomial arithmetic only | Port/stoichiometry/simplex screening (already in `FormalChemGen`) |
| `mpmath` (`mpmath.iv`) | `BSD-3-Clause` | No IEEE 1788 strict outward rounding | Untrusted numerical exploration only; never used as a certificate backend |
| `KeYmaera X`, `CAPD`, `Flow*`, `CORA`, `VNODE-LP` | `GPL-2.0` / `GPL-3.0` / non-OSI | Mature hybrid/ODE verification | Literature comparison baselines only; excluded from `Apache-2.0` distribution |

### 1.3 Unverified / Unknown Items (Section 1)
- Exact performance and scalability of `SymLean`'s `ndsolve` on stiff coupled chemical ODEs (e.g., non-isothermal CSTR, Robertson) and parametric interval IVPs have not been audited in source or benchmarked (`unknown`).
- Public repository URL, license, and non-polynomial/Arrhenius extensions for the Radii Polynomial Lean 4 framework (`arXiv:2610.02335`) are `unknown`.

### 1.4 Related Physics, Statistical Learning, and Verification-Audit Benchmarks

Beyond interval arithmetic and validated ODE libraries, eight open-source repositories inform FormalChemLab's formalization methodology, statistical uncertainty bounds, thermodynamics coverage, and audit discipline:

| Repository | URL | SPDX License | Scope & Relevance to FormalChemLab |
| :--- | :--- | :--- | :--- |
| `leanprover-community/physlib` | `https://github.com/leanprover-community/physlib` | `Apache-2.0` | Community Lean 4 physics library (formerly `HEPLean/PhysLean`) spanning 20 physics domains, including `Thermodynamics` and `Units`; reference benchmark for typed physical quantities and thermodynamic conventions. |
| `mrdouglasny/seiberg-witten` | `https://github.com/mrdouglasny/seiberg-witten` | `Apache-2.0` | Establishes a zero-physical-`axiom` formalization methodology using explicit named hypotheses (`H0–H7`), a physical-to-mathematical transcription audit (`audit/FIDELITY_REVIEW.md`), and golden `#print axioms` reports; directly adopted in FormalChemLab Module 1 (`modules/m1_uncertainty/FIDELITY_REVIEW.md`). |
| `Robby955/FormalSLT` | `https://github.com/Robby955/FormalSLT` | `MIT` | Lean 4 formalization of empirical Bernstein inequalities and time-uniform PAC-Bayes bounds; relevant to finite-sample experimental confidence bounds and sequential hypothesis testing across Modules 1–2. |
| `YuanheZ/lean-stat-learning-theory` | `https://github.com/YuanheZ/lean-stat-learning-theory` | `Apache-2.0` | Zero-`sorry` Lean 4 statistical learning theory library (ICML 2026); reference infrastructure for formalizing finite-sample statistical generalization and concentration inequalities. |
| `facebookresearch/ProvenChance` | `https://github.com/facebookresearch/ProvenChance` | `Other` *(methodology reference only; license audit required prior to any code reuse)* | Binds probability distributions, numerical error upper bounds, and statistical guarantees directly to executable code; architectural reference for coupling statistical uncertainty bounds with verified checkers. |
| `jdhart81/viridis-canon` | `https://github.com/jdhart81/viridis-canon` | `Apache-2.0` | Pairs Lean 4 proofs with rerunnable comparator certificates and executable decision functions; aligns with FormalChemLab's decoupled external-computation plus in-kernel-verification workflow. |
| `ATOMSLab/LeanSAFT` | `https://github.com/ATOMSLab/LeanSAFT` | `Apache-2.0` | Lean 4 formalization of Statistical Associating Fluid Theory (SAFT) equations of state in chemical engineering thermodynamics; direct domain sibling for thermodynamic property formalization. |
| `Sounio-lang/sounio` | `https://github.com/Sounio-lang/sounio` | `Apache-2.0` | Scientific computing language integrating physical units and uncertainty tracking at the language level; design reference for typed uncertainty propagation outside the proof assistant. |

---

## 2. Contrapositive Mechanism Falsification, OED for Model Discrimination, and Real Experimental Datasets

### 2.1 Verified Facts

#### Statistical and Information-Theoretic OED for Model Discrimination
- **Foundational Criteria**: Hunter & Reiner (1965, *Technometrics*, DOI `10.1080/00401706.1965.10490265`) and Box & Hill (1967, *Technometrics*, DOI `10.1080/00401706.1967.10490441`).
- **Chemical Kinetics Extensions**: Buzzi-Ferraris & Forzatti (1983, *Chem. Eng. Sci.* 38(2):225–232 for single-response; 1984, *Chem. Eng. Sci.* 39:81 for multi-response), Schwaab et al. (2006, *Chem. Eng. Sci.* 61:5791–5806), Franceschini & Macchietto (2008, state-of-the-art review in *Chem. Eng. Sci.* 63(19):4846–4872; anticorrelation parameter-precision design in *AIChE J.*, DOI `10.1002/aic.11429`), and Donckels et al. (2009, *Chemom. Intell. Lab. Syst.*).
- **Modern Open-Source MBDoE**: `Pyomo.DOE` (Wang & Dowling, 2022, *AIChE J.* 68(12), DOI `10.1002/aic.17813`) implements Fisher Information Matrix (FIM) parameter-precision MBDoE and does **not** include built-in model-discrimination criteria.

#### Deterministic / Set-Membership Invalidation (Isomorphic to $\neg Y_i \implies \neg M_i$)
- **Interval & Set-Inversion Foundations**: Jaulin (1993, *Math. Comput. Simul.*), Walter & Kieffer (2003), Kieffer & Walter (2005, *MCMDS*; 2011, DOI `10.1002/acs.1194`), and Raïssi, Ramdani & Candau (2004, *Automatica*).
- **Taylor-Model & Domain-Reduction Parameter Bounding**: Paulen, Villanueva & Chachuat (2015, combining Taylor models, ellipsoidal calculus, and optimization-based domain reduction for guaranteed parameter estimation) and Chachuat (2015, ADCHEM *IFAC-PapersOnLine*).
- **Optimization-Based Model Invalidation**: Rumschinski, Borchers, Bosio, Weismantel & Findeisen (2010, *BMC Syst. Biol.* 4:69, `PMC2898671`), Borchers et al. (SDP invalidation of biochemical networks, publication year recorded as 2009/2010), and Streif, Savchenko, Rumschinski, Borchers & Findeisen (2012, *Bioinformatics* 28(9):1290–1291, **ADMIT** — MATLAB/YALMIP/SDP/MILP toolbox, free download with no declared open-source license).
- **Bounded-Error OED & Incremental Identification**: Mukkula & Paulen (2017, *Comput. Chem. Eng.*, OED for bounded-error estimation); Marquardt (2005, *Chem. Eng. Res. Des.*, MEXA) and Brendel et al. (2006) on incremental stoichiometry-before-kinetics identification.

#### Real Open Experimental Dataset Audit
- **Negative Finding (Exothermic Calorimetry / CSTR Benchmarks)**: Across classic exothermic calorimetry and CSTR benchmark reactions (acetic anhydride hydrolysis, $\text{H}_2\text{O}_2$ decomposition, propylene oxide hydrolysis), **no open, well-documented, raw wet-lab trajectory dataset with error bars** was found on Zenodo, Figshare, Mendeley, or NIST. Available sources are limited to published papers containing plots (Garcia-Hernandez et al. 2019; Kumar et al. 2022) and one essentially undocumented batch-reactor MISO spreadsheet (`10.5281/zenodo.22689367`, `CC-BY-4.0`, lacking column descriptions, sampling rate, and replicates). Open battery calorimetry repositories (NREL Battery Failure Databank; Mendeley `10.17632/sn2kv34r4h/1`) measure electrochemical cell thermal runaway rather than chemical reaction kinetics.
- **Gas-Phase Kinetics — ReSpecTh** (Turányi, Zsély et al., *Scientific Data* 2025, DOI `10.1038/s41597-025-05272-6`, `CC-BY-4.0`, XML RKD v2.4): Shock-tube and rapid compression machine (RCM) ignition delay times (IDTs), species-time profiles, and rate coefficients spanning 1974–2019. **Only dataset audited that natively separates and provides experimental uncertainty (typical IDT $\pm 10\text{–}20\%$) and parameter uncertainty** in a machine-readable XML schema.
- **Catalysis**:
  - **Open Reaction Database (ORD)** (`ord-schema` `Apache-2.0`, `ord-data` `CC-BY-SA-4.0`; Kearnes et al., *JACS* 2021, DOI `10.1021/jacs.1c09820`): Includes replicate runs, but generally lacks time-resolved concentration trajectories.
  - **NCCR Catalysis Dataset Index**: 375+ Zenodo / Materials Cloud records, predominantly `CC-BY-4.0` (e.g., Ni/MFI dry reforming of methane `10.5281/zenodo.18672580`; Co–Pt DRM `10.5281/zenodo.22009367`); error bars are not declared on the landing pages.
  - **NIST Chemical Kinetics Database** (`kinetics.nist.gov`): Provides an Experiment/Theory filter; its uncertainty schema is not documented in the search form (`unknown`).
  - **Kunz et al.** (2021, *Chem. Eng. J.*, DOI `10.1016/j.cej.2021.129610`): Temporal analysis of products (TAP) CO oxidation on $\text{Pt}/\text{SiO}_2$; open raw data deposition status is `unknown`.
- **Electrochemistry (PEM / AEM Water Electrolysis)**:
  - **Hou, Sekar, Jaramillo, Boettcher et al.** (2025, Zenodo DOI `10.5281/zenodo.14868077`, `CC-BY-4.0`): AEM pure-water electrolysis beginning-of-test (BOT) and end-of-test (EOT) polarization and durability data across 9 catalyst/ionomer `.xlsx` sheets. Per-point error bars are not declared on the landing page, but BOT-to-EOT drift supplies real physical model discrepancy.
  - **Chen** (2026, Zenodo DOI `10.5281/zenodo.23086317`, `CC-BY-4.0`): 1D PEM electrolyzer model paired with measured cell voltage and high-frequency resistance (HFR) at 40, 50, and 60 °C (391.8 MB `.zip`); presence of replicate error bars is `unknown` until unpacked.
  - **Khan** (2026, Zenodo DOI `10.5281/zenodo.23978503`, `CC-BY-4.0`): Derived degradation and polarization CSV files.

### 2.2 Technical Assessment & Bottlenecks
- **Relaxation Bottleneck on Catalytic Rate Laws**: Existing deterministic set-membership invalidation frameworks (ADMIT and related SDP/MILP pipelines) focus primarily on polynomial biochemical networks and fault diagnosis. Rational catalytic Langmuir–Hinshelwood rate laws lose semidefinite relaxation tightness when denominators are cleared to polynomial form, creating a concrete methodological gap for formally verified catalytic and electrochemical mechanism discrimination.
- **Data Grounding Consequence**: Because raw wet-lab exothermic calorimetry trajectories with error bars are absent from public repositories, Module 1 and Module 2 prototypes must not fabricate synthetic calorimetry uncertainty under experimental labels ([AI-POLICY.md](../AI-POLICY.md)). Instead, ReSpecTh provides immediate native-uncertainty gas-phase kinetic ground truth, while the Zenodo AEM/PEM electrolysis datasets provide real electrochemical discrepancy and discrimination benchmarks once their archives are unpacked and audited.

### 2.3 Unverified / Unknown Items (Section 2)
- Exact publication year disambiguation for Borchers et al. SDP biochemical invalidation (`2009` vs `2010`).
- Open-source license status of ADMIT (free download, no declared OSI license).
- Presence and schema of experimental error bars inside NIST Chemical Kinetics Database records, NCCR Catalysis records, and the unpacked Chen (2026, `10.5281/zenodo.23086317`) archive (`unknown`).
- Public data deposition status of Kunz et al. (2021, DOI `10.1016/j.cej.2021.129610`) (`unknown`).

---

## 3. Formal Chemical Experimental Protocols, Safety Rulebases, and SDL Bottlenecks

### 3.1 Verified Facts

#### Experimental Protocol Languages, Orchestrators, and Verification Prototypes

| System | Repository / Reference | License | Audited Capabilities & Safety Scope |
| --- | --- | --- | --- |
| `XDL` / `Chemputer` | `https://gitlab.com/croningroup/chemputer/xdl`; Cronin Group (*Science* 2019/2020/2022) | `AGPL-3.0` / commercial dual | XDL 2.0 + Hardware Graph + `SanityCheck` verify topology, `max_volume`, and temperature bounds; do **not** check stoichiometry, chemical incompatibility, or thermal runaway. |
| `Autoprotocol` | `https://github.com/autoprotocol/autoprotocol-python` (PyPI 10.3.0; Strateos acquired by Multiply Labs, Dec 2023) | `BSD-3-Clause` | Open SDK validates JSON schema, well indices, and basic volumes; hardware safety enforcement lives in a closed cloud backend. |
| `PyLabRobot` | `https://github.com/PyLabRobot/pylabrobot` (PyPI 0.2.2, July 2026) | `MIT` | Active liquid-handling SDK with transactional `volume_tracker` and `tip_tracker`; no chemical safety checks. |
| `SiLA 2` | `https://gitlab.com/SiLA2/sila_base` | `MIT` | gRPC/Protobuf/FDL v1.1 device RPC standard with typed parameter `Constraints`; does not model chemical protocol semantics. |
| `ORD` | Open Reaction Database | `Apache-2.0` (schema) / `CC-BY-SA-4.0` (data) | Protobuf reaction data record; not an executable hardware control protocol. |
| `Antha` | Commercial platform | Closed proprietary | Proprietary workflow environment. |
| `BioCoder` | Microsoft Research (2010) | Proprietary research license (archived) | Archived C++ biological protocol language. |
| `AlabOS` | *Digital Discovery* 2024, DOI `10.1039/D4DD00129J` | `MIT` | Exclusive resource reservation preventing multi-task scheduling deadlocks. |
| `ChemOS 2.0` | *Matter* 2024, DOI `10.1016/j.matt.2024.04.022` | `MIT` | Self-driving lab orchestrator built on a `SiLA 2` backbone. |
| `CLAIRify` | `arXiv:2303.14100` | `MIT` | Iterative syntax and resource verifier for LLM-generated lab code. |
| `ORGANA` | *Matter* 2024, DOI `10.1016/j.matt.2024.10.015` | No explicit `LICENSE` file (`unknown`) | Automated chemistry scheduling/assistant system. |
| `LabOP` | RDF / SBOL3 lab protocol representation | `MIT` | Semantic protocol interchange graph. |
| `BPL / BPL-COGEN` | bioRxiv 2026, DOI `10.64898/2026.05.05.720956` | `unknown` | Typed bio-protocol prototype tracking physical units and physical state. |
| `MolLean` | `arXiv:2610.20459` | `unknown` | Lean kernel verification of molecular graph edits. |

#### Chemical Incompatibility and Thermochemical Rulebases
- **`NOAA CAMEO Chemicals` & `AIChE CCPS CRW4`**: Maintain a 68-Reactive-Group compatibility matrix covering ~5,200+ chemicals, but provide **no official open downloadable SQLite/CSV/REST dump**, and software/CCPS distribution terms apply.
- ***Bretherick's Handbook of Reactive Chemical Hazards*** (8th Ed., 2017, Elsevier): Commercial copyright; unstructured narrative text rather than a machine-checkable relational rulebase.
- **`PubChem LCSS / GHS`** (NIH/NCBI PUG-View REST JSON, >260,000 compounds): Public-domain core with third-party depositor notices; supplies machine-readable single-substance static hazard statements only, without mixture reactivity inference.
- **`NFPA 704`**: Copyrighted standard offering only coarse 0–4 integer hazard ratings.
- **`NIST Chemistry WebBook (SRD 69)` & `ThermoML Archive`**: **Not** unconditional public domain — SRD 69 is protected under 15 U.S.C. § 290e, and ThermoML carries publisher terms. Coverage is sparse for novel intermediates and solution-phase reaction enthalpies.

#### LLM-in-the-Lab Safety Benchmarks and Systems
- **Coscientist** (*Nature* 2023, DOI `10.1038/s41586-023-06792-0`): Autonomous experimental planning and execution prototype.
- **ChemCrow** (*Nature Machine Intelligence* 2024, DOI `10.1038/s42256-024-00832-8`): Integrates single-molecule `ExplosiveCheck` and `ControlChemCheck` tools, without mixture incompatibility or thermochemical runaway verification.
- **Safety Benchmarks**: LabSafety Bench (`arXiv:2410.14182`), ChemSafetyBench (`arXiv:2411.16736`), and ChemBench evaluate hazard recognition rather than formal execution-time safety proofs.

### 3.2 Technical Assessment & Bottlenecks

Existing SDL compilers and orchestrators validate **syntax, fluidic topology, container volumes, and resource deadlocks**, but leave five chemical safety classes unchecked:
1. **Stoichiometric and mass balance** across multi-step addition, dilution, and workup sequences.
2. **Mixture reactive-group incompatibility** (as opposed to single-compound hazard lookups).
3. **Stoessel thermal criticality bounds** — adiabatic temperature rise ($\Delta T_{\mathrm{ad}}$), maximum temperature of synthesis reaction ($\mathrm{MTSR}$), maximum temperature for technical reasons ($\mathrm{MTT}$), and decomposition threshold ($T_{D24}$), specifically verifying $\mathrm{MTSR} < \min(\mathrm{MTT}, T_{D24})$.
4. **Atmosphere and moisture state invariants** (e.g., maintaining inert headspace for pyrophoric or water-sensitive reagents across transfers).
5. **Cross-batch contamination taint propagation** across shared vessels, syringes, and fluidic manifolds.

#### Assume–Guarantee Split: Module 4 vs. Module 5

To avoid overloading either static compilation or runtime control, FormalChemLab partitions safety obligations along a strict Assume–Guarantee boundary:

| Layer | Static / Runtime Assumptions | Guaranteed Obligations | Failure Handling |
| --- | --- | --- | --- |
| **Module 4: Static Protocol Compiler (`Protocol-as-Proof`)** | Declared reagent identities, purity/concentration intervals, thermochemical bounds, vessel capacities, and compatibility rules are valid within declared tolerances. | Rejects procedures violating stoichiometry, reactive-group compatibility, Stoessel static envelopes ($\Delta T_{\mathrm{ad}}$, $\mathrm{MTSR} < \mathrm{MTT}, T_{D24}$), atmosphere/moisture state invariants, equipment limits, or taint rules **before actuation**. | Compile-time rejection with explicit counterexample step; zero physical actuation. |
| **Module 5: Online Safety Filter & Residual Monitor** | Sensors operate within `MeasurementErrorSpec`, actuators obey `InputSaturationSpec` / `ActuationDelaySpec`, and plant dynamics stay within certified discrepancy $\delta$ (`model_discrepancy_cert@1`). | Continuously monitors sensor residuals against $\delta$, projects nominal commands through verified `FormalControl` ZOH-CBF / HOCBF filters (`halfSpaceSafetyFilter`, `hocbfOrder2SafetyFilter`), and maintains forward invariance of the safe operating envelope. | If runtime residual exceeds $\delta$ or filter feasibility degrades, immediately revokes nominal autonomy and triggers a safe quench/abort state. |

### 3.3 Unverified / Unknown Items (Section 3)
- Open-source license status of `ORGANA` (no explicit `LICENSE` file), `BPL / BPL-COGEN`, and `MolLean` (`unknown`).
- Redistribution legality of compiling an open `Apache-2.0` reactive-group compatibility table from secondary literature without infringing NOAA/CCPS or Elsevier terms (`unknown`; requires a clean-room rulebase design in Module 4).

---

## 4. Audited Capabilities and Minimal Interface Contract with Sibling Repositories

### 4.1 Verified Static Audit of Sibling Repositories

#### `FormalChem/FormalChem`
- **Audited Snapshot**: Lean `v4.36.0`, Mathlib `v4.36.0`, commit `c08f71a`, 456 modules under `ChemPaperLib/`.
- **Reusable Theorems and Structures**:
  - *Kinetics*: `ChemPaperLib/Kinetics/Network.lean` (`ReactionNetwork`), `ChemPaperLib/Kinetics/MassAction.lean` (`massActionVF`, `IsDetailedBalanced`), `ChemPaperLib/Kinetics/ArrheniusLaw.lean`.
  - *Thermodynamics*: `ChemPaperLib/Thermodynamics/OpenThermodynamics.lean` (`entropyProduction_nonneg`, `wegscheider_closed_loop`).
  - *Electrochemistry*: `ChemPaperLib/Electrochemistry/NernstEquation.lean`, `ChemPaperLib/Electrochemistry/ButlerVolmer.lean`, and `ChemPaperLib/Electrochemistry/TafelIdentifiability/` (`AssumptionLedger.lean` for $\varepsilon$-envelopes, `EvidenceBounds.lean` for `falsify_*` contrapositive theorems, and `Foundations.lean` for rational brackets).
  - *Chemical Engineering*: `ChemPaperLib/ChemicalEngineering/Reactors.lean` (`tauPFR_lt_tauCSTR`, `semenovCrit`) and `ChemPaperLib/ChemicalEngineering/AdiabaticReactor.lean`.
  - *Foundations*: `ChemPaperLib/Foundations/Farkas.lean`, `ChemPaperLib/Foundations/KKTDuality.lean`, and `ChemPaperLib/Foundations/Units.lean`.
- **Audited Gaps**:
  - All domain models operate over bare `ℝ` rather than typed `Quantity`.
  - No native `Enclosure`, `Measurement`, `Uncertain`, or model-discrepancy ($\delta$) structures exist yet.
  - No `Lean.Json`, CLI, or FFI bridge is present.

#### `FormalChem/FormalChemGen`
- **Audited Snapshot**: Python `0.2.0`, commit `298a6b6`.
- **Reusable Components**:
  - `formalchemgen/schema.py`: `MechanismGraph`, `Dimension7D`, `LinearBound`, `KineticModelSpec` (`her_surface`), `OERKineticSpec` (`oer_surface`), `ReactorKineticSpec` (`catalytic_reactor`), and `_Canonical.canonical_sha256()`.
  - `formalchemgen/screen.py`: Z3 `QF_LRA` port and simplex feasibility screening.
  - `formalchemgen/certificate.py`: 6-stage subprocess `lean` (`v4.36.0`) verification directly against precompiled `ChemPaperLib.olean` without invoking `lake`.
- **Critical Architectural Constraints**:
  1. **Hash-Locked Schema Invariant**: Every dataclass in `formalchemgen/schema.py` participates in `canonical_sha256()`, which locks Lean certificate manifests and generated module prefixes (`M<graph_sha12>`). **FormalChemLab records MUST NOT modify `MechanismGraph`; all uncertainty, observation, discrepancy, and discrimination metadata must attach externally via `mechanism_ref@1` (`mechanism_ref_id`, cryptographically anchored by `graph_sha256` + `spec_sha256` for `FormalChemGen` outputs or `equation_sha256` for standalone literature equations).**
  2. **HER-Specific Simulation Slots**: `SimulationResult` scalar slots are specific to HER; cross-domain observables require an independent FormalChemLab observation schema.
  3. **Fixed Screening & Proof Scope**: Z3 screening currently models ports and surface coverages only (not parameter intervals), and Lean certificate obligations are hardcoded to 5 theorems per family.

#### `FormalControl/FormalControl`
- **Audited Snapshot**: Lean `v4.36.0`, Mathlib `v4.36.0`, `ControlPaperLib/`. Integration contracts are strictly restricted to registered stable catalog entries (`CORE-01`–`CORE-49`).
- **Reusable Theorems and Structures**:
  - *Control Barrier Functions*: `ControlPaperLib/Safety/ControlBarrierFunctions.lean` (`cbfResidual`, `zoh_cbf_segment_invariance`, `periodic_cbf_invariance`, `robust_cbf_residual_nonneg_of_lipschitz` enforcing the Lipschitz budget $L_x d_X + L_u d_U \le \mathrm{cbfResidual}(z_{\mathrm{ref}}, u_{\mathrm{ref}})$ where $L_x, L_u$ are the state and input Lipschitz constants of `cbfResidual`, time-varying `dX`/`dU` in `robust_piecewise_cbf_invariance`, and single-constraint `halfSpaceSafetyFilter`), and `ControlPaperLib/Safety/HighOrderCBF.lean` (`hocbfOrder2SafetyFilter`).
  - *Digital Implementation Assumptions*: `ControlPaperLib/DigitalImplementation/Assumptions.lean` (`SamplingSpec`, `InputSaturationSpec`, `ActuationDelaySpec`, `MeasurementErrorSpec`, `DigitalImplementationAssumptions`).
  - *Comparison & Gronwall*: `ControlPaperLib/Foundations/GronwallAndComparison.lean`.
  - *Kernel Certificate Checkers*: `ControlPaperLib/CertificateCheckers/Core.lean` (`RatLDLT` checked by in-kernel `decide`, with `native_decide` banned) and `ControlPaperLib/CertificateCheckers/MatrixCertificates.lean` (`RatRayleighCert`, `RatContinuousLyapunovCert`).
  - *Process Benchmarks*: `ControlPaperLib/Applications/Benchmarks.lean` (`ExothermicCSTR`).
- **Audited Gaps**:
  - No first-class vector-field model-discrepancy ($\|\dot{x}_{\text{true}} - f_{\text{model}}(x_{\text{true}}, u)\| \le \delta$) theorem exists yet; FormalChemLab must convert $\delta$ and initial error $d_0$ into a trajectory deviation bound via Gronwall comparison and combine it with `MeasurementErrorSpec.maxError` to form $d_X$ before invoking `robust_cbf_residual_nonneg_of_lipschitz`.
  - `ExothermicCSTR` currently lacks a concrete numeric parameter set and closed-loop safety certificate.
  - No input-to-state safety (ISSf), no multi-constraint QP safety filter, and no JSON-to-Lean certificate parser exist yet.

### 4.2 Normative Versioned JSON Interface Contract (FormalChemLab Sidecar Schemas)

This section is the **single normative specification** for the **six** versioned JSON sidecar contracts owned by `FormalChemLab`. Module 1 instantiates four of these contracts (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`), while `discrimination_task@1` and `discrimination_result@1` are reserved for Module 2.

No sibling repository schema is mutated: `mechanism_ref@1` is produced by a `FormalChemLab` adapter consuming either `FormalChemGen` outputs (cryptographically anchored by `graph_sha256` and `spec_sha256`) or standalone literature kinetic equations (cryptographically anchored by `equation_sha256`). Every mechanism record MUST carry a 64-hex SHA-256 anchor—there is no hashless escape hatch.

Per [AI-POLICY.md](../AI-POLICY.md), declared parameter boxes, observation brackets, `bound_interpretation`, `coverage_factor`, epistemic `basis`, `delta_bound`, `delta_semantics`, and `delta_space` are immutable inputs to verification runs and must never be silently relaxed by automated scripts.

**Shared Encoding Rules**:
- **Exact rational strings**: All numeric bounds (`lower`, `upper`, `value_lower`, `value_upper`, `delta_bound`, `envelope_L`, `envelope_H`, `initial_bound_d0`, `trajectory_bound_dX`, `input_bound_dU`, `lipschitz_Lx`, `lipschitz_Lu`, `coverage_factor`) MUST be encoded as exact rational strings (e.g., `"314159/100000"`, `"-1/2"`, `"2"`) or certified outward-rounded rational endpoint strings, never bare IEEE-754 floating-point numbers.
- **Typed interval-with-unit object**: Every entry in `operating_conditions`, `domain`, `condition_domain`, and `witness_conditions` maps a variable name to `{"lower": "<rat>", "upper": "<rat>", "unit": "<unit>"}` with `lower <= upper`.
- **Consistent schema discriminator**: Every contract uses the top-level `"schema"` field (never `"schema_version"`).
- **Space-indexed discrepancy interpretation**: In `model_discrepancy_cert@1`, `delta_bound` is interpreted according to `delta_space`—additive linear bound $\delta$ in observable/vector-field units when `delta_space == "linear"`, or additive logarithmic bound $\delta_{\ln}$ in $\ln y$ (equivalently multiplicative factor $e^{\pm \delta_{\ln}}$ on strictly positive $y$) when `delta_space == "log"`.

| Schema ID | Producer / Owner | Consumers | Purpose & Key Invariant |
| --- | --- | --- | --- |
| `mechanism_ref@1` | `FormalChemLab` adapter (consuming `FormalChemGen` or standalone literature equations; never mutates `FormalChemGen`) | Modules 1–3 | Cryptographically hash-anchored foreign-key record (`mechanism_ref_id`) keyed by `graph_sha256`+`spec_sha256` (`formalchemgen`) or `equation_sha256` (`standalone_literature`). |
| `parameter_interval@1` | `FormalChemLab` (literature / fit / assumption ledger) | Modules 1, 2, 5 | One record per parameter; exact rational bounds (`lower`, `upper`, `unit`) linked via `mechanism_ref_id` with explicit epistemic `basis`. |
| `observable_observation@1` | `FormalChemLab` (dataset adapters) | Modules 1, 2, 5 | Cross-domain experimental measurements (`value_lower`, `value_upper`, `operating_conditions`) with explicit `uncertainty_type`, `bound_interpretation`, and `coverage_factor`. |
| `model_discrepancy_cert@1` | `FormalChemLab` -> Lean 4 / interval checkers | Modules 1, 5 | Certifies `[envelope_L, envelope_H]` under locked `delta_bound`, `delta_semantics`, and `delta_space`; links vector-field discrepancy to Gronwall (`d0`, `dX`) and `FormalControl` CBF budgets (`dU`, `Lx`, `Lu`). |
| `discrimination_task@1` | `FormalChemLab` *(reserved for Module 2)* | Module 2 | Specifies competing `candidate_ref_ids`, `condition_domain`, and set-separation / OED `criterion`. |
| `discrimination_result@1` | `FormalChemLab` *(reserved for Module 2)* | Module 2 | Records discriminating `witness_conditions` and formally refuted `falsified_ref_ids` for a `discrimination_task@1`. |

#### Normative Schema Definitions

Each block below is a valid JSON Schema (Draft 2020-12) specification defining exact property names, types, and `enum` sets.

1. **`mechanism_ref@1`**
   - *Cross-field invariants*:
     - When `source_type == "formalchemgen"`: `graph_sha256` (64-hex SHA-256), `spec_sha256` (64-hex SHA-256), and `module_prefix` (`"M<graph_sha12>"`) MUST be non-null; `equation_sha256` MAY be `null` or a 64-hex SHA-256.
     - When `source_type == "standalone_literature"`: `equation_sha256` (64-hex SHA-256 of the canonical equation definition) MUST be non-null; `graph_sha256`, `spec_sha256`, and `module_prefix` MUST be `null`.
   ```json
   {
     "$schema": "https://json-schema.org/draft/2020-12/schema",
     "title": "mechanism_ref@1",
     "type": "object",
     "additionalProperties": false,
     "required": [
       "schema",
       "mechanism_ref_id",
       "source_type",
       "graph_sha256",
       "spec_sha256",
       "equation_sha256",
       "family",
       "name",
       "module_prefix",
       "required_theorems",
       "sibling_repo_ref",
       "screen_status",
       "cert_status"
     ],
     "properties": {
       "schema": { "const": "mechanism_ref@1" },
       "mechanism_ref_id": { "type": "string", "minLength": 1 },
       "source_type": { "type": "string", "enum": ["formalchemgen", "standalone_literature"] },
       "graph_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}$" },
       "spec_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}$" },
       "equation_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}$" },
       "family": {
         "type": "string",
         "enum": [
           "her_surface",
           "oer_surface",
           "catalytic_reactor",
           "elementary_kinetics",
           "electrolysis_polarization"
         ]
       },
       "name": { "type": "string", "minLength": 1 },
       "module_prefix": { "type": ["string", "null"], "pattern": "^M[0-9a-f]{12}$" },
       "required_theorems": { "type": "array", "items": { "type": "string" } },
       "sibling_repo_ref": { "type": "string", "minLength": 1 },
       "screen_status": { "type": "string", "enum": ["pass", "fail", "not_applicable", "unknown"] },
       "cert_status": { "type": "string", "enum": ["verified", "failed", "not_run"] }
     }
   }
   ```

2. **`parameter_interval@1`**
   - *Cross-field invariants*: One record per parameter. `mechanism_ref_id` is a foreign key into `mechanism_ref@1.mechanism_ref_id`; `graph_sha256` MUST match the referenced `mechanism_ref@1.graph_sha256` (non-null when `source_type == "formalchemgen"`, `null` when `"standalone_literature"`). Rational values MUST satisfy `lower <= upper`.
   ```json
   {
     "$schema": "https://json-schema.org/draft/2020-12/schema",
     "title": "parameter_interval@1",
     "type": "object",
     "additionalProperties": false,
     "required": [
       "schema",
       "mechanism_ref_id",
       "graph_sha256",
       "parameter",
       "lower",
       "upper",
       "unit",
       "basis",
       "provenance"
     ],
     "properties": {
       "schema": { "const": "parameter_interval@1" },
       "mechanism_ref_id": { "type": "string", "minLength": 1 },
       "graph_sha256": { "type": ["string", "null"], "pattern": "^[0-9a-f]{64}$" },
       "parameter": { "type": "string", "minLength": 1 },
       "lower": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
       "upper": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
       "unit": { "type": "string", "minLength": 1 },
       "basis": { "type": "string", "enum": ["literature", "fitted", "assumed"] },
       "provenance": { "type": "string", "minLength": 1 }
     }
   }
   ```

3. **`observable_observation@1`**
   - *Cross-field invariants*:
     - Rational endpoints MUST satisfy `value_lower <= value_upper`, representing $Y_{\text{obs}} = [\underline{y}_{\text{obs}}, \overline{y}_{\text{obs}}]$.
     - `digitized_assumed` (values digitized from published plots with assumed/estimated error bounds) MUST remain strictly distinct from `simulated_benchmark` (forward-simulated benchmark trajectories) per [AI-POLICY.md](../AI-POLICY.md) Rule 4.
     - When `bound_interpretation == "hard_bound"`, `coverage_factor` MUST be `null`. When `bound_interpretation` is `"expanded_uncertainty"` or `"standard_uncertainty"`, `coverage_factor` MUST be a positive exact rational string (e.g., `"2"`, `"1"`).
   ```json
   {
     "$schema": "https://json-schema.org/draft/2020-12/schema",
     "title": "observable_observation@1",
     "type": "object",
     "additionalProperties": false,
     "required": [
       "schema",
       "observation_id",
       "quantity",
       "operating_conditions",
       "value_lower",
       "value_upper",
       "unit",
       "uncertainty_type",
       "bound_interpretation",
       "coverage_factor",
       "dataset_doi",
       "dataset_license",
       "data_sha256",
       "source"
     ],
     "properties": {
       "schema": { "const": "observable_observation@1" },
       "observation_id": { "type": "string", "minLength": 1 },
       "quantity": { "type": "string", "minLength": 1 },
       "operating_conditions": {
         "type": "object",
         "additionalProperties": {
           "type": "object",
           "additionalProperties": false,
           "required": ["lower", "upper", "unit"],
           "properties": {
             "lower": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "upper": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "unit": { "type": "string", "minLength": 1 }
           }
         }
       },
       "value_lower": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
       "value_upper": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
       "unit": { "type": "string", "minLength": 1 },
       "uncertainty_type": {
         "type": "string",
         "enum": [
           "reported_error_bar",
           "replicate_spread",
           "instrument_spec",
           "bot_eot_drift",
           "digitized_assumed",
           "assumed",
           "simulated_benchmark"
         ]
       },
       "bound_interpretation": {
         "type": "string",
         "enum": ["hard_bound", "expanded_uncertainty", "standard_uncertainty"]
       },
       "coverage_factor": { "type": ["string", "null"], "pattern": "^[1-9][0-9]*(/[1-9][0-9]*)?$" },
       "dataset_doi": { "type": "string", "minLength": 1 },
       "dataset_license": { "type": "string", "minLength": 1 },
       "data_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
       "source": { "type": "string", "minLength": 1 }
     }
   }
   ```

4. **`model_discrepancy_cert@1`**
   - *Cross-field invariants*:
     - `delta_bound` is a locked, non-negative exact rational input ($\delta \ge 0$).
     - **`delta_space` composition rule**:
       - `"linear"`: composes additively as $[L_{\text{model}} - \delta,\; H_{\text{model}} + \delta]$.
       - `"log"`: requires strictly positive observables $y_{\text{model}} > 0$ and $y_{\text{true}} > 0$ ($0 < L_{\text{model}} \le H_{\text{model}}$) and composes additively in $\ln y$ as $[\ln L_{\text{model}} - \delta_{\ln},\; \ln H_{\text{model}} + \delta_{\ln}]$, equivalently $[L_{\text{model}} e^{-\delta_{\ln}},\; H_{\text{model}} e^{+\delta_{\ln}}]$ in linear space (outward-rounded into exact rational `[envelope_L, envelope_H]`).
     - **`delta_semantics` conditional fields**:
       - When `delta_semantics == "vector_field_bound"`, `initial_bound_d0`, `trajectory_bound_dX`, and `input_bound_dU` MUST be non-null (`trajectory_bound_dX` derived via Gronwall comparison in `ControlPaperLib/Foundations/GronwallAndComparison.lean` plus `MeasurementErrorSpec.maxError`; `input_bound_dU` covering actuator/quantization/input deviations); `lipschitz_Lx` and `lipschitz_Lu` record the state and input Lipschitz constants of `cbfResidual` so `FormalControl`'s `robust_cbf_residual_nonneg_of_lipschitz` budget ($L_x d_X + L_u d_U \le \mathrm{cbfResidual}(z_{\mathrm{ref}}, u_{\mathrm{ref}})$) is directly checkable.
       - When `delta_semantics == "observable_residual"`, `initial_bound_d0`, `trajectory_bound_dX`, `input_bound_dU`, `lipschitz_Lx`, and `lipschitz_Lu` are `null`.
     - **Verdict semantics**: `empirical_verdict` evaluates the observations listed in `observation_ids`. `"falsified_hard_bound"` is reserved strictly for disjointness against observations with `bound_interpretation == "hard_bound"`; disjointness against `"expanded_uncertainty"` or `"standard_uncertainty"` observations MUST record `"inconsistent_at_coverage"`. `proof_status == "verified"` MAY be recorded only after an actual checker pass (and, for Lean backends, zero `sorry`, zero `native_decide`, and standard axioms only).
   ```json
   {
     "$schema": "https://json-schema.org/draft/2020-12/schema",
     "title": "model_discrepancy_cert@1",
     "type": "object",
     "additionalProperties": false,
     "required": [
       "schema",
       "cert_id",
       "mechanism_ref_id",
       "input_digests",
       "observation_ids",
       "domain",
       "delta_bound",
       "delta_semantics",
       "delta_space",
       "envelope_L",
       "envelope_H",
       "initial_bound_d0",
       "trajectory_bound_dX",
       "input_bound_dU",
       "lipschitz_Lx",
       "lipschitz_Lu",
       "checker_backend",
       "lean_certificate_path",
       "proof_status",
       "empirical_verdict"
     ],
     "properties": {
       "schema": { "const": "model_discrepancy_cert@1" },
       "cert_id": { "type": "string", "minLength": 1 },
       "mechanism_ref_id": { "type": "string", "minLength": 1 },
       "input_digests": {
         "type": "object",
         "additionalProperties": false,
         "required": [
           "mechanism_ref_sha256",
           "parameter_intervals_sha256",
           "observations_sha256"
         ],
         "properties": {
           "mechanism_ref_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
           "parameter_intervals_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
           "observations_sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" }
         }
       },
       "observation_ids": { "type": "array", "items": { "type": "string", "minLength": 1 } },
       "domain": {
         "type": "object",
         "additionalProperties": {
           "type": "object",
           "additionalProperties": false,
           "required": ["lower", "upper", "unit"],
           "properties": {
             "lower": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "upper": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "unit": { "type": "string", "minLength": 1 }
           }
         }
       },
       "delta_bound": { "type": "string", "pattern": "^[0-9]+(/[1-9][0-9]*)?$" },
       "delta_semantics": { "type": "string", "enum": ["observable_residual", "vector_field_bound"] },
       "delta_space": { "type": "string", "enum": ["linear", "log"] },
       "envelope_L": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
       "envelope_H": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
       "initial_bound_d0": { "type": ["string", "null"], "pattern": "^[0-9]+(/[1-9][0-9]*)?$" },
       "trajectory_bound_dX": { "type": ["string", "null"], "pattern": "^[0-9]+(/[1-9][0-9]*)?$" },
       "input_bound_dU": { "type": ["string", "null"], "pattern": "^[0-9]+(/[1-9][0-9]*)?$" },
       "lipschitz_Lx": { "type": ["string", "null"], "pattern": "^[0-9]+(/[1-9][0-9]*)?$" },
       "lipschitz_Lu": { "type": ["string", "null"], "pattern": "^[0-9]+(/[1-9][0-9]*)?$" },
       "checker_backend": { "type": "string", "enum": ["python_interval", "lean4_rat", "lean4_floatlib"] },
       "lean_certificate_path": { "type": ["string", "null"], "minLength": 1 },
       "proof_status": { "type": "string", "enum": ["verified", "failed", "not_run"] },
       "empirical_verdict": {
         "type": "string",
         "enum": ["consistent", "inconsistent_at_coverage", "falsified_hard_bound", "not_evaluated"]
       }
     }
   }
   ```

5. **`discrimination_task@1`** *(reserved for Module 2)*
   - *Cross-field invariants*: `candidate_ref_ids` references at least two `mechanism_ref@1.mechanism_ref_id` records.
   ```json
   {
     "$schema": "https://json-schema.org/draft/2020-12/schema",
     "title": "discrimination_task@1",
     "type": "object",
     "additionalProperties": false,
     "required": [
       "schema",
       "candidate_ref_ids",
       "condition_domain",
       "criterion"
     ],
     "properties": {
       "schema": { "const": "discrimination_task@1" },
       "candidate_ref_ids": {
         "type": "array",
         "minItems": 2,
         "items": { "type": "string", "minLength": 1 }
       },
       "condition_domain": {
         "type": "object",
         "additionalProperties": {
           "type": "object",
           "additionalProperties": false,
           "required": ["lower", "upper", "unit"],
           "properties": {
             "lower": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "upper": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "unit": { "type": "string", "minLength": 1 }
           }
         }
       },
       "criterion": {
         "type": "string",
         "enum": ["set_disjointness", "max_interval_separation", "cost_weighted_separation"]
       }
     }
   }
   ```

6. **`discrimination_result@1`** *(reserved for Module 2)*
   - *Cross-field invariants*: `falsified_ref_ids` is a subset of `candidate_ref_ids`; `witness_conditions` lies within `condition_domain` and uses the same `{"lower", "upper", "unit"}` interval object encoding.
   ```json
   {
     "$schema": "https://json-schema.org/draft/2020-12/schema",
     "title": "discrimination_result@1",
     "type": "object",
     "additionalProperties": false,
     "required": [
       "schema",
       "candidate_ref_ids",
       "condition_domain",
       "criterion",
       "witness_conditions",
       "falsified_ref_ids"
     ],
     "properties": {
       "schema": { "const": "discrimination_result@1" },
       "candidate_ref_ids": {
         "type": "array",
         "minItems": 2,
         "items": { "type": "string", "minLength": 1 }
       },
       "condition_domain": {
         "type": "object",
         "additionalProperties": {
           "type": "object",
           "additionalProperties": false,
           "required": ["lower", "upper", "unit"],
           "properties": {
             "lower": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "upper": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "unit": { "type": "string", "minLength": 1 }
           }
         }
       },
       "criterion": {
         "type": "string",
         "enum": ["set_disjointness", "max_interval_separation", "cost_weighted_separation"]
       },
       "witness_conditions": {
         "type": "object",
         "additionalProperties": {
           "type": "object",
           "additionalProperties": false,
           "required": ["lower", "upper", "unit"],
           "properties": {
             "lower": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "upper": { "type": "string", "pattern": "^-?[0-9]+(/[1-9][0-9]*)?$" },
             "unit": { "type": "string", "minLength": 1 }
           }
         }
       },
       "falsified_ref_ids": {
         "type": "array",
         "items": { "type": "string", "minLength": 1 }
       }
     }
   }
   ```

### 4.3 Cross-Repository Architecture Dataflow

```mermaid
flowchart LR
    EXP["Experimental Datasets (ReSpecTh, Zenodo AEM/PEM, ORD)"] --> OBS["observable_observation@1"]
    EXP --> PAR["parameter_interval@1"]
    FCG["FormalChem/FormalChemGen (MechanismGraph, Z3, Lean Cert)"] --> MREF["mechanism_ref@1 (mechanism_ref_id; graph_sha256 / equation_sha256)"]

    subgraph FCL["FormalChemLab Sidecar Contracts & Engines"]
        MREF
        PAR
        OBS
        MREF --> MDC["model_discrepancy_cert@1 (delta_bound, delta_space, Gronwall d0/dX, dU)"]
        PAR --> MDC
        OBS --> MDC
        MREF --> DISC["discrimination_task@1 / discrimination_result@1 (Module 2)"]
        PAR --> DISC
        OBS --> DISC
    end

    MDC --> FC["FormalChem/FormalChem (ChemPaperLib: Kinetics, Thermo, Tafel falsify_*)"]
    DISC --> FC
    MDC --> FCTRL["FormalControl/FormalControl (ControlPaperLib CORE-01..49: ZOH-CBF, Gronwall, RatLDLT)"]
```

---

## 5. Explicit Unknowns and Unverified Items

Every unresolved item identified during the Module 0 audit is tracked below so downstream modules execute targeted verification rather than relying on assumptions.

| Domain | Unknown / Unverified Item | Required Downstream Verification |
| --- | --- | --- |
| Lean 4 Validated ODEs | Performance and scalability of `lean-dojo/SymLean` `ndsolve` on stiff coupled chemical ODEs (Robertson, non-isothermal CSTR) and parametric interval IVPs. | Source audit and benchmark prototype in Module 1. |
| Lean 4 Radii Polynomials | Public repository URL, SPDX license, and applicability to non-polynomial Arrhenius kinetics for `arXiv:2610.02335`. | Check public release status before considering as a backend. |
| Set-Membership Tools | Exact publication year disambiguation for Borchers et al. SDP biochemical invalidation (`2009` vs `2010`) and licensing terms of ADMIT (no declared OSI license). | Primary bibliographic check before citing in Module 2; exclude ADMIT from distribution. |
| Experimental Datasets | Exact per-file uncertainty values and coverage factors for direct elementary $k(T)$ XML files in ReSpecTh RKD v2.4 (the paper's $\pm 10\text{–}20\%$ summary pertains to IDTs); replicate error-bar availability inside unpacked Chen (2026, `10.5281/zenodo.23086317`), NCCR Catalysis records (`10.5281/zenodo.18672580`, `10.5281/zenodo.22009367`), NIST Chemical Kinetics Database schema, and Kunz et al. (2021, DOI `10.1016/j.cej.2021.129610`) open data deposition. | Unpack and inspect primary XML/archive files prior to Module 1 / Module 2 dataset ingestion. |
| Exothermic Calorimetry Data | Absence of any audited open, raw wet-lab calorimetry/CSTR trajectory dataset with error bars across Zenodo, Figshare, Mendeley, and NIST. | Do not fabricate error bars; either obtain an authorized primary dataset or label simulation benchmarks explicitly as simulated per `AI-POLICY.md`. |
| SDL & Protocol Licensing | Open-source license status of `ORGANA` (no explicit `LICENSE` file), `BPL / BPL-COGEN`, and `MolLean`; clean-room licensing boundary for a reactive-group incompatibility table. | License audit before Module 4 design; construct an independently attributed open rulebase. |
| `FormalControl` Bridge | Numeric parameters and closed-loop safety certificate for `ControlPaperLib/Applications/Benchmarks.lean` (`ExothermicCSTR`), plus vector-field discrepancy-to-Gronwall-to-CBF composition. | Instantiate and prove in Module 1 and Module 5 without modifying upstream `CORE-01`–`CORE-49` signatures. |
