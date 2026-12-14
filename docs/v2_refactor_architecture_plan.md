# FormalChemLab v2.0 Architecture Refactoring Plan

- **Status**: Draft for v2.0 Design Approval (Tier-3 Refactor)
- **Supersedes**: [../roadmap/chemlib-v05-integration.md](../roadmap/chemlib-v05-integration.md) §4 (Phase 2 upstream `v0.5.0` release & catalog extraction completed; remaining bridge/adapter work consolidated into `PR-V2-1`..`PR-V2-5`)
- **Baseline Anchor**: Frozen `v1.0.0` (`5c201028473d7feabd4dd61999c6f5291998b39a`), preserved as an immutable historical baseline
- **Governance & Change Control**: Tier 3 under [DECISION_MAKING.md](../DECISION_MAKING.md), [GOVERNANCE.md](../GOVERNANCE.md), and [AI-POLICY.md](../AI-POLICY.md)
- **Review Gates**: [review/rubrics/README.md](../review/rubrics/README.md) ([Stage 1](../review/rubrics/correctness-and-axioms.md), [Stage 2](../review/rubrics/physical-and-experimental-fidelity.md), [Stage 3](../review/rubrics/feasibility-scope-and-honesty.md))

---

## 1. Executive Summary & Return to First Principles

### 1.1 Founding Mission: Guarding the Physical Reality <-> `ModelAssumptions` Boundary

Formal proof establishes logical implication ($M \wedge \text{Assumptions} \implies Y$), never the empirical truth of a physical model $M$. Within the FormalChem open-source ecosystem, **FormalChemLab** exists to guard the bidirectional boundary between **physical experimental reality** and **Layer-3 `ModelAssumptions`** formalized in `FormalChem/chemlib`, `FormalChemGen`, and `FormalControl`:

- **From Below (Experimental Support)**: Propagating measured or explicitly attributed experimental error bars, unit conversions, and calibrated model-discrepancy bounds ($\delta$) into exact-rational operating envelopes that support formal theorem hypotheses.
- **From Above (Formal Confrontation & Falsification)**: Translating proven observable inequalities ($M_i \implies Y_i$), non-uniqueness theorems, conservation invariants, and control barrier certificates into contrapositive falsification tests ($\neg Y_i \implies \neg M_i$), bounded discriminative experimental suggestions, static protocol verification, and online runtime residual monitors.

FormalChemLab achieves this through a **decoupled two-tier verification architecture**: exact rational computation (`fractions.Fraction`) outside in Python paired with independent kernel checking inside Lean 4 `v4.36.0` over `Rat`/`Real`, restricted strictly to standard axioms `[propext, Classical.choice, Quot.sound]` (zero `sorry`, zero custom `axiom`, zero `native_decide`).

### 1.2 Quantitative Audit of `v1.0.0` (`5c20102`) Deficiencies

The completed `v1.0.0` milestone (`Modules 0-5`, `245` audited public and generated certificate theorems) validated feasibility across five operational layers, but a quantitative audit at tag `v1.0.0` (`5c201028473d7feabd4dd61999c6f5291998b39a`) exposes five structural deficiencies that prevent FormalChemLab from scaling as a reusable verification library.

**Counting Rule & Reproducible Audit Command**: Python `modules/*/src/` counts exclude `__init__.py` and classify files whose basename starts with `target_` or `case_` as benchmark scripts; orchestrators are counted separately as `modules/*/scripts/reproduce.py`. Lean 4 `modules/*/lean/` counts classify files whose basename starts with `Generated` as benchmark-specific generated certificates and all other `.lean` files as foundation modules. The exact numbers below are reproduced directly from tag `v1.0.0` via:

```bash
git ls-tree -r --name-only v1.0.0 modules/ | python3 -c 'import subprocess,sys; fs=[l.strip() for l in sys.stdin]; cnt=lambda p: (len(p), sum(len(subprocess.check_output(["git","show",f"v1.0.0:{f}"]).splitlines()) for f in p)); py_case=[f for f in fs if "/src/" in f and f.endswith(".py") and f.rsplit("/",1)[-1].startswith(("target_","case_"))]; py_core=[f for f in fs if "/src/" in f and f.endswith(".py") and not f.endswith("__init__.py") and f not in py_case]; py_rep=[f for f in fs if f.endswith("/scripts/reproduce.py")]; ln_gen=[f for f in fs if "/lean/" in f and f.endswith(".lean") and f.rsplit("/",1)[-1].startswith("Generated")]; ln_fnd=[f for f in fs if "/lean/" in f and f.endswith(".lean") and not f.rsplit("/",1)[-1].startswith("Generated")]; print("py_core",cnt(py_core),"py_case",cnt(py_case),"py_rep",cnt(py_rep),"ln_fnd",cnt(ln_fnd),"ln_gen",cnt(ln_gen))'
```

