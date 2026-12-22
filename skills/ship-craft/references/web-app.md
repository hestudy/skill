# Web & Full-Stack Application Reference

Verify every item below against the live running server and a real browser—never trust unit tests or source review alone.

## 1. Functional completeness & persistence

- **Zero dead controls**: click every visible button, tab, menu, filter, sort, link, and form; eliminate stubs, `TODO` panels, and hardcoded mock lists.
- **True round-trip persistence**: perform create, edit, status change, comment/sub-item add, and delete—then **reload the browser AND restart the backend process** to confirm state survives intact.
- **Live state synchronization**: verify summary counters, badges, filters, and alternate views (e.g., board vs list) update immediately after every mutation with zero stale caches.

## 2. Data integrity & adversarial edge cases

- **Atomic writes & concurrency**: guard file/DB writes against partial corruption (serialized write queue + temp-file atomic rename or real DB transactions).
- **Merge / import / bulk-action safety**:
  - Reject malformed syntax and schema violations cleanly (HTTP `400`) without touching live data.
  - When merging records without IDs, assign fresh non-colliding IDs from current storage state (never silently overwrite existing items or create duplicate IDs).
  - When merging partial updates to an existing ID, preserve omitted optional fields (comments, tags, descriptions) instead of wiping them with defaults.
  - Guard payload size limits cleanly (return structured HTTP `413` JSON and localize network errors rather than aborting sockets into raw `Failed to fetch`).
- **Destructive-action confirmation**: require explicit confirmation before permanent deletes or destructive bulk actions (such as replacing a non-empty dataset with `[]`).
- **Input & submit resilience**: reject blank/whitespace-only required fields, prevent duplicate records on rapid double-clicks, sanitize/escape rendered text against XSS, and verify `Escape` and backdrop clicks close modals/drawers cleanly without leaving stuck state.

## 3. UI, responsive architecture & micro-UX

- **Multi-viewport 2× DPR inspection**: capture and inspect desktop (`1440×900`), compact laptop (`1280×720`), and mobile (`390×844`) views with zero unintended horizontal overflow (`scrollWidth <= clientWidth`).
- **Real mobile first-screen hierarchy**: on narrow screens (`390px`), compact secondary chrome (e.g., 2×2 stat grids, section jump pills) so primary work items remain visible above the fold instead of burying content under stacked banners.
- **Long-content & scroll hygiene**: test `120+`-character unbroken strings in titles, cards, table cells, and edit drawers—use wrapping controls (e.g., auto-sizing `<textarea>`) so editable titles never clip horizontally; reset drawer/panel scroll position when switching items or views.
- **Clear mental models & non-blocking feedback**:
  - Keep save semantics unmistakable (never show a green "Saved" badge while manual text edits remain unsaved or invalid).
  - Position toasts/notifications so they never cover primary action buttons (such as drawer submit buttons), headers, or KPI titles.
  - Convey urgent states (overdue dates, errors) with explicit text labels in addition to color.
- **Distinct empty states**: differentiate an empty database (offer primary create CTA plus sample/import recovery) from zero-match search/filter results (offer one-click filter reset).

## 4. Runtime & network health

- Confirm **0 `console.error`**, **0 uncaught `pageerror`**, and **0 unexpected 4xx/5xx responses** (including `/favicon.ico`) across all normal user flows.
- Verify offline / zero-external-CDN constraints when specified so assets load locally without external network failures.
