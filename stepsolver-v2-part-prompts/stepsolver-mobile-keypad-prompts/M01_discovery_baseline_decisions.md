# M01 — Discovery, baseline and decisions (run first)

**Goal:** understand the existing app before building anything, and record the decisions the later parts depend on.
**Depends on:** nothing. **Read first:** `00_CONTEXT_MOBILE.md`.

## Do
1. Create the branch `calculator-keypad` in the app repo.
2. Map the current calculator code: panel/screen, any existing keypad, the MathLive WebView and its HTML/JS, the calc
   service client, state management, persistence layer, navigation, theming, i18n, test tooling. Write
   `docs/mobile/architecture-baseline.md` with a diagram (Mermaid) and file paths.
3. Record versions: React Native (new architecture on/off), Expo or bare, Hermes, `react-native-webview`, MathLive and
   compute-engine, gesture/animation libraries, persistence library, Node/TS/ESLint, test runners.
4. Run the existing lint/tests/build and record the baseline results and any failures.
5. Measure the baseline on at least one low/mid Android device (and the tablet): calculator open (cold/warm), key press ->
   editor update, preview latency (client side), memory with the WebView open. Keep cold and warm separate.
6. Decide and record as ADRs in `docs/mobile/decisions/`: phone support vs tablet-first (layouts for portrait/landscape),
   minimum OS versions, how MathLive is bundled offline, persistence for steps/history, test tooling (Jest + RN Testing
   Library; Maestro or Detox), how the app obtains the engine JSON Schemas (copy on upgrade vs generate), and the proxy
   endpoints used for preview/solve/capabilities (document them if undocumented).
7. List gaps between the current code and this pack (M02–M12) with size estimates and risks.

## Rules
Do not refactor or build features in this part. If the existing code already covers something (e.g. a keypad prototype),
record how later parts should extend it rather than replace it.

## Acceptance
`architecture-baseline.md`, the baseline measurements and the ADRs exist; the gap list names which parts can be shortened.
