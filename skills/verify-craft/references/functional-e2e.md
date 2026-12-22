# Functional, Integration & E2E Reference

Verify real behavior across true system boundaries rather than testing mocked abstractions.

## 1. Real boundary execution (no core mocking)

- Spawn the actual server, CLI binary, or app process against real local storage/databases and send real HTTP/IPC/CLI requests.
- Verify the exact wire contract: HTTP status codes, JSON shapes, exit codes, `stdout`/`stderr` separation, and headers—never accept swallowed errors or transport resets (`ECONNRESET`/`EPIPE`) as equivalent to a structured `4xx` response (such as `413 Payload Too Large`).

## 2. Persistence, restart & concurrency checks

- **Real restart durability**: perform create, partial update (`PATCH`/`PUT`), sub-record creation, delete, and import—then **terminate and restart the server process** and assert every record, sequence counter (`nextSeq` never regressing after deleting the highest ID), and derived stat matches.
- **True concurrency races**: fire overlapping requests against the *same* record (e.g., parallel multi-field `PATCH`es, simultaneous double `DELETE` asserting strictly one `200` and one `404`, mixed `POST` + `merge` + `GET`) and assert zero lost updates, zero duplicate IDs, and zero leftover `.tmp` files.
- **Exact capacity & boundary values**: test `max` (pass) and `max + 1` (reject cleanly) on string lengths, collection counts, payload size limits (`>2MB`), leap-year/invalid calendar dates, and global capacity caps (`MAX_ISSUES`).

## 3. Security & hostile input assertions

- Send raw un-normalized sockets/requests when testing path traversal (standard `fetch`/URL parsers normalize `..` before sending and hide real server vulnerabilities).
- Verify invalid syntax, illegal enum/mode values, and schema failures are rejected atomically with **zero mutation** to existing persisted state.
- Verify XSS payloads across every rendered field are safely escaped in live DOM views, not merely checked via regex on source code.

## 4. Live browser E2E & layout invariants

- Exercise real user interactions (keyboard shortcuts, drag-and-drop, modals, discard/cancel flows, Escape key, server-`500` optimistic rollback, destructive-action double-confirmation gates).
- Test both desktop (`1280×800` / `1440×900`) and mobile (`390×844`) viewports: assert `scrollWidth <= clientWidth` under real content AND under `150+`-character unbroken strings, verify editable titles wrap without horizontal clipping, and assert **0 `console.error`** and **0 `pageerror`** across all normal flows.

## 5. Isolation & anti-flakiness discipline

- Bind ephemeral free ports (`127.0.0.1:0` or probe-allocated) and isolate/restore persistent data directories with `SIGINT`/`SIGTERM` signal cleanup (including child-process exit waits and Windows file-unlock retries).
- Wait on observable readiness (health checks, DOM selectors, network responses) rather than arbitrary fixed `sleep()` calls.
