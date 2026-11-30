# M02 — Key registry and capability gating

**Goal:** a data-driven keypad definition where every key is enabled only by the engine's capability flags.
**Depends on:** M01. **Reference:** `keypad_layout_proposal.md`, work list §1 and Appendix A.

## Key registry (TypeScript, single source of truth)
`KeyDef`: `id`, `label` (LaTeX or text, plus a pre-rendered glyph reference), `a11yLabel` and `a11yHint`, `featureId: FeatureId |
null`, `action` (`insertTemplate{latex}` | `command{name}` | `navigatePage` | `composite`), `page`, `group`, `longPress?: KeyDef[]`,
`repeatOnHold?`, `span?`. Registry validated at startup in dev (duplicate ids, missing a11y labels, unknown FeatureIds).

## `FeatureId` and capabilities
- `FeatureId` is generated from the engine's `capabilities.schema.json`; until it exists, check in the Appendix A list and
  regenerate later (the drift test in M10 keeps both honest). Include `trig_reciprocal` (D1).
- `useCapabilities()`: fetch via the proxy at app start and on reconnect; cache the last good response in storage keyed by
  `schema_version`; states `loading | ready | failed`. Enabled-rule: `null` always; flag true enabled; false or missing disabled.
  While `loading`/`failed` without cache: only `null` keys are enabled (conservative).
- Never branch on engine version. Ignore unknown FeatureIds in the response. If `schema_version` is higher than the app knows,
  keep working and log it.
- Soft limits from `capabilities().limits` (e.g. `max_rows`, expression length) are exposed to the editor/bridge, never used as
  the authority (the server remains authoritative).
- Stub behaviour: visible, greyed, inert, announced as "not available yet"; tapping shows a brief non-blocking hint.
- Dev menu: override flags locally to test every state (dev builds only).

## Tests
Registry validation; gating matrix (flag true/false/missing x loading/ready/failed); cache fallback; unknown flags ignored;
stub press does nothing to the editor.

## Acceptance
The keypad can be rendered from the registry alone; changing a flag changes key state without code changes.
