# Mobile Accessibility & Locale Checklist (M09 — TalkBack & VoiceOver)

- **Branch:** `mobile-client`
- **Target Standard:** Android TalkBack 14+ & iOS VoiceOver WCAG 2.1 AA (`>= 4.5:1` contrast, `>= 48dp` targets, reduced motion, font scaling, locale/RTL safety)

## 1. TalkBack & VoiceOver Golden "Basic" Screen-Reader Flow

| # | Flow Step | Expected TalkBack / VoiceOver Behavior | Status |
|---|---|---|---|
| 1 | Navigate keypad tabs | `accessibilityRole="tablist"`, each tab announces `Basic keypad page` / localized page name & `selected` state | Automated Jest tests passing; manual device QA scheduled for `M10` |
| 2 | Switch keypad page | Calls `AccessibilityInfo.announceForAccessibility()` with localized page announcement | Automated `AccessibilityInfo` spy test passing |
| 3 | Enter `x^2 - 4 = 0` | Keys announce speech labels (`zero`, `two`, `exponent`, `minus`, `four`, `equals`), touch targets `>= 48dp` across phone/tablet/one-handed layouts | Automated tests passing across 3 viewports x 3 handedness modes |
| 4 | Press disabled stub | Announces `<key>: not available yet` (`accessibilityState={{ disabled: true }}`), stays inert, announces toast via `AccessibilityInfo` | Automated Jest test over entire `KEYPAD_REGISTRY` passing |
| 5 | Preview result readout | `PreviewResultCard` sets `accessibilityLiveRegion="polite"` and spoken `accessibilityLabel` (`Result x equals plus or minus 2`) | Automated Jest test passing |
| 6 | Read solution & steps | `SolutionStepsScreen` exposes spoken answer label (`steps-answer-latex`), expandable step headings (`accessibilityState={{ expanded }}`), and spoken transformation descriptions | Automated Jest test passing |
| 7 | Decimal locale (`fr` / `de` / `es`) | Displays `,` on `decimal` key glyph & result text, while tapping key ALWAYS emits `{ kind: "insertTemplate", latex: "." }` | Automated Jest test passing |
| 8 | RTL locale (`ar`) & one-handed mode | `KeypadSheet` & `KeypadPageGrid` enforce `direction: "ltr"`, WebView sets `dir="ltr"` on `#editor-rows`, and `handedness="left" | "right"` aligns tray cleanly | Automated Jest test passing |

## 2. Logged Accessibility Findings & Ownership

| ID | Finding | Resolution | Owner | Status |
|---|---|---|---|---|
| `M09-A11Y-01` | Font scaling could clip key labels if `maxFontSizeMultiplier` is unbounded on compact tabs | Bounded tab/glyph multipliers cleanly (`maxFontSizeMultiplier={1.2}`) with `>= 48dp` targets | Mobile client | Resolved |
| `M09-A11Y-02` | MathLive WebView speech requires fallback when offline or headless | Added deterministic `latexToSpokenText` wired into `PreviewResultCard` & `SolutionStepsScreen` | Mobile client | Resolved |
| `M09-A11Y-03` | Physical Android TalkBack & iOS VoiceOver device verification | Blocked on emulator/device absence in VM; queued in `M10` hardware QA sign-off | Mobile QA | Open (`M10`) |
