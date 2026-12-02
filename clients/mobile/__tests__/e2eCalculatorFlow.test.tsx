import React, { act } from "react";
import { Text } from "react-native";
import { fireEvent, render } from "@testing-library/react-native";
import { ComputeEngine } from "@cortex-js/compute-engine";
import {
  CalcClient,
  CalculatorErrorBoundary,
  CrashReporter,
  DEFAULT_SOFT_LIMITS,
  HistorySheet,
  InMemorySqliteExecutor,
  KeypadSheet,
  MultiRowEditorHost,
  PreviewResultCard,
  SolutionStepsScreen,
  SqliteHistoryStore,
  WebViewBridge,
  adaptRowsToMathJson,
  buildHistoryEntryFromSolve,
  computeKeypadLayout,
  createMockCalcFetch,
  normalizeSolveResponse,
  resetKeypadSessionPage,
  useLivePreview,
  type CapabilitiesPayload,
  type EditorContentSnapshot,
  type MathJsonNode,
  type RowAdapter,
} from "../src";

const ce = new ComputeEngine();

const FULL_CAPS: CapabilitiesPayload = {
  schema_version: 1,
  engine_version: "0.2.0",
  limits: DEFAULT_SOFT_LIMITS,
  features: {
    arith: true,
    fraction: true,
    power: true,
    equation: true,
    system: true,
    trig: true,
    trig_reciprocal: false,
  },
};

