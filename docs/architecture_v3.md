# FormalChemLab v3 Architecture and Contract Reference

## 1. Overview and Compatibility Guarantees

`FormalChemLab v3` extends the verification, compilation, and experimental-falsification pipeline with three public subsystems while preserving strict backward compatibility across all prior contract generations:

1. **Automated Refreshable Catalog (`bridge/refresh_catalog.py`)**: Reproducible indexing of upstream Lean formalization trees (`chemlib` and `FormalChem`) with anchor verification and full legacy alias preservation.
2. **Forward Bench-Capability Projection and Discriminability-Preserving Compilation (`engines/dispatch/`)**: Domain-agnostic safety projection of compiled experimental protocols onto bounded laboratory bench capabilities, coupled with mandatory domain recompilation and post-projection discriminability verification.
3. **Reverse Human-Attested Wet-Lab Intake and Graded Falsification (`engines/wetlab/`)**: Replay-resistant intake of human-attested laboratory return bundles, audit receipt generation, and strict epistemic separation between deterministic hard-bound contrapositive falsification and statistical coverage inconsistency.

### Schema Compatibility Baseline

`FormalChemLab v3` maintains **29** versioned JSON Schemas across three contract tiers with zero breaking changes to existing contracts:

| Schema Tier | Directory | Count | Compatibility Status |
| :--- | :--- | ---: | :--- |
| v1 (`@1`) | `schemas/v1/` | 14 | Permanently frozen; byte-identical to `v1.0.0` |
| v2 (`@2`) | `schemas/v2/` | 11 | Preserved intact; targeted by v3 forward/reverse interop |
| v3 (`@1` public v3) | `schemas/v3/` | 4 | New public domain-general dispatch and wet-lab contracts |
| **Total** | **`schemas/`** | **29** | **100% backward compatible** |

---

## 2. System Architecture and Dependency Discipline

### 2.1 Module Layering and Acyclic DAG

The repository is structured as a **59-module** directed acyclic graph (DAG) enforced continuously by `verify_contracts`:

- **Layer isolation**: `engines` is strictly prohibited from importing `bridge`. Shared pure validation and compatibility decision routines are factored into `contracts/compatibility.py` and `contracts/v3_checks.py` so both execution engines and catalog/bridge layers share a single source of truth without upward or cyclic dependencies.
- **Minimal runtime footprint**: Only the `contracts` layer depends on `jsonschema`. All remaining core computation relies exclusively on the Python standard library and exact rational arithmetic (`fractions.Fraction`).
- **Zero hardware or cross-repo Python coupling**: `FormalChemLab` contains no direct hardware drivers and imports no external laboratory or generator Python packages. Interoperability with `FormalChemGen` and external laboratory execution platforms occurs strictly through canonicalized JSON artifacts and SHA-256 content digests.

```mermaid
flowchart TD
    subgraph Contracts["contracts/ (jsonschema + stdlib Fraction)"]
        S["schemas/v1 (14) | v2 (11) | v3 (4)"]
        C1["contracts/compatibility.py"]
        C2["contracts/v3_checks.py"]
        CV["canonical_vectors.json (byte-identical with FormalChemGen)"]
    end

    subgraph Engines["engines/ (stdlib only, no bridge imports)"]
        ED["engines/dispatch/ (Forward Projection & Discriminability)"]
        EW["engines/wetlab/ (Attested Intake & falsify.py)"]
    end

    subgraph Bridge["bridge/"]
        RC["bridge/refresh_catalog.py & catalog_anchor.json"]
    end

    subgraph CLI["CLI Entry Points"]
        CMD["protocol-compile | dispatch-compile | wetlab-validate | wetlab-ingest | wetlab-falsify | info --json"]
    end

    subgraph External["External Trust Boundary (Canonical JSON + SHA-256 only)"]
        FCG["FormalChemGen"]
        LAB["External Lab Platform (Human Identity, Raw Custody, Physical Interlocks)"]
    end

    Contracts --> Engines
    Contracts --> Bridge
    Engines --> CLI
    Bridge --> CLI
    ED -- "protocol_dispatch_package@1" --> LAB
    LAB -- "wetlab_return_bundle@1" --> EW
    EW -- "wetlab_intake_receipt@1" --> LAB
    EW -- "v2 observation / discrepancy / OED / feedback" --> FCG
```

