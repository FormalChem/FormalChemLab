# AI-Assisted Research & Verification Policy

FormalChemLab enforces strict separation between **formal mathematical claims**, **numerical/uncertainty computation**, and **experimental evidence**:

1. **Immutable Statements & Explicit Assumptions**: Automated proof or code-repair loops may modify scripts or helper lemmas, but may **never** silently weaken declared `ModelAssumptions`, uncertainty intervals, or model-discrepancy bounds ($\delta$).
2. **Evidence vs. Proof**: Formal proof establishes logical implication ($M \implies Y$), never empirical truth of $M$. All experimental claims must cite real, verifiable primary measurements or clearly label synthetic/simulated data as simulated.
3. **Tamper-Proof Audit Trail**: Supervisory or orchestration agents may restart runs, but may **never** alter verification outputs, certificate checker verdicts, or experimental test logs.
4. **Zero Fabrication**: Missing experimental constants, error bars, or characterization parameters must be marked as unknown/unverified rather than estimated without explicit attribution.
