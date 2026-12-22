---
name: verify-craft
description: Invariant-driven testing, stateful property/fuzzing, formal verification, and mutation-falsification loop to build durable, non-rubber-stamp test suites.
disable-model-invocation: true
---

# Verify Craft

Build verification defenses that actually catch real bugs—never rubber-stamp suites that stay green when core logic breaks. Derive invariants independently of the implementation, layer fast black-box and stateful model checks before slow E2E runs, prove your suite catches injected faults via mutation falsification, and pass it through a zero-context red-team audit before finishing.

## 1. Load the verification reference(s)

Select every verification layer warranted by the project's risk profile and read its reference file before writing tests. Most applications benefit from combining functional E2E with stateful property testing; add formal methods only for high-risk concurrent, security, or algorithmic cores.

- **Functional, integration, API/CLI & browser E2E suites** → [`references/functional-e2e.md`](references/functional-e2e.md)
- **Stateful property-based testing, reference models & fuzzing** (lightweight formal verification) → [`references/property-fuzz.md`](references/property-fuzz.md)
- **Formal methods & solver-backed proofs** (TLA+/Quint, Alloy, Z3/SMT, Kani/CBMC) → [`references/formal-methods.md`](references/formal-methods.md)

## 2. Derive implementation-independent invariants first

Before mirroring code paths into test cases, write down the system's invariants from requirements and domain rules:
- Data and state invariants (primary-key uniqueness, monotonic IDs, field preservation on partial updates, conservation laws, round-trip serialization equivalence).
- Persistence and concurrency invariants (survival across process restarts, atomicity on failure, absence of lost updates under concurrent writes).
- Trust-boundary and UX invariants (hostile input rejection without state corruption, path/XSS boundaries, destructive-action confirmation, responsive layout bounds).

**Done when:** you have a concise list of invariants stated independently of how the current code happens to implement them (avoiding encoding existing bugs as expected behavior).

## 3. Build a fail-fast layered suite

Organize tests from fastest to slowest behind one repeatable entry command (exiting `0` on full pass, non-zero on any failure):
- **Fast inner layers first**: run black-box contract/integration and stateful model/property checks before launching browsers or heavy harnesses so backend regressions fail in under a second.
- **Test real boundaries**: execute the real server, storage layer, compiled binary, or browser—never mock away the core storage, routing, or concurrency mechanism under test.
- **Keep runs isolated and repeatable**: allocate ephemeral free ports, isolate or backup/restore persistent data directories, register signal-safe teardown, and avoid fixed `sleep` timers.

**Done when:** the entire suite runs from one command, passes cleanly on unmodified production code, and leaves zero stray processes or test artifacts.

## 4. Prove the suite bites via mutation falsification

Never assume a green suite catches real bugs. On an **isolated temporary copy** of the project (leaving the real working tree untouched):
- Deliberately inject **3–5 realistic faults** targeting your highest-risk invariants (such as breaking partial-update field preservation, dropping a concurrency lock, bypassing a validation/capacity guard, weakening a security boundary, or breaking a key UI constraint).
- Run your full verification suite against each mutant and confirm it **turns RED (non-zero exit)**.
- Any surviving mutant exposes a real blind spot—strengthen the test or property generator until every mutant is killed, then delete the temporary copies.

**Done when:** every realistic injected mutant is killed by the suite and all temporary copies are cleaned up.

## 5. Run a zero-context red-team test audit

Spawn a **fresh-context read-only subagent** (with no test-authoring history) to audit your test suite and specs cold.

Instruct the auditor to hunt specifically for:
- Rubber-stamp assertions, exception masking (e.g., treating `ECONNRESET` as a valid HTTP `413`), or tests that copy server responses into the expected model.
- Over-mocking that hides real persistence, concurrency, or wire-protocol failures.
- Flakiness risks (hardcoded ports, wall-clock assumptions, fixed sleeps, order coupling, incomplete Windows/POSIX teardown).
- High-risk invariants left uncovered.

Execute **1 targeted polish pass** resolving every valid audit finding.

**Done when:** every valid red-team finding is fixed and re-verified.

## 6. Prove determinism and deliver an honest verification matrix

Before finishing:
- Confirm production source files were not accidentally altered (when adding verification to existing code).
- Run the full test command **twice consecutively** and confirm both runs exit `0` with consistent timing and zero leftover processes or data pollution.
- Report concisely:
  - **Layered defenses added** and the single command to run them.
  - **Invariants proven & mutants killed** (including blind spots exposed during mutation falsification and red-team audit).
  - **Known boundaries & gaps**: browser/OS coverage limits, bounded model-checking scopes, and any Model-Code Gap assumptions not covered by automated checks.