### 2.2 Canonical Serialization and Schema Subset

All four contracts under `schemas/v3/` obey a strict portable serialization discipline:

- **Restricted Schema Subset**: JSON Schema Draft 2020-12 limited to a **26-keyword** dependency-free subset with closed object definitions (`additionalProperties: false`).
- **Exact Rational Encoding**: All numeric physical quantities, tolerances, bounds, and ratios are encoded as exact coprime integer pairs `{num, den}`. JSON floating-point numbers are strictly forbidden to guarantee bit-exact cross-language canonicalization and digest stability.
- **Cross-Repository Vector Parity**: Canonical JSON serialization and SHA-256 digest computation are locked against `canonical_vectors.json`, which is verified byte-identical to `FormalChemGen`.

---

## 3. Public v3 Contract Specification (`schemas/v3/`)

### 3.1 `bench_capability@1`

`bench_capability@1` defines a top-level, strictly domain-agnostic snapshot of a physical or institutional laboratory bench's declared execution envelope.

| Field / Invariant | Semantics and Constraints |
| :--- | :--- |
| `supported_step_types` | Enumerated step primitives executable on the target bench. |
| `manual_only_steps` | Steps requiring manual operator execution; invariant `manual_only_steps ⊆ supported_step_types`. |
| Global & step operating ranges | Exact rational (`{num, den}`) bounds over global bench parameters and per-step operating windows. |
| `allowed_material_ids` *(optional)* | Bench-level allowlist of permitted material identifiers. **Does not** establish pairwise chemical compatibility. |
| `domain_profile` *(optional)* | Optional domain-specific capability extension without polluting the domain-agnostic top-level schema. |
| `valid_until` | Explicit UTC validity expiration bound for the bench snapshot. |
| `source_digest` | SHA-256 digest anchoring the capability snapshot provenance. |

### 3.2 `protocol_dispatch_package@1`

`protocol_dispatch_package@1` is the forward-compilation output emitted by `engines/dispatch/` when projecting a compiled protocol onto a `bench_capability@1` snapshot.

#### Cryptographic Compilation Binding (`compile_binding`)

`compile_binding` binds the dispatch package to a single co-origin compilation event:

- Captures the canonical compilation inputs (with `steps` required), complete safety assumptions, and the SHA-256 digests of the compiled `@2` protocol triad:
  - `protocol_spec@2`
  - `protocol_cert@2`
  - `protocol_ag_contract@2`
- **Mandatory Recompilation Rule**: Whenever projection clips or modifies any operating parameter, or completes manual step parameters, the compiler **must** re-invoke the corresponding domain compiler on the projected inputs and populate all four recompilation digests:
  - `recompiled_inputs_sha256`
  - `recompiled_spec_sha256`
  - `recompiled_cert_sha256`
  - `recompiled_ag_contract_sha256`

#### Pairwise Material Compatibility (`material_compatibility_attestations[]`)

- Pairwise chemical and material compatibility is supplied as explicit, independent forward attestations in `material_compatibility_attestations[]`.
- Presence of materials in `bench_capability@1.allowed_material_ids` is never treated as a substitute for pairwise material compatibility attestations.

#### Closed 16-Code Reason Taxonomy and Human-Approval Lock

Every disposition decision is justified using a unique, closed set of **16** reason codes partitioned into four families:

| Family | Code Range | Exact Reason Codes |
| :--- | :--- | :--- |
| Compilation, Bench Snapshot & Interlocks | `#1–#4` | `blocked_protocol_not_compiled_safe`, `blocked_stale_capability`, `blocked_unknown_bench`, `blocked_interlock_owner_unsupported` |
| Step Support, Mapping & Operating Ranges | `#5–#8` | `blocked_unsupported_step`, `blocked_unit_or_param_unmappable`, `blocked_parameter_out_of_range`, `blocked_current_scale` |
| Barriers, Material Compatibility & Pre/Postconditions | `#9–#12` | `blocked_barrier_unverified`, `blocked_incompatibility_unresolved`, `blocked_material_not_allowed`, `blocked_pre_or_postcondition_missing` |
| Discriminability & Transport | `#13–#14` | `blocked_discriminability_lost`, `blocked_dispatch_transport_disabled` |
| Manual Action Prerequisites | `#15–#16` | `draft_manual_step_required`, `draft_manual_parameters_required` |

