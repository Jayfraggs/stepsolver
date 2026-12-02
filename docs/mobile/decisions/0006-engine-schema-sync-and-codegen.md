# ADR 0006 — Engine JSON Schema Sync and TypeScript Codegen

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

`00_CONTEXT_MOBILE.md` mandates that types at the contract boundary be generated from the engine's JSON Schemas (no hand-written payload types, no `any`). Currently `docs/schemas/` on `main` exports `solve`, `preview`, `error`, `function_analysis`, `graph_scene`, `visual_scene`, and `practice` (`SCHEMA_VERSION = 1`), while `capabilities.schema.json` and `request.schema.json` (and `golden_cases.json` with `mathjson_rows`) from `app-integration` are not yet present on `main`.

## Decision

- **Sync mechanism:** Copy exported JSON Schemas from the pinned engine release (`docs/schemas/*.schema.json` plus future `app-integration` `schema/*.schema.json`) into `clients/mobile/contracts/schemas/` on deliberate engine upgrades, and generate strict TypeScript types (`clients/mobile/src/types/generated/`) via a deterministic script (`json-schema-to-typescript`).
- **Bootstrap before `app-integration` lands:** Use the existing `docs/schemas/{solve,preview,error}.schema.json` immediately, and pair them with checked-in provisional schema files for `capabilities.schema.json` (including Appendix A FeatureIds + `trig_reciprocal` per D1) and `request.schema.json` clearly marked provisional until replaced by the engine's exported files.
- **Drift enforcement:** CI runs a check verifying generated TS types match the checked-in schemas (`git diff --exit-code`), and verifies `FeatureId` parity against the key registry.

## Consequences

- Prevents silent type drift between Python engine dataclasses and TypeScript clients (`mobile-client` and `web-runtime`).
- Guarantees easy swap-in when `app-integration` exports official `capabilities.schema.json` and `request.schema.json`.
