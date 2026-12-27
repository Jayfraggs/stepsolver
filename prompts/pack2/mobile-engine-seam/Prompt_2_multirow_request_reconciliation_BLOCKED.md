# Prompt 2 — Multi-row request/response reconciliation (BLOCKED until the engine has a multi-row entry point)

**Do not start this prompt until you have confirmed, against current `main` of the engine repo, that a public multi-row solve entry point exists** (built by `engine-new-features/Prompt_B_structural_extensions.md`). Check by running the pinned engine version's own test suite for it, or by calling the new entry point directly. If it doesn't exist yet, stop here and say so — do not invent a provisional shape for it again; that is exactly the mistake this pack exists to unwind.

Read `00_SHARED_CONTEXT.md` and the result of Prompt 1 (this depends on Prompt 1's generic-limits reader and real-schema adoption) before starting.

## 1. Learn the real shape, don't assume ADR 0007's provisional one is still right
ADR 0007's `{rows: MathJsonNode[], options?: {domain?, variable?, angle_mode?}}` request shape and `{origin, payload}` response envelope were a reasonable guess made before the engine feature existed. Now that it does:
1. Read whatever the engine's new multi-row entry point actually accepts and returns (its own tests/docstrings are the source of truth, not this document or ADR 0007). Note every difference from ADR 0007's guess: field names, how definition-rows vs. evaluation-rows vs. equation-rows are distinguished, how a per-row error is reported (row index? which field?), whether `angle_mode` made it in as a real option (it should have, per `engine-new-features/Prompt_A_numeric_literal_extensions.md`) and under what exact name.
2. Write a new ADR (e.g. `0008-multirow-request-reconciliation.md`) recording the **actual** shape and explicitly marking ADR 0007 as superseded for the `rows`-bearing parts (capabilities/single-expression preview/solve from ADR 0007 may still stand if Prompt 1 confirmed them — say which parts survive).

## 2. Build the real `request.schema.json` relationship
There still is no deployed HTTP proxy, so there is no server-exported `request.schema.json` to copy the way Prompt 1 copied `capabilities`/`solve`/`preview`/`error`. Two acceptable paths — pick whichever matches how the rest of this pack's engine-bridge tooling evolved, and justify your choice:
- (a) If the engine-new-features work also added a JSON-serializable request shape for its new entry point (check — it may have, as a natural consequence of building a multi-row API), export **that** as the schema and treat it as authoritative, same pattern as Prompt 1.
- (b) If the engine's new entry point is Python-only with no JSON request schema of its own (plausible — it's a library function, not a service), the request schema legitimately belongs to the (still-undeployed) proxy layer, not the engine. In that case, keep a schema in this repo, but mark it clearly as **owned by mobile until the proxy exists**, validated by the same live-engine bridge from Prompt 1 (construct a request, convert it to whatever the engine's new entry point needs, confirm it actually solves correctly end-to-end) rather than by comparison to a nonexistent server-side file.
Either way: no hand-written TypeScript types for the request/response at this boundary — generate from whichever schema you land on.

## 3. Update the mobile-side consumers
1. `mathjsonAdapter.ts` (or equivalent): confirm its row-building logic matches the real engine's row semantics discovered in section 1 (definition-row detection, evaluation-row placement, equation-row grouping) — this was built against ADR 0007's guess and needs re-validation against real behaviour via the Prompt-1 bridge, not just against the mock.
2. The row-count UI limit (the `max_rows`-shaped client constant from Prompt 1 section 1): if the engine's new entry point reports its own row-count ceiling (check), switch to reading it genuinely; if not, keep the documented client-only constant.
3. `calcClient.ts` request builder and response parser: update for the real shape from section 1; keep the tolerant-consumer behaviour (unknown fields ignored, unknown status renders like `unsolved`) exactly as already specified in ADR 0007 and preserved by the existing tests.
4. Extend `mockCalcServer.ts`'s fixtures to include multi-row cases, seeded from the live-engine bridge (Prompt 1) rather than hand-authored, so the mock can't silently diverge from the function-definition/sequence semantics the engine actually implements.
5. Re-run the end-to-end calculator flow test (`__tests__/e2eCalculatorFlow.test.tsx`) with at least one genuine multi-row scenario (a function definition followed by an evaluation) exercised through the full stack down to the live-engine bridge, not only the mock.

## 4. Generalization and probes
This prompt is reconciliation, not new mathematics — the engine side already did the generalization-matrix work in `Prompt_B_structural_extensions.md`. Your job here is to confirm the **boundary** is faithful: that every row-shape distinction the engine makes (definition vs. evaluation vs. equation vs. invalid) round-trips correctly through the mobile adapter and back, for a representative sample of the engine's own test cases (pull them via the bridge rather than re-deriving your own). Write at least 15 held-out multi-row scenarios of your own (not copied from the engine's test suite) that exercise the editor → adapter → bridge → engine → response → UI path end-to-end, and report the results.

## 5. Acceptance
- [ ] A new ADR records the real multi-row request/response shape and explicitly supersedes the relevant parts of ADR 0007.
- [ ] No hand-written types at this boundary; everything generated from whichever schema source was chosen in section 2, with the ownership/authority of that schema documented.
- [ ] `mathjsonAdapter.ts`/`calcClient.ts`/the mock are all updated and verified against the live-engine bridge, not only against each other.
- [ ] ≥ 15 held-out multi-row scenarios run end-to-end, results reported.
- [ ] `npm run check` green; all existing tests still pass, extended where relevant; the e2e test includes a genuine multi-row path exercised against the live bridge.
