# CLI, Compiled Binary & Systems Reference

Verify the actual compiled release artifact as a black box—passing unit tests inside the source tree does not prove the shipped binary behaves cleanly in the wild.

## 1. Strict build, static & dynamic hygiene

- **Clean release build**: compile in release/production mode with strict warnings enabled (`-Wall -Wextra`, `cargo clippy --all-targets`, `go vet`, strict typechecking, etc.) and resolve warnings rather than silencing them carelessly.
- **Memory & concurrency sanitizers**: when supported by the toolchain and platform, run the test suite under sanitizers or race detectors (ASan/UBSan/TSan, `go test -race`, `miri`/valgrind) to catch UB, leaks, and data races early.
- **Artifact sanity**: confirm the built binary runs standalone without dev-only build artifacts or undocumented shared libraries.

## 2. Black-box adversarial input testing

Invoke the real compiled executable directly across hostile inputs:
- **Boundary & malformed inputs**: empty input/EOF, huge payloads/streams, binary garbage/null bytes, deeply nested structures, invalid UTF-8, and numeric edge cases (`0`, `-1`, overflow).
- **Filesystem & path hazards**: paths with spaces, quotes, leading dashes (`-file`), non-ASCII/Unicode names, symlinks, missing files, directories passed where files are expected, and read-only/permission-denied paths.
- **Flag & argument abuse**: unknown flags, missing required args, conflicting flag combinations, `--` end-of-options separator, and piped `stdin` vs file-path arguments.

## 3. CLI & service contracts

- **Exit codes**: return `0` on success and consistent non-zero exit codes on usage errors vs runtime failures—never print an error message and exit `0`.
- **`stdout` vs `stderr` separation**: keep `stdout` strictly for clean primary output (machine-readable/pipeable); send all logs, progress, warnings, and errors to `stderr`.
- **Self-documenting UX**: verify `--help` and `--version` match actual implemented flags and defaults, and error messages name the failing input/flag and how to fix it.

## 4. Signals, crash safety & clean teardown

- **Atomic persistence**: write output or state files via temp-file + flush/rename so crashes or interrupts never leave truncated or corrupted files.
- **Signal handling**: test `SIGINT` / `SIGTERM` on long-running commands or daemons—confirm graceful shutdown, lock/temp-file cleanup, and zero orphaned child processes or bound ports left behind.
- **Concurrency & idempotency**: test repeated or overlapping invocations against shared state to verify locking, deduplication, or clear conflict reporting.

## 5. Clean-environment reproducibility

- Execute the binary from an unrelated temporary working directory with a minimal environment (no implicit repo CWD, no dev-only env vars) to verify zero hidden path or environment assumptions.
