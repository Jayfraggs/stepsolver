# M03 — Native keypad UI (mobile only)

**Goal:** a fast, accessible, touch-first keypad built from the registry.
**Depends on:** M02.

## Layout
- Pages A Basic, B Functions, C Trig, D Calculus (see `keypad_layout_proposal.md`) with a page switcher and swipe between
  pages; remember the last page per session.
- Responsive grids: phone portrait (keypad about 40–45% of height), phone landscape (compact, editor stays visible), tablet
  (wider keys, optional two-column pages). Respect safe areas, notches, split-screen and rotation without losing editor state.
- Touch targets ≥48 dp; consistent spacing; keys sized from layout units, not font size.

## Interaction
- Press feedback <50 ms (pressed state), optional haptics (setting), long-press alternates in a popover (e.g. `x²` -> x³/xⁿ,
  `√` -> ∛/nth root, `π` -> π/2, π/3), hold-to-repeat with acceleration for backspace and arrows, multi-touch safe (fast typing
  must not drop or reorder keys).
- The keypad **must not take focus from the editor** and must never raise the system keyboard.
- Show/hide with a smooth animation (Reanimated, UI thread); reduced-motion respected.
- Stub keys per M02; dark and light themes.

## Rendering math labels
No WebView per key. Use pre-rendered vector glyphs or a bundled math font; labels crisp at all densities; memoise keys so a page
switch does not re-render the whole keypad.

## Tests
Component tests per page; layout tests at phone/tablet sizes and both orientations; hold-repeat timing tests; an e2e flow that
types an expression with fast taps and checks the editor content; visual snapshots (light/dark).

## Acceptance
All four pages render from the registry, meet the budgets in the context, and pass the accessibility checks from M09.
