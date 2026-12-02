import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import {
  FALLBACK_RULE_COPY,
  MemoryHistoryStore,
  RULE_COPY,
  StepsViewController,
  buildHistoryEntryFromSolve,
  formatCompletenessNotice,
  formatStepsAsLatex,
  formatStepsAsText,
  migrateHistoryRecordV1ToV2,
  resolveRuleCopy,
} from "../src/stepsolver/web_assets/keypad.mjs";

const goldenRules = JSON.parse(
  readFileSync(new URL("./fixtures/golden_rules.json", import.meta.url), "utf8"),
);

function makeStep(number, rule = "Evaluate the arithmetic") {
  return {
    number,
    rule,
    explanation: `Perform step ${number}.`,
    explanation_parts: [
      { text: `Perform step ${number} on `, latex: null },
      { text: null, latex: "x+1" },
    ],
    before_ascii: `step_${number - 1}`,
    after_ascii: `step_${number}`,
    before_latex: `x + ${number - 1}`,
    after_latex: `x + ${number}`,
    verification_method: "sympy_equivalence",
    verification_detail: "Verified",
    notes: [],
    introduced_constraints: [],
  };
}

test("RULE_COPY covers 100% of golden_rules.json and unknown rule ids fall back to 'Next step'", () => {
  for (const ruleId of goldenRules) {
    const entry = RULE_COPY[ruleId];
    assert.ok(entry, `Missing RULE_COPY entry for "${ruleId}"`);
    assert.ok(entry.title.length > 0);
    assert.ok(entry.simpleExplanation.length > 0);
  }
  assert.deepEqual(resolveRuleCopy("CompletelyUnknownFutureRuleId"), FALLBACK_RULE_COPY);
  assert.equal(resolveRuleCopy("CompletelyUnknownFutureRuleId").title, "Next step");
});

test("formatCompletenessNotice handles partial, answer_only, and complete payloads cleanly", () => {
  assert.ok(formatCompletenessNotice("partial")?.includes("Partial"));
  assert.ok(formatCompletenessNotice("answer_only")?.includes("Answer only"));
  assert.equal(formatCompletenessNotice("complete"), null);
});

test("StepsViewController handles 64-step progressive reveal, show-all, collapse, and copy formatting", () => {
  const steps = Array.from({ length: 64 }, (_, i) =>
    makeStep(i + 1, i === 0 ? "Unknown_Rule_42" : "Evaluate the arithmetic"),
  );
  const ctrl = new StepsViewController();

  const initial = ctrl.loadSteps(steps, { mode: "progressive" });
  assert.equal(initial.mode, "progressive");
  assert.equal(initial.visibleCount, 1);
  assert.equal(ctrl.getVisibleSteps(steps).length, 1);

  ctrl.nextStep();
  assert.equal(ctrl.getVisibleSteps(steps).length, 2);

  ctrl.toggleCollapsed(1);
  assert.equal(ctrl.getState().collapsedStepNumbers.has(1), true);

  const all = ctrl.showAll();
  assert.equal(all.visibleCount, 64);
  assert.equal(ctrl.getVisibleSteps(steps).length, 64);

  const textExport = formatStepsAsText(steps.slice(0, 2), "33");
  assert.ok(textExport.includes("1. Next step"));
  assert.ok(textExport.includes("Answer: 33"));

  const latexExport = formatStepsAsLatex(steps.slice(0, 2), "33");
  assert.ok(latexExport.includes("\\implies"));
  assert.ok(latexExport.includes("\\text{Answer: } 33"));
});

test("HistoryStore supports migration v1->v2, search, pin ordering, delete, and offline reopen", async () => {
  const migrated = migrateHistoryRecordV1ToV2({
    id: "legacy-1",
    rows: [["Equal", ["Add", "x", 1], 2]],
    steps: [makeStep(1)],
    result_latex: "x = 1",
    formatted_ascii: "x = 1",
    timestampMs: 1000,
  });
  assert.equal(migrated.explanation_completeness, "complete");
  assert.equal(migrated.origin, "engine");

  const store = new MemoryHistoryStore([migrated]);
  const newer = buildHistoryEntryFromSolve({
    id: "new-1",
    latex: "12+7\\cdot3",
    rows: [["Add", 12, ["Multiply", 7, 3]]],
    timestampMs: 2000,
    payload: {
      schema_version: 1,
      status: "exact",
      source: "12+7*3",
      formatted_ascii: "33",
      result_latex: "33",
      reason: null,
      reason_code: null,
      explanation_completeness: "complete",
      steps: [makeStep(1)],
      matrix_data: null,
      scenes: [],
    },
  });
  await store.save(newer);

  let listed = await store.list();
  assert.deepEqual(listed.map((e) => e.id), ["new-1", "legacy-1"]);

  // Pin legacy-1 -> sorted ahead of newer items.
  await store.togglePin("legacy-1");
  listed = await store.list();
  assert.deepEqual(listed.map((e) => e.id), ["legacy-1", "new-1"]);

  // Search query matches formatted_ascii / latex / result_latex.
  const searched = await store.list("33");
  assert.deepEqual(searched.map((e) => e.id), ["new-1"]);

  // Reopen offline by ID recovers full steps & metadata cleanly.
  const reopened = await store.getById("new-1");
  assert.equal(reopened?.steps.length, 1);
  assert.equal(reopened?.result_latex, "33");

  assert.equal(await store.remove("legacy-1"), true);
  assert.equal((await store.list()).length, 1);
});
