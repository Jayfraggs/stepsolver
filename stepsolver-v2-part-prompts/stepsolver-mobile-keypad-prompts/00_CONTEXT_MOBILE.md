# Shared context — mobile keypad and calculator client (paste with every part)

## Product and architecture (from the engine work list in `reference/`)
- The app is a React Native study workspace (tablet today; this pack also targets phones). The calculator panel is rebuilt
  Photomath-style: a **MathLive editor in a WebView** produces **MathJSON**, one expression per editor row; a **native keypad**
  drives it; a **live preview** appears while typing; **Show Solution** displays the steps.
- A FastAPI calc-service imports the StepSolver engine as a library behind warm worker processes; a Fastify proxy sits in
  front. **The app never talks to the engine directly.** The engine infers the operation from the problem.
- Engine steps are persisted on-device, so repeat views, history and simple step explanations never need an LLM.
- If the engine returns `status: "unsolved"`, the proxy may ask a cloud LLM and verify the answer with the engine. Only
  `unsolved` triggers this; invalid input, limits and timeouts never do. The app wraps the engine payload untouched in its own
  envelope and uses `origin` ("engine" | "llm") because the payload already owns `source`.

## Consumer rules (non-negotiable)
- Ignore unknown payload fields. Unknown step `rule` ids render as a generic step. An unknown `status` is displayed like
  `unsolved`, without escalation.
- **A key is enabled iff `capabilities().features[<FeatureId>] === true`**; `null` means always enabled. False = greyed, inert
  stub. Never branch on engine version, only on `features` and `schema_version`. A missing flag means false.
- Types at the contract boundary are **generated from the engine's JSON Schemas** (no hand-written payload types, no `any`).
- No hard-coded "this key is supported" lists.

## Hard constraints
- Keypad is **mobile only** and touch-first. The system keyboard and MathLive's own virtual keyboard must never appear for math
  input. MathLive assets are bundled locally (no CDN, no network to render the editor).
- No OCR, handwriting, camera or free-form NLP. No Photomath assets or look-alike artwork.
- Accessibility is part of "done" (Part M09 rules apply to every part).

## Quality and performance budgets (measure on a real low/mid Android device; cold and warm separately)
Key press visual feedback <50 ms; keypad page switch <100 ms; key press -> editor updated <100 ms; preview request sent ≤250 ms
after the last keystroke (trailing debounce); calculator panel warm open <500 ms; 60 fps while typing and scrolling steps; no
leaked listeners/WebView instances. Record numbers in every report.

## Working agreement
1. Read the app repo and the part prompt first; write a short plan; keep PRs small.
2. TypeScript strict, ESLint clean, tests for new logic, no new dependency without a one-line justification in the PR.
3. If something is ambiguous or the engine contract is not available yet, pick the conservative behaviour, record it in
   `docs/mobile/decisions/NNNN-title.md`, and continue (use mocks/fixtures from M05/M06).
4. Do not claim a check you did not run.
5. Finish with `docs/mobile/reports/mNN.md`.
