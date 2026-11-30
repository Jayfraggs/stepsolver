# M05 — Template and MathJSON conformance, and the MathLive head spike

**Goal:** prove that every key template produces the MathJSON the engine expects, and report what MathLive actually emits.
**Depends on:** M02, M04.

## The spike (this is the app-side spike the engine's Part 30 pass 2 waits for)
- Script `tools/mathjson-spike`: insert every key template into a headless MathLive/compute-engine (Node/jsdom or the real
  WebView), capture LaTeX and MathJSON, and write `docs/mobile/mathlive-heads-report.json` and `.md`: per template, the heads
  actually emitted (including `Error`, `Delimiter`, `Matrix`, `Rational`, `Subscript`, `Degrees`-style forms).
- Hand the report to the engine team. Classify each mismatch with the engine's canonical MathJSON
  (`docs/mathjson-contract.md` when available): **semantic** differences go to the engine as issues; **pure reshaping** is
  fixed in `src/adapters/mathjsonAdapter.ts`.

## Adapter rules
Adapters reshape only (for example a `Matrix` wrapper -> list of lists); they never change mathematical meaning, never guess,
and have unit tests with before/after fixtures. Unknown heads are passed through unchanged for the engine to report.

## Conformance test
LaTeX rows from the engine's golden cases (copy `golden_cases.json` on every engine upgrade) -> editor -> adapter -> MathJSON
must equal the golden `mathjson_rows`. Until the engine provides them, use the Appendix B table in `reference/` as fixtures.
CI re-runs the spike when MathLive is upgraded.

## Acceptance
A head report exists for every template; all reshaping mismatches have adapter tests; semantic mismatches are filed with
the engine team.
