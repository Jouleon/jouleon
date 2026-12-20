# Prepared milestones (on hold)

These three milestones are prepared but **not started**. Each one starts only when Lukas
explicitly triggers it (decision 2026-12-01). The sections record what already exists, what
has to be done and how the work is measured, so that a later thread can start without
questions. Each milestone has a GitHub issue with the same checklist.

| Milestone | Issue | Prerequisite from Lukas |
|---|---|---|
| v2.5.0 – Web demo (optional) | #208 | ✅ implemented 2026-12-07 (started by Lukas), see `docs/web-demo.md`; open for Lukas: enable GitHub Pages |
| Windows signing and Microsoft Store | #209 | Partner Center account; decision store signing or own certificate |
| v4.0.0 – Apple apps (macOS + iOS) | #210 | Apple Developer Program (99 USD/year), a Mac for testing |

---

## v2.5.0 – Web demo (optional)

> **Implemented on 2026-12-07** (Lukas started the milestone). Status, structure, build and
> test: [`docs/web-demo.md`](https://github.com/jouleon/jouleon-app/blob/main/docs/web-demo.md). The section stays as the task description; the
> checks below are met. Hosting: GitHub Pages (branch `gh-pages` from the release run); Lukas
> enables Pages once in the repository settings.

**Goal.** A demo in the browser, without installation: mode 1 (loss balance of a buck, half
bridge or B6 project) with results and sweep, everything calculated locally in the browser.

**Starting point.**
- `jouleon-core` and `jouleon-library` build for `wasm32-unknown-unknown` (CI job "WASM build
  check" verifies this on every PR).
- `flutter_rust_bridge` 2.13 already generates `frb_generated.web.dart`; `jouleon-ffi` itself
  is not yet built for WASM (it pulls in `jouleon-io`, `jouleon-fem2d`, `jouleon-ai` and the
  local AI with llama.cpp).
- The app has file dialogs, background service and local AI through platform code; they are
  missing on the web.

**Work packages.**
1. `jouleon-ffi` with feature switch `web`: without llama.cpp, without threads/file system;
   `cargo check --target wasm32-unknown-unknown -p jouleon-ffi --no-default-features
   --features web` in CI.
2. Flutter web build (`flutter build web --wasm`), entry point only with project page (mode 1),
   results, sweep and PDF report (download instead of save dialog). Schematic, 2D field,
   assistant and file open hidden or marked "desktop app only".
3. Load/save project by browser download/upload (`.jouleon`).
4. Publication as a static page (GitHub Pages) from the release run; no server, no data leaves
   the browser.
5. Note in `docs/user/README.md` and on the page: demo, calculation core identical to the app.

**Acceptance criteria.**
- [x] The demo loads in current Chrome, Firefox and Edge (desktop) and calculates the example
      project `examples/projects/buck.jouleon` with the same numbers as the desktop app (same
      loss balance to 4 significant digits, automatic test).
- [x] Sweep over f_sw with 20 points runs without freezing the page (< 5 s on a mid-range
      laptop).
- [x] PDF report is created as a download.
- [x] No network access after loading (checked with the developer tools).
- [x] CI builds the web version on every PR (Linux), the release run publishes it.

---

## Windows signing and Microsoft Store

**Goal.** Windows packages without SmartScreen warning and the app in the Microsoft Store.

**Starting point.**
- `release.yml` can already sign: Azure Artifact Signing (preferred) or a PFX certificate;
  without secrets the packages stay unsigned (current state, decision 2026-11-30). Setup in
  [`docs/releasing.md`](../releasing.md).
- MSI and ZIP are built; an MSIX package is missing.
- Store texts exist only for Android (`docs/store/android/`).

**Work packages.**
1. Decision (Lukas): Store signing (the Store signs MSIX itself, free for individual
   developers) or own certificate/Azure Artifact Signing for MSI/ZIP outside the Store.
   Recommendation: Store signing for the MSIX, MSI/ZIP stay unsigned until then.
2. MSIX package in the release run (`msix` package for Flutter or `makeappx`), identity from
   the Partner Center (publisher, package family name) as repository variables.
3. Store texts `docs/store/windows/` (de, en), privacy URL (`docs/privacy.md` published), age
   rating, screenshots.
4. Local AI in the Store package: models as a download on first start (like Android), not in
   the package.
5. Documentation: installation through the Store in `docs/user/README.md`, release process in
   `docs/releasing.md`.

**Acceptance criteria.**
- [ ] The release run creates an MSIX that passes the `Windows App Certification Kit` without
      errors.
- [ ] The app is published in the Microsoft Store and starts after installation from the Store
      without SmartScreen warning.
- [ ] Project files open by double-click (file association `.jouleon` in the MSIX).
- [ ] The local AI downloads its model in the Store version and answers offline.
- [ ] If an own certificate is chosen: MSI and all `.exe`/`.dll` are signed, `signtool verify
      /pa` green in the release run.

---

## v4.0.0 – Apple apps (macOS + iOS)

**Goal.** Jouleon on macOS (DMG, signed and notarized) and iOS (App Store), at the very end
after the finished desktop app.

**Starting point.**
- The sources `app/macos`, `app/ios` and the podspecs are in the repository; the macOS and iOS
  jobs in `ci.yml` and `release.yml` are switched off (comment at the top of both files).
  `scripts/package/package.sh` still knows `macos`.
- Open technical points from earlier runs: llama.cpp on Apple (Metal, OpenSSL in cpp-httplib),
  XCFramework for iOS.
- The touch operation (schematic, plots) and the mobile layout from v1.1/v2.2 are the basis
  for iOS.

**Work packages.**
1. Switch the macOS and iOS jobs in CI back on (only `main` and label `ci:full`, because of CI
   costs), `cargo check --target aarch64-apple-ios -p jouleon-core` back in PR CI.
2. macOS: universal2 build, signing with Developer ID, notarization, DMG in the release run;
   describe the `APPLE_*` secrets in `docs/releasing.md`.
3. iOS: XCFramework of the Rust core, file access through the document picker, background
   calculation within the iOS limits, local AI (models as a download, check size).
4. TestFlight distribution, App Store texts `docs/store/ios/`, privacy details.
5. Python wheel universal2 back in the release.

**Acceptance criteria.**
- [ ] The release run creates a signed, notarized DMG; it starts on macOS 14+ without a
      Gatekeeper warning.
- [ ] All Flutter and Rust tests run green on macOS (CI with `ci:full`).
- [ ] The iOS app runs in TestFlight on an iPhone: open project, calculate, result and report;
      edit schematic by touch.
- [ ] App Store review passed.
