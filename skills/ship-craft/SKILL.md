---
name: ship-craft
description: End-to-end build, real execution, adversarial QA, and polish loop to bring web, native, or compiled projects to ship-ready completeness.
disable-model-invocation: true
---

# Ship Craft

Deliver software that survives real users, dirty inputs, restarts, and tight viewports—not a happy-path prototype that falls apart on first contact. Exercise the actual running artifact repeatedly, hunt down half-wired features and data-loss traps, and put it through a zero-context adversarial QA pass before calling it done.

## 1. Load the target reference(s)

Identify what kind of artifact you are shipping and read its reference file before planning or hardening. For hybrid projects (such as a Tauri/Electron app with a Rust/C++ core, or a web app backed by a native CLI), load every branch that applies.

- **Web apps & full-stack products** (browser UI + API/storage) → [`references/web-app.md`](references/web-app.md)
- **Native desktop & mobile apps** (Electron, Tauri, Qt, WinUI, SwiftUI, Flutter, Android/iOS) → [`references/native-app.md`](references/native-app.md)
- **CLI tools, compiled binaries, daemons, libraries & SDKs** (Rust, C/C++, Go, Zig, system tools) → [`references/cli-systems.md`](references/cli-systems.md)
- **Other software deliverables** → load the closest reference above and list 4–6 concrete failure modes specific to the target before building.

## 2. Inventory promises and failure surfaces

Before writing or polishing code, map the full contract so nothing stays half-baked:
- List every visible entry point, command, route, and core end-to-end user journey.
- Mark every persistence boundary (what must survive reload, process restart, or crash) and every destructive action (delete, overwrite, bulk import, reset).
- Name the 3–5 highest-risk edge cases where a happy-path build typically breaks (data corruption, malformed inputs, narrow/scaled UI, hostile paths, unclean teardown).

**Done when:** every promised feature, persistence boundary, and high-risk failure surface is explicitly accounted for.

## 3. Get a real end-to-end build running early

Stand up the real stack as early as possible—real server, real persistence, real compiled binary, not mocked handlers or static placeholders.
- Confirm clean startup and zero build/runtime errors before investing in polish.
- Establish repeatable verification commands or scripts that drive the real artifact from the outside.

**Done when:** the artifact builds and runs end-to-end on real code paths and you can exercise it programmatically.

## 4. Exercise for real and harden worst-first

Run **2–3 focused verification-and-fix passes** against the live running artifact—never assume code works from reading source or passing unit tests alone.

In every pass:
1. **Use it like a demanding user**: execute every primary journey end-to-end, reload/restart to prove persistence, inspect real UI captures across target viewports/DPIs, and feed hostile inputs against every boundary.
2. **Apply the loaded reference(s)**: check every item in `references/*.md` against observed behavior.
3. **Fix worst-first**: eliminate **P0** (crashes, data loss/corruption, silent wipes, security flaws) before **P1** (broken/stubbed features, stale state, bad validation, broken exit/HTTP contracts) before **P2** (layout/UI polish, ergonomics).
4. **Rebuild weak foundations**: if state management, layout structure, or persistence logic is brittle, refactor it cleanly rather than stacking workarounds.

**Done when:** every visible feature works end-to-end, all P0/P1 defects are resolved, and the active reference checklist passes live verification.

## 5. Run a zero-context adversarial QA pass

Once you believe the project is ship-ready, spawn a **fresh-context subagent** (with no implementation history) to attack the live artifact cold.

Give the QA subagent:
- The user's requirements, how to build/start the artifact, and the active `references/*.md` checklist (omit your implementation notes so it tests black-box).
- Strict instruction **not to edit source files**—only build/run the artifact on an isolated temp port or temp directory, try to break it with dirty inputs, restarts, destructive flows, and viewport/UI checks, clean up any processes it starts, and return an evidence-backed defect list ranked **P0 / P1 / P2** (no filler praise).

Execute **1 targeted final polish pass** resolving every valid P0/P1/P2 defect, re-run end-to-end verification and updated captures to confirm zero regressions, and only repeat QA if you performed a major architectural rewrite.

**Done when:** every valid QA finding is fixed and re-verified on the live artifact (or explicitly recorded as an intentional scope boundary).

## 6. Clean teardown and honest ship report

Before finishing:
- Stop every temporary server, emulator, or background process started during testing, and clean temporary test databases, scratch scripts, and debug captures so the repository/directory starts cleanly.
- Summarize concisely:
  - **Verified end-to-end**: the exact journeys, persistence checks, and build/test targets proven on the live artifact.
  - **Caught by adversarial QA**: the concrete P0/P1/P2 issues uncovered and fixed before handoff.
  - **Known limits & unverified surfaces**: real scope constraints and anything you could not directly exercise (e.g., physical mobile touch drag, real OS GUI rendering when headless, or multi-node concurrency). Never claim you verified a surface you could not actually observe.
