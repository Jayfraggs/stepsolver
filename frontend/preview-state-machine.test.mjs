import assert from "node:assert/strict";
import test from "node:test";

import { ComputeEngine } from "@cortex-js/compute-engine";
import {
  CalcServiceError,
  PreviewController,
  PreviewLruCache,
  analyzeEditorRow,
  buildPreviewCacheKey,
  normalizePreviewResponse,
  normalizeSolveResponse,
} from "../src/stepsolver/web_assets/keypad.mjs";

const ce = new ComputeEngine();

test("PreviewLruCache keys by canonical rows + options and evicts LRU entry", () => {
  const cache = new PreviewLruCache(2);
  const k1 = buildPreviewCacheKey([["Add", 1, 2]], { angle_mode: "rad" });
  const k2 = buildPreviewCacheKey([["Add", 3, 4]], { angle_mode: "rad" });
  const k3 = buildPreviewCacheKey([["Add", 5, 6]], { domain: "complex" });

  cache.set(k1, "3", 1);
  cache.set(k2, "7", 2);
  assert.equal(cache.get(k1), "3");
  cache.set(k3, "11", 3);

  assert.equal(cache.size, 2);
  assert.equal(cache.get(k1), "3");
  assert.equal(cache.get(k2), undefined);
  assert.equal(cache.get(k3), "11");
});

test("normalizePreviewResponse and normalizeSolveResponse tolerate unknown fields/statuses and preserve verified strictness", () => {
  const preview = normalizePreviewResponse({
    origin: "engine",
    future_extra: true,
    payload: {
      schema_version: 2,
      status: "unrecognized_beta_status",
      result_latex: null,
    },
  });
  assert.equal(preview.knownStatus, false);
  assert.equal(preview.payload.status, "unsolved");

  const solve = normalizeSolveResponse({
    origin: "llm",
    verified: false,
    payload: {
      schema_version: 1,
      status: "exact",
      source: "x=1",
      formatted_ascii: "x = 1",
      result_latex: "x = 1",
      explanation_completeness: "complete",
      steps: [],
    },
  });
  assert.equal(solve.origin, "llm");
  assert.equal(solve.verified, false);
});

test("PreviewController skips incomplete rows, cancels in-flight requests on newer input, drops stale responses, and caches hits", async () => {
  const signals = [];
  const pendingResolvers = [];
  let callCount = 0;

  const controller = new PreviewController({
    debounceMs: 20,
    spinnerDelayMs: 10,
    client: {
      preview: (_req, signal) => {
        callCount += 1;
        signals.push(signal);
        return new Promise((resolve) => {
          pendingResolvers.push(resolve);
        });
      },
    },
  });

  // Incomplete expression with placeholder must never fire preview.
  controller.handleEditorSnapshot({
    activeRow: 0,
    rows: [
      {
        index: 0,
        latex: "\\frac{#?}{2}",
        mathjson: ["Divide", "Error", 2],
        hasError: true,
        incomplete: true,
      },
    ],
  });
  await new Promise((r) => setTimeout(r, 35));
  assert.equal(callCount, 0);
  assert.equal(controller.getState().status, "idle");

  // First valid edit: 12+7*3
  const row1 = analyzeEditorRow(0, "12+7\\cdot3", {
    parse: (latex) => ce.parse(latex, { form: "raw" }).json,
  });
  controller.handleEditorSnapshot({ activeRow: 0, rows: [row1] });
  await new Promise((r) => setTimeout(r, 40)); // debounce + spinner elapsed
  assert.equal(callCount, 1);
  assert.equal(controller.getState().status, "loading");
  assert.equal(controller.getState().showSpinner, true);

  // Newer edit aborts first in-flight signal.
  const row2 = analyzeEditorRow(0, "12+7\\cdot4", {
    parse: (latex) => ce.parse(latex, { form: "raw" }).json,
  });
  controller.handleEditorSnapshot({ activeRow: 0, rows: [row2] });
  assert.equal(signals[0].aborted, true);
  await new Promise((r) => setTimeout(r, 30));
  assert.equal(callCount, 2);

  // Stale #1 resolves BEFORE #2 -> stale #1 must be dropped.
  pendingResolvers[0](
    normalizePreviewResponse({
      schema_version: 1,
      status: "exact",
      result_latex: "33",
      alternative_latex: null,
    }),
  );
  await Promise.resolve();
  assert.equal(controller.getState().preview, null);

  // #2 resolves cleanly.
  pendingResolvers[1](
    normalizePreviewResponse({
      schema_version: 1,
      status: "exact",
      result_latex: "40",
      alternative_latex: "40.0",
    }),
  );
  await Promise.resolve();
  assert.equal(controller.getState().status, "result");
  assert.equal(controller.getState().preview.result_latex, "40");
  assert.equal(controller.getState().canShowSolution, true);

  // Alternative display variant toggles cleanly.
  controller.toggleDisplayVariant();
  assert.equal(controller.getState().displayVariant, "alternative");

  // Retyping cached "12+7*4" costs zero network requests.
  controller.handleEditorSnapshot({ activeRow: 0, rows: [row1] });
  controller.handleEditorSnapshot({ activeRow: 0, rows: [row2] });
  assert.equal(callCount, 2);
  assert.equal(controller.getState().status, "result");
  assert.equal(controller.getState().preview.result_latex, "40");

  controller.destroy();
});

test("PreviewController surfaces timeout + retry, limit_exceeded, invalid_input, and offline transitions", async () => {
  let mode = "timeout";
  const controller = new PreviewController({
    debounceMs: 15,
    spinnerDelayMs: 10,
    client: {
      preview: () => {
        if (mode === "timeout") {
          return Promise.reject(new CalcServiceError("timeout", "Timed out"));
        }
        if (mode === "limit") {
          return Promise.reject(new CalcServiceError("limit_exceeded", "Too large"));
        }
        if (mode === "invalid") {
          return Promise.reject(new CalcServiceError("invalid_input", "Syntax issue"));
        }
        return Promise.resolve(
          normalizePreviewResponse({
            schema_version: 1,
            status: "exact",
            result_latex: "33",
          }),
        );
      },
    },
  });

  const snap = {
    activeRow: 0,
    rows: [
      {
        index: 0,
        latex: "12+7\\cdot3",
        mathjson: ["Add", 12, ["Multiply", 7, 3]],
        hasError: false,
        incomplete: false,
      },
    ],
  };

  controller.handleEditorSnapshot(snap);
  await new Promise((r) => setTimeout(r, 30));
  assert.equal(controller.getState().status, "timeout");
  assert.equal(controller.getState().canRetry, true);

  mode = "ok";
  controller.retry();
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(controller.getState().status, "result");
  assert.equal(controller.getState().preview.result_latex, "33");

  mode = "limit";
  controller.handleEditorSnapshot({
    activeRow: 0,
    rows: [{ ...snap.rows[0], mathjson: ["Add", 1, 2] }],
  });
  await new Promise((r) => setTimeout(r, 30));
  assert.equal(controller.getState().status, "limit_exceeded");

  mode = "invalid";
  controller.handleEditorSnapshot({
    activeRow: 0,
    rows: [{ ...snap.rows[0], mathjson: ["Add", 1, 3] }],
  });
  await new Promise((r) => setTimeout(r, 30));
  assert.equal(controller.getState().status, "invalid_input");

  controller.setOffline(true);
  assert.equal(controller.getState().status, "offline");
  controller.destroy();
});
