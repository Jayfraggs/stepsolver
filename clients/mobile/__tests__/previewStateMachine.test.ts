import {
  CalcServiceError,
  PreviewController,
  createMockCalcFetch,
  CalcClient,
  type EditorContentSnapshot,
  type PreviewState,
} from "../src";

function makeSnapshot(latex: string, mathjson: unknown, incomplete = false, hasError = false): EditorContentSnapshot {
  return {
    activeRow: 0,
    rows: [
      {
        index: 0,
        latex,
        mathjson: mathjson as EditorContentSnapshot["rows"][number]["mathjson"],
        incomplete,
        hasError,
      },
    ],
  };
}

describe("PreviewController state machine (M06)", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  test("never previews empty or incomplete placeholder rows", () => {
    const previewSpy = jest.fn();
    const controller = new PreviewController({
      client: { preview: previewSpy, solve: jest.fn() },
    });

    controller.handleEditorSnapshot(makeSnapshot("", null, true));
    expect(controller.getState().status).toBe("idle");

    controller.handleEditorSnapshot(makeSnapshot("\\frac{#?}{2}", ["Divide", "Error", 2], true));
    jest.advanceTimersByTime(500);
    expect(controller.getState().status).toBe("idle");
    expect(previewSpy).not.toHaveBeenCalled();

    controller.destroy();
  });

  test("debounces 250 ms, aborts older in-flight requests, and drops stale responses", async () => {
    let callCount = 0;
    const signals: AbortSignal[] = [];
    const pendingResolvers: Array<(val: { origin: "engine"; knownStatus: boolean; rawStatus: string; payload: { schema_version: number; status: "exact"; result_latex: string; alternative_latex: null; reason: null; reason_code: null } }) => void> = [];

    const controller = new PreviewController({
      debounceMs: 250,
      spinnerDelayMs: 150,
      client: {
        preview: (_req, signal) => {
          callCount += 1;
          if (signal) {
            signals.push(signal);
          }
          return new Promise((resolve) => {
            pendingResolvers.push(resolve);
          });
        },
        solve: jest.fn(),
      },
    });

    // Rapid typing burst only schedules one debounced request.
    controller.handleEditorSnapshot(makeSnapshot("1", 1));
    jest.advanceTimersByTime(100);
    controller.handleEditorSnapshot(makeSnapshot("12+7\\cdot3", ["Add", 12, ["Multiply", 7, 3]]));
    expect(callCount).toBe(0);

    // Spinner must NOT flicker right at 250ms when request starts.
    jest.advanceTimersByTime(250);
    expect(callCount).toBe(1);
    expect(controller.getState().showSpinner).toBe(false);

    // Spinner appears only after 150ms in-flight delay.
    jest.advanceTimersByTime(150);
    expect(controller.getState().status).toBe("loading");
    expect(controller.getState().showSpinner).toBe(true);

    // New edit aborts the in-flight request via AbortController!
    controller.handleEditorSnapshot(makeSnapshot("12+7\\cdot4", ["Add", 12, ["Multiply", 7, 4]]));
    expect(signals[0]?.aborted).toBe(true);
    jest.advanceTimersByTime(250);
    expect(callCount).toBe(2);

    // Resolve stale #1 with "33" BEFORE resolving #2 with "40" -> stale #1 MUST be ignored.
    pendingResolvers[0]?.({
      origin: "engine",
      knownStatus: true,
      rawStatus: "exact",
      payload: {
        schema_version: 1,
        status: "exact",
        result_latex: "33",
        alternative_latex: null,
        reason: null,
        reason_code: null,
      },
    });
    await Promise.resolve();
    expect(controller.getState().preview).toBeNull();

    pendingResolvers[1]?.({
      origin: "engine",
      knownStatus: true,
      rawStatus: "exact",
      payload: {
        schema_version: 1,
        status: "exact",
        result_latex: "40",
        alternative_latex: null,
        reason: null,
        reason_code: null,
      },
    });
    await Promise.resolve();
    expect(controller.getState().status).toBe("result");
    expect(controller.getState().preview?.result_latex).toBe("40");

    controller.destroy();
  });

  test("caches canonical preview results across backspace/retype edits", async () => {
    const mockFetch = jest.fn(createMockCalcFetch());
    const client = new CalcClient({ fetchImpl: mockFetch });
    const controller = new PreviewController({ client, debounceMs: 250, spinnerDelayMs: 150 });

    controller.handleEditorSnapshot(makeSnapshot("12+7\\cdot3", ["Add", 12, ["Multiply", 7, 3]]));
    jest.advanceTimersByTime(250);
    for (let i = 0; i < 6; i += 1) {
      await Promise.resolve();
    }

    expect(mockFetch).toHaveBeenCalledTimes(1);
    expect(controller.getState().preview?.result_latex).toBe("33");

    // Backspace -> incomplete ("12+7\\cdot"), then retype "3" -> LRU cache hit with zero extra fetches.
    controller.handleEditorSnapshot(makeSnapshot("12+7\\cdot", ["Add", 12, 7], true));
    controller.handleEditorSnapshot(makeSnapshot("12+7\\cdot3", ["Add", 12, ["Multiply", 7, 3]]));
    expect(mockFetch).toHaveBeenCalledTimes(1);
    expect(controller.getState().status).toBe("result");
    expect(controller.getState().preview?.result_latex).toBe("33");

    controller.destroy();
  });

  test("handles timeout + retry, limit_exceeded, invalid_input, offline, and unknown_status", async () => {
    let mode: "timeout" | "limit" | "invalid" | "unknown" | "ok" = "timeout";
    const states: PreviewState[] = [];
    const controller = new PreviewController({
      debounceMs: 250,
      spinnerDelayMs: 150,
      onStateChange: (s) => states.push(s),
      client: {
        preview: () => {
          if (mode === "timeout") {
            return Promise.reject(new CalcServiceError("timeout", "Timed out"));
          }
          if (mode === "limit") {
            return Promise.reject(new CalcServiceError("limit_exceeded", "Too many terms"));
          }
          if (mode === "invalid") {
            return Promise.reject(new CalcServiceError("invalid_input", "Malformed"));
          }
          if (mode === "unknown") {
            return Promise.resolve({
              origin: "engine",
              knownStatus: false,
              rawStatus: "exotic_status",
              payload: {
                schema_version: 1,
                status: "unsolved",
                result_latex: null,
                alternative_latex: null,
                reason: "Unsupported solver status: exotic_status",
                reason_code: null,
              },
            });
          }
          return Promise.resolve({
            origin: "engine",
            knownStatus: true,
            rawStatus: "exact",
            payload: {
              schema_version: 1,
              status: "exact",
              result_latex: "33",
              alternative_latex: "33.0",
              reason: null,
              reason_code: null,
            },
          });
        },
        solve: jest.fn(),
      },
    });

    controller.handleEditorSnapshot(makeSnapshot("x+1", ["Add", "x", 1]));
    jest.advanceTimersByTime(250);
    await Promise.resolve();
    expect(controller.getState().status).toBe("timeout");
    expect(controller.getState().canRetry).toBe(true);

    mode = "ok";
    controller.retry();
    await Promise.resolve();
    expect(controller.getState().status).toBe("result");
    expect(controller.getState().canShowSolution).toBe(true);

    controller.toggleDisplayVariant();
    expect(controller.getState().displayVariant).toBe("alternative");

    mode = "limit";
    controller.handleEditorSnapshot(makeSnapshot("x+2", ["Add", "x", 2]));
    jest.advanceTimersByTime(250);
    await Promise.resolve();
    expect(controller.getState().status).toBe("limit_exceeded");
    expect(controller.getState().canShowSolution).toBe(false);

    mode = "invalid";
    controller.handleEditorSnapshot(makeSnapshot("x+3", ["Add", "x", 3]));
    jest.advanceTimersByTime(250);
    await Promise.resolve();
    expect(controller.getState().status).toBe("invalid_input");

    mode = "unknown";
    controller.handleEditorSnapshot(makeSnapshot("x+4", ["Add", "x", 4]));
    jest.advanceTimersByTime(250);
    await Promise.resolve();
    expect(controller.getState().status).toBe("unknown_status");
    expect(controller.getState().origin).toBe("engine");

    controller.setOffline(true);
    expect(controller.getState().status).toBe("offline");
    expect(states.length).toBeGreaterThan(0);

    controller.destroy();
  });
});
