# Formal Methods & Solver-Backed Proof Reference

Apply heavy formal verification selectively where state-space explosion defeats example tests: concurrent/distributed protocols, state machines, lock/queue liveness, access-control matrices, financial ledgers, and low-level memory/arithmetic kernels.

## 1. Choose the right formal tool for the property

- **TLA+ / Quint**: concurrent state machines, distributed consensus/replication, job queues, lock/retry protocols, safety ("nothing bad happens") and liveness ("something good eventually happens" under fairness).
- **Alloy**: relational data models, RBAC/ABAC permission policies, referential integrity, and complex structural constraints.
- **SMT / Symbolic / Bounded Model Checking (Z3, Kani, CBMC, Lean/Coq)**: Rust/C memory safety, integer overflow/underflow, arithmetic conservation laws, parser/serializer equivalence, and algorithmic edge proofs.

## 2. Specify real safety & liveness properties

- State concrete, falsifiable invariants—never trivial tautologies (`len >= 0`).
- Separate **safety invariants** (no double-spend, no duplicate primary key, no lost committed write, no privilege escalation) from **liveness/progress properties** (every queued write eventually completes or fails cleanly without deadlock).
- Make environment fault models explicit: crashes, message reordering/duplication, partial writes, concurrent interleavings, and permission failures.

## 3. Mandatory non-vacuity (counterexample) check

A formal spec that passes on the first run often has an over-constrained precondition or unreachable state:
- Deliberately weaken one protocol guard or invariant defense in a temporary copy and run the model checker / solver.
- Confirm it **actually produces a concrete counterexample trace** violating the property. If no counterexample appears, fix the spec's preconditions or state bounds before trusting a green proof.

## 4. Bridge the Model-Code Gap

A proven abstract model does not prove the production implementation matches it:
- Map each formal action and state variable explicitly to its counterpart in production code (file + symbol).
- Lower the same safety invariants into executable property tests or debug/runtime assertions on the real code (see `property-fuzz.md`) so future code edits cannot drift silently from the proven model.
- Record all bounds and assumptions explicitly (finite state domains, loop unwind limits, solver timeouts, ignored OS/filesystem faults) and never report a bounded check as an unbounded proof.
