import assert from "node:assert/strict";
import test from "node:test";

import {
  CalcServiceError,
  DEFAULT_SOFT_LIMITS,
  MultiRowWebEditor,
  OfflineSolveQueue,
  PERFORMANCE_BUDGETS,
  PerfMonitor,
  PreviewController,
  StepsViewController,
  checkSoftLimits,
  withRetryBackoff,
} from "../src/stepsolver/web_assets/keypad.mjs";

function makeSnapshot(latex, mathjson) {
  return {
    activeRow: 0,
    rows: [{ index: 0, latex, mathjson, hasError: false, incomplete: false }],
  };
}

test("checkSoftLimits blocks oversized inputs before firing preview requests", () => {
  let calls = 0;
  const controller = new PreviewController({
    limits: { ...DEFAULT_SOFT_LIMITS, expression_characters: 10 },
    client: {
      preview: () => {
        calls += 1;
        return Promise.resolve({});
      },
    },
  });

  controller.handleEditorSnapshot(makeSnapshot("12345678901", ["Add", 1, 2]));
  assert.equal(controller.getState().status, "limit_exceeded");
  assert.equal(calls, 0);

  const deepAst = ["Add", ["Add", ["Add", ["Add", 1, 2], 3], 4], 5];
  const deepCheck = checkSoftLimits(["1+2+3+4+5"], [deepAst], {
    ...DEFAULT_SOFT_LIMITS,
    ast_depth: 3,
  });
  assert.equal(deepCheck.ok, false);
  assert.ok(deepCheck.reason?.includes("nesting is too deep"));
  controller.destroy();
});

test("setAppBackgrounded(true) aborts active preview signal cleanly", async () => {
  const signals = [];
  const controller = new PreviewController({
    debounceMs: 15,
    spinnerDelayMs: 10,
    client: {
      preview: (_req, signal) => {
        signals.push(signal);
        return new Promise(() => {});
      },
    },
  });

  controller.handleEditorSnapshot(makeSnapshot("12+7\\cdot3", ["Add", 12, ["Multiply", 7, 3]]));
  await new Promise((r) => setTimeout(r, 25));
  assert.equal(signals.length, 1);
  assert.equal(signals[0].aborted, false);

  controller.setAppBackgrounded(true);
  assert.equal(signals[0].aborted, true);
  controller.destroy();
});

test("withRetryBackoff retries transient timeout/offline failures and skips permanent invalid_input", async () => {
  let transientAttempts = 0;
  const result = await withRetryBackoff(
    () => {
      transientAttempts += 1;
      if (transientAttempts < 3) {
        return Promise.reject(new CalcServiceError("timeout", "Temporary timeout"));
      }
      return Promise.resolve("ok");
    },
    { maxRetries: 2, baseDelayMs: 10 },
  );
  assert.equal(result, "ok");
  assert.equal(transientAttempts, 3);

  let permanentAttempts = 0;
  await assert.rejects(
    () =>
      withRetryBackoff(
        () => {
          permanentAttempts += 1;
          return Promise.reject(new CalcServiceError("invalid_input", "Malformed"));
        },
        { maxRetries: 2, baseDelayMs: 10 },
      ),
    (err) => err instanceof CalcServiceError && err.code === "invalid_input",
  );
  assert.equal(permanentAttempts, 1);
});

test("OfflineSolveQueue enqueues offline requests without faking results and flushes cleanly when back online", async () => {
  const queue = new OfflineSolveQueue(5);
  queue.enqueue({
    id: "q-1",
    latex: "12+7\\cdot3",
    rows: [["Add", 12, ["Multiply", 7, 3]]],
  });
  assert.equal(queue.size, 1);

  const results = await queue.flush(() =>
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

  assert.equal(results.length, 1);
  assert.equal(results[0].ok, true);
  assert.equal(queue.size, 0);
});

test("PerfMonitor enforces Web editor keystroke and 64-step reveal latency budgets", () => {
  const monitor = new PerfMonitor();
  let parseCount = 0;
  let latex = "";

  const editor = new MultiRowWebEditor({
    debounceMs: 75,
    parser: {
      parse: () => {
        parseCount += 1;
        return ["Add", 1, 2];
      },
    },
    createRowAdapter: () => ({
      getLatex: () => latex,
      setLatex: (v) => {
        latex = v;
      },
      insertLatex: (v) => {
        latex += v;
      },
      executeMathLiveCommand: () => {},
      focus: () => {},
    }),
  });

  monitor.markStart("editor_keystroke");
  editor.insertTemplate("12+7");
  const keyMetric = monitor.measureEnd("editor_keystroke", PERFORMANCE_BUDGETS.keypressToEditorMs);
  assert.equal(parseCount, 0);
  assert.equal(keyMetric.withinBudget, true);

  const stepsCtrl = new StepsViewController();
  const steps64 = Array.from({ length: 64 }, (_, idx) => ({
    number: idx + 1,
    rule: "Evaluate the arithmetic",
    explanation: "Step",
    explanation_parts: [{ text: "Step", latex: null }],
    before_ascii: "1",
    after_ascii: "2",
    before_latex: "1",
    after_latex: "2",
    verification_method: "sympy_equivalence",
    verification_detail: "Verified",
    notes: [],
    introduced_constraints: [],
  }));
  monitor.markStart("steps_64_load");
  stepsCtrl.loadSteps(steps64, { mode: "all" });
  const stepsMetric = monitor.measureEnd("steps_64_load", PERFORMANCE_BUDGETS.stepList64RenderMs);
  assert.equal(stepsMetric.withinBudget, true);
  assert.equal(monitor.getViolations().length, 0);

  editor.destroy();
});
