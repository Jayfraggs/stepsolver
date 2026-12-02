import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { ComputeEngine } from "@cortex-js/compute-engine";
import {
  KEYPAD_REGISTRY,
  adaptMathJson,
  adaptRowsToMathJson,
  collectMathJsonHeads,
  flattenKeys,
} from "../src/stepsolver/web_assets/keypad.mjs";

const ce = new ComputeEngine();
const goldenCases = JSON.parse(
  readFileSync(new URL("./fixtures/golden_cases.json", import.meta.url), "utf8"),
);

test("adaptMathJson unwraps Matrix wrappers into nested Lists with before/after fixtures", () => {
  const raw = [
    "Multiply",
    ["Matrix", ["List", ["List", 1, 2], ["List", 3, 4]], "'[]'"],
    ["Matrix", ["List", ["List", 0, 1], ["List", 1, 0]], "'[]'"],
  ];
  assert.deepEqual(adaptMathJson(raw), [
    "Multiply",
    ["List", ["List", 1, 2], ["List", 3, 4]],
    ["List", ["List", 0, 1], ["List", 1, 0]],
  ]);
});

test("adaptMathJson reshapes binary logarithm Lb into Log(x, 2) and comma Sequences into List", () => {
  assert.deepEqual(adaptMathJson(["Lb", 8]), ["Log", 8, 2]);
  assert.deepEqual(adaptMathJson(["Delimiter", ["Sequence", 1, 2, 3], "','"]), ["List", 1, 2, 3]);
  // Scalar Delimiter inside derivatives must pass through unchanged for existing engine contracts.
  assert.deepEqual(adaptMathJson(["D", ["Delimiter", ["Power", "x", 2]], "x"]), [
    "D",
    ["Delimiter", ["Power", "x", 2]],
    "x",
  ]);
});

test("adaptMathJson passes unknown and semantic heads through unchanged", () => {
  const unknownNodes = [
    ["Degrees", 30],
    ["OverBar", ["Add", 3, ["InvisibleOperator", 4, "i"]]],
    ["PseudoInverse", 0],
    ["Superminus", 0],
    ["__unit__", "rad"],
    ["Error", "'unexpected-command'", ["LatexString", "'\\binom'"]],
  ];
  for (const node of unknownNodes) {
    assert.deepEqual(adaptMathJson(node), node);
  }
});

test("adaptRowsToMathJson handles empty, single-row, and multi-row systems", () => {
  assert.equal(adaptRowsToMathJson([]), null);
  assert.deepEqual(adaptRowsToMathJson([["Add", "x", 1]]), ["Add", "x", 1]);
  assert.deepEqual(
    adaptRowsToMathJson([
      ["Equal", ["Add", "x", "y"], 5],
      ["Equal", ["Subtract", "x", "y"], 1],
    ]),
    [
      "List",
      ["Equal", ["Add", "x", "y"], 5],
      ["Equal", ["Subtract", "x", "y"], 1],
    ],
  );
});

test("collectMathJsonHeads extracts all distinct nested heads cleanly", () => {
  const heads = collectMathJsonHeads(["Add", ["Lb", 8], ["Delimiter", ["Multiply", 2, "x"]]]);
  assert.deepEqual(heads, ["Add", "Lb", "Delimiter", "Multiply"]);
});

test("all 54 Appendix B golden cases are present and parseable via ComputeEngine + adapter", () => {
  assert.equal(goldenCases.length, 54);
  for (const gc of goldenCases) {
    const parsedRows = gc.rows.map((r) => ce.parse(r, { form: "raw" }).json);
    const adapted = adaptRowsToMathJson(parsedRows);
    assert.ok(adapted !== null, `Expected non-null adapted MathJSON for ${gc.id}`);
  }
});

test("generated docs/web/mathlive-heads-report.json covers every insertTemplate key in KEYPAD_REGISTRY", () => {
  const report = JSON.parse(
    readFileSync(new URL("../docs/web/mathlive-heads-report.json", import.meta.url), "utf8"),
  );
  const templateKeys = flattenKeys(KEYPAD_REGISTRY).filter(
    (k) => k.action.kind === "insertTemplate",
  );
  assert.equal(report.templates.length, templateKeys.length);
  assert.equal(report.goldenCases.length, 54);
});
