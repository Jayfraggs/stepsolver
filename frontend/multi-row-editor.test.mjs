import assert from "node:assert/strict";
import test from "node:test";

import { ComputeEngine } from "@cortex-js/compute-engine";
import {
  KEYPAD_REGISTRY,
  MultiRowWebEditor,
  analyzeEditorRow,
  containsMathJsonError,
  isLatexIncomplete,
  sanitizeLatexInput,
} from "../src/stepsolver/web_assets/keypad.mjs";

function makeFakeRow(initialLatex) {
  let latex = initialLatex;
  return {
    getLatex: () => latex,
    setLatex: (value) => {
      latex = value;
    },
    insertLatex: (value) => {
      latex += value;
    },
    executeMathLiveCommand: (command) => {
      if (command === "deleteBackward" && latex.length > 0) {
        latex = latex.slice(0, -1);
      }
    },
    focus: () => {},
  };
}

test("sanitizeLatexInput strips tags, javascript URIs, control chars, and respects maxChars", () => {
  const cleaned = sanitizeLatexInput("  <img src=x onerror=1>x+javascript:2\x00\x1f  ", 8);
  assert.equal(cleaned, "x+2");
});

test("row analysis helpers detect errors, placeholders, unbalanced braces, and trailing operators", () => {
  assert.equal(containsMathJsonError(["Add", "x", 1]), false);
  assert.equal(containsMathJsonError(["Error", "syntax-error"]), true);
  assert.equal(containsMathJsonError(["Add", 1, ["Error", "missing"]]), true);

  assert.equal(isLatexIncomplete(""), true);
  assert.equal(isLatexIncomplete("\\frac{#?}{2}"), true);
  assert.equal(isLatexIncomplete("x+"), true);
  assert.equal(isLatexIncomplete("\\sqrt{x"), true);
  assert.equal(isLatexIncomplete("x^2-4=0"), false);

  const ce = new ComputeEngine();
  const parser = {
    parse(latex) {
      return ce.parse(latex, { form: "raw" }).json;
    },
  };
  const valid = analyzeEditorRow(0, "x+1", parser);
  assert.equal(valid.hasError, false);
  assert.equal(valid.incomplete, false);
  assert.deepEqual(valid.mathjson, ["Add", "x", 1]);
});

test("MultiRowWebEditor enforces maxRows, removes empty secondary rows on deleteBackward, and builds single or multi-row payloads", () => {
  const ce = new ComputeEngine();
  const limitMessages = [];
  const removedRows = [];
  let parseCount = 0;

  const editor = new MultiRowWebEditor({
    maxRows: 2,
    debounceMs: 40,
    parser: {
      parse(latex) {
        parseCount += 1;
        return ce.parse(latex, { form: "raw" }).json;
      },
    },
    createRowAdapter: (initial) => makeFakeRow(initial),
    onLimitReached: (msg) => limitMessages.push(msg),
    onRowRemoved: (idx) => removedRows.push(idx),
  });

  // Type "12+7\cdot 3" via real basic keypad keys without eager synchronous parse calls.
  const findBasic = (id) => {
    const key = KEYPAD_REGISTRY.basic.find((k) => k.id === id);
    assert.ok(key, `Expected basic key ${id}`);
    return key;
  };
  for (const keyId of ["digit_1", "digit_2", "op_add", "digit_7", "op_mul", "digit_3"]) {
    editor.dispatchKeypadAction(findBasic(keyId).action);
  }
  assert.equal(parseCount, 0, "ComputeEngine must not run synchronously inside rapid keystrokes");

  const singlePayload = editor.buildSubmissionPayload();
  assert.equal(singlePayload.latex, "12+7\\cdot3");
  assert.deepEqual(singlePayload.math_json, ["Add", 12, ["Multiply", 7, 3]]);

  // Switch to a 2-row system and test maxRows + empty secondary row deletion.
  editor.setSingleExpression("2x+y=5");
  assert.equal(editor.addRow(), true);
  assert.equal(editor.getRowCount(), 2);
  assert.equal(editor.addRow(), false);
  assert.deepEqual(limitMessages, ["Row limit reached (2 max rows)"]);

  // deleteBackward on empty secondary row removes row 1 instead of wiping row 0.
  assert.equal(editor.executeCommand("deleteBackward"), true);
  assert.equal(editor.getRowCount(), 1);
  assert.equal(editor.getActiveRow(), 0);
  assert.deepEqual(removedRows, [1]);

  // Add second row again and verify combined system submission payload.
  assert.equal(editor.addRow("x-y=1"), true);
  const systemPayload = editor.buildSubmissionPayload();
  assert.equal(systemPayload.latex, "\\begin{cases}2x+y=5\\\\x-y=1\\end{cases}");
  assert.deepEqual(systemPayload.math_json, [
    "List",
    ["Equal", ["Add", ["InvisibleOperator", 2, "x"], "y"], 5],
    ["Equal", ["Subtract", "x", "y"], 1],
  ]);

  // Loading a single example collapses secondary rows cleanly.
  editor.setSingleExpression("x^2-4=0");
  assert.equal(editor.getRowCount(), 1);
  assert.equal(editor.getRowLatex(0), "x^2-4=0");
  editor.destroy();
});

test("MultiRowWebEditor emits debounced snapshots only after idle period", async () => {
  const ce = new ComputeEngine();
  const emitted = [];
  let parseCount = 0;

  const editor = new MultiRowWebEditor({
    debounceMs: 25,
    parser: {
      parse(latex) {
        parseCount += 1;
        return ce.parse(latex, { form: "raw" }).json;
      },
    },
    createRowAdapter: (initial) => makeFakeRow(initial),
    onContentChange: (snap) => emitted.push(snap),
  });

  editor.insertTemplate("x");
  editor.insertTemplate("+");
  editor.insertTemplate("2");
  assert.equal(parseCount, 0);
  assert.equal(emitted.length, 0);

  await new Promise((resolve) => setTimeout(resolve, 60));
  assert.equal(parseCount, 1);
  assert.equal(emitted.length, 1);
  assert.equal(emitted[0].rows[0].latex, "x+2");
  assert.deepEqual(emitted[0].rows[0].mathjson, ["Add", "x", 2]);
  editor.destroy();
});
