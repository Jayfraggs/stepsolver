# Mobile ↔ engine seam reconciliation pack

Target: `clients/mobile/` on the `mobile-client` branch. Closes the drift found between the mobile client's provisional contract and the real engine's `capabilities()`/schema exports.

Read `00_SHARED_CONTEXT.md` first — it documents exactly what was compared (real vs. provisional schema, real vs. assumed `FEATURE_IDS`, real vs. assumed `limits` field names) and how, plus the one thing that is a genuine missing engine feature (multi-row acceptance) rather than drift.

| File | Scope | Depends on |
|---|---|---|
| `Prompt_1_adopt_authoritative_contract.md` | Swap in the real `capabilities`/`solve`/`preview`/`error` schemas, fix the `max_rows`/limits mismatch, resolve the `graph` flag, build a live-engine CI test bridge | Nothing — can start now |
| `Prompt_2_multirow_request_reconciliation_BLOCKED.md` | Reconcile the `rows`/request contract once it exists | `engine-new-features/Prompt_B_structural_extensions.md` (the engine's multi-row entry point) — **check before starting** |

Run `npm run check` before and after each prompt. Prompt 1 is independent of the `engine-new-features` pack entirely (it reconciles contracts the engine already exports today); only Prompt 2 is blocked.
