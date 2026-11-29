# M09 — Accessibility and locale (applies to every part)

**Goal:** usable with TalkBack/VoiceOver, large text and different locales. **Depends on:** M03–M07.

- Every key has a speech-friendly label ("square root", "fraction", "integral") and a state announced for disabled stubs
  ("not available yet"). Correct roles, focus order and grouping; pages announced on change.
- Math results and steps expose a spoken form (use MathLive's speech support from the WebView, or a documented fallback).
- Respect font scaling without breaking the grid (touch targets in dp), contrast ≥4.5:1, reduced motion, haptics toggle,
  optional one-handed/left-handed layout.
- Locale: key labels and UI copy localised; display numbers with the locale's decimal separator but always **insert `.`** into the
  editor and send engine-standard numbers; math stays left-to-right even in RTL UIs.
- Manual checklist (TalkBack and VoiceOver) and automated checks in CI where possible.

## Acceptance
A user can enter, solve and read steps for the golden "basic" cases using only a screen reader; accessibility findings are logged
with owners.
