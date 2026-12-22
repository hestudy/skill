# Stateful Property-Based Testing & Fuzzing Reference

Use stateful property testing and fuzzing as high-ROI lightweight formal verification directly against the real implementation.

## 1. Independent abstract reference model

- Build a clean, minimal **Reference Model** (in-memory map/state machine) derived from the *specification*, completely independent of production internals.
- Never synchronize the reference model by blindly copying the server's returned payload—compute expected state transitions independently and assert that live system outputs match the model (comparing by semantic identity/key sets rather than brittle internal array order unless ordering is part of the contract).

## 2. Deterministic replay & counterexample diagnostics

- Drive random generation with a deterministic PRNG (`fast-check`, `Hypothesis`, `proptest`, `go test -fuzz`, or a seeded pure PRNG like Mulberry32) controlled by an environment variable (e.g., `SEED=...`).
- On any failure, print the exact `SEED`, the one-line replay command, the minimal/recent sequence of operations leading to the violation, and the exact diff between model state and actual state.

## 3. High-leverage operations & invariants to mix

Generate multi-step sequences (e.g., 3+ rounds × 40+ steps) mixing valid mutations, edge cases, hostile inputs, and restarts in the same run:
- **Mixed state transitions**: create, partial update (`PATCH`), full replace (`PUT`), sub-item add, delete (biased toward highest-ID items to stress sequence monotonicity), bulk `merge` (combining no-ID new items, partial updates to existing IDs, explicit field clears, and colliding explicit IDs in the same batch), bulk `replace` (including empty arrays), and seed/reset.
- **Interleaved faults & restarts**: inject malformed/invalid operations mid-sequence and assert zero state drift; perform real process restarts mid-sequence and assert exact state preservation.
- **Universal invariants checked after every step**:
  - Primary-key uniqueness across all records and nested sub-records;
  - Sequence/ID generator monotonicity (never reusing deleted IDs or locking up);
  - Round-trip equivalence (`export -> replace-import` preserves exact semantic state);
  - Omitted optional fields strictly preserved on partial `merge`/`PATCH`;
  - Timestamp validity/monotonicity and exact agreement of derived aggregates/stats with raw records.

## 4. Input fuzzing for parsers & boundaries

- Fuzz parsers, validators, decoders, and file/path handlers with empty inputs, truncated buffers, random UTF-8/binary garbage, extreme lengths, deeply nested structures, and special path segments (`.`, `..`, `%00`, backslashes).
- Assert two properties on every fuzz input: **no unhandled crash/500/hang**, and **no corruption of persisted state**.
