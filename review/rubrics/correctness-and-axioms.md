# Stage 1 Rubric: Formal Correctness, Kernel Axioms & Contract Integrity

> **Protocol Stage**: Stage 1 of 3 ([Short-Circuiting Adversarial Review Protocol](./README.md)). Any **`P0`** failure below immediately short-circuits the review to **`REJECT`**. Proceed to [Stage 2: Physical & Experimental Fidelity](./physical-and-experimental-fidelity.md) only when every `P0` check passes.

This rubric audits the decoupled two-tier verification architecture of [FormalChemLab](../../README.md): exact rational arithmetic (`fractions.Fraction`) in Python paired with independent kernel checking in Lean 4 `v4.36.0` over `Rat`/`Real`, bound by [AI-POLICY.md](../../AI-POLICY.md).

---

## 1. Hard Short-Circuit (`P0`) Triggers

Every check below is a hard stop. If any trigger fires, emit `REJECT` immediately and skip Stages 2 and 3.

| Check ID | Requirement | Failure Condition (Immediate `REJECT`) |
| :---: | :--- | :--- |
| **`C-P0-1`** | **Lean 4 Kernel Hygiene** | Any tracked `.lean` file contains `sorry`, `admit`, custom `axiom`, `native_decide`, `unsafe`, `implemented_by`, or `Lean.ofReduceBool`. Any audited public theorem reports `#print axioms` outside `[propext, Classical.choice, Quot.sound]` (including `sorryAx`). |
| **`C-P0-2`** | **Decoupled Exact-Rational Contract Integrity** | Floating-point literals (`Float`, IEEE-754 decimals, or unrounded binary64 artifacts) are smuggled into Lean certificate statements. Rational encodings violate schema tier rules: the **6 immutable Module 0 `@1` schemas** must use exact `"p/q"` strings, while the **8 additive Module 3–5 `@1` schemas** must use reduced integer `{"num", "den"}` pairs (`den > 0`, `gcd(|num|, den) = 1`). |
| **`C-P0-3`** | **Strict Draft 2020-12 Schema Enforcement** | Any contract schema omits `additionalProperties: false` on normative objects, fails Draft 2020-12 validation on positive instances, or lacks negative rejection cases proving malformed or extra-field payloads are rejected. |
| **`C-P0-4`** | **Tamper-Proof Negative Fault Injection** | A module omits negative fault-injection checks, or perturbing a certificate endpoint, witness, or residual fails to trigger **both** Python contract rejection and Lean 4 kernel compilation failure (`exit 1`). |
| **`C-P0-5`** | **Zero Mutation of Immutable Contracts & Sibling Repos** | Any diff modifies the 6 immutable Module 0 `@1` schemas (`mechanism_ref@1`, `parameter_interval@1`, `observable_observation@1`, `model_discrepancy_cert@1`, `discrimination_task@1`, `discrimination_result@1`) or mutates sibling repositories (`FormalChem`, `FormalChemGen`, `FormalControl`). |

---

## 2. Blocking (`P1`) Checks

Complete all Stage 1 checks before issuing `REQUEST_CHANGES` for any blocking item below.

| Check ID | Requirement | Blocking Condition (`REQUEST_CHANGES`) |
| :---: | :--- | :--- |
| **`C-P1-1`** | **Python–Lean Differential Parity** | Operational checkers in Python and Lean kernel decision procedures disagree on boundary, saturation, or negative cases (matching the differential parity standard audited in Modules 4 and 5: `10/10` and `16/16` checks). |
| **`C-P1-2`** | **Complete Public Theorem Audit Coverage** | A Lean module adds public foundation or generated certificate theorems that are omitted from its `#print axioms` audit script or report (`reports/*axioms*.txt`). |
| **`C-P1-3`** | **Self-Contained Build Independence** | A module introduces an undeclared local path dependency or undocumented Lake checkout requirement against sibling repositories (see [chemlib-v05-integration.md](../../roadmap/chemlib-v05-integration.md) for approved integration boundaries). |
| **`C-P1-4`** | **Cross-Field Semantic Consistency** | Schema-valid JSON payloads pass syntax checks while violating cross-field invariants (for example, unmeasured analytical fields populated with placeholder `0/0` ratios, or `lean_status = "verified"` without a mapped theorem name). |
| **`C-P1-5`** | **Tamper-Proof Audit Trail** | Any automation or helper script modifies verification outputs, certificate checker verdicts, or `#print axioms` logs after kernel execution rather than regenerating them directly from source. |

---

## 3. Non-Blocking (`P2`) Improvements

- **`C-P2-1`**: Proof scripts that compile cleanly but rely on fragile or slow tactics where `norm_num`, `linarith`, or `decide` would reduce kernel replay time.
- **`C-P2-2`**: Missing docstrings on newly added foundation lemmas explaining which JSON contract fields map to which Lean theorem hypotheses.
- **`C-P2-3`**: Redundant helper definitions duplicated across generated certificate files that could be factored into the module's `*Foundations.lean` file without altering public theorem statements.

---

## 4. Schema Tier Reference

| Contract Tier | Count | Required Rational Encoding | Mutability Rule |
| :--- | :---: | :--- | :--- |
| **Module 0 Core (`@1`)** | `6` | Exact rational strings (`"p/q"`) | Immutable across all downstream modules |
| **Modules 3–5 Additive (`@1`)** | `8` | Reduced integer pairs `{"num", "den"}` | Additive only; strict `additionalProperties: false` |

---

## 5. Required Verification Commands

Reviewers must execute these checks directly inside the target module directory (`modules/<module_dir>`) before signing off on Stage 1:

```bash
# 1. Static scan for forbidden Lean 4 kernel escapes
grep -rnE '\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b' lean/

# 2. Independent Lean 4 v4.36.0 kernel build
(cd lean && lake build)

# 3. Verify #print axioms reports contain only [propext, Classical.choice, Quot.sound]
grep -nE 'sorryAx|Lean\.ofReduceBool|custom' reports/*axioms*.txt

# 4. Run end-to-end contract validation, fault injection, and differential checks
uv sync
uv run python scripts/reproduce.py

# 5. Confirm zero mutation of immutable Module 0 schemas
git diff --stat -- 'modules/*/schemas/mechanism_ref.v1.schema.json' \
  'modules/*/schemas/parameter_interval.v1.schema.json' \
  'modules/*/schemas/observable_observation.v1.schema.json' \
  'modules/*/schemas/model_discrepancy_cert.v1.schema.json' \
  'modules/*/schemas/discrimination_task.v1.schema.json' \
  'modules/*/schemas/discrimination_result.v1.schema.json'
```

*Short-circuit reminder:* If any command above exposes a `C-P0-*` violation, stop immediately and issue `REJECT`.