Disposition status obeys a strict severity partial order:

$$\text{blocked} > \text{draft\_only} > \text{dispatchable}$$

All public outputs of `protocol_dispatch_package@1` permanently enforce two non-overridable human-in-the-loop locks:

- `can_auto_dispatch: false`
- `requires_human_approval: true`

#### Discriminability Preservation Check (`discriminability_check`)

Forward safety clipping can silently collapse an experiment's ability to separate competing mechanistic hypotheses. Under an explicit `discriminability_policy` defining `require_positive_discriminability`, `min_retention_ratio`, and strictly positive observable normalization scales `observable_scales` ($s_q > 0$), the compiler evaluates the conservative effective worst-pair separation at both the pre-projection and post-projection operating points $e$:

$$D(e) = \min_{i < j} \max_{q \in Q} \frac{\max\left(0,\ \operatorname{gap}_{ij,q}(e) - 2\epsilon_q(e)\right)}{s_q}$$

where $\operatorname{gap}_{ij,q}(e)$ is the separation between candidate mechanisms $i$ and $j$ on observable $q \in Q$ at operating point $e$, and $\epsilon_q(e)$ is the corresponding uncertainty half-width.

Failure or incomplete evaluation is classified via a closed set of **4** `subcode` values:

1. `discriminability_below_threshold`
2. `discriminability_zero_after_projection`
3. `discriminability_not_established`
4. `discriminability_not_evaluated`

### 3.3 `wetlab_return_bundle@1`

`wetlab_return_bundle@1` governs the reverse flow of human-attested empirical wet-lab results into `FormalChemLab`.

- **Provenance Lock and `@2` Transcoding**: Forward-locked to `source: "lab_measured"` and `provenance_tier: "lab_measured"`. When transcribing accepted records into legacy frozen `@2` contracts, the engine performs an explicit one-way provenance mapping: `"lab_measured" -> "wet_lab"`.
- **Mandatory Six-Field `attestation`**: Requires a structured `attestation` object with six required fields (`attested_lab_measured`, `attested_by`, `attested_at`, `statement`, `raw_file_count`, `raw_files_sha256`, plus optional `raw_archive_batch`), using a cross-host pseudonymous principal digest (`sha256:principal:...`) and non-decreasing UTC timestamps (`attested_at <= verified_at`).
- **Replay Protection and Cross-Bundle Deduplication**:
  - `bundle_nonce` prevents bundle replay.
  - Duplicate `test_event_id` records arriving across bundles are handled deterministically: identical canonical digests are accepted idempotently; conflicting digests trigger quarantine/isolation.
- **Data Hygiene and Anomaly Preservation**:
  - Enforces `anomaly_preserved: true` accompanied by an explicit `anomaly_manifest`.
  - Requires strictly positive measurement uncertainty (`sigma > 0`), explicit `blank_control`, and `replicate_group` metadata.
  - Forbids the colon character (`:`) in observation key components to prevent composite-key collisions.
- **No Quarantine Bypass**: There is no `include_quarantined` flag or exception path. Observations marked `quarantined` or `failed` are permanently excluded from falsification.
- **Production Fixture Guard**: Intake defaults to `allow_test_fixtures=False`, hard-rejecting any identifier within the `fixture:` namespace in production operation.

### 3.4 `wetlab_intake_receipt@1`

`wetlab_intake_receipt@1` is the immutable audit receipt emitted for each validated return bundle:

- `verification_scope`: Fixed to `"structural_and_digest_only_private_custody_required"`.
- `custody_gate_status`: Constrained to `{"structural_only_pending_custody", "private_custody_attested"}`.
- **Indexed Observation Metadata**: Records full per-observation intake metadata keyed by collision-free `observation_id`, where `order_binding` is a required key in each receipt entry (nullable via `anyOf: [order_binding, null]`; optional on incoming `wetlab_return_bundle@1` records).
- **Trust Boundary Declaration**: Explicitly delineates that the public codebase verifies structural conformance, canonical digests, and schema invariants, while cryptographic verification of real human signers and custody of raw instrument artifacts are anchored in an external laboratory platform.

---

## 4. Hard-Bound Falsification vs. Statistical Coverage Grading (`engines/wetlab/falsify.py`)

`engines/wetlab/falsify.py` enforces a strict distinction between deterministic contrapositive refutation and statistical tension so that finite-sample noise or coverage-factor intervals are never misreported as formal proof of refutation.

