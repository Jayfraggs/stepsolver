import {
  CalcServiceError,
  DEFAULT_SOFT_LIMITS,
  MultiRowEditorHost,
  OfflineSolveQueue,
  PERFORMANCE_BUDGETS,
  PerfMonitor,
  PreviewController,
  StepsViewController,
  checkSoftLimits,
  withRetryBackoff,
  type EditorContentSnapshot,
  type MathJsonNode,
  type StepPayload,
} from "../src";

function makeSnapshot(latex: string, mathjson: MathJsonNode): EditorContentSnapshot {
  return {
    activeRow: 0,
    rows: [{ index: 0, latex, mathjson, hasError: false, incomplete: false }],
  };
}

describe("M08 performance, soft limit pre-checks, backoff, and offline queue", () => {
  afterEach(() => {
    jest.useRealTimers();
  });

  test("checkSoftLimits blocks oversized rows/characters/AST depth before firing network preview", () => {
    const previewSpy = jest.fn();
    const controller = new PreviewController({
      limits: {
        ...DEFAULT_SOFT_LIMITS,
        expression_characters: 12,
        ast_nodes: 8,
        ast_depth: 3,
      },
      client: { preview: previewSpy, solve: jest.fn() },
    });

    // Oversized character count fails soft limit pre-check with zero network calls.
    controller.handleEditorSnapshot(
      makeSnapshot("123456789012345", ["Add", 1, 2]),
    );
    expect(controller.getState().status).toBe("limit_exceeded");
    expect(previewSpy).not.toHaveBeenCalled();

    // Deep AST nesting check works directly.
    const deepAst: MathJsonNode = ["Add", ["Add", ["Add", ["Add", 1, 2], 3], 4], 5];
    const check = checkSoftLimits(["1+2+3+4+5"], [deepAst], {
      ...DEFAULT_SOFT_LIMITS,
      ast_depth: 3,
    });
    expect(check.ok).toBe(false);
    expect(check.reason).toContain("nesting is too deep");

    controller.destroy();
  });

  test("setAppBackgrounded(true) aborts active requests and suspends pending preview timers", () => {
    jest.useFakeTimers();
    const signals: AbortSignal[] = [];
    const controller = new PreviewController({
      debounceMs: 250,
      spinnerDelayMs: 150,
      client: {
        preview: (_req, signal) => {
          if (signal) {
            signals.push(signal);
          }
          return new Promise(() => {});
        },
        solve: jest.fn(),
      },
    });

    controller.handleEditorSnapshot(makeSnapshot("12+7\\cdot3", ["Add", 12, ["Multiply", 7, 3]]));
    jest.advanceTimersByTime(250);
    expect(signals).toHaveLength(1);
    expect(signals[0]?.aborted).toBe(false);

    controller.setAppBackgrounded(true);
    expect(signals[0]?.aborted).toBe(true);
    controller.destroy();
  });

  test("withRetryBackoff retries transient timeout/offline errors and aborts immediately on permanent errors", async () => {
    jest.useFakeTimers();
    let transientCalls = 0;
    const retryPromise = withRetryBackoff(
      () => {
        transientCalls += 1;
        if (transientCalls < 3) {
          return Promise.reject(new CalcServiceError("timeout", "Transient timeout"));
        }
        return Promise.resolve("ok");
      },
      { maxRetries: 2, baseDelayMs: 50 },
    );

    await jest.advanceTimersByTimeAsync(50);
    await jest.advanceTimersByTimeAsync(100);
    await expect(retryPromise).resolves.toBe("ok");
    expect(transientCalls).toBe(3);

    // Permanent invalid_input must NEVER retry.
    let permanentCalls = 0;
    await expect(
      withRetryBackoff(
        () => {
          permanentCalls += 1;
          return Promise.reject(new CalcServiceError("invalid_input", "Bad syntax"));
        },
        { maxRetries: 2, baseDelayMs: 50 },
      ),
    ).rejects.toMatchObject({ code: "invalid_input" });
    expect(permanentCalls).toBe(1);
  });

  test("OfflineSolveQueue enqueues offline solve requests without faking results and flushes cleanly when back online", async () => {
    const queue = new OfflineSolveQueue(10);
    const queued = queue.enqueue({
      id: "offline-1",
      latex: "12+7\\cdot3",
      rows: [["Add", 12, ["Multiply", 7, 3]]],
    });
    expect(queue.size).toBe(1);
    expect(queued.latex).toBe("12+7\\cdot3");

    const flushResults = await queue.flush(() =>
      Promise.resolve({
        origin: "engine",
        verified: false,
        knownStatus: true,
        rawStatus: "exact",
        payload: {
          schema_version: 1,
          status: "exact",
          source: "12+7*3",
          formatted_ascii: "33",
          result_latex: "33",
          reason: null,
          reason_code: null,
          explanation_completeness: "complete",
          steps: [],
          matrix_data: null,
          scenes: [],
        },
      }),
    );

    expect(flushResults).toHaveLength(1);
    expect(flushResults[0]?.ok).toBe(true);
    expect(queue.size).toBe(0);
  });

  test("PerfMonitor enforces JS keystroke-to-host and 64-step reveal budgets without MathJSON overhead on keypress", () => {
    const monitor = new PerfMonitor();
    const parseSpy = jest.fn(() => ["Add", 1, 2]);
    let latex = "";
    const host = new MultiRowEditorHost({
      mathliveVersion: "0.110.0",
      parser: { parse: parseSpy },
      createRowAdapter: () => ({
        getLatex: () => latex,
        setLatex: (v) => {
          latex = v;
        },
        insertLatex: (v) => {
          latex += v;
        },
        executeCommand: () => {},
        focus: () => {},
      }),
      postMessage: () => {},
      debounceMs: 75,
    });

    monitor.markStart("keypress_to_editor");
    host.handleInboundRaw(
      JSON.stringify({ v: 1, id: "k-1", type: "insert", payload: { latex: "12+7" } }),
    );
    const keyMetric = monitor.measureEnd("keypress_to_editor", PERFORMANCE_BUDGETS.keypressToEditorMs);
    expect(parseSpy).not.toHaveBeenCalled();
    expect(keyMetric.withinBudget).toBe(true);

    const steps: StepPayload[] = Array.from({ length: 64 }, (_, i) => ({
      number: i + 1,
      rule: "Evaluate the arithmetic",
      explanation: "Step",
      explanation_parts: [{ text: "Step", latex: null }],
      before_ascii: "1",
      after_ascii: "2",
      before_latex: "1",
      after_latex: "2",
      verification_method: "sympy_equivalence",
      verification_detail: "OK",
      notes: [],
      introduced_constraints: [],
    }));
    const stepsCtrl = new StepsViewController();
    monitor.markStart("steps_64_load");
    stepsCtrl.loadSteps(steps, { mode: "all" });
    const stepMetric = monitor.measureEnd("steps_64_load", PERFORMANCE_BUDGETS.stepList64RenderMs);
    expect(stepMetric.withinBudget).toBe(true);
    expect(monitor.getViolations()).toHaveLength(0);

    host.destroy();
  });
});
