# M07 — Show Solution, steps, persistence and history

**Goal:** step-by-step display, on-device persistence and history that work offline. **Depends on:** M06.

## Steps screen
- Render `steps`: title from a static `ruleCopy` map keyed by the step `rule` id (unknown id -> generic "Next step"),
  `explanation_parts` (text vs LaTeX), before/after expressions, notes (identities used) and constraint chips.
- Two modes: progressive reveal ("next step") and show-all; collapsible steps; virtualised list (64 steps).
- When the payload offers alternative methods, show a method picker that re-requests the explanation.
- If `explanation_completeness` is `partial` or `answer_only`, show a short notice instead of pretending the steps are complete.
- Copy/share the steps as text and LaTeX.

## Persistence and history
- Store problem rows, options, steps, `result_latex`, `origin`, `schema_version` and a timestamp in the app's persistence layer
  (SQLite recommended), with migrations. History list: search, delete, pin, open offline with no network.
- "Simple step explanations" come from the static `ruleCopy` (no LLM). A script lists every rule id seen in the golden cases and
  reports copy coverage; CI fails when a known rule id has no copy.

## Tests
Rendering with unknown rule ids/fields, large step lists, offline reopen of history, migration tests, copy-coverage check.

## Acceptance
A solved problem reopens from history offline with all steps; the steps screen meets the frame budget.