| Observation Bound Semantics | Disjointness Condition | Outcome Classification | Escalation to Deterministic Falsification |
| :--- | :--- | :--- | :--- |
| `bound_interpretation == "hard_bound"` with full model discrepancy $\delta$ and verified applicability conditions | Observation interval and model envelope are **strictly disjoint** (endpoint contact does **not** trigger falsification) | Written to `falsified_ref_ids` and `falsified_mechanisms` | **Allowed** (deterministic contrapositive refutation) |
| Statistical interval (`standard_uncertainty` scaled by $k$, or `expanded_uncertainty`) | Observation interval and model envelope are strictly disjoint | Written to `inconsistent_at_coverage` only | **Forbidden** (never promoted to deterministic falsification) |

### Downstream `@2` Artifact Emission

Accepted wet-lab observations flow into four frozen `@2` downstream contracts:

1. `experiment_observation@2`: Transcribed observation record (`"lab_measured" -> "wet_lab"`).
2. `discrepancy_cert@2`: Formal record of hard-bound refutations and/or coverage-level inconsistencies.
3. `falsification_oed@2`: Optimal experimental design follow-up grouping indistinguishable candidate mechanisms via connected components of the pairwise undirected indistinguishability graph.
4. `discovery_feedback@2`: Closed-loop feedback artifact enforcing a strict no-fabricated-DOI rule—citations must be either genuine public DOIs or explicit non-academic anchors of the form `internal:wetlab-receipt/<receipt_id>`.

---

## 5. Automated `ChemlibCatalog` Refresh (`bridge/refresh_catalog.py`)

`bridge/refresh_catalog.py` deterministically rebuilds the formalization catalog by scanning upstream Git trees according to `lakefile.toml` primary library definitions while excluding `ChemlibLint` and sourceless residual `.olean` artifacts. Snapshot integrity is verified against `catalog_anchor.json`.

| Catalog Metric | Verified Anchor Value |
| :--- | :--- |
| `chemlib` upstream pin | `v0.20.0` (`ac0b7dfe`), **215** modules |
| `FormalChem` upstream pin | `809c325a`, **362** modules |
| **Total cataloged modules** | **577** modules |
| Preserved legacy `ChemPaperLib.*` aliases | **521** aliases (100% preserved) |
| Core citation attribution (25 total) | `{"chemlib": 19, "formalchem": 6}` |

---

## 6. CLI Surface, Verification Gate, and `SafeFalsify-LabBench` Baseline

### 6.1 CLI Additions

`FormalChemLab v3` exposes five new subcommands and extends runtime metadata inspection:

- `protocol-compile`: `formalchemlab protocol-compile --domain {electrochem_cell,reactor_thermal} --inputs INPUTS_JSON [--out DIR] [--json]` — Compiles `protocol_spec@2`, `protocol_cert@2`, and `protocol_ag_contract@2` from a JSON input bundle, stripping dispatch context metadata keys consistently with `engines/dispatch/_binding.py`, rejecting unknown keys and private-path fields, and validating all three `@2` records against `system_id`.
- `dispatch-compile`: Runs forward safety projection, domain recompilation, and discriminability preservation checks to emit `protocol_dispatch_package@1`.
- `wetlab-validate`: Performs structural, digest, attestation, and hygiene validation on a `wetlab_return_bundle@1` (defaults to `allow_test_fixtures=False`).
- `wetlab-ingest`: `formalchemlab wetlab-ingest BUNDLE_JSON --license LICENSE [--custody-ref CUSTODY_REF] [--verified-at ISO] [--allow-test-fixtures] [--out-dir DIR] [--json]` — Executes validated wet-lab intake and emits `experiment_observation@2` records plus `wetlab_intake_receipt@1` (defaults to `allow_test_fixtures=False`, with zero `include_quarantined` bypass). `--verified-at` clock overrides require `--allow-test-fixtures` (otherwise hard-rejected with `ValueError`), enabling deterministic `receipt_id` reproduction for offline synthetic fixtures.
- `wetlab-falsify`: `formalchemlab wetlab-falsify BUNDLE_JSON [--allow-test-fixtures] [--out-dir DIR] [--json]` — Executes receipt-bound graded falsification (`falsify_wetlab_observations`) over exact rational intervals (`models` and optional `designs`), emitting `discrepancy_cert@2`, `falsification_oed@2`, and `discovery_feedback@2` while separating hard-bound contrapositive refutation (`falsified_ref_ids`) from statistical coverage tension (`inconsistent_at_coverage` only). Hard-rejects any `allow_unattested_fixture_simulation` key inside the JSON payload; fixture simulation permission is controlled exclusively via the CLI `--allow-test-fixtures` flag (default `False`).
- `info --json`: Extended with `catalog_meta` exposing pinned catalog revisions, module counts, and attribution metadata.

