# ADR 0002 — Extend Existing Toolbar & Responsive Web Input Policy

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

The restored `web_assets/index.html` and `app.js` already contain `#expression-field` (`<math-field math-virtual-keyboard-policy="manual">`), `.math-toolbar` (20 buttons), `#math-keyboard-button`, and `#mobile-keyboard-proxy`. Replacing everything from scratch would discard working theme handling, MathLive rendering, and step display.

## Decision

- **Extend `.math-toolbar`** into the 4-page capability-gated keypad (`Page A Basic`, `Page B Functions`, `Page C Trig`, `Page D Calculus`) inside `#solve-form`, preserving the existing `pointerdown`/`click` insertion guards and MathLive template system.
- **Desktop vs. touch web input policy:**
  - On desktop browsers, users can use both the on-screen 4-page keypad and their physical hardware keyboard seamlessly.
  - On touch / coarse-pointer viewports (`(hover: none) and (pointer: coarse)`), the on-screen 4-page keypad acts as the primary input surface so the OS keyboard and MathLive's built-in virtual keyboard do not cover the viewport (retiring `#mobile-keyboard-proxy` once the full 4-page keypad covers digits, variables, and editing keys, or keeping it strictly opt-in).
- **Responsive targets:** Verify layouts across `375px` (mobile portrait), `768px` (tablet), `1024px`, and `1440px` (desktop), with `>=44x44px` (`>=48px` preferred on touch) targets and zero horizontal page overflow.

## Consequences

- Avoids regression in existing MathLive editing, cancellation rendering, and step display while unifying the keypad experience across Web and Android.
