# FormalChemLab Roadmap

FormalChemLab is developed sequentially — one foundational module at a time. Each module combines (a) a source-verified technical baseline and (b) a minimal, reproducible prototype grounded in real experimental or physical benchmark data before advancing to the next module.

## Module 0: Focused Baseline Landscape
- Audit existing work across formal methods for experimental chemistry, self-driving labs (SDLs), verified interval arithmetic / validated numerics (Lean 4, Coq, KeYmaera X, SymLean), and formal experimental protocol languages (e.g., XDL, Autoprotocol).
- Define minimal, clean interfaces with `FormalChem`, `FormalChemGen`, and `FormalControl`.

## Module 1: Measurement Uncertainty, Interval Arithmetic & Model Discrepancy ($\delta$)
- Formalize how real experimental error bars (rate constants, activation energies, temperature drift, concentration noise) and explicit model-discrepancy bounds enter verifiable statements to certify a physical **operating envelope**.
- Minimal prototype: literature-grounded kinetic, electrochemical, and exothermic reactor benchmarks demonstrating uncertainty quantification -> rational/interval certificate -> verifiable check.

## Module 2: Contrapositive Falsification & Discriminative Experimental Design (OED)
- Given competing chemical mechanisms $M_1, \dots, M_k$ with proven observable bounds $M_i \implies Y_i$, identify experimental conditions where $Y_i$ and $Y_j$ are mutually exclusive so minimal experiments falsify wrong hypotheses.
- Minimal prototype: competing catalytic/kinetic mechanism discrimination case study grounded in experimental data.

## Module 3: Physics Guardrails for Chemical Foundation Models
- Interface formal conservation laws, detailed balance, and thermodynamic cycle invariants as automated screening and guidance layers for chemical reaction foundation models and MLIPs.
- Minimal prototype: verification and filtering pipeline over predicted reaction pathways or kinetic parameters.

## Module 4: Protocol-as-Proof (Formal Chemical SOP Compiler)
- Represent experimental procedures with typed constraints for mass/stoichiometric balance, chemical incompatibility, temperature/pressure bounds, and equipment state machines.
- Minimal prototype: typed procedure checker with fault-injection negative cases.

## Module 5: Online Safety Filters & Residual Monitoring for Automated Labs
- Pair `FormalControl` safety certificates (ZOH-CBF / Lyapunov / LMI) with online sensor-residual monitors that detect when physical equipment drifts outside the certified model-discrepancy bound $\delta$.
- Minimal prototype: closed-loop safety filter connecting `FormalControl` and `FormalChem` process benchmarks.
