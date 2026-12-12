# FormalChemLab

**FormalChemLab** is an open research and prototyping repository bridging **formal chemical and control theory** ([FormalChem](https://github.com/FormalChem/FormalChem), [FormalChemGen](https://github.com/FormalChem/FormalChemGen), [FormalControl](https://github.com/FormalControl/FormalControl)) with **real-world experimental chemistry**.

## Core Principle

Formal proof establishes logical implication ($M \implies Y$), never empirical truth of $M$. Connecting formal verification to wet-lab and process chemistry therefore relies on turning formal guarantees into:

1. **Interval & Model-Discrepancy Certificates** — propagating real experimental error bars and explicit model-discrepancy bounds ($\delta$) into verifiable operating envelopes.
2. **Contrapositive Falsification & Optimal Experimental Design (OED)** — using proven observable inequalities ($M_i \implies Y_i$) to design minimally costly experiments that falsify incorrect mechanisms ($\neg Y_i \implies \neg M_i$).
3. **Physics Guardrails for Chemical Foundation Models** — screening neural potentials and reaction foundation models against conservation laws, detailed balance, and thermodynamic consistency.
4. **Protocol-as-Proof (Formal Experimental SOP Compiler)** — statically checking stoichiometry, chemical incompatibility, and equipment limits before execution.
5. **Online Safety Filters for Automated Laboratories** — coupling verified control barrier certificates with runtime sensor-residual monitors.

## Progressive Roadmap

See [ROADMAP.md](./ROADMAP.md) for the sequential module plan (`Module 0` through `Module 5`), building one verified foundation and reproducible prototype at a time.

## License

Licensed under the [Apache License 2.0](./LICENSE).
