# Mobile Client Architecture Baseline (M01)

> **Branch:** `mobile-client` (branched from engine-only `main` at `fade3ad`)
> **Status:** Greenfield React Native client under `clients/mobile/`; StepSolver v0.1.0 (`SCHEMA_VERSION = 1`) engine exists on `main`.
> **Rule:** M01 is discovery, baseline measurement, and decisions only — no app refactoring or feature implementation here.

## 1. Current Repository & Workspace Map

This repository currently hosts the pure-Python StepSolver V2 engine (`src/stepsolver/`) and engine prompt/documentation artifacts. No React Native application code (`clients/mobile/`), proxy service (`Fastify`), or `calc-service` (`FastAPI`) exists in this repository or on connected GitHub repositories yet.

### Existing Engine & Contract Files (Present on `mobile-client` from `main`)

| Area | Existing Paths | Notes |
|---|---|---|
| Core Solver & Public API | `src/stepsolver/__init__.py`, `src/stepsolver/api.py`, `src/stepsolver/solver.py` | Exposes `solve()`, `preview()`, `explain()`, `analyze_function()`, `graph()`, `convert()`, `clear_caches()`, `SCHEMA_VERSION = 1`. |
| MathJSON Input Adapter | `src/stepsolver/mathjson.py` | Implements `query_from_mathjson(value)` for single-expression MathJSON; lacks `problem_from_rows(rows)` and `function_def` row scoping. |
| Payloads & Schemas | `src/stepsolver/presentation.py`, `src/stepsolver/schemas.py`, `docs/schemas/*.schema.json` | Defines `SolvePayload`, `PreviewPayload`, `ErrorPayload`, `GraphScene`, `VisualScene`, `FunctionAnalysis`, `PracticeProblem`. Missing `capabilities.schema.json` and `request.schema.json`. |
| Isolated Runner | `src/stepsolver/isolated.py`, `src/stepsolver/isolated_runner.py` | `DEFAULT_ISOLATED_LIMITS` (4096 B request, 2048 chars, 256 AST nodes, depth 32, 64 symbols, 8×8 matrix, 64 steps). ASCII-only request validation today. |
| Mobile Prompt Pack | `stepsolver-v2-part-prompts/stepsolver-mobile-keypad-prompts/` | `00_CONTEXT_MOBILE.md`, `keypad_layout_proposal.md`, `M01`–`M12`, `reference/stepsolver_engine_work_list.md`. |
| Web Baseline (Sibling Branch) | `web-runtime` branch (separate from `mobile-client` and `main`) | Pre-split V1 web app (`frontend/`, `web.py`, `web_assets/`) lives on `web-runtime`, never merged into `main`. |

### Missing Target Layers (Greenfield in `clients/mobile/` and Service Tier)

- **Calculator panel / screen:** Not yet created (`clients/mobile/src/screens/CalculatorScreen.tsx` planned).
- **Native touch keypad:** Not yet created (`clients/mobile/src/keypad/` planned in M02–M03).
- **MathLive WebView & local HTML/JS bridge:** Not yet created (`clients/mobile/assets/editor/` + `clients/mobile/src/bridge/` planned in M04). Note: pre-split web history (`3938dcd~1:frontend/package.json`) pins `mathlive@0.110.0` and `@cortex-js/compute-engine@0.58.0`.
- **Calc service client & MSW mock:** Not yet created (`clients/mobile/src/api/` planned in M06).
- **State management & persistence:** Not yet created (SQLite history/steps store + capability cache planned in M02/M07).
- **Navigation, theming, i18n, test tooling:** Not yet created (planned across M01–M10).

## 2. Target vs. Current Architecture

```mermaid
flowchart LR
    subgraph Mobile["clients/mobile (React Native - Greenfield)"]
        Keypad["Native Touch Keypad\n(M02 Registry + M03 UI)"]
        Bridge["Versioned WebView Bridge\n(M04 Protocol v1)"]
        WebView["Local MathLive WebView\n(MathLive 0.110 + Compute Engine 0.58\nNo CDN, No Virtual Keyboard)"]
        Adapter["MathJSON Reshaping Adapter\n(M05)"]
        PreviewFlow["Live Preview & Solve State Machine\n(M06: 250ms debounce + AbortController)"]
        StepsUI["Steps & History UI\n(M07: ruleCopy + SQLite offline store)"]
        Keypad --> Bridge --> WebView
        WebView -->|"rows: latex + mathjson"| Adapter --> PreviewFlow --> StepsUI
    end

    subgraph Services["Service Boundary (External / Mocked until available)"]
        Proxy["Fastify Proxy\n(optional LLM fallback on status='unsolved')"]
        CalcSvc["FastAPI calc-service\n(warm Python worker pool)"]
        Proxy <--> CalcSvc
    end

    subgraph Engine["StepSolver Engine (Exists today on main)"]
        API["stepsolver.api\n(solve / preview / mathjson)"]
        Schemas["docs/schemas/*.schema.json\n(solve / preview / error)"]
        Gaps["Pending app-integration:\ncapabilities(), problem_from_rows(),\ndocs/mathjson-contract.md"]
    end

    PreviewFlow <-->|"HTTP JSON (mocked in M06)"| Proxy
    CalcSvc --> API
    Schemas -.->|"codegen TS types"| PreviewFlow
```

## 3. Environment & Toolchain Versions

### Verified on VM (Measured)

| Tool / Runtime | Measured Version / Status | Source |
|---|---|---|
| Python | `3.12.16` (Poetry venv active) | `poetry env info` |
| SymPy | `1.14.0` | `poetry install` / `poetry.lock` |
| StepSolver Engine | `0.1.0` (`SCHEMA_VERSION = 1`) | `pyproject.toml`, `src/stepsolver/schemas.py` |
| Node.js / npm | `v22.23.5` / `12.2.2` | `node -v`, `npm -v` |
| Java (OpenJDK) | `21.0.13.0.3` | `java -version` |
| Gradle | Installed (`/usr/share/gradle/bin/gradle`) | `which gradle` |
| Android SDK | Installed at `/opt/android-sdk`: build-tools `33.0.2`, `34.0.0`, `35.0.0`; platforms `android-34`, `android-35`, `android-36`; `adb` present | `ls /opt/android-sdk`, `which adb` |
| Attached Android Devices / Emulators | **0 devices** (`List of devices attached` empty) | `adb devices` |
| Watchman / React Native CLI / Expo CLI | Not installed globally yet | `which watchman react-native expo` |

### Target Client Dependencies (Pending M02/M04 Scaffolding)

| Package | Target / Baseline Pin | Notes |
|---|---|---|
| React Native | `0.76+` (New Architecture enabled, Hermes enabled, bare or Expo prebuild) | See ADR `0002` |
| `react-native-webview` | Latest RN-compatible release | Local asset URI only (`originWhitelist` locked) |
| `mathlive` | `0.110.0` (aligned with `web-runtime` / pre-split `frontend/package.json`) | Bundled via `esbuild` with local KaTeX `.woff2` fonts |
| `@cortex-js/compute-engine` | `0.58.0` (aligned with `web-runtime`) | Same MathJSON parser across mobile and web |
| Reanimated / Gesture Handler | `react-native-reanimated`, `react-native-gesture-handler` | UI-thread keypad show/hide + hold-repeat/long-press |
| Persistence | `react-native-quick-sqlite` / `expo-sqlite` | Offline history, steps, and capabilities cache |
| Test Runners | Jest + `@testing-library/react-native`; Maestro for Android E2E | See ADR `0005` |