| Deficiency | Verified `v1.0.0` (`5c201028473d7feabd4dd61999c6f5291998b39a`) Measurement | Architectural Impact |
| :--- | :--- | :--- |
| **1. Five Siloed Module Packages** | `5` independent directories (`modules/m1_uncertainty` .. `m5_online_safety_filters`), each duplicating `pyproject.toml`, `uv.lock`, `lakefile.toml`, `src/`, `schemas/`, `data/`, and `reports/`, wired together by `4` local `path =` Lake dependency edges across the `5` packages (`M5 -> M4`, `M4 -> M3`, `M3 -> M1`, and `M2 -> M1`). | No installable `formalchemlab` Python package; shared interval, rational linear algebra, and schema utilities are copy-pasted across modules, and Lean builds traverse chained local path edges. |
| **2. Benchmark-Hardcoded Python & Lean Dominance** | **Python `modules/*/src/` (excl. `__init__.py`)**: `27` core files (`4,823` LOC) vs. `15` `target_*.py`/`case_*.py` benchmark scripts (`8,778` LOC, **`64.5%`** of `src/`). Including the `5` `modules/*/scripts/reproduce.py` orchestrators (`1,897` LOC), total non-case Python is `32` files (`6,720` LOC) and benchmark scripts are `8,778 / 15,498` LOC (**`56.6%`**).<br>**Lean 4 `modules/*/lean/`**: `5` foundation files (`2,981` LOC) vs. `15` benchmark-specific `Generated*` files (`6,203` LOC, **`67.5%`** of `9,184` Lean LOC). | Roughly two-thirds of both `src/` Python and Lean code is per-benchmark boilerplate rather than reusable parametric engines and checkers. |
| **3. Zero Direct Upstream Lake Imports** | `0` direct Lake imports of `FormalChem`/`Chemlib` or `FormalControl` across all `5` `lakefile.toml` files (each imports only `mathlib@v4.36.0` + local `FormalChemLabM*` packages via `path =`). | Upstream correspondence to `FormalChem` and `FormalControl` is prose-level (`FIDELITY_REVIEW.md`) rather than kernel-checked theorem invocation. |
| **4. Schema & Rational-Encoding Fragmentation** | `18` tracked `@1` schema files (`14` unique `@1` titles; `4` verbatim duplicates between `m1` and `m2`; M0's `6` schemas are also embedded inline in [docs/m0_baseline.md](m0_baseline.md)); two incompatible exact-rational encodings (`"p/q"` strings in M0's `6` schemas vs. `{"num", "den"}` pairs in M3-M5's `8` schemas); benchmark-hardcoded enums (`protocol_ag_contract@1` locks `target_control_benchmark` to `["exothermic_cstr_henson_seborg", "cstr_example_formalcontrol"]` and `provenance_tier` to `["simulated_benchmark"]`). | Downstream contracts cannot generalize to electrochemistry or new wet-lab apparatus without breaking `@1` schemas. |
| **5. Disjoint Domain Islands** | Five separate chemical domains across M1-M5 with no shared contract family threading Guardrails -> Uncertainty -> Falsification -> Protocol -> Runtime Monitoring -> Discovery Feedback across an audited physical domain family. | Proves pairwise handoffs (e.g., M4->M5 on simulated CSTR) but not a unified multi-layer scientific feedback loop. |

### 1.3 Why `v1.0.0` Remains Frozen While `v2.0` Executes a Tier-3 Refactoring

Under [DECISION_MAKING.md](../DECISION_MAKING.md) Section 4, `v1.0.0` (`5c201028473d7feabd4dd61999c6f5291998b39a`) is preserved intact as an immutable historical baseline: its `14` unique `@1` JSON schemas are never mutated in place, and its `v0.4` `ChemPaperLib` provenance records remain auditable. Version `v2.0` is classified as a **Tier-3 architectural change** because it introduces `@2` sidecar contracts, amends [GOVERNANCE.md](../GOVERNANCE.md) (in `PR-V2-1`, prior to landing upstream imports) to permit direct Lake dependencies on `FormalChem/chemlib@v0.5.0` and spike-gated `FormalControl` alongside sidecar consumption, consolidates the Python and Lean packages, and preserves deterministic `v1.0.0` benchmark parity through lossless migration adapters.

### 1.4 Live Verified Upstream Ecosystem (Audited `2026-12-14`)

All upstream dependencies share the exact same **Lean 4 `v4.36.0` + `mathlib4 v4.36.0` (resolved commit `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`)** toolchain and **Apache-2.0** license, eliminating toolchain diamond conflicts:

| Upstream Repository | Audited Tag / Commit | Namespace & Key Audited Facts | FormalChemLab v2.0 Integration Mode |
| :--- | :--- | :--- | :--- |
| **`FormalChem/chemlib`** | `v0.5.0` (`bfd1d9fcc46d67267227fca396dc75a4eaf81e15`) | `Chemlib.*` (`platformIndependent = true`, `allowNonModules = true`, `autoImplicit = false`, `relaxedAutoImplicit = false`, `weak.linter.mathlibStandardSet = true`, `warningAsError = true`). Hosts **`17 / 25`** of FormalChemLab's referenced upstream modules (`Electrochemistry`, `Kinetics`, `Foundations`, `Thermodynamics`, `ChemicalEngineering.Reactors`). | **Direct Lake dependency** (pinned commit/tag, authorized by `PR-V2-1` `GOVERNANCE.md` Tier-3 amendment) imported by `FormalChemLab/Bridge/Chemlib*Bridge.lean`. |
| **`FormalChem/FormalChem`** | `v0.5.0` (`e026ef25f9dd85b5f789b6a0e67d4844372c9755`) | `FormalChem.*` incubator (`385` modules; live `v0.5.0` uses two repositories—`Chemlib.*` + `FormalChem.*`—not a single-repo `ChemlibAlpha` namespace). Publishes machine-authoritative `catalog/v05_module_map.json` (`521` entries) mapping the remaining **`8 / 25`** referenced modules (`AdiabaticReactor`, `ComputationalChemistry.*`, `KKTDuality`, `ReactionBalancing`, `StoichiometryBridge`, `Thermochemistry`). | **Read-only catalog provenance only** via byte-identical pinned snapshot `src/formalchemlab/bridge/data/v05_module_map.json` with SHA-256 verification; zero hard Lake dependency on incubator modules until promoted to `Chemlib.*`. |
| **`FormalControl/FormalControl`** | `main` (`31578b895c2adef39962ae1d083af10fedde10d7`) | `ControlPaperLib.*` (sets `allowNonModules = true` and does **not** declare `platformIndependent = true`; FormalChemLab sets `platformIndependent = true` on its own package; `DigitalImplementation.ExactZOHDiscretization`, `Safety.HighOrderCBF`, `Safety.OutputAdmissibleSets`, `Stability.LyapunovAndISS`, `Stability.ISSCharacterizations`, `CertificateCheckers.SOSLyapunovBarrier`). | **Spike-gated optional Lake target (`FormalChemLabControl`)** (gated by `PR-V2-1` `GOVERNANCE.md` approval and empirical build spike). |
| **`FormalChem/FormalChemGen`** | Concurrent refactor over `chemlib@v0.5.0` | Open-ended compositional mechanism generation & discovery. | **Strictly decoupled versioned JSON sidecars** (`@1`/`@2`); zero Python runtime import coupling. |

---

## 2. Target Repository Architecture (Three-Zone Clean Separation)

FormalChemLab `v2.0` reorganizes the repository into three clean zones: (1) a unified installable Python library (`src/formalchemlab/`), (2) a unified Lean 4 `v4.36.0` verification and upstream bridge package (`lean/FormalChemLab/` plus optional layered `lean/FormalChemLabControl/`), and (3) reproducible benchmarks and end-to-end case studies (`benchmarks/`), connected exclusively by versioned JSON schemas (`schemas/v1/` frozen immutable + `schemas/v2/`).

#### System Data-Flow & Verification Pipeline (Distinct from Python Import DAG)

The diagram below depicts **runtime data and proof flow** across zones. At the Python code level, `benchmarks/` acts as the composition root that wires `adapters/`, `assumptions/`, `engines/`, `contracts/`, and `bridge/` together—`adapters/`, `engines/`, and `bridge/` never import each other (enforced by the strict Python Import DAG in Section 2.2).

```mermaid
flowchart LR
  subgraph Upstream["Upstream Formal Ecosystem (Read-Only)"]
    CH["FormalChem/chemlib v0.5.0 (Chemlib.*)"]
    FC["FormalControl (ControlPaperLib.*)"]
    FG["FormalChemGen (Sidecar JSON)"]
  end

  subgraph Zone3["Zone 3: Composition Root (benchmarks/)"]
    BM["m1..m5 Parity + Electrochem Family & CSTR Control"]
  end

  subgraph Zone1["Zone 1: Python Core (src/formalchemlab/)"]
    AD["adapters/ (CSV, XDL, extxyz)"]
    AS["assumptions/ (ModelAssumptions Ledger)"]
    EN["engines/ (M1-M5 Parametric Engines)"]
    CT["contracts/ (v1 Immutable + v2 Registry)"]
    BR["bridge/ (Catalog, Sidecar, Lean Verifier)"]
  end

  subgraph Zone2["Zone 2: Lean 4 v4.36.0 (lean/)"]
    FD["FormalChemLab Core Checkers"]
    LB["FormalChemLab/Bridge/ (Chemlib Bridges)"]
    CB["FormalChemLabControl/ (Optional Control Bridge)"]
    AC["FormalChemLab/Archive/ (Snapshot Certs & Tamper Tests)"]
  end

  FG -- "mechanism_ref / candidates JSON" --> BR
  BM -- "invokes" --> AD
  BM -- "invokes" --> AS
  BM -- "invokes" --> EN
  BM -- "invokes" --> BR
  AD -- "parsed observations" --> BM
  AS -- "assumption ledgers" --> EN
  EN -- "validated @2 payloads" --> CT
  CT -- "canonical Rat JSON" --> BR
  BR -- "instance proof modules / kernel check" --> FD
  CH -- "Direct Lake Import" --> LB
  FC -. "Spike-Gated Optional Target" .-> CB
  FD --> LB
  FD --> CB
  LB --> AC
  CB --> AC
  BR -- "discovery_feedback@2 JSON" --> FG
```

### 2.1 Proposed Repository Directory Tree

```text
formalchem-lab/
├── pyproject.toml                        # Single installable package (formalchemlab >= 2.0.0; bundles schemas & catalog data)
├── uv.lock                               # Single unified lockfile
├── schemas/
│   ├── v1/                               # FROZEN IMMUTABLE (14 unique @1 schemas, byte-identical to v1.0.0)
│   └── v2/                               # Unified @2 contracts (11 schemas, canonical {"num","den"} rationals)
├── src/
│   └── formalchemlab/
│       ├── core/                         # Fraction codec, interval/transcendental enclosures, gronwall, linalg, subdivision
│       ├── contracts/                    # Draft 2020-12 registry, validator, SHA-256 provenance, lossless v1->v2 adapters
│       ├── assumptions/                  # First-class ModelAssumptions ledger & upstream theorem hypothesis binder
│       ├── engines/
│       │   ├── uncertainty.py            # M1: interval propagation & exact-rational delta* calibration
│       │   ├── falsification.py          # M2: contrapositive falsification, non-identifiability & bounded OED suggestions
│       │   ├── guardrails.py             # M3: stoichiometry, Wegscheider/Hess cycles, MLIP conservation guardrails
│       │   ├── protocols/                # M4: static SOP compiler & A-G emitter with pluggable primitive packs
│       │   │   ├── compiler.py
│       │   │   ├── synthesis_xdl.py      # Pack 1: wet-lab XDL synthesis + CAMEO/PubChem incompatibility
│       │   │   ├── reactor_thermal.py    # Pack 2: exothermic CSTR / Stoessel thermal safety
│       │   │   └── electrochem_cell.py   # Pack 3: PEMWE/AEM/OER cell polarization & durability SOPs
│       │   └── monitoring.py             # M5: dual-layer CBF/residual monitors, betting martingales, fallback automata
│       ├── bridge/
│       │   ├── data/
│       │   │   └── v05_module_map.json   # Pinned byte-identical snapshot of FormalChem@v0.5.0:catalog/v05_module_map.json
│       │   ├── chemlib_catalog.py        # Consumes bundled v05_module_map.json (17 Chemlib.* core vs. 8 FormalChem.* incubator)
│       │   ├── formalchemgen_sidecar.py  # Sidecar reader/writer for candidates & discovery_feedback@2
│       │   └── lean_verifier.py          # Per-instance kernel proof verifier, archival .lean emitter & axiom auditor
│       └── adapters/                     # Thin experimental I/O (polarization CSV, kinetics CSV/XML, time-series, extxyz, XDL)
├── lean/
│   ├── lean-toolchain                    # leanprover/lean4:v4.36.0
│   ├── lakefile.toml                     # Pinned mathlib@v4.36.0 + FormalChem/chemlib@v0.5.0 (+ spike-gated FormalControl)
│   ├── lake-manifest.json                # Committed lockfile resolving mathlib -> fc4f59e577feb1a4956671bc04ac18aaaf8cd842
│   ├── FormalChemLab.lean                # Default root library (excludes FormalControl)
│   ├── FormalChemLab/
│   │   ├── Uncertainty/                  # Consolidated from CertFoundations.lean + parametric Rat checkers
│   │   ├── Falsification/                # Consolidated from DiscriminationFoundations.lean + parametric checkers
│   │   ├── Guardrails/                   # Consolidated from GuardrailFoundations.lean + parametric checkers
│   │   ├── Protocol/                     # Consolidated from ProtocolFoundations.lean + generalized primitive-pack checkers
│   │   ├── Monitoring/                   # Consolidated from SafetyFilterFoundations.lean + dual-layer runtime checkers
│   │   ├── Bridge/
│   │   │   ├── ChemlibElectrochemBridge.lean
│   │   │   └── ChemlibKineticsThermoBridge.lean
│   │   └── Archive/                      # Milestone archival snapshot certificates & negative tamper-test harnesses
│   ├── FormalChemLabControl.lean         # Optional layered library target (built via `lake build FormalChemLabControl`)
│   └── FormalChemLabControl/
│       └── FormalControlBridge.lean      # Imports FormalChemLab + ControlPaperLib.* (or isolated in lean/control_bridge/ if spike fails)
├── benchmarks/
│   ├── m1_uncertainty/                   # Migrated v1.0 benchmarks (data/raw <= 300 KB, scripts/reproduce.py, FIDELITY_REVIEW.md)
│   ├── m2_falsification_oed/
│   ├── m3_physics_guardrails/
│   ├── m4_protocol_as_proof/
│   ├── m5_online_safety_filters/
│   ├── e2e_electrochem_her_oer/          # Multi-system electrochemistry contract family (PEMWE + NiFe OER + 20-h AEM)
│   └── e2e_cstr_control/                 # Secondary 3-layer control anchor (M1, M4, M5; Exothermic CSTR + FormalControl)
├── docs/                                 # Architecture plans (including this document and m0_baseline.md .. m5 plan)
├── roadmap/                              # Human-steered thematic tracks
└── review/rubrics/                       # Short-circuiting adversarial review rubrics
```

### 2.2 Zone 1 — Unified Installable Python Core (`src/formalchemlab/`)

Zone 1 replaces five siloed `src/` trees and all legacy `sys.path` import bridges with one cleanly layered, pure-Python installable package (`uv sync` at repo root):

1. **`core/` (Exact Arithmetic & Numerical Enclosures)**: Unifies `Fraction` serialization (`{"num", "den"}` canonical coprime codec plus legacy `"p/q"` parser for `@1` ingestion), outward-rounded interval and transcendental enclosures (`exp`, `log`, `sqrt` via rational Taylor/continued-fraction brackets), Gronwall bounds, exact rational linear algebra (Gauss-Jordan, nullspace, Farkas witness verification), and box subdivision. Zero `float` values cross the contract or Lean verification boundary.
2. **`contracts/` (Schema Registry, Provenance & Migration)**: Loads Draft 2020-12 schemas from bundled `schemas/v1/` and `schemas/v2/`, enforces `additionalProperties: false` and cross-field semantic invariants (such as forbidding `lean_status = "verified"` without a mapped theorem identifier and proof-instance reference), anchors raw datasets via SHA-256 manifests, and provides lossless, deterministic `v1 -> v2` adapters.
3. **`assumptions/` (First-Class `ModelAssumptions` Ledger)**: Represents every physical assumption, operating window, uncertainty type (`measured` vs. `assumed`), and discrepancy bound ($\delta$, with explicit `delta_space` and `delta_semantics`) as structured data bound to explicit upstream theorem hypotheses in `Chemlib.*` or `ControlPaperLib.*`. Makes silent assumption weakening statically detectable across diffs.
4. **`engines/` (Domain-Agnostic Verification Engines)**: Implements the five operational layers (`uncertainty`, `falsification`, `guardrails`, `protocols`, `monitoring`) completely decoupled from dataset file paths or benchmark constants. In `engines/protocols/`, domain semantics are isolated into pluggable **primitive packs** (`synthesis_xdl`, `reactor_thermal`, `electrochem_cell`) implementing a common static-check and assume-guarantee interface.
5. **`bridge/` (Ecosystem & Kernel Connectors)**:
   - `chemlib_catalog.py`: Loads the bundled, byte-identical snapshot `src/formalchemlab/bridge/data/v05_module_map.json` (pinned to `FormalChem/FormalChem@v0.5.0:catalog/v05_module_map.json`, `521` entries, verified at load time against its committed SHA-256 digest) to resolve module provenance into `chemlib_core` (`17/25` audited `Chemlib.*` modules) vs. `formalchem_incubator` (`8/25` `FormalChem.*` modules), preventing incubator declarations from ever being mislabeled as audited core.
   - `formalchemgen_sidecar.py`: Ingests candidate mechanism sets exported by `FormalChemGen` and emits structured `discovery_feedback@2` packets without importing any `FormalChemGen` Python code.
   - `lean_verifier.py`: Executes per-instance kernel verification (Section 2.3), archival `.lean` certificate emission for milestone snapshots, `#print axioms` audits, and negative tamper-injection tests.
6. **`adapters/` (Thin Experimental I/O)**: Isolated parsers for polarization CSV/XLSX, ReSpecTh kinetics XML/CSV, time-series durability CSV, MLIP `extxyz`, and XDL XML. All untrusted parsing, unit conversion, and binary64 pre-processing live strictly here and are disclosed in each benchmark's `FIDELITY_REVIEW.md` trust-boundary table.

#### Strict Python Module Import DAG & Wheel Packaging

To prevent circular imports and benchmark leakage into core engines, `src/formalchemlab/` enforces a strict acyclic import hierarchy. Legacy `sys.path` manipulation across modules is removed completely once `benchmarks/m1..m5` migrate in `PR-V2-3`.

| Package Layer | Allowed Internal Imports | Forbidden Dependencies | Primary Public Entrypoints |
| :--- | :--- | :--- | :--- |
| `core/` | *(none; stdlib only)* | `contracts`, `engines`, `adapters`, external ML frameworks | `RatInterval`, `canonical_rat`, `exp_enclosure`, `log_enclosure`, `gronwall_bound`, `verify_farkas_witness` |
| `contracts/` | `core/` | `engines`, `bridge`, `adapters` | `SchemaRegistry`, `validate_contract`, `sha256_anchor`, `migrate_v1_to_v2` |
| `assumptions/` | `core/`, `contracts/` | `engines`, `adapters` | `AssumptionLedger`, `bind_upstream_hypotheses`, `diff_assumptions_anti_weakening` |
| `engines/` | `core/`, `contracts/`, `assumptions/` | `adapters`, `bridge`, benchmark paths, hardcoded dataset constants | `calibrate_discrepancy`, `run_falsification_oed`, `evaluate_guardrails`, `compile_protocol`, `run_safety_monitor` |
| `bridge/` | `core/`, `contracts/`, `assumptions/` | `adapters`, `engines`, `FormalChemGen` Python imports | `ChemlibCatalog`, `read_candidate_mechanisms`, `emit_discovery_feedback`, `verify_instance_in_lean` |
| `adapters/` | `core/`, `contracts/` | `engines`, `bridge`, Lean toolchain | `load_polarization_csv`, `load_respecth_xml`, `load_durability_timeseries`, `load_extxyz`, `load_xdl_xml` |
| `benchmarks/*` *(composition root)* | `core/`, `contracts/`, `assumptions/`, `engines/`, `bridge/`, `adapters/` | Cross-benchmark imports, `sys.path` hacks | Per-benchmark `scripts/reproduce.py` orchestrators |

**Wheel Packaging (`pyproject.toml`)**: The build backend (Hatchling `force-include` / setuptools `package-data`) explicitly bundles `schemas/v1/*.json`, `schemas/v2/*.json`, and `src/formalchemlab/bridge/data/v05_module_map.json` into the built wheel and sdist so `SchemaRegistry` and `ChemlibCatalog` resolve all schemas and catalog data deterministically via `importlib.resources` both in editable checkouts and installed wheels.

### 2.3 Zone 2 — Unified Lean 4 `v4.36.0` Bridge Package (`lean/`)

#### Complete `lean/lakefile.toml` & Split Targets

The Lean package uses Lake v5 `leanOptions` (never deprecated `moreLeanArgs`), matches upstream `chemlib@v0.5.0` manifest flags (`platformIndependent = true`, `allowNonModules = true`) and `FormalControl@31578b89`'s `allowNonModules = true` (`FormalControl@31578b89` does not declare `platformIndependent = true`; FormalChemLab sets `platformIndependent = true` on its own package), enables `builtinLint = true` so `lake lint` runs under Lean 4.36.0, and separates the default chemistry library (`FormalChemLab`) from the optional layered control library (`FormalChemLabControl`) with zero module overlap:

```toml
name = "FormalChemLab"
version = "2.0.0"
defaultTargets = ["FormalChemLab"]
platformIndependent = true
allowNonModules = true
builtinLint = true

[leanOptions]
autoImplicit = false
relaxedAutoImplicit = false

[[require]]
name = "mathlib"
git = "https://github.com/leanprover-community/mathlib4.git"
rev = "v4.36.0"

[[require]]
name = "chemlib"
git = "https://github.com/FormalChem/chemlib.git"
rev = "bfd1d9fcc46d67267227fca396dc75a4eaf81e15" # tag v0.5.0

# Spike-gated in PR-V2-1 (after GOVERNANCE.md Tier-3 approval): kept in this
# manifest ONLY if co-compilation stays within budget (<= 15 min first build
# with Mathlib cache and chemlib oleans present, <= 20 s incremental rebuild,
# < 8 GB peak RSS); otherwise isolated in lean/control_bridge/.
[[require]]
name = "FormalControl"
git = "https://github.com/FormalControl/FormalControl.git"
rev = "31578b895c2adef39962ae1d083af10fedde10d7"

[[lean_lib]]
name = "FormalChemLab"
roots = ["FormalChemLab"]
globs = ["FormalChemLab.*"]
leanOptions = { weak.linter.mathlibStandardSet = true, warningAsError = true }

[[lean_lib]]
name = "FormalChemLabControl"
roots = ["FormalChemLabControl"]
globs = ["FormalChemLabControl.*"]
leanOptions = { weak.linter.mathlibStandardSet = true, warningAsError = true }
```

**Manifest Lockfile Verification**: `PR-V2-1` commits `lean/lake-manifest.json` and verifies that `mathlib` resolves identically to commit `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` across `FormalChemLab`, `chemlib@v0.5.0`, and `FormalControl@31578b89` with zero diamond conflict.

#### Architectural Decision Gate on `FormalControl` Co-Compilation

Both `FormalChem/chemlib@v0.5.0` and `FormalControl` pin Lean `v4.36.0` and `mathlib4 v4.36.0` (`fc4f59e5`). **PR-V2-1 executes an explicit build spike** (recorded in `docs/v2_spike_report.md`) measuring empirical wall time, peak RSS, incremental rebuild latency on **both** targets via two consecutive runs—default target `(cd lean && lake build && lake build)` and control target `(cd lean && lake build FormalChemLabControl && lake build FormalChemLabControl)` when co-hosted in `lean/` (or `(cd lean/control_bridge && lake build && lake build)` when isolated under the fallback branch, keyed explicitly to the spike outcome in `docs/v2_spike_report.md`)—and `(cd lean && lake lint)`. All thresholds below are empirically measured in `PR-V2-1`, never assumed:
- **Unified Budget Gate**: `<= 15 min` first build (with Mathlib cache and `chemlib` oleans present), `<= 20 s` incremental rebuild on both default and control targets, and `< 8 GB` peak RSS, plus clean `lake lint`.
- **Fallback Trigger**: If co-compilation of `FormalChemLabControl` exceeds `15 min` first build, exceeds `20 s` incremental rebuild, or reaches `>= 8 GB` peak RSS (zero gap against the `< 8 GB` budget), `FormalControl` and `FormalChemLabControl/` move to an isolated optional Lake package `lean/control_bridge/` sharing the same `v4.36.0` toolchain, so chemistry contributors building `FormalChemLab` never pay control-library build overhead.

#### Consolidation of Local Foundations + Genuine Upstream Bridges

The five `v1.0.0` foundation files (`CertFoundations`, `DiscriminationFoundations`, `GuardrailFoundations`, `ProtocolFoundations`, `SafetyFilterFoundations`, totaling `2,981` LOC) consolidate into `FormalChemLab/{Uncertainty,Falsification,Guardrails,Protocol,Monitoring}/` with shared `Rat` interval and matrix helpers factored into `FormalChemLab/Uncertainty/RatInterval.lean`. On top of these local checkers, `v2.0` adds three **genuine kernel-verified upstream bridge modules**:

1. **`FormalChemLab/Bridge/ChemlibElectrochemBridge.lean`**:
   - Directly imports `Chemlib.Electrochemistry.TafelIdentifiability.{Foundations, AssumptionLedger, EvidenceBounds, NonUniqueness, ECModel, VHModel, VTModel, FrumkinModel}` and `Chemlib.Electrochemistry.ButlerVolmer` (`Chemlib.Electrochemistry.NernstEquation` is also present in pinned `chemlib@v0.5.0` and reserved for downstream `PR-V2-4` electrochemistry guardrails).
   - Proves compositional `Rat -> Real` bridge theorems invoking live `EvidenceBounds`, `AssumptionLedger`, and `NonUniqueness` declarations directly inside the Lean kernel.
2. **`FormalChemLab/Bridge/ChemlibKineticsThermoBridge.lean`**:
   - Directly imports `Chemlib.Kinetics.{ArrheniusLaw, DetailedBalance}`, `Chemlib.Foundations.{Stoichiometry, Farkas}`, `Chemlib.Thermodynamics.OpenThermodynamics`, and `Chemlib.ChemicalEngineering.Reactors` (`Kinetics.{MassAction, Network, TransitionStateTheory}`, `Foundations.Units`, and `Thermodynamics.ChemicalEquilibrium` are also present in pinned `chemlib@v0.5.0` and reserved for subsequent modules).
   - Connects M1 Arrhenius uncertainty brackets, M3 stoichiometry/Wegscheider/Hess guardrails, and reactor mass/energy balance invariants directly to audited `Chemlib.*` definitions rather than duplicating them locally.
3. **`FormalChemLabControl/FormalControlBridge.lean`** *(layered optional target, built via `lake build FormalChemLabControl`)*:
   - Directly imports `FormalChemLab`, `ControlPaperLib.DigitalImplementation.ExactZOHDiscretization`, `ControlPaperLib.Safety.HighOrderCBF`, and `ControlPaperLib.Stability.LyapunovAndISS`.
   - Connects M4 compile-time assume-guarantee dwell/invariant budgets and M5 discrete-time ZOH safety-filter residuals directly to `ControlPaperLib` soundness theorems under explicit local linearization / Lipschitz remainder hypotheses (Section 4.2).

#### Exact Compositional Bridge Theorems (`ChemlibElectrochemBridge.lean`)

The three declarations below match the live verified signatures of `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds` at `chemlib@v0.5.0` (`bfd1d9fcc46d67267227fca396dc75a4eaf81e15`), cleanly separating rational bracket enclosure, lower-bound transfer, and direct upstream falsification theorem invocation:

```lean
import Chemlib.Electrochemistry.TafelIdentifiability.Foundations
import Chemlib.Electrochemistry.TafelIdentifiability.AssumptionLedger
import Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds
import Chemlib.Electrochemistry.TafelIdentifiability.NonUniqueness

namespace FormalChemLab.Bridge

open Chemlib.Electrochemistry
open Chemlib.Electrochemistry.TafelIdentifiability
open Foundations ECModel

/-- Exact-rational enclosure for an experimental apparent transfer coefficient. -/
structure AlphaBracket where
  lo : Rat
  hi : Rat
  h_valid : lo ≤ hi

/-- Membership predicate stating that a real value lies inside the rational bracket. -/
def AlphaBracket.contains (b : AlphaBracket) (x : ℝ) : Prop :=
  (b.lo : ℝ) ≤ x ∧ x ≤ (b.hi : ℝ)

/-- Lower-bound transfer lemma (`Rat -> ℝ`) via `Rat.cast_one`, `Rat.cast_le.mpr`, and `le_trans`. -/
theorem rat_bracket_lower_le_real
    (b : AlphaBracket) (h_ge_one : (1 : Rat) ≤ b.lo)
    {α_obs : ℝ} (h_cover : b.contains α_obs) :
    (1 : ℝ) ≤ α_obs := by
  have _ : (b.lo : ℝ) ≤ (b.hi : ℝ) := Rat.cast_le.mpr b.h_valid
  have h : (1 : ℝ) ≤ (b.lo : ℝ) := by
    simpa only [Rat.cast_one] using
      (show ((1 : Rat) : ℝ) ≤ (b.lo : ℝ) from Rat.cast_le.mpr h_ge_one)
  exact h.trans h_cover.1

/-- Bridge theorem 1: rational lower bound `1 ≤ b.lo` falsifies `singleStepBVForward`. -/
theorem rat_bracket_falsifies_singleStepBVForward
    (b : AlphaBracket) (h_ge_one : (1 : Rat) ≤ b.lo)
    {j : ℝ → ℝ} {f η : ℝ} (hf : 0 < f)
    (h_cover : b.contains (apparentAlpha f j η)) :
    ∀ k0 β : ℝ, 0 < k0 → 0 < β → β < 1 →
      apparentAlpha f j η ≠ apparentAlpha f (bvForward k0 β f) η :=
  EvidenceBounds.falsify_singleStepBVForward_of_alpha_ge_one hf
    (rat_bracket_lower_le_real b h_ge_one h_cover)

/-- Bridge theorem 2: rational lower bound `1 ≤ b.lo` falsifies `ecIrrev2`. -/
theorem rat_bracket_falsifies_ecIrrev2
    (b : AlphaBracket) (h_ge_one : (1 : Rat) ≤ b.lo)
    {α_obs : ℝ} (h_cover : b.contains α_obs)
    (p : ECParams) {c : ℝ} (hc : 0 < c) (η : ℝ) :
    α_obs ≠ apparentAlpha p.f (ecIrrev2Current p c) η :=
  EvidenceBounds.falsify_ecIrrev2_of_alpha_ge_one
    (rat_bracket_lower_le_real b h_ge_one h_cover) p hc η

end FormalChemLab.Bridge
```

**Explicit Physical-Modeling Bridge Assumption (`h_cover`)**: The hypothesis `h_cover : b.contains (apparentAlpha f j η)` (asserting that an experimental finite-window OLS slope enclosure brackets the local theoretical derivative `apparentAlpha f j η`) is an explicit `ModelAssumptions` hypothesis recorded in `assumption_ledger@2`. It is never hidden, silently discharged, or conflated with a purely algebraic identity.

**Tactic Boundary**:
- `decide` is strictly restricted to computable `Rat`-valued goals (e.g., `b.h_valid : lo ≤ hi`, `(1 : Rat) ≤ b.lo`, and computable `Bool` checker predicates).
- `ℝ` inequalities are noncomputable and MUST NOT use `decide` or `native_decide`.
- Every `Rat -> ℝ` bridge lemma is discharged by `Rat.cast_one` + `Rat.cast_le.mpr` + `le_trans` (or `linarith` / `norm_num` after casting constants) without `decide` or `native_decide`.

#### Per-Instance Kernel Verification Mechanism & TCB Boundary

In `v1.0.0`, `6,203` lines (`67.5%` of `9,184` Lean LOC) consisted of `15` generated files repeating near-identical theorem proofs for hardcoded dataset numbers. In `v2.0`, runtime data binds to kernel-checked Lean proofs via a strict four-rule mechanism:

1. **Computable Checker + Generic Soundness Theorem**: Runtime JSON inputs are normalized into canonical reduced `Rat` literals and checked by a computable `Rat` predicate (`checker : Instance → Bool`), paired with a single pre-proved generic soundness theorem (`checker r = true → TargetProp r`) that composes with the upstream `Chemlib` / `ControlPaperLib` bridge theorems.
2. **Kernel Verification Required for `lean_status = "verified"`**: To earn `lean_status = "verified"`, `bridge/lean_verifier.py` MUST either:
   - emit a compact instance proof module (~10–25 lines containing the normalized `Rat` literal, `by decide` on the computable `Bool` checker, and direct application of the generic soundness + upstream bridge theorem, kernel-checked via `lake env lean` or `lake build`), OR
   - submit the elaborated proof term directly to the Lean 4 kernel,
   recording both `proof_decl_ref` (exact Lean declaration name) and `lean_file_sha256` in the emitted certificate.
3. **Honest `not_run` Labeling**: Pure Python execution without a kernel-checked instance proof MUST always record `lean_status = "not_run"` (never `"verified"`).
4. **Trusted Computing Base (TCB) Boundary**: Python CSV/XML parsing, unit conversions, binary64 pre-processing, and JSON serialization sit explicitly outside the Lean 4 kernel TCB; they are audited via deterministic reproduction (`reproduce.py` SHA-256 identity across consecutive runs) and each benchmark's `FIDELITY_REVIEW.md` trust-boundary table. Standalone archival certificates under `FormalChemLab/Archive/` remain reserved for milestone snapshot `#print axioms` audits and negative tamper-injection checks (`exit 1`).

#### Upstream `v0.5.0` Declaration Verification Ledger

Every upstream declaration cited in this plan was verified via live GitHub API read at `FormalChem/chemlib@v0.5.0` (`bfd1d9fcc46d67267227fca396dc75a4eaf81e15`):

| `v0.4` / Roadmap Reference | Verified `chemlib@v0.5.0` Full Declaration Name | Verification Status (`bfd1d9fc`) & Notes |
| :--- | :--- | :--- |
| `EvidenceBounds.falsify_singleStepBVForward_of_alpha_ge_one` | `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.falsify_singleStepBVForward_of_alpha_ge_one` | **Verified**; takes `hf : 0 < f` and `hα : 1 ≤ apparentAlpha f j η`. |
| `EvidenceBounds.falsify_ecIrrev2_of_alpha_ge_one` | `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.falsify_ecIrrev2_of_alpha_ge_one` | **Verified**; takes `hα : 1 ≤ α_obs`, `p : ECParams`, `hc : 0 < c`, `η : ℝ`. |
| `EvidenceBounds.falsify_vhIrrev2_of_alpha_ge_two` | `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.falsify_vhIrrev2_of_alpha_ge_two` | **Verified**; falsifies 2-step Volmer-Heyrovsky when `2 ≤ α_obs`. |
| `EvidenceBounds.falsify_vtSteady_of_alpha_ge_two` | `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.falsify_vtSteady_of_alpha_ge_two` | **Verified**; falsifies steady-state Volmer-Tafel when `2 ≤ α_obs`. |
| `EvidenceBounds.reversible_falsification_with_backReaction_budget` | `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.reversible_falsification_with_backReaction_budget` | **Verified**; propagates bounded back-reaction error budget. |
| `EvidenceBounds.reactionOrder_separates_temkinVH_from_ec_and_temkinVT` | `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.reactionOrder_separates_temkinVH_from_ec_and_temkinVT` | **Verified** (`EvidenceBounds.lean:248-253`); requires exact half-coverage `frumkinTheta p c η = 1 / 2`, exact symmetry factor `p.γ = 1 / 2`, and positivity `0 < k2p0`, `0 < kT`, `0 < c`. Because `AssumptionLedger.TemkinWindow` supplies only an interval bound (not exact `1/2`), interval experimental data supports conditional design suggestions unless an explicit perturbation/error-propagation theorem is proved. |
| `EvidenceBounds.highEta_separates_chemical_from_electrochemical_rds` | `Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.highEta_separates_chemical_from_electrochemical_rds` | **Verified**; asymptotic high-overpotential separation theorem (see Section 4.1). |
| `AssumptionLedger` predicates & window lemmas | `Chemlib.Electrochemistry.TafelIdentifiability.AssumptionLedger.{SymmetricBarrier, IdealLangmuir, LowCoverageBound, HighCoverageBound, TemkinWindow, NegligibleBackReaction, SmallMassTransportFraction, tafel_120_from_volmer_assumptions, tafel_60_from_ec_assumptions, tafel_40_from_vh_assumptions, tafel_30_from_vt_assumptions, consistent_window_ec_60, consistent_window_vh_40}` | **Verified** at `bfd1d9fc`. |
| `NonUniqueness` collision & duality theorems | `Chemlib.Electrochemistry.TafelIdentifiability.NonUniqueness.{exact_120_three_way_collision, exact_60_three_way_collision, exact_40_three_way_collision, approx_*, vhDuality_current_eq, vhDuality_apparentAlpha_eq, vhDuality_reactionOrder_eq}` | **Verified**: upstream `NonUniqueness.lean` provides both exact three-way mechanism collision theorems (`exact_{120,60,40}_three_way_collision`) and approximate collision theorems (`approx_*`); separately, `vhDuality_apparentAlpha_eq` proves equivalence between two specific Volmer-Heyrovsky parameterizations rather than a three-way mechanism collision. |
| `NonUniqueness.MechanismClass` | `Chemlib.Electrochemistry.TafelIdentifiability.NonUniqueness.MechanismClass` | **Verified (`13` exact constructors)**: `singleStepBVForward`, `volmerRDSLowCoverage`, `heyrovskyRDSHighCoverage`, `volmerHeyrovskyQELow`, `ecChemicalRDSQELow`, `volmerTafelQELow`, `volmerTafelIntermediateCoverage`, `temkinECIntermediate`, `temkinVTIntermediate`, `temkinVHIntermediate`, `twoState2ePreChemicalRDS`, `twoState2ePreElectrochemIntermediate`, `massTransportDistortedEC`. |

#### Upstream `v0.4 -> v0.5` 25-Module Provenance Split

FormalChemLab `v2.0` resolves all `25` upstream files tracked in [roadmap/chemlib-v05-integration.md](../roadmap/chemlib-v05-integration.md) using the bundled `src/formalchemlab/bridge/data/v05_module_map.json` snapshot of `FormalChem/FormalChem@v0.5.0:catalog/v05_module_map.json`:

| Namespace | `Chemlib.*` Audited Core (`17 / 25`, Direct Lake Import) | `FormalChem.*` Incubator (`8 / 25`, Catalog Provenance Only) |
| :--- | :--- | :--- |
| `Electrochemistry/` (`6`) | `ButlerVolmer`, `NernstEquation`, `TafelIdentifiability.{Foundations, AssumptionLedger, EvidenceBounds, NonUniqueness}` | *(none — 6/6 in audited `Chemlib` core)* |
| `Kinetics/` (`5`) | `ArrheniusLaw`, `DetailedBalance`, `MassAction`, `Network`, `TransitionStateTheory` | *(none — 5/5 in audited `Chemlib` core)* |
| `Foundations/` (`5`) | `Farkas`, `Stoichiometry`, `Units` | `KKTDuality`, `ReactionBalancing` |
| `Thermodynamics/` (`4`) | `ChemicalEquilibrium`, `OpenThermodynamics` | `StoichiometryBridge`, `Thermochemistry` |
| `ChemicalEngineering/` (`2`) | `Reactors` | `AdiabaticReactor` |
| `ComputationalChemistry/` (`3`) | *(none)* | `Equivariance`, `MolecularMechanicsForceField`, `NormalModesThermochemistry` |

#### Axiom & Linter Policy

Every Lean file under `lean/FormalChemLab/` and `lean/FormalChemLabControl/` must satisfy:
- **Standard Axioms Only**: `#print axioms` on every public foundation, bridge, and archival theorem must report a subset of `[propext, Classical.choice, Quot.sound]`. Zero `sorry`, `admit`, custom `axiom`, `native_decide`, `unsafe`, `implemented_by`, or `Lean.ofReduceBool`.
- **Targeted Imports**: Bare `import Mathlib`, bare `import Chemlib`, and bare `import ControlPaperLib` are prohibited; every module imports only the minimal upstream files it consumes.
- **Linter Configuration & Deliberate Scope vs. `chemlib@v0.5.0`**: `platformIndependent = true`, `allowNonModules = true`, `autoImplicit = false`, `relaxedAutoImplicit = false`, `weak.linter.mathlibStandardSet = true`, and `warningAsError = true`. Rather than replicating `chemlib@v0.5.0`'s custom `lintDriver = "batteries/runLinter"` (`Chemlib.LintAll`), `FormalChemLab` enables Lake's native `builtinLint = true` (verified by `lake lint`) and deliberately does not adopt `chemlib`'s two extra library options (`weak.linter.unusedVariables.analyzeTactics` and `weak.linter.style.longFile = 1500`).

### 2.4 Zone 3 — Reproducible Benchmarks & Case Studies (`benchmarks/`)

Existing `v1.0.0` benchmarks (`Modules 1-5`) migrate cleanly into `benchmarks/m1_uncertainty/` through `benchmarks/m5_online_safety_filters/`. Each migrated benchmark:
- Calls `formalchemlab` library APIs instead of re-implementing interval arithmetic, schema validation, or Lean emitters inline.
- Preserves all tracked raw data slices (`<= 300 KB` per file), `data/manifest_*.json` SHA-256 digests, `NOTICE` license records, and `FIDELITY_REVIEW.md` audits verbatim.
- Retains a self-contained `scripts/reproduce.py` entrypoint verified against `v1.0.0` historical parity invariants (Section 5.1) with zero silent regression.

---

## 3. Unified `@2` Contract Architecture & Backward Traceability

### 3.1 Strict `@1` Immutability Compliance & `schemas/v1/` Materialization

Per [DECISION_MAKING.md](../DECISION_MAKING.md) (Tier 3 Schema Immutability Rule) and [correctness-and-axioms.md](../review/rubrics/correctness-and-axioms.md) (`C-P0-5`), all **`14` unique published `@1` schemas** are frozen permanently in `schemas/v1/` and never modified:
- **Materialization Source**: The `4` verbatim duplicates shared between `m1` and `m2` (`mechanism_ref`, `model_discrepancy_cert`, `observable_observation`, `parameter_interval`) are copied byte-for-byte from `modules/m2_falsification_oed/schemas/` (consistent with [README.md](../README.md) line 40), and the remaining `10` unique schemas are copied byte-for-byte from `m2`–`m5` (`discrimination_task`, `discrimination_result`, `guardrail_spec`, `guardrail_cert`, `protocol_spec`, `protocol_cert`, `protocol_ag_contract`, `safety_filter_spec`, `runtime_monitor_cert`, `fallback_event`). M0's `6` schemas (`m1`/`m2` set) also remain documented inline in [docs/m0_baseline.md](m0_baseline.md).

### 3.2 Canonical `@2` Schema Inventory (`schemas/v2/`)

To prevent schema sprawl while preserving clean consumer and lifecycle boundaries across all five layers and closing the loop to `FormalChemGen`, `v2.0` defines a strictly capped inventory of **`11` Draft 2020-12 `@2` schemas**. Every `@2` schema enforces `additionalProperties: false`, explicit `schema` version constants, an explicit lossless `provenance_tier` union covering all `@1` values plus `"wet_lab"` (`"wet_lab" | "real_experimental_time_series" | "real_dft_benchmark" | "real_curated_mechanism" | "real_ab_initio_md" | "real_xdl_protocol" | "clean_room_rulebase_benchmark" | "simulated_benchmark" | "synthetic_perturbation_over_real_data" | "synthetic_fault_over_real_data" | "synthetic_fault_over_real_protocol" | "synthetic_fault_over_simulated_benchmark"`), explicit `system_id` scoping where physical parameters or operating envelopes appear, an optional `migration_metadata` object for lossless `v1 -> v2` provenance, and **one single canonical exact-rational encoding**:

```json
{
  "num": 120,
  "den": 1
}
```

where `num` is an integer, `den` is an integer `>= 1`, and `gcd(|num|, den) = 1` (enforced by Python contract validation and checked in Lean). Certificate schemas carrying Lean verification state allow the exact `lean_status` enum `["verified", "failed", "not_run"]` so historical `failed` verdicts migrate losslessly without collapsing into `not_run`.

| # | `@2` Schema Name | Independent Consumer / Lifecycle Justification | Core Role & Key Generalizations |
| :---: | :--- | :--- | :--- |
| 1 | `assumption_ledger@2` | Authored once per system/model family; consumed by M1–M5 engines and Lean bridge binders. | First-class `ModelAssumptions` ledger binding `system_id`, operating windows, `measured` vs. `assumed` uncertainty tags, and exact `Chemlib.*` / `ControlPaperLib.*` theorem identifiers (separating `chemlib_core` from `formalchem_incubator`). |
| 2 | `experiment_observation@2` | Emitted by `adapters/`; consumed by M1/M2/M5 engines independently of downstream certs. | Unified experimental or simulated observable record with `system_id`, exact-rational brackets, units, DOI/SHA-256 slice provenance, `evidence_strength` (`"replicate_measured" \| "descriptive_spread" \| "single_trace"`), and explicit anomaly preservation flags. |
| 3 | `discrepancy_cert@2` | Emitted by M1; consumed by M2/M4/M5 and `discovery_feedback@2`. | Calibrated $\delta^*$ certificate with `system_id`, explicit `delta_space`, `delta_semantics`, `lean_status` (`verified \| failed \| not_run`), `proof_decl_ref`, and `lean_file_sha256`. |
| 4 | `falsification_oed@2` | Emitted by M2; consumed by M4 protocol synthesis and `FormalChemGen` feedback. | Combined contrapositive falsification verdict, `NonUniqueness` indistinguishability witnesses, and bounded discriminative OED suggestion (explicitly stating candidate set, error bounds, and operating limits). |
| 5 | `guardrail_cert@2` | Emitted by M3; gates candidate mechanisms before M1/M2 spend budget. | Physics guardrail specification and verdict for stoichiometry, formal charge, Wegscheider/Hess thermodynamic cycles, and MLIP conservation laws (`lean_status`: `verified \| failed \| not_run`). |
| 6 | `protocol_spec@2` | Authored per experimental SOP; input to M4 static compiler. | Generalized experimental SOP specification parameterized by `system_id`, `domain_profile`, and `primitive_pack` (`synthesis_xdl`, `reactor_thermal`, `electrochem_cell`). |
| 7 | `protocol_cert@2` | Emitted by M4 for **standalone static SOP verification** (e.g., Case 4A/4B synthesis SOPs that have no M5 runtime handoff). | Independent static protocol verification certificate (`lean_status`: `verified \| failed \| not_run`, compatibility/incompatibility checks, and archival proof reference) without forcing an unnecessary M5 assume-guarantee handoff. |
| 8 | `protocol_ag_contract@2` | Emitted by M4 **only when handing off to M5 runtime monitoring**; governs live or replayed trajectories. | Generalized compile-time-to-runtime assume-guarantee handoff: replaces hardcoded CSTR enums with `system_id`, `domain_profile`, `primitive_pack`, lossless `provenance_tier`, nullable `discrepancy_cert_id` (`string \| null`, with matching nullable `discrepancy_cert_sha256: string \| null`) to support monitoring-only durability tracks without M1 calibration (preserving historical `null` in `modules/m5_online_safety_filters/src/case_5b_electrolyzer_drift.py` without cross-system borrowing from PEMWE), explicit fixed `operating_setpoints` vs. `measured_telemetry_channels`, and trajectory-capable `operating_envelope` (`horizon_s`, `dwell_s`, `invariant_set`). |
| 9 | `runtime_monitor_cert@2` | Emitted by M5; consumed by safety auditors and `discovery_feedback@2`. | Dual-layer online safety filter and sensor-residual/martingale certificate separating conditional probabilistic Type-I bounds from deterministic exact-rational trace replay (`lean_status`: `verified \| failed \| not_run`). |
| 10 | `fallback_event@2` | Emitted by M5 only upon assumption breach; event-scoped audit record. | Auditable runtime assumption-breach and safe-fallback transition record anchored to `system_id`, explicit timestamp and `time_unit`, nullable `discrepancy_cert_id` / `discrepancy_cert_sha256` (`string \| null`) for monitoring-only tracks without M1 calibration, and the governing `protocol_ag_contract@2` ID + SHA-256 hash (mandatory non-null for all newly generated `v2.0` runtime events; jointly nullable `ag_contract_id = null` and `ag_contract_sha256 = null` **only** for migrated historical `v1.0.0` `fallback_event@1` records carrying `migration_metadata`, preserving Case 5B's `6/6` historical `ag_contract_id = null` events losslessly). |
| 11 | `discovery_feedback@2` | Emitted for external `FormalChemGen` ingestion; strictly system- and revision-scoped. | Closed-loop scientific feedback packet carrying `candidate_id`, `candidate_revision`, `system_id`, `assumption_ledger_ref`, `evidence_ref`, `delta_bound`, `falsified_mechanisms[]` (each with `mechanism_class`, `upstream_theorem`, `proof_instance_ref`, `evidence_strength`, `lean_status`), `non_identifiability_witnesses[]`, and `runtime_breach_events[]`. |

#### Complete 14-Row `@1 -> @2` Source-to-Target Mapping Table

Every single one of the `14` unique `@1` schemas maps cleanly and losslessly into `schemas/v2/`:

| # | Frozen `@1` Schema (`schemas/v1/`) | Target `@2` Schema (`schemas/v2/`) | Lossless Mapping & Preserved Metadata |
| :---: | :--- | :--- | :--- |
| 1 | `mechanism_ref@1` | `assumption_ledger@2` | Maps `mechanism_ref_id`, `module_prefix`, `required_theorems`, and `sibling_repo_ref` (`v0.4` -> `v05_module_map.json` provenance), and stores original `@1` SHA-256 in `migration_metadata`. |
| 2 | `parameter_interval@1` | `assumption_ledger@2` | Converts `"p/q"` bounds to canonical `{"num","den"}` entries inside `assumption_ledger@2.parameters`; preserves raw `"p/q"` tokens in `migration_metadata.raw_rational_tokens`. |
| 3 | `observable_observation@1` | `experiment_observation@2` | Converts `"p/q"` values to canonical `{"num","den"}`; maps provenance and sets explicit `evidence_strength`. |
| 4 | `model_discrepancy_cert@1` | `discrepancy_cert@2` | Converts `"p/q"` $\delta^*$ bounds to canonical `{"num","den"}`; preserves `empirical_verdict` (including `inconsistent_at_coverage`) and stores historical `@1` `proof_status` in `migration_metadata.original_status` separately from the new `v2.0` instance `lean_status` (`verified \| failed \| not_run`) without conflation. |
| 5 | `discrimination_task@1` | `falsification_oed@2` | Embedded as the `task_spec` section of `falsification_oed@2` with `migration_metadata.migrated_from_v1_schema`. |
| 6 | `discrimination_result@1` | `falsification_oed@2` | Embedded as the `verdict` / `oed_recommendation` sections; preserves `falsified_ref_ids`, normalizes rational strings inside `witness_conditions` to canonical `{"num","den"}` while preserving raw strings in `migration_metadata.raw_rational_tokens`, and sets `migration_metadata.original_status = null` (as `discrimination_result@1` carries no historical status field) separately from `v2.0` `lean_status`. |
| 7 | `guardrail_spec@1` | `guardrail_cert@2` | Embedded as `guardrail_cert@2.spec` with exact `{"num","den"}` canonicalization. |
| 8 | `guardrail_cert@1` | `guardrail_cert@2` | Maps verdicts, theorem refs, and lossless `provenance_tier` directly; records `migration_metadata.original_provenance_tier` (never collapsing real-data or fault-injection provenance into `simulated_benchmark`) and preserves `failed` verdicts verbatim (`migration_metadata.original_status` stored separately from `v2.0` `lean_status`). |
| 9 | `protocol_spec@1` | `protocol_spec@2` | Maps steps and parameter bounds to `domain_profile` + `primitive_pack` (`synthesis_xdl` or `reactor_thermal`). |
| 10 | `protocol_cert@1` | `protocol_cert@2` | Direct 1-to-1 upgrade for standalone static SOP certificates (Case 4A/4B), preserving check verdicts, lossless `provenance_tier`, and `migration_metadata.original_provenance_tier` (never collapsing real-data or fault-injection provenance into `simulated_benchmark`), with historical `@1` status stored in `migration_metadata.original_status` separately from `v2.0` `lean_status`. |
| 11 | `protocol_ag_contract@1` | `protocol_ag_contract@2` | Maps `target_control_benchmark` into `domain_profile = "reactor_cstr"`, `primitive_pack = "reactor_thermal"`, `operating_envelope` (`horizon_s`, `dwell_s`, `invariant_set`), and preserves the exact enum (`exothermic_cstr_henson_seborg` vs. `cstr_example_formalcontrol`) in `migration_metadata.source_benchmark_id`. |
| 12 | `safety_filter_spec@1` | `runtime_monitor_cert@2` | Embedded as `runtime_monitor_cert@2.filter_spec` with exact canonical rationals. |
| 13 | `runtime_monitor_cert@1` | `runtime_monitor_cert@2` | Maps dual-layer bounds, trace replay verdicts, and lossless `provenance_tier`; records `migration_metadata.original_provenance_tier` (never collapsing real-data or fault-injection provenance into `simulated_benchmark`) and stores historical `@1` status in `migration_metadata.original_status` separately from `v2.0` `lean_status` (`verified \| failed \| not_run`). |
| 14 | `fallback_event@1` | `fallback_event@2` | Direct 1-to-1 upgrade adding `system_id`, `time_unit`, nullable `discrepancy_cert_id`, lossless `provenance_tier`, and `migration_metadata.original_provenance_tier` (never collapsing real-data or fault-injection provenance into `simulated_benchmark`). When a historical `@1` event has `ag_contract_id = null` (verified `6/6` in Case 5B), `ag_contract_id` and `ag_contract_sha256` migrate jointly as `null` alongside `migration_metadata`, whereas newly emitted `v2.0` runtime events require non-null governing A-G contract references. |

### 3.3 Lossless `v1 -> v2` Conversion Semantics & Validation Matrix

`formalchemlab.contracts.migrate` implements deterministic, lossless `v1 -> v2` up-converters so every `v1.0.0` benchmark output can be consumed by `v2.0` engines without rewriting historical files:
- **`migration_metadata` Object & Non-Conflated Proof Status**: Every `@2` schema permits an optional `migration_metadata` object (explicitly declared in schema properties, compatible with `additionalProperties: false`) containing `migrated_from_v1_schema`, `migrated_from_v1_sha256`, `source_benchmark_id`, `original_status`, `original_provenance_tier`, and optional `raw_rational_tokens`. Historical `@1` proof status (e.g., `model_discrepancy_cert@1.proof_status`, preserved in `migration_metadata.original_status`) and new `v2.0` instance `lean_status` are always stored separately without conflation.
- **Lossless `provenance_tier` Union**: `@2` `provenance_tier` uses the full lossless union `"wet_lab" | "real_experimental_time_series" | "real_dft_benchmark" | "real_curated_mechanism" | "real_ab_initio_md" | "real_xdl_protocol" | "clean_room_rulebase_benchmark" | "simulated_benchmark" | "synthetic_perturbation_over_real_data" | "synthetic_fault_over_real_data" | "synthetic_fault_over_real_protocol" | "synthetic_fault_over_simulated_benchmark"`. Migrators record `migration_metadata.original_provenance_tier` (including on `guardrail_cert@1`, `protocol_cert@1`, `runtime_monitor_cert@1`, and `fallback_event@1`) and are strictly forbidden from collapsing real-data or fault-injection provenance into `simulated_benchmark`.
- **Exact Round-Trip Parity Invariant**: For every migrated rational field, `Fraction(migrated["num"], migrated["den"]) == Fraction(*parse_v1_rational(raw))` MUST hold identically, AND all lossless metadata (`migrated_from_v1_schema`, record IDs, `source_benchmark_id`, `original_provenance_tier`, and non-conflated `original_status` / `lean_status`) MUST recover the original `@1` provenance without loss.
- **Validation Test Matrix**: Every `@2` schema ships with five mandatory automated test classes:
  - **(a)** Positive canonical instances;
  - **(b)** Negative extra-field (`additionalProperties`) rejection cases;
  - **(c)** Unreduced (`gcd(|num|, den) != 1`) or zero/negative-denominator rational rejection cases;
  - **(d)** Cross-field semantic rejection cases (`lean_status = "verified"` without `proof_decl_ref` and `lean_file_sha256`; `measured` tag on a manifest with `native_uncertainty_columns = 0`; cross-system `system_id` mismatch or unknown `candidate_revision` in `discovery_feedback@2`);
  - **(e)** Registry dead-field lint verifying that every declared `@2` schema field maps to at least one active engine input, contract provenance anchor, or Lean theorem hypothesis (preventing unconsumed dead fields).

### 3.4 Key `@2` Contract Structural Examples

The two JSON blocks below are **illustrative structural templates** (placeholder `"<64-hex-sha256>"` tokens are replaced by computed SHA-256 digests at runtime): (1) a trajectory-capable `protocol_ag_contract@2` matching the actual 20-h AEM durability dataset (`2 A/cm^2`, `70 °C`, pure-water feed, `cell_voltage_V`-only telemetry, monitoring-only track with `"discrepancy_cert_id": null`—preserving historical `null` in `modules/m5_online_safety_filters/src/case_5b_electrolyzer_drift.py` without cross-system borrowing from PEMWE—and using the real audited operating envelope `[2, 5/2] V` (`2000–2500 mV`, so initial traces in `aem_durability_1min.csv` at `2.21571 V` and `2.20771 V` start inside the window) plus safety ceiling `53/20 V` (`2650 mV`)), and (2) a strictly system-scoped `discovery_feedback@2` for the steady-state NiFe LDH OER RDE system (`sys-oer-berger2023-nifeldh-1m-koh`, with `"runtime_breach_events": []` and zero cross-system AEM events):

```json
{
  "schema": "protocol_ag_contract@2",
  "contract_id": "ag-aem-durability-20h-001",
  "system_id": "sys-aem-20h-70C-2acm2",
  "domain_profile": "electrochem_water_electrolysis",
  "primitive_pack": "electrochem_cell",
  "provenance_tier": "wet_lab",
  "discrepancy_cert_id": null,
  "discrepancy_cert_sha256": null,
  "operating_setpoints": {
    "current_density_A_cm2": { "num": 2, "den": 1 },
    "temperature_K": { "num": 6863, "den": 20 },
    "feed_electrolyte": "pure_water"
  },
  "measured_telemetry_channels": ["cell_voltage_V"],
  "operating_envelope": {
    "horizon_s": { "num": 72000, "den": 1 },
    "dwell_s": { "num": 60, "den": 1 },
    "cell_voltage_V": { "lo": { "num": 2, "den": 1 }, "hi": { "num": 5, "den": 2 }, "unit": "V" },
    "invariant_set": [
      {
        "channel": "cell_voltage_V",
        "kind": "upper_safety_ceiling",
        "bound": { "num": 53, "den": 20 },
        "unit": "V"
      }
    ]
  },
  "runtime_assumptions": ["constant_current_2A_cm2_setpoint", "constant_70C_pure_water_feed"],
  "fallback_policy": "step_down_current_and_open_circuit"
}
```

```json
{
  "schema": "discovery_feedback@2",
  "feedback_id": "fb-oer-nife-001",
  "target_consumer": "FormalChemGen",
  "candidate_id": "cand-oer-nifeldh-bv-01",
  "candidate_revision": "rev-2026-12-14-01",
  "system_id": "sys-oer-berger2023-nifeldh-1m-koh",
  "provenance_tier": "wet_lab",
  "assumption_ledger_ref": { "id": "al-oer-nifeldh-001", "sha256": "<64-hex-sha256>" },
  "evidence_ref": { "doi": "10.5281/zenodo.8031660", "manifest_sha256": "<64-hex-sha256>" },
  "falsified_mechanisms": [
    {
      "mechanism_class": "singleStepBVForward",
      "upstream_theorem": "Chemlib.Electrochemistry.TafelIdentifiability.EvidenceBounds.falsify_singleStepBVForward_of_alpha_ge_one",
      "proof_instance_ref": {
        "proof_decl_ref": "FormalChemLab.Archive.OERNiFe.falsify_bv_inst_01",
        "lean_file_sha256": "<64-hex-sha256>"
      },
      "evidence_strength": "descriptive_spread",
      "lean_status": "verified"
    }
  ],
  "non_identifiability_witnesses": [
    {
      "collision_regime": "tafel_40_mV_dec",
      "upstream_theorem": "Chemlib.Electrochemistry.TafelIdentifiability.NonUniqueness.exact_40_three_way_collision",
      "recommended_oed_observable": "reaction_order_pH_sweep"
    }
  ],
  "delta_bound": {
    "value": { "num": 17, "den": 500 },
    "unit": "dimensionless_alpha",
    "delta_space": "apparent_transfer_coefficient",
    "delta_semantics": "lower_bound_on_model_discrepancy_at_declared_window"
  },
  "runtime_breach_events": []
}
```

**Sidecar Rejection Semantics**: `formalchemgen_sidecar.py` MUST reject any `discovery_feedback@2` or candidate packet whose `candidate_revision` is unknown to the governing `assumption_ledger_ref` or whose `system_id` differs from the `system_id` recorded on the linked `assumption_ledger@2`, `experiment_observation@2`, `discrepancy_cert@2`, or `fallback_event@2` artifacts.

---

## 4. Multi-System Electrochemistry Contract Family & 3-Layer CSTR Control Anchor

### 4.1 Electrochemistry Contract Family Across Three Distinct Physical Systems (PEMWE Stack, NiFe LDH Alkaline RDE, AEM Cell)

Rather than claiming that three incompatible cell chemistries constitute "one physical system", `v2.0` exercises **one unified electrochemistry `@2` contract family and `Chemlib.Electrochemistry.*` bridge** across **three distinct, explicitly separated `wet_lab` physical systems** (`<= 300 KB` audited slices), enforcing strict `system_id` isolation so $\delta^*$ bounds, operating envelopes, and breach events are never transferred across chemistries:

| System ID | Physical System & Audited Dataset | Role in Contract Family | Key Provenance & Physical Caveats |
| :--- | :--- | :--- | :--- |
| **`sys-pemwe-chen2026-10cell-60C`** | 60 °C PEMWE 10-cell stack (`LCWE_25_10`, normalized to mean single-cell voltage; `DOI: 10.5281/zenodo.23086317`) | **M1 Uncertainty & $\delta^*$ Calibration** | `wet_lab`; stack-to-single-cell normalization documented explicitly in `assumption_ledger@2`; `assumed` vs. `measured` uncertainty explicitly tagged per `F-P1-1`. |
| **`sys-oer-berger2023-nifeldh-1m-koh`** | NiFe LDH alkaline RDE OER polarization/Tafel dataset (`DOI: 10.5281/zenodo.8031660`) | **M3 Guardrails + M2 Falsification, Non-Identifiability & Bounded OED + `discovery_feedback@2`** | `wet_lab`; OED suggestions remain strictly scoped to `sys-oer-berger2023-nifeldh-1m-koh` and are never conflated with historical AEM durability runs. |
| **`sys-aem-20h-70C-2acm2`** | 20-h AEM electrolyzer voltage-drift durability trace (`DOI: 10.5281/zenodo.14868077`) | **M4 Electrochemistry SOP (`protocol_ag_contract@2`) + M5 Runtime Monitoring (`runtime_monitor_cert@2`, `fallback_event@2`)** | `wet_lab`; fixed operating setpoints (`2 A/cm^2`, `70 °C`, pure-water feed) separated explicitly from per-step measured telemetry (`cell_voltage_V` only—zero phantom temperature or HFR telemetry). |

**Step-by-Step Contract Family & Proof Flow (Per-System Scoped)**:

1. **Upstream Mechanism Ingestion (`bridge/formalchemgen_sidecar.py` + `Chemlib.Electrochemistry.TafelIdentifiability`)**:
   - Ingests candidate HER/OER microkinetic mechanisms mapped to the exact `13` constructors of `NonUniqueness.MechanismClass` (e.g., `singleStepBVForward`, `volmerRDSLowCoverage`, `heyrovskyRDSHighCoverage`, `volmerHeyrovskyQELow`, `ecChemicalRDSQELow`, `volmerTafelQELow`, `temkinECIntermediate`, `temkinVTIntermediate`, `temkinVHIntermediate`, `massTransportDistortedEC`).
   - Binds each candidate to its explicit `AssumptionLedger` predicates (`SymmetricBarrier`, `IdealLangmuir`, `LowCoverageBound`, `HighCoverageBound`, `TemkinWindow`, `NegligibleBackReaction`, `SmallMassTransportFraction`).
2. **Layer 3 — Physics Guardrails (`engines/guardrails.py` -> `guardrail_cert@2`)**:
   - Screens candidate elementary steps for element and formal-charge balance (`Chemlib.Foundations.Stoichiometry`) and checks thermodynamic cycle / Nernst equilibrium consistency (`Chemlib.Electrochemistry.NernstEquation`, `Chemlib.Thermodynamics.OpenThermodynamics`) before spending experimental or OED budget.
3. **Layer 1 — Uncertainty & $\delta^*$ Calibration (`sys-pemwe-chen2026-10cell-60C`; `engines/uncertainty.py` -> `discrepancy_cert@2`)**:
   - Ingests the 60 °C 10-cell PEMWE polarization slice (`LCWE_25_10`, mean single-cell voltage normalized), explicitly tagging `evidence_strength` and `assumed` vs. `measured` uncertainty.
   - Computes exact-rational apparent transfer-coefficient intervals `[\alpha_{\text{lo}}, \alpha_{\text{hi}}]` and minimal model-discrepancy bounds $\delta^*$ under `ButlerVolmer` + ohmic/mass-transport window assumptions, checked by `FormalChemLab/Uncertainty/` + `ChemlibElectrochemBridge.lean`.
4. **Layer 2 — Contrapositive Falsification, Non-Identifiability & Bounded OED (`sys-oer-berger2023-nifeldh-1m-koh`; `engines/falsification.py` -> `falsification_oed@2` -> `discovery_feedback@2`)**:
   - Feeds exact-rational apparent $\alpha$ brackets into `ChemlibElectrochemBridge.lean`: when `(1 : Rat) ≤ b.lo`, per-instance kernel proofs invoke `rat_bracket_falsifies_singleStepBVForward` and `rat_bracket_falsifies_ecIrrev2` (and `falsify_vhIrrev2_of_alpha_ge_two` / `falsify_vtSteady_of_alpha_ge_two` when `(2 : Rat) ≤ b.lo`).
   - **Honest Non-Uniqueness & OED Framing**:
     - *Existential vs. Empirical Indistinguishability*: Upstream `NonUniqueness.lean` defines both exact three-way mechanism collision theorems (`NonUniqueness.exact_{120,60,40}_three_way_collision`, certifying existential theoretical collision witnesses where three distinct mechanism classes share an exact Tafel slope) and approximate collision theorems (`approx_*`); separately, `NonUniqueness.vhDuality_apparentAlpha_eq` proves equivalence between two specific Volmer-Heyrovsky parameterizations. All such theoretical witnesses are reported separately from **empirical candidate non-identifiability** on finite noisy data.
     - *Reaction-Order Separation Preconditions*: Invoking `EvidenceBounds.reactionOrder_separates_temkinVH_from_ec_and_temkinVT` requires all five exact upstream preconditions enumerated in Section 2.3 (`frumkinTheta p c η = 1 / 2`, `p.γ = 1 / 2`, and positivity of `k2p0`, `kT`, and `c`). Because `AssumptionLedger.TemkinWindow` provides only a coverage interval rather than exact half-coverage, interval experimental data supports **conditional design suggestions only** unless an explicit perturbation/error-propagation theorem is proved.
     - *Asymptotic vs. Finite-Window OED*: `EvidenceBounds.highEta_separates_chemical_from_electrochemical_rds` is an **asymptotic** high-overpotential theorem. Finite-window OED selection requires explicit admissible candidate sets, measurement error bounds, finite operating limits, and a declared cost metric; whenever those inputs are incomplete, `engines/falsification.py` outputs **bounded experimental suggestions** rather than claiming minimum-cost optimality.
5. **Layers 4 & 5 — Electrochemistry SOP & Runtime Durability Monitoring (`sys-aem-20h-70C-2acm2`; `engines/protocols/electrochem_cell.py`, `engines/monitoring.py` -> `protocol_ag_contract@2` -> `runtime_monitor_cert@2` -> `fallback_event@2`)**:
   - Compiles the 20-h AEM durability operating envelope (`2 A/cm^2`, `70 °C`, pure-water feed, `cell_voltage_V`-only telemetry, operating range `[2, 5/2] V` / `2000–2500 mV` with safety ceiling `53/20 V` / `2650 mV` per `case_5b_electrolyzer_drift.py`) into a `wet_lab`-compatible `protocol_ag_contract@2` with `discrepancy_cert_id = null` (supporting monitoring-only durability tracks without M1 calibration and never borrowing PEMWE discrepancy bounds), `horizon_s`, `dwell_s`, and `invariant_set`.
   - Monitors the 20-h AEM durability trace (`10.5281/zenodo.14868077`, initial trace values `2.21571 V` and `2.20771 V` in `aem_durability_1min.csv`) with a dual-layer voltage-drift betting martingale + deterministic exact-rational trace checker, separating conditional probabilistic Type-I bounds from deterministic trace replay (`S-P1-2`).
   - Upon assumption breach, emits a SHA-256-anchored `fallback_event@2` (`discrepancy_cert_id = null`) scoped strictly to `sys-aem-20h-70C-2acm2`.

#### Contract Family & Proof Traceability Matrix (Electrochemistry)

| Stage | Scoped `system_id` & Dataset Provenance | Python Engine | Emitted `@2` Contract | Kernel-Checked Lean 4 Target |
| :---: | :--- | :--- | :--- | :--- |
| **0. Ingest** | Per-system (`sys-pemwe-*`, `sys-oer-*`, `sys-aem-*`) | `bridge/formalchemgen_sidecar.py` | `assumption_ledger@2` | `Chemlib.Electrochemistry.TafelIdentifiability.AssumptionLedger` |
| **1. Guardrails (M3)** | `sys-oer-berger2023-nifeldh-1m-koh` candidate steps | `engines/guardrails.py` | `guardrail_cert@2` | `FormalChemLab/Guardrails/` + `ChemlibKineticsThermoBridge.lean` |
| **2. Uncertainty (M1)** | `sys-pemwe-chen2026-10cell-60C` (`10.5281/zenodo.23086317`, `wet_lab`) | `engines/uncertainty.py` | `experiment_observation@2`, `discrepancy_cert@2` | `FormalChemLab/Uncertainty/` + `ChemlibElectrochemBridge.lean` |
| **3. Falsification & OED (M2)** | `sys-oer-berger2023-nifeldh-1m-koh` (`10.5281/zenodo.8031660`, `wet_lab`) | `engines/falsification.py` | `falsification_oed@2`, `discovery_feedback@2` | `ChemlibElectrochemBridge.lean` (`EvidenceBounds`, `NonUniqueness`) |
| **4. Protocol (M4)** | `sys-aem-20h-70C-2acm2` (`2 A/cm^2`, `70 °C`, pure water) | `engines/protocols/electrochem_cell.py` | `protocol_spec@2`, `protocol_ag_contract@2` | `FormalChemLab/Protocol/` (generalized primitive-pack checker) |
| **5. Runtime (M5)** | `sys-aem-20h-70C-2acm2` (`10.5281/zenodo.14868077`, `wet_lab`) | `engines/monitoring.py` | `runtime_monitor_cert@2`, `fallback_event@2` | `FormalChemLab/Monitoring/` (deterministic exact-rational trace replay) |

### 4.2 Secondary 3-Layer Control Anchor: Exothermic CSTR (`M1`, `M4`, `M5`)

To keep formal control-theory integration first-class alongside electrochemistry without overstating scope, `benchmarks/e2e_cstr_control/` is explicitly scoped as a **3-layer control anchor (`M1`, `M4`, `M5`)** over the exothermic CSTR benchmark (`provenance_tier = "simulated_benchmark"`, `system_id = "sys-cstr-henson-seborg-sim"`), connecting `Chemlib.ChemicalEngineering.Reactors` + optional `FormalChemLabControl` (`ControlPaperLib.DigitalImplementation.ExactZOHDiscretization`, `Safety.HighOrderCBF`, `Stability.LyapunovAndISS`):

- **Flow (`M1 -> M4 -> M5`)**: M1 calibrated residual/sensor-noise bounds (`discrepancy_cert@2`) -> M4 `reactor_thermal` SOP, Stoessel criticality checks, and trajectory `operating_envelope` (`horizon_s`, `dwell_s`, `invariant_set` including CSTR rate margin $\delta$ in `K/min` inside `protocol_ag_contract@2`) -> M5 closed-loop ZOH CBF safety filter & residual monitor (`runtime_monitor_cert@2`, `fallback_event@2`), reporting infeasible operating corners verbatim (`S-P1-1`).
- **Linear vs. Nonlinear Discretization Honesty**: `ControlPaperLib.DigitalImplementation.ExactZOHDiscretization` formalizes **linear matrix discretization**, whereas the Henson–Seborg exothermic CSTR dynamics are **nonlinear**. Accordingly, `FormalControlBridge.lean` enumerates the exact proof obligations required for every nonlinear certificate:
  1. **Local Linearization & Lipschitz Remainder Bound**: Explicit Taylor/Lipschitz remainder enclosure bounding nonlinear drift from the linearized Jacobian matrix over the declared state box;
  2. **Hold Period ($\Delta t$)**: Explicit exact-rational zero-order-hold sampling period matching `dwell_s`;
  3. **Inter-Sample Enclosure**: Gronwall/interval enclosure certifying that continuous-time trajectories remain inside the certified safe set between discrete sampling instants.
- Nonlinear CSTR regimes are strictly reported as **conditional local certificates** within those explicit hypotheses, and verified upstream gaps (absence of global nonlinear ZOH discretization in `ControlPaperLib`) are documented verbatim in `FIDELITY_REVIEW.md`.

### 4.3 Feasibility-Prototype Scope & Non-Certification Disclaimer

Consistent with [GOVERNANCE.md](../GOVERNANCE.md) Section 4 and [feasibility-scope-and-honesty.md](../review/rubrics/feasibility-scope-and-honesty.md) (`S-P0-1`):

> **Scope Boundary**: FormalChemLab `v2.0` artifacts—including the multi-system electrochemistry contract family and the 3-layer exothermic CSTR control anchor—are **reproducible, formally verified feasibility prototypes** evaluated within declared `ModelAssumptions`, operating windows, sensor noise models, and tracked dataset slices (`<= 300 KB`). They do **not** constitute all-regime industrial safety certification, SIL qualification, or wet-lab EHS approval, and never replace physical relief devices, hardware interlocks, or site safety engineering.

---

## 5. Phased 5-PR Migration Roadmap, Risk Register & Rubric-Mapped Acceptance Criteria

### 5.1 Phased 5-PR Execution Plan (`PR-V2-1` through `PR-V2-5`)

Each PR is independently reviewable under [DECISION_MAKING.md](../DECISION_MAKING.md) and maintains zero breakage of `v1.0.0` reproducibility until `PR-V2-5` retires the legacy duplicated module packages cleanly.

| PR | Title & Primary Deliverables | Exclusive File Ownership | Verification Commands & Parity Invariants |
| :---: | :--- | :--- | :--- |
| **`PR-V2-1`** | **Governance Amendment, Toolchain Spike, Unified Lean Package & Bridges**<br>- Land Tier-3 [GOVERNANCE.md](../GOVERNANCE.md) amendment (requiring explicit human maintainer approval BEFORE any `FormalControl` or `chemlib` Lean import merges) permitting direct Lake imports of `chemlib@v0.5.0` and optional `FormalControl` alongside sidecar consumption.<br>- Create root `lean/lakefile.toml` + committed `lean/lake-manifest.json` (`mathlib` -> `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`, `chemlib@v0.5.0`, spike-gated `FormalControl`).<br>- Execute build spike (`docs/v2_spike_report.md`): empirically measure first build (`<= 15 min` with Mathlib cache and `chemlib` oleans present), incremental rebuild (`<= 20 s` via consecutive builds on both default and control targets), peak RSS (`< 8 GB`, fallback triggered at `>= 8 GB`), and `lake lint`.<br>- Consolidate 5 foundations into `lean/FormalChemLab/{Uncertainty..Monitoring}/` and implement `ChemlibElectrochemBridge.lean`, `ChemlibKineticsThermoBridge.lean`, and layered `FormalChemLabControl/FormalControlBridge.lean` (or `lean/control_bridge/` if spike triggers isolation). | `GOVERNANCE.md` *(temporally exclusive across sequential PRs: Tier-3 import amendment in `PR-V2-1` before `PR-V2-5` alignment)*, `lean/**`, `docs/v2_spike_report.md` | `(cd lean && lake build && lake build && lake lint)` plus the spike-selected control branch recorded in `docs/v2_spike_report.md`—either co-hosted `(cd lean && lake build FormalChemLabControl && lake build FormalChemLabControl)` or isolated `(cd lean/control_bridge && lake build && lake build && lake lint)`—pass with zero warnings; static escape scan (`sorry`, `axiom`, `native_decide`) returns `0` matches; `#print axioms` audit covers 100% of public foundation + bridge theorems (`[propext, Classical.choice, Quot.sound]` only); legacy `modules/m1..m5` untouched and still green. |
| **`PR-V2-2`** | **Unified `@2` Schemas (`11`), Frozen `@1` Archive (`14`) & Core Python Package**<br>- Freeze all `14` unique `@1` schemas verbatim in `schemas/v1/` (sourced from `m2` for the `4` M1/M2 duplicates + `m2..m5` unique files).<br>- Author the `11` `@2` schemas in `schemas/v2/` (including standalone `protocol_cert@2`, `migration_metadata`, `lean_status` enum `verified \| failed \| not_run`, `evidence_strength`, trajectory `operating_envelope`, and upgraded `discovery_feedback@2`).<br>- Commit pinned `src/formalchemlab/bridge/data/v05_module_map.json` (byte-identical to `FormalChem@v0.5.0:catalog/v05_module_map.json` with SHA-256 verification) and configure `pyproject.toml` wheel packaging (`schemas/v1/`, `schemas/v2/`, `v05_module_map.json`).<br>- Build `src/formalchemlab/{core,contracts,assumptions,bridge}/` and lossless `v1 -> v2` adapters. | `pyproject.toml`, `uv.lock`, `schemas/v1/**`, `schemas/v2/**`, `src/formalchemlab/{core,contracts,assumptions,bridge}/**` *(including `src/formalchemlab/bridge/data/v05_module_map.json`)* | `uv sync`; Draft 2020-12 5-class validation matrix (a–e, including dead-field registry lint) passes across all `14` `@1` and `11` `@2` schemas; `git diff` confirms byte-identical `@1` schemas against `v1.0.0`; **real smoke consumer** runs `chemlib_catalog` + `v1 -> v2` migration adapters directly against real tracked `v1.0.0` audit/contract artifacts verifying exact `Fraction` equality and lossless metadata recovery. |
| **`PR-V2-3`** | **Parametric Python Engines (`M1-M5`) & `v1.0.0` Benchmark Migration**<br>- Implement `src/formalchemlab/engines/{uncertainty,falsification,guardrails,protocols,monitoring}` and `adapters/`.<br>- Migrate `modules/m1..m5` into `benchmarks/m1..m5` calling `formalchemlab` APIs (removing all legacy `sys.path` bridges) while keeping `data/raw` (`<= 300 KB`), `FIDELITY_REVIEW.md`, and `NOTICE` intact.<br>- Run full per-module differential parity against `v1.0.0` (`5c20102`) outputs. | `src/formalchemlab/{engines,adapters}/**`, `benchmarks/m1_uncertainty/**` .. `benchmarks/m5_online_safety_filters/**` | Fail-fast + pre-checked 5-benchmark parity loop: `[ "$(ls -d benchmarks/m*/scripts/reproduce.py 2>/dev/null | wc -l)" -eq 5 ] || exit 1; for d in benchmarks/m*; do (cd "$d" && uv run python scripts/reproduce.py) || exit 1; done` (5/5 `exit 0`). Verifies **historical `v1.0.0` parity** (separated cleanly from new `v2.0` obligations): exact numerical brackets, per-module fault-injection taxonomy (distinguishing Python schema/input rejection, `inconsistent_at_coverage` verdicts in M2, and Lean tamper `exit 1`), per-certificate `lean_status` coverage, M4 `10/10` + M5 `16/16` Python-Lean differential parity, and identical SHA-256 outputs across two consecutive runs (`S-P1-3`). |
| **`PR-V2-4`** | **Electrochemistry Contract Family & 3-Layer CSTR Control Anchor**<br>- Implement `benchmarks/e2e_electrochem_her_oer/` exercising the `@2` electrochemistry contract family across `sys-pemwe-chen2026-10cell-60C`, `sys-oer-berger2023-nifeldh-1m-koh`, and `sys-aem-20h-70C-2acm2` with live per-instance `ChemlibElectrochemBridge.lean` kernel checks.<br>- Implement `benchmarks/e2e_cstr_control/` (`M1`, `M4`, `M5`) bridging `Chemlib.ChemicalEngineering.Reactors` + `FormalChemLabControl` under explicit local linearization / Lipschitz remainder / hold-period / inter-sample enclosure obligations.<br>- Author dedicated `FIDELITY_REVIEW.md` and archival tamper-test certificates for both benchmarks. | `benchmarks/e2e_electrochem_her_oer/**`, `benchmarks/e2e_cstr_control/**`, `lean/FormalChemLab/Archive/**` | End-to-end CPU `reproduce.py` + `(cd lean && lake build)` + spike-selected control build (`(cd lean && lake build FormalChemLabControl)` or `(cd lean/control_bridge && lake build)` per `docs/v2_spike_report.md`) pass for both benchmarks; tampered endpoint/witness injection triggers both Python rejection and Lean `exit 1`; `#print axioms` audit green; `NonUniqueness` existential collision witnesses, bounded OED preconditions, and infeasible CSTR corners reported verbatim. |
| **`PR-V2-5`** | **Legacy Package Retirement, Complete Doc/Rubric Alignment & `v2.0.0` Release Audit**<br>- Retire duplicated `modules/m1..m5` directories once `PR-V2-3` parity is signed off (preserving `v1.0.0` git tag `5c20102` for full historical checkout). Across `docs/m0..m5` there are `75` verified lines / `106` occurrences of `modules/`, of which `10` are live relative Markdown links (`../modules/...`) in `docs/m2_falsification_oed_plan.md` .. `docs/m5_online_safety_filters_plan.md` rewritten to permanent tag-pinned URLs (`https://github.com/FormalChem/FormalChemLab/blob/v1.0.0/modules/...`), while the remaining prose mentions trace to frozen tag `v1.0.0`.<br>- Align all `11` affected root, roadmap, and rubric documents (plus the `4` `docs/m2..m5` link-rewrite files); update rubric verification commands to `schemas/v1/`, `schemas/v2/`, and `benchmarks/*/data/raw/*` WITH explicit non-empty file-count assertions so empty globs can never silently pass.<br>- Execute full 3-stage independent cross-model blind review. | `README.md`, `ROADMAP.md`, `CONTRIBUTING.md`, `GOVERNANCE.md` *(temporally exclusive across sequential PRs: post-migration alignment after `PR-V2-1` merges)*, `DECISION_MAKING.md`, `roadmap/README.md`, `roadmap/observability-and-non-identifiability.md`, `roadmap/verified-feasibility-prototypes.md`, `roadmap/chemlib-v05-integration.md`, `review/rubrics/correctness-and-axioms.md`, `review/rubrics/feasibility-scope-and-honesty.md`, `docs/m2_falsification_oed_plan.md`, `docs/m3_physics_guardrails_plan.md`, `docs/m4_protocol_as_proof_plan.md`, `docs/m5_online_safety_filters_plan.md` *(solely to rewrite the 10 live `../modules/...` links to `v1.0.0` URLs)*, removal of superseded `modules/` | Full Stage 1 + Stage 2 + Stage 3 rubric verification commands pass (with explicit non-empty glob assertions on ALL THREE: `schemas/v1/*.json == 14`, `schemas/v2/*.json == 11`, and `benchmarks/*/data/raw/* > 0`) with zero `P0` and zero `P1` findings; fail-fast + pre-checked 5-benchmark parity loop `[ "$(ls -d benchmarks/m*/scripts/reproduce.py 2>/dev/null | wc -l)" -eq 5 ] || exit 1; for d in benchmarks/m*; do (cd "$d" && uv run python scripts/reproduce.py) || exit 1; done` green; 100% pure English, zero local paths, all raw slices `<= 300 KB`, zero broken relative links, human maintainer sign-off recorded. |

### 5.2 Risk Register & Concrete Mitigations

| Risk ID | Risk Description | Likelihood / Impact | Concrete Mitigation & Fallback Trigger |
| :---: | :--- | :---: | :--- |
| **R1** | **Lean 4 / Mathlib / `chemlib` / `FormalControl` CPU Build Latency & RAM** | Medium / High | **PR-V2-1 Build Spike**: Empirically measure first build wall time (with Mathlib cache and `chemlib` oleans present), consecutive incremental rebuild latency on both targets (`lake build && lake build` and `lake build FormalChemLabControl && lake build FormalChemLabControl`), peak RSS, and `lake lint`. Enforce targeted imports (never bare `import Mathlib`, `import Chemlib`, or `import ControlPaperLib`). **Fallback**: If co-building `FormalChemLabControl` exceeds `15 min` first build, exceeds `20 s` incremental rebuild, or reaches `>= 8 GB` peak RSS, isolate `FormalControlBridge.lean` into a dedicated optional `lean/control_bridge/` package (verified via `(cd lean/control_bridge && lake build && lake build && lake lint)`) while keeping `lean/FormalChemLab` dependent only on `mathlib@v4.36.0` + `chemlib@v0.5.0`. |
| **R2** | **Concurrent `FormalChemGen` Refactoring** | High / Medium | **Strict Sidecar Decoupling**: Zero Python runtime imports or shared mutable state between repositories. Interoperate exclusively via frozen `@1` or versioned `@2` JSON sidecars (`assumption_ledger@2`, `discovery_feedback@2`) validated against `schemas/v2/` with strict `candidate_revision` and `system_id` matching. |
| **R3** | **Schema Bloat & Premature Infrastructure Over-Engineering** | Medium / Medium | **Hard Scope Caps**: Cap `schemas/v2/` at exactly `11` schemas; forbid adding runtime web servers, databases, hardware drivers, or unrequested orchestration daemons. Enforce registry dead-field lint (validation class (e)) so every `@2` field maps to an active engine input, provenance anchor, or Lean theorem hypothesis. |
| **R4** | **Upstream `FormalChem.*` Incubator Instability (`8/25` Modules)** | Medium / High | **Core-Only Hard Dependency**: Pin Lake exclusively to audited `FormalChem/chemlib@v0.5.0` (`17/25` modules). The remaining `8/25` incubator modules in `FormalChem/FormalChem@v0.5.0` are tracked strictly as read-only catalog provenance via bundled `src/formalchemlab/bridge/data/v05_module_map.json` (`formalchem_incubator` tag) and never presented as audited core coverage until promoted upstream. |

### 5.3 Rubric-Mapped Acceptance Criteria

Release `v2.0.0` cannot merge or tag until an independent cross-model blind reviewer executes the three-stage protocol in [review/rubrics/README.md](../review/rubrics/README.md)—running all verification commands in [correctness-and-axioms.md](../review/rubrics/correctness-and-axioms.md) and [feasibility-scope-and-honesty.md](../review/rubrics/feasibility-scope-and-honesty.md) (updated in `PR-V2-5` with non-empty file-count guards)—and verifies zero `P0` and zero `P1` findings across all three stages:

- **Stage 1 — [Formal Correctness, Kernel Axioms & Contract Integrity](../review/rubrics/correctness-and-axioms.md)**:
  - `C-P0-1` / `C-P1-2`: `100%` of public foundation, bridge, and archival Lean theorems audited via `#print axioms` report only `[propext, Classical.choice, Quot.sound]`; zero `sorry`, `admit`, custom `axiom`, `native_decide`, `unsafe`, or `implemented_by`; `decide` restricted strictly to computable `Rat` goals.
  - `C-P0-2` / `C-P0-3`: Zero `Float` literals cross into Lean statements; all `14` `@1` schemas preserve their exact tier encodings verbatim in `schemas/v1/`, and all `11` `@2` schemas enforce canonical reduced `{"num", "den"}` pairs, `additionalProperties: false`, and all five validation classes (a–e).
  - `C-P0-4` / `C-P1-1`: Every migrated benchmark (`benchmarks/m1..m5`) and both `e2e_*` benchmarks pass negative fault-injection (preserving exact per-module taxonomy including Python rejection, `inconsistent_at_coverage`, and Lean tamper `exit 1`) and Python-Lean differential parity checks (`10/10` M4, `16/16` M5).
  - `C-P0-5` / `C-P1-3`: Zero mutation of `@1` schemas or sibling repositories; all Lake dependencies pinned by exact git commit hash (`mathlib -> fc4f59e5`, `chemlib@v0.5.0 -> bfd1d9fc`, `FormalControl -> 31578b89`) with zero undeclared local path dependencies.
- **Stage 2 — [Physical & Experimental Fidelity](../review/rubrics/physical-and-experimental-fidelity.md)**:
  - `F-P0-1` / `F-P0-2`: Every `ModelAssumptions` predicate (including `h_cover` OLS-to-derivative enclosure and CSTR local linearization / Lipschitz remainder / hold-period / inter-sample enclosure obligations), operating window, and $\delta$ parameter appears explicitly in `assumption_ledger@2` and Lean theorem hypotheses; zero silent weakening or row dropping (preserving the `6` real formal-charge imbalances in `wb97xd3.csv`).
  - `F-P0-3` / `F-P1-1` / `F-P1-2`: Strict lossless `provenance_tier` separation (forbidding collapse of `wet_lab`, `real_*`, or `synthetic_*_over_*` tiers into `simulated_benchmark`); strict `system_id` isolation across PEMWE, NiFe LDH OER, and AEM; explicit `measured` vs. `assumed` uncertainty and `evidence_strength` tagging; complete DOI, SHA-256, byte-size, and permissive SPDX license provenance in every manifest.
  - `F-P0-4` / `F-P1-4` / `F-P1-5`: Explicit trust-boundary tables in every `FIDELITY_REVIEW.md`, explicit upstream gap ledger separating `Chemlib.*` core (`17/25`) from `FormalChem.*` incubator (`8/25`) and linear vs. nonlinear `ControlPaperLib` discretization, and clear separation of definitional/algebraic checks from empirical validations.
- **Stage 3 — [Feasibility Scope, Observability & Public Hygiene](../review/rubrics/feasibility-scope-and-honesty.md)**:
  - `S-P0-1` / `S-P0-2`: Honest feasibility-prototype framing across all docs and contracts; exact per-certificate `lean_status` (`verified | failed | not_run`) backed by per-instance kernel proof refs (`proof_decl_ref`, `lean_file_sha256`) with zero inflated counts.
  - `S-P1-1` / `S-P1-2`: Negative and non-identifiable results (`Case 2A` non-separation, `NonUniqueness` existential collision witnesses vs. empirical non-identifiability, CSTR infeasible corners) reported verbatim; conditional probabilistic martingale bounds separated from deterministic exact-rational trace replay.
  - `S-P0-3` / `S-P0-4` / `S-P1-3` / `S-P1-5`: `100%` pure English (zero CJK), zero local filesystem paths, zero personal identifiers or internal hostnames, all tracked raw slices `<= 300 KB`, deterministic consecutive `reproduce.py` runs, and `100%` valid relative markdown links.