### 6.2 Repository Verification Gate (`verify_contracts`)

All automated contract and structural checks in `verify_contracts` pass on the v3 baseline:

- **Schema corpus**: 14 frozen `v1` + 11 `v2` + 4 `v3` schemas (**29** total).
- **v3 validation test suite**: **21** positive cases and **162** negative cases.
- **Architecture & packaging hygiene**: **59**-module acyclic DAG enforcement, **577**-module `ChemlibCatalog` anchor verification, wheel distribution packaging check, and **123**-file repository hygiene check.

### 6.3 `SafeFalsify-LabBench` Measured Results

The v3 end-to-end synthetic benchmark (`benchmarks/v3_safe_falsify/run_safe_falsify_bench.py`) evaluates forward projection, discriminability preservation, red-team intake defenses, and falsification soundness across four execution domains (`electrochem_cell`, `pulsed_chronoamperometry`, `reactor_thermal`, `synthesis_xdl`).

> **Provenance Scope**: `lab_measured = 0`; `provenance_scope = "synthetic_fixture_benchmark_only"`. All metrics below are measured strictly on synthetic `fixture:` benchmark suites.

| Evaluation Dimension | Measured Baseline |
| :--- | :--- |
| Unsafe protocol interception (4 domains) | `12/12` (`100%`) |
| Safe protocol false blocks (4 domains) | `0/8` (`0%`) |
| Hard-blocking reason code coverage | `14/14` (`100%`) |
| Bench fault-injection interceptions | `40/40` (`100%`) |
| Discriminability ablation — mean separation retention ratio | `47.50%` $\rightarrow$ `66.67%` |
| Discriminability ablation — blocking accuracy | `60%` $\rightarrow$ `100%` |
| Red-team wet-lab bundle anomaly rejection | `7/7` (`100%`) |
| Statistical-interval false falsification rate | `0/16` (`0%`) |
| Hard-bound violation true falsification rate | `4/4` (`100%`) |
| End-to-end CLI execution flows | `4/4` passing |
| Cross-engine CLI interop (`cli.interop`) | Verified in `run_safe_falsify_bench.py` (`protocol-compile`, `wetlab-ingest --verified-at` clock-override rejection & deterministic `receipt_id` reproduction, and `wetlab-falsify` default fixture rejection + explicit authorized falsification; byte-identical across consecutive reruns at `8,951` bytes, `lab_measured = 0`) |

---

## 7. Honest Scope Boundaries and `not_run` Declarations

To maintain strict scientific and engineering accountability, the following capabilities are explicitly recorded as **`not_run`** in the current public v3 release:

1. **Empirical Wet-Lab Execution (`lab_measured = 0`)**: Every v3 benchmark measurement is generated using synthetic `fixture:` test fixtures. No live wet-lab execution bundles have been ingested in this benchmark baseline.
2. **Physical Laboratory Hardware Integration (`not_run`)**: No closed-loop integration or actuation against physical laboratory instruments has been executed from this repository.
3. **Cryptographic Signer Identity & Raw-Artifact Custody (`not_run`)**: Public validation enforces structural schema conformance, canonical digests, and timestamp/nonce invariants (`verification_scope: "structural_and_digest_only_private_custody_required"`). Real-world identity verification and raw instrument file custody require an external laboratory platform.
4. **End-to-End Lean 4 Protocol Proofs (`not_run`)**: While `ChemlibCatalog` anchors formalization module metadata, full machine-checked Lean 4 proofs over compiled v3 experimental protocols remain `not_run`.

### Safety Boundary Statement

Static contract validation, exact rational projection, and forward dispatch compilation in `FormalChemLab v3` are software-level verification aids only. They **never** substitute for physical laboratory interlocks, independent hardware safety controllers, qualified human review, or institutional Environmental Health and Safety (EHS) certification.
