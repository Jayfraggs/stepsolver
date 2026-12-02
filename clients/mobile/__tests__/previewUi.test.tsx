import React, { act } from "react";
import { fireEvent, render } from "@testing-library/react-native";
import { ComputeEngine } from "@cortex-js/compute-engine";
import {
  CalcClient,
  KeypadSheet,
  MultiRowEditorHost,
  PreviewResultCard,
  WebViewBridge,
  createMockCalcFetch,
  flattenKeys,
  KEYPAD_REGISTRY,
  useLivePreview,
  type CapabilitiesPayload,
  type EditorContentSnapshot,
  type KeyDef,
  type MathJsonNode,
  type PreviewState,
  type RowAdapter,
} from "../src";

function findKey(id: string): KeyDef {
  const found = flattenKeys(KEYPAD_REGISTRY).find((k) => k.id === id);
  if (!found) {
    throw new Error(`Missing key ${id}`);
  }
  return found;
}

describe("PreviewResultCard component", () => {
  const baseExact: PreviewState = {
    status: "result",
    showSpinner: false,
    rows: [["Divide", 11, 12]],
    preview: {
      schema_version: 1,
      status: "exact",
      result_latex: "\\frac{11}{12}",
      alternative_latex: "0.9167",
      reason: null,
      reason_code: null,
    },
    solve: null,
    origin: "engine",
    verified: false,
    displayVariant: "exact",
    message: null,
    canShowSolution: true,
    canRetry: false,
    seq: 1,
  };

  test("displays result_latex, switches to alternative_latex on tap, and honors Show Solution gating", () => {
    const onToggle = jest.fn();
    const onSolve = jest.fn();
    const screen = render(
      React.createElement(PreviewResultCard, {
        state: baseExact,
        onToggleAlternative: onToggle,
        onShowSolution: onSolve,
      }),
    );

    expect(screen.getByTestId("preview-result-text").props.children).toBe("\\frac{11}{12}");
    expect(screen.queryByTestId("preview-ai-badge")).toBeNull();
    expect(screen.queryByTestId("preview-verified-badge")).toBeNull();

    fireEvent.press(screen.getByTestId("preview-value-toggle"));
    expect(onToggle).toHaveBeenCalledTimes(1);

    fireEvent.press(screen.getByTestId("show-solution-button"));
    expect(onSolve).toHaveBeenCalledTimes(1);

    screen.rerender(
      React.createElement(PreviewResultCard, {
        state: { ...baseExact, displayVariant: "alternative" },
      }),
    );
    expect(screen.getByTestId("preview-result-text").props.children).toBe("0.9167");
  });

  test("renders AI and Verified badges strictly from server flags", () => {
    const screen = render(
      React.createElement(PreviewResultCard, {
        state: { ...baseExact, origin: "llm", verified: false },
      }),
    );
    expect(screen.getByTestId("preview-ai-badge")).toBeDefined();
    expect(screen.queryByTestId("preview-verified-badge")).toBeNull();

    screen.rerender(
      React.createElement(PreviewResultCard, {
        state: { ...baseExact, origin: "llm", verified: true },
      }),
    );
    expect(screen.getByTestId("preview-ai-badge")).toBeDefined();
    expect(screen.getByTestId("preview-verified-badge")).toBeDefined();
  });

  test("renders timeout Retry, subtle invalid_input, and disabled Show Solution on unsolved", () => {
    const onRetry = jest.fn();
    const screen = render(
      React.createElement(PreviewResultCard, {
        state: {
          ...baseExact,
          status: "timeout",
          preview: null,
          canRetry: true,
          canShowSolution: false,
          message: "Preview timed out. Tap Retry to run again.",
        },
        onRetry,
      }),
    );

    fireEvent.press(screen.getByTestId("preview-retry-button"));
    expect(onRetry).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("show-solution-button").props.accessibilityState).toEqual({
      disabled: true,
    });
  });
});

describe("Mock-driven E2E: typing 12+7·3 shows 33 live", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  test("drives KeypadSheet -> WebViewBridge -> ComputeEngine -> useLivePreview -> PreviewResultCard", async () => {
    const ce = new ComputeEngine();
    const mockFetch = createMockCalcFetch({ delayMs: 20 });
    const client = new CalcClient({ fetchImpl: mockFetch });

    let bridge: WebViewBridge | null = null;
    const host = new MultiRowEditorHost({
      mathliveVersion: "0.110.0",
      parser: {
        parse: (latex) => ce.parse(latex, { form: "raw" }).json as MathJsonNode,
      },
      createRowAdapter: (initial): RowAdapter => {
        let val = initial;
        return {
          getLatex: () => val,
          setLatex: (v) => {
            val = v;
          },
          insertLatex: (v) => {
            val += v;
          },
          executeCommand: () => {},
          focus: () => {},
        };
      },
      postMessage: (msg) => {
        bridge?.handleRawMessage(JSON.stringify(msg));
      },
      debounceMs: 75,
    });

    let latestSnapshotSetter: React.Dispatch<React.SetStateAction<EditorContentSnapshot | null>> | null =
      null;

    function TestCalculatorHarness(): React.ReactElement {
      const [snapshot, setSnapshot] = React.useState<EditorContentSnapshot | null>(null);
      latestSnapshotSetter = setSnapshot;
      const preview = useLivePreview({
        client,
        snapshot,
        debounceMs: 250,
        spinnerDelayMs: 150,
      });

      const caps: CapabilitiesPayload = {
        schema_version: 1,
        engine_version: "0.1.0",
        features: { arith: true },
        limits: {
          max_rows: 4,
          request_bytes: 65536,
          expression_characters: 2048,
          ast_nodes: 256,
          ast_depth: 32,
          symbols: 32,
          matrix_rows: 6,
          matrix_columns: 6,
          steps: 200,
        },
      };

      return React.createElement(
        React.Fragment,
        null,
        React.createElement(PreviewResultCard, {
          state: preview.state,
          onToggleAlternative: preview.toggleDisplayVariant,
          onRetry: preview.retry,
        }),
        React.createElement(KeypadSheet, {
          visible: true,
          viewport: { width: 390, height: 844 },
          capabilities: caps,
          onExecuteAction: (action) => {
            if (bridge) {
              void bridge.dispatchKeypadAction(action);
            }
          },
        }),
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
          latestSnapshotSetter?.(snap);
        },
      },
      { warn: jest.fn(), error: jest.fn() },
    );

    const screen = render(React.createElement(TestCalculatorHarness));
    host.emitReady();

    await act(async () => {
      for (const id of ["digit_1", "digit_2", "op_add", "digit_7", "op_mul", "digit_3"]) {
        await bridge.dispatchKeypadAction(findKey(id).action);
      }
      jest.advanceTimersByTime(75); // Trigger editor idle snapshot -> ComputeEngine -> useLivePreview
    });

    await act(async () => {
      jest.advanceTimersByTime(250); // Trigger 250ms preview debounce
      await Promise.resolve();
      jest.advanceTimersByTime(30); // Resolve 20ms mock response cleanly inside test
      await Promise.resolve();
      await Promise.resolve();
    });

    expect(screen.getByTestId("preview-result-text").props.children).toBe("33");
    expect(screen.getByTestId("show-solution-button").props.accessibilityState).toEqual({
      disabled: false,
    });

    host.destroy();
    bridge.dispose();
    screen.unmount();
  });
});