describe("M10 End-to-End Mobile Calculator QA Scenarios", () => {
  beforeEach(() => {
    resetKeypadSessionPage();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  test("covers 12+7\\cdot3 -> preview 33 -> Show Solution, two-row system, stub key, LLM origin, offline history reopen, and rotation", async () => {
    jest.useFakeTimers();

    const rowValues: string[] = [];
    let bridge: WebViewBridge | null = null;
    const host = new MultiRowEditorHost({
      mathliveVersion: "0.110.0",
      parser: {
        parse: (latex) => ce.parse(latex, { form: "raw" }).json as MathJsonNode,
      },
      createRowAdapter: (initial, idx): RowAdapter => {
        rowValues[idx] = initial;
        return {
          getLatex: () => rowValues[idx] ?? "",
          setLatex: (v) => {
            rowValues[idx] = v;
          },
          insertLatex: (v) => {
            rowValues[idx] = `${rowValues[idx] ?? ""}${v}`;
          },
          executeCommand: (cmd) => {
            if (cmd === "deleteBackward") {
              rowValues[idx] = (rowValues[idx] ?? "").slice(0, -1);
            } else if (cmd === "clear") {
              rowValues[idx] = "";
            }
          },
          focus: () => {},
        };
      },
      postMessage: (msg) => {
        bridge?.handleRawMessage(JSON.stringify(msg));
      },
      debounceMs: 50,
    });

    const mockFetch = createMockCalcFetch({ delayMs: 10 });
    const calcClient = new CalcClient({ fetchImpl: mockFetch });

    let setSnap: React.Dispatch<React.SetStateAction<EditorContentSnapshot | null>> | null = null;
    let latestPreviewRows: readonly MathJsonNode[] = [];
    let setOfflineHook: React.Dispatch<React.SetStateAction<boolean>> | null = null;

    function E2EHarness(): React.ReactElement {
      const [snapshot, setSnapshot] = React.useState<EditorContentSnapshot | null>(null);
      const [offline, setOffline] = React.useState(false);
      setSnap = setSnapshot;
      setOfflineHook = setOffline;
      const preview = useLivePreview({
        client: calcClient,
        snapshot,
        offline,
        debounceMs: 250,
        spinnerDelayMs: 150,
      });
      latestPreviewRows = preview.state.rows;

      return (
        <>
          <PreviewResultCard
            state={preview.state}
            onToggleAlternative={preview.toggleDisplayVariant}
            onRetry={preview.retry}
          />
          <KeypadSheet
            visible={true}
            viewport={{ width: 375, height: 812 }}
            capabilities={FULL_CAPS}
            onExecuteAction={(action) => {
              if (bridge) {
                void bridge.dispatchKeypadAction(action);
              }
            }}
          />
        </>
      );
    }

    bridge = new WebViewBridge(
      {
        sendRaw: (raw) => {
          host.handleInboundRaw(raw);
        },
      },
      {
        onContent: (snap) => {
          setSnap?.(snap);
        },
      },
      { warn: jest.fn(), error: jest.fn() },
    );

    const keypadUi = render(<E2EHarness />);
    host.emitReady();
    await act(async () => {
      await bridge.configure({ maxRows: 8, expressionMaxChars: 2048 });
    });

    // 1. Tap 12+7\cdot3 -> preview 33 -> Show Solution
    for (const testId of [
      "keypad-key-digit_1",
      "keypad-key-digit_2",
      "keypad-key-op_add",
      "keypad-key-digit_7",
      "keypad-key-op_mul",
      "keypad-key-digit_3",
    ]) {
      fireEvent.press(keypadUi.getByTestId(testId));
    }

    await act(async () => {
      jest.advanceTimersByTime(60);
      await Promise.resolve();
    });
    expect(rowValues[0]).toBe("12+7\\cdot3");

    await act(async () => {
      jest.advanceTimersByTime(260);
      await Promise.resolve();
      jest.advanceTimersByTime(20);
      await Promise.resolve();
      await Promise.resolve();
    });

    expect(keypadUi.getByTestId("preview-result-text").props.children).toBe("33");
    expect(keypadUi.getByTestId("show-solution-button").props.accessibilityState).toEqual({
      disabled: false,
    });

    const adapted = adaptRowsToMathJson(latestPreviewRows);
    const solvePromise = calcClient.solve({ rows: adapted !== null ? [adapted] : [] });
    await act(async () => {
      jest.advanceTimersByTime(30);
      await Promise.resolve();
    });
    const solved = await solvePromise;
    expect(solved.payload.status).toBe("exact");

    // 2. Disabled stub key press stays inert and announces toast
    fireEvent.press(keypadUi.getByTestId("keypad-tab-trig"));
    fireEvent.press(keypadUi.getByTestId("keypad-key-csc"));
    expect(keypadUi.getByTestId("keypad-stub-toast")).toBeTruthy();

    // 3. Two-row system via enter_row
    fireEvent.press(keypadUi.getByTestId("keypad-tab-basic"));
    fireEvent.press(keypadUi.getByTestId("keypad-key-clear"));
    await act(async () => {
      await bridge.dispatchKeypadAction({ kind: "insertTemplate", latex: "x+y=3" });
      await bridge.dispatchKeypadAction({ kind: "command", name: "newRow" });
      await bridge.dispatchKeypadAction({ kind: "insertTemplate", latex: "x-y=1" });
      jest.advanceTimersByTime(60);
      await Promise.resolve();
    });
    expect(rowValues.length).toBeGreaterThanOrEqual(2);

    // 4. LLM origin normalized strictness (solve endpoint escalates unsolved -> llm) & offline transition
    const llmEnvelope = normalizeSolveResponse({
      origin: "llm",
      verified: true,
      payload: {
        schema_version: 1,
        status: "exact",
        source: "x+1=5",
        formatted_ascii: "x = 4",
        result_latex: "x=4",
        reason: null,
        reason_code: null,
        explanation_completeness: "complete",
        steps: [],
        matrix_data: null,
        scenes: [],
      },
    });
    expect(llmEnvelope.origin).toBe("llm");
    expect(llmEnvelope.verified).toBe(true);
    expect(llmEnvelope.payload.result_latex).toBe("x=4");

    act(() => {
      setOfflineHook?.(true);
    });
    expect(keypadUi.getByText("Offline")).toBeTruthy();

    // 5. Device rotation layout stays responsive >= 48dp
    const landscape = computeKeypadLayout({ width: 812, height: 375 }, "basic", 20);
    expect(landscape.formFactor).toBe("phone-landscape");
    expect(landscape.keyHeight).toBeGreaterThanOrEqual(48);

    host.destroy();
    bridge.dispose();
    keypadUi.unmount();

    // 6. Verify SolutionStepsScreen and offline SQLite HistorySheet reopen
    const stepsScreen = render(<SolutionStepsScreen solvePayload={solved.payload} />);
    expect(stepsScreen.getByTestId("steps-answer-latex").props.children).toBe("33");
    stepsScreen.unmount();

    const sqlite = new InMemorySqliteExecutor();
    const historyStore = new SqliteHistoryStore(sqlite);
    await historyStore.migrate();
    await historyStore.save(
      buildHistoryEntryFromSolve({
        id: "e2e-33",
        latex: "12+7\\cdot3",
        rows: latestPreviewRows,
        payload: solved.payload,
        origin: "engine",
        verified: false,
      }),
    );

    let openedId: string | null = null;
    const historyUi = render(
      <HistorySheet
        entries={await historyStore.list()}
        searchQuery=""
        onSearchChange={() => {}}
        onOpenEntry={(entry) => {
          openedId = entry.id;
        }}
        onTogglePin={() => {}}
        onDeleteEntry={() => {}}
      />,
    );
    fireEvent.press(historyUi.getByTestId("history-open-e2e-33"));
    expect(openedId).toBe("e2e-33");
    historyUi.unmount();
  });

  test("CalculatorErrorBoundary captures render crashes into CrashReporter and resets cleanly", () => {
    const reporter = new CrashReporter();
    reporter.addBreadcrumb("keypad", "pressed_solve");
    const spyError = jest.spyOn(console, "error").mockImplementation(() => {});

    let shouldThrow = true;
    function Bomb(): React.ReactElement {
      if (shouldThrow) {
        throw new Error("Simulated WebView crash");
      }
      return <Text testID="recovered-child">Recovered</Text>;
    }

    const screen = render(
      <CalculatorErrorBoundary reporter={reporter}>
        <Bomb />
      </CalculatorErrorBoundary>,
    );

    expect(screen.getByTestId("calculator-error-fallback")).toBeTruthy();
    expect(reporter.getReports()).toHaveLength(1);
    expect(reporter.getReports()[0]?.breadcrumbs[0]?.message).toBe("pressed_solve");

    shouldThrow = false;
    fireEvent.press(screen.getByTestId("calculator-error-reset"));
    screen.rerender(
      <CalculatorErrorBoundary reporter={reporter}>
        <Bomb />
      </CalculatorErrorBoundary>,
    );
    expect(screen.getByTestId("recovered-child")).toBeTruthy();
    spyError.mockRestore();
  });
});
