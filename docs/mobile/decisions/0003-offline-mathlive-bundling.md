# ADR 0003 — Offline MathLive & Compute Engine WebView Bundling

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

`00_CONTEXT_MOBILE.md` mandates that MathLive assets be bundled locally (zero CDN, zero network calls to render the editor), and that the system keyboard and MathLive's built-in virtual keyboard never appear for math input.

## Decision

- Bundle `mathlive@0.110.0` and `@cortex-js/compute-engine@0.58.0` via `esbuild` into a single local static asset directory (`clients/mobile/assets/editor/`) containing:
  - `editor.html` (inline or local bridge script)
  - `vendor.mjs` / `vendor.js` (bundled MathLive + Compute Engine)
  - `fonts/` (local KaTeX `.woff2` files copied from `mathlive/fonts`, with `MathfieldElement.fontsDirectory` pointed locally and `soundsDirectory = null`)
  - `THIRD_PARTY_NOTICES.txt` + `vendor.LEGAL.txt`
- On Android, package `assets/editor/` into Android APK assets (`android/app/src/main/assets/editor/`) and load via `file:///android_asset/editor/editor.html` (with `originWhitelist={['file://*', 'about:blank']}`, `allowFileAccess={true}`, `allowFileAccessFromFileURLs={true}` restricted strictly to bundled assets, and no remote navigation allowed).
- Lock MathLive with `mathVirtualKeyboardPolicy = "manual"`, `readOnly` disabled only for programmatic bridge commands, and `inputMode = "none"` / `virtualKeyboardMode = "off"` so neither Android IME nor MathLive's virtual keyboard opens.

## Consequences

- Editor startup requires zero network access and matches the exact MathLive/Compute Engine versions used on `web-runtime`.
- WebView stays single-instance and preloaded to satisfy the `<500 ms` warm open budget.
