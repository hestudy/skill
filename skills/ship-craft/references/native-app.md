# Native Desktop & Mobile Application Reference

Verify against the real compiled/packaged application whenever possible—dev-server builds hide path, bundling, signing, and lifecycle failures.

## 1. Packaged build & cold-start integrity

- **Test the real build artifact**: build and launch the packaged/release executable or app bundle (not only hot-reload dev mode).
- **Self-contained assets & paths**: verify icons, fonts, templates, migrations, and native helpers resolve via bundle-relative paths (zero hardcoded developer-machine absolute paths or missing runtime DLLs/frameworks).
- **Clean first launch**: start with a fresh app data/config directory to confirm initial onboarding, database/config initialization, and default settings succeed without errors.

## 2. Window, DPI & native interaction completeness

- **Scaling & window bounds**: verify layout at standard and HiDPI/fractional scaling (e.g., 100%, 150%, 200%) and at the minimum supported window size—no clipped buttons, overlapping toolbars, or unreachable dialogs.
- **Platform ergonomics**: verify standard OS shortcuts, tab/focus traversal, `Escape` dismissal on modals, native file pickers/dialogs, and scroll behavior across resizable panes.
- **Long text & state hygiene**: test long unbroken filenames/titles, empty states, loading indicators during blocking I/O (never freeze the UI thread), and clear error dialogs with recovery actions.

## 3. Lifecycle, persistence & clean teardown

- **Full quit & relaunch**: save user work, settings, and window state, fully terminate the application, relaunch it, and verify everything restores accurately.
- **Zero leaked processes or locks**: after closing windows and quitting the app, confirm no orphaned background workers, helper binaries, child daemons, or stale lock files remain running.
- **Safe local storage**: write state/config files atomically (temp file + rename) so sudden termination never leaves half-written corrupted JSON/SQLite/config files.

## 4. Hostile environment resilience

- Test paths containing spaces, non-ASCII/Unicode characters, deep nesting, missing parent directories, and read-only/permission-denied targets.
- Test offline startup / network loss and corrupted local config or cache files—the app must surface a clear recovery path instead of crashing silently on launch.

## 5. Honest GUI verification discipline

- Drive the real UI with available platform automation, window screenshots, WebView/Playwright hooks (Electron/Tauri), or simulator/emulator tools whenever present on the machine.
- When native GUI driving or physical device testing is unavailable in the current environment, maximize coverage through compiled integration/headless harnesses against the real core and **explicitly report every unverified native GUI or hardware behavior** in the final handoff.
