# Short-Circuiting Adversarial Review Rubrics

FormalChemLab uses a **three-stage, short-circuiting adversarial review protocol** for pull requests, design specifications, and module promotions. Rather than spending review effort polishing prose on an unsound proof or an unfaithful physical transcription, reviewers execute three angle-specific rubrics in strict priority order and **short-circuit immediately** upon any `P0` violation.

This protocol operationalizes [AI-POLICY.md](../../AI-POLICY.md), [GOVERNANCE.md](../../GOVERNANCE.md), [DECISION_MAKING.md](../../DECISION_MAKING.md), and [CONTRIBUTING.md](../../CONTRIBUTING.md) across all artifacts in [FormalChemLab](../../README.md).

---

## 1. Execution Order & Short-Circuit Rule

Reviewers evaluate every submission in the exact sequence below. If any `P0` check fails at Stage 1 or Stage 2, the review stops immediately with verdict `REJECT`, cites the violated check ID and observed evidence, and does not advance to later stages.

| Stage | Rubric | Focus & Primary Short-Circuit Gate |
| :---: | :--- | :--- |
| **1** | [correctness-and-axioms.md](./correctness-and-axioms.md) | Lean 4 `v4.36.0` kernel hygiene (`#print axioms`), decoupled exact-rational contract schemas, tamper-proof negative fault injection, Python–Lean differential parity, and zero mutation of immutable contracts or sibling repos. |
| **2** | [physical-and-experimental-fidelity.md](./physical-and-experimental-fidelity.md) | Physical-to-mathematical transcription fidelity (`FIDELITY_REVIEW.md`), explicit `ModelAssumptions` with zero physical axioms, anti-weakening enforcement, primary dataset/license provenance, and dimensional/upstream consistency. |
| **3** | [feasibility-scope-and-honesty.md](./feasibility-scope-and-honesty.md) | Honest feasibility-prototype framing, observability and non-identifiability boundaries, exact `lean_status` accounting, deterministic end-to-end reproduction, and public repository hygiene. |

---

## 2. Severity Levels

| Severity | Label | Review Action |
| :---: | :--- | :--- |
| **`P0`** | **Hard Short-Circuit Reject** | Immediately halt review and emit `REJECT`. Indicates formal unsoundness, forbidden Lean escapes, silent assumption weakening, fabricated or misattributed data, immutable-contract mutation, overclaimed safety certification, or public-hygiene leakage. |
| **`P1`** | **Blocking Revision** | Complete the current stage, record all findings, and emit `REQUEST_CHANGES`. Artifact cannot merge or promote until every `P1` item is resolved and independently re-verified. |
| **`P2`** | **Non-Blocking Improvement** | Clarifications, cross-links, table readability, or secondary audit notes. Does not block merge when zero `P0` and zero `P1` findings remain. |

---

## 3. Standardized Review Verdicts

Every completed review must conclude with exactly one verdict token, a list of executed verification commands, and explicit evidence per finding:

- **`APPROVE`**: Zero `P0`, zero `P1`, and zero `P2` items requiring follow-up; independent verification commands passed.
- **`APPROVE_WITH_MINOR_FIXES`**: Zero `P0` and zero `P1` findings; only `P2` non-blocking items noted.
- **`REQUEST_CHANGES`**: Zero `P0` findings, but one or more `P1` blocking items require revision and re-verification.
- **`REJECT`**: One or more `P0` short-circuit triggers fired; later rubric stages were intentionally skipped.

---

## 4. Reviewer Independence & Verification Discipline

To prevent confirmation bias and circular self-certification:

1. **Zero Shared Authoring Context**: Reviewers must evaluate the diff and rendered repository state independently without inheriting the author's drafting transcript or informal rationale.
2. **Cross-Model Blind Review for AI-Assisted Work**: When an AI system assists with drafting proofs, code, or technical documentation, adversarial review must be performed by an independent reviewer (and, when AI-assisted, a distinct model family with zero shared conversation history).
3. **Direct Execution Over Self-Reports**: Whenever a submission touches Lean 4 sources, schemas, or Python generators, the reviewer must independently run `lake build` (including `#print axioms` audits) and `uv run python scripts/reproduce.py` rather than trusting summary tables or author-reported logs.
4. **Evidence-Only Reporting**: Every finding must cite an exact file path, theorem or schema identifier, and observed command output or diff hunk. Unexecuted checks must be recorded as `not_run`, never as passed.

---

## 5. Standard Review Record Format

Reviewers should emit findings in a uniform structure so maintainers can audit short-circuit decisions and track remediation cleanly:

```markdown
Verdict: APPROVE | APPROVE_WITH_MINOR_FIXES | REQUEST_CHANGES | REJECT
Highest Stage Completed: Stage 1 | Stage 2 | Stage 3
Short-Circuited: yes (<Check ID>) | no
Commands Executed:
  - <exact command and exit status>
Findings:
  - [<Severity>][<Check ID>] <file:line or artifact> — <observed defect and required fix>
```

For roadmap context on how review gates govern future module promotions, see [roadmap/README.md](../../roadmap/README.md).
