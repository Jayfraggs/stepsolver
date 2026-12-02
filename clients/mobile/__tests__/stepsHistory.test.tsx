import React from "react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fireEvent, render } from "@testing-library/react-native";
import {
  FALLBACK_RULE_COPY,
  HistorySheet,
  InMemorySqliteExecutor,
  RULE_COPY,
  SQLITE_HISTORY_SCHEMA_VERSION,
  SolutionStepsScreen,
  SqliteHistoryStore,
  buildHistoryEntryFromSolve,
  formatCompletenessNotice,
  resolveRuleCopy,
  type HistoryEntry,
  type SolvePayload,
  type StepPayload,
} from "../src";

const goldenRules = JSON.parse(
  readFileSync(resolve(__dirname, "../fixtures/golden_rules.json"), "utf8"),
) as readonly string[];

function makeStep(number: number, rule = "Evaluate the arithmetic"): StepPayload {
  return {
    number,
    rule,
    explanation: `Execute operation ${String(number)}.`,
    explanation_parts: [
      { text: `Execute operation ${String(number)} on `, latex: null },
      { text: null, latex: `x + ${String(number)}` },
    ],
    before_ascii: `x+${String(number - 1)}`,
    after_ascii: `x+${String(number)}`,
    before_latex: `x + ${String(number - 1)}`,
    after_latex: `x + ${String(number)}`,
    verification_method: "sympy_equivalence",
    verification_detail: "Verified symbolically",
    notes: [{ label: "Identity", expression_ascii: "a+0=a", expression_latex: "a + 0 = a" }],
    introduced_constraints: [
      { explanation: "Nonzero denominator", expression_ascii: "x != 0", expression_latex: "x \\ne 0" },
    ],
  };
}

function makeSolvePayload(
  steps: readonly StepPayload[],
  completeness: SolvePayload["explanation_completeness"] = "complete",
): SolvePayload {
  return {
    schema_version: 1,
    status: "exact",
    source: "12+7*3",
    formatted_ascii: "33",
    result_latex: "33",
    reason: null,
    reason_code: null,
    explanation_completeness: completeness,
    steps,
    matrix_data: null,
    scenes: [],
  };
}

describe("M07 ruleCopy + SQLite migrations + offline HistoryStore", () => {
  test("covers 100% of golden_rules.json and safely falls back for unknown rule ids", () => {
    for (const ruleId of goldenRules) {
      expect(RULE_COPY[ruleId]).toBeDefined();
      expect(RULE_COPY[ruleId]?.title.length).toBeGreaterThan(0);
    }
    expect(resolveRuleCopy("Nonexistent_Future_Rule_99")).toEqual(FALLBACK_RULE_COPY);
    expect(resolveRuleCopy("Nonexistent_Future_Rule_99").title).toBe("Next step");
    expect(formatCompletenessNotice("partial")).toContain("Partial");
    expect(formatCompletenessNotice("answer_only")).toContain("Answer only");
    expect(formatCompletenessNotice("complete")).toBeNull();
  });

  test("migrates v1 SQLite database to v2 preserving rows and supports offline search/pin/delete/reopen", async () => {
    const sqlite = new InMemorySqliteExecutor();
    // Simulate a legacy v1 database already populated before upgrading to v2.
    await sqlite.executeSql("CREATE TABLE IF NOT EXISTS history_entries (v1)");
    await sqlite.executeSql("PRAGMA user_version = 1");
    sqlite.table.set("legacy-1", {
      id: "legacy-1",
      latex: "x+1=2",
      rows_json: JSON.stringify([["Equal", ["Add", "x", 1], 2]]),
      options_json: JSON.stringify({ angle_mode: "rad" }),
      steps_json: JSON.stringify([makeStep(1, "Subtract the constant from both sides")]),
      result_latex: "x = 1",
      formatted_ascii: "x = 1",
      status: "exact",
      origin: "engine",
      verified: 0,
      schema_version: 1,
      timestamp_ms: 1000,
      pinned: 0,
    });

    const store = new SqliteHistoryStore(sqlite);
    const migratedVersion = await store.migrate();
    expect(migratedVersion).toBe(SQLITE_HISTORY_SCHEMA_VERSION);
    expect(sqlite.columns.has("explanation_completeness")).toBe(true);
    expect(sqlite.indexes.has("idx_history_pinned_ts")).toBe(true);

    // Save a new solved problem offline and verify query/pin/delete/reopen.
    const steps64 = Array.from({ length: 64 }, (_, idx) => makeStep(idx + 1));
    const freshEntry = buildHistoryEntryFromSolve({
      id: "arith-64",
      latex: "12+7\\cdot3",
      rows: [["Add", 12, ["Multiply", 7, 3]]],
      timestampMs: 2000,
      payload: makeSolvePayload(steps64, "partial"),
    });
    await store.save(freshEntry);

    let list = await store.list();
    expect(list.map((e) => e.id)).toEqual(["arith-64", "legacy-1"]);

    await store.togglePin("legacy-1");
    list = await store.list();
    expect(list.map((e) => e.id)).toEqual(["legacy-1", "arith-64"]);

    const searched = await store.list("33");
    expect(searched.map((e) => e.id)).toEqual(["arith-64"]);

    const reopened = await store.getById("arith-64");
    expect(reopened?.steps).toHaveLength(64);
    expect(reopened?.explanation_completeness).toBe("partial");
    expect(reopened?.result_latex).toBe("33");

    expect(await store.remove("legacy-1")).toBe(true);
    expect((await store.list()).map((e) => e.id)).toEqual(["arith-64"]);
  });
});

describe("M07 SolutionStepsScreen & HistorySheet components", () => {
  test("renders 64 steps, unknown rule fallback, progressive mode, collapse, method picker, and copy/share", () => {
    const steps = Array.from({ length: 64 }, (_, i) =>
      makeStep(i + 1, i === 0 ? "Future_Experimental_Rule" : "Evaluate the arithmetic"),
    );
    const payload = makeSolvePayload(steps, "answer_only");
    const onSelectMethod = jest.fn();
    const onCopyText = jest.fn();
    const onCopyLatex = jest.fn();
    const onShare = jest.fn();

    const screen = render(
      React.createElement(SolutionStepsScreen, {
        solvePayload: payload,
        initialMode: "progressive",
        alternativeMethods: ["Factoring", "Quadratic formula"],
        selectedMethod: "Factoring",
        onSelectMethod,
        onCopyText,
        onCopyLatex,
        onShare,
      }),
    );

    expect(screen.getByTestId("completeness-notice")).toBeDefined();
    expect(screen.getByTestId("step-card-1")).toBeDefined();
    expect(screen.queryByTestId("step-card-2")).toBeNull();
    expect(screen.getByTestId("step-toggle-1").props.accessibilityLabel).toBe("Step 1: Next step");

    // Advance progressive reveal -> reveals step 2.
    fireEvent.press(screen.getByTestId("steps-next-button"));
    expect(screen.getByTestId("step-card-2")).toBeDefined();

    // Collapse step 1 -> hides body.
    expect(screen.getByTestId("step-body-1")).toBeDefined();
    fireEvent.press(screen.getByTestId("step-toggle-1"));
    expect(screen.queryByTestId("step-body-1")).toBeNull();

    // Switch to all steps -> renders all 64 steps cleanly.
    fireEvent.press(screen.getByTestId("steps-mode-toggle"));
    expect(screen.getByTestId("step-card-64")).toBeDefined();

    fireEvent.press(screen.getByTestId("method-option-Quadratic formula"));
    expect(onSelectMethod).toHaveBeenCalledWith("Quadratic formula");

    fireEvent.press(screen.getByTestId("copy-steps-text"));
    expect(onCopyText).toHaveBeenCalledTimes(1);
    fireEvent.press(screen.getByTestId("copy-steps-latex"));
    expect(onCopyLatex).toHaveBeenCalledTimes(1);
    fireEvent.press(screen.getByTestId("share-steps-button"));
    expect(onShare).toHaveBeenCalledTimes(1);
  });

  test("HistorySheet searches, pins, deletes, and opens entries offline", () => {
    const entry: HistoryEntry = buildHistoryEntryFromSolve({
      id: "h-1",
      latex: "12+7\\cdot3",
      rows: [["Add", 12, ["Multiply", 7, 3]]],
      payload: makeSolvePayload([makeStep(1)]),
      timestampMs: 5000,
    });
    const onSearchChange = jest.fn();
    const onOpenEntry = jest.fn();
    const onTogglePin = jest.fn();
    const onDeleteEntry = jest.fn();

    const screen = render(
      React.createElement(HistorySheet, {
        entries: [entry],
        searchQuery: "",
        offline: true,
        onSearchChange,
        onOpenEntry,
        onTogglePin,
        onDeleteEntry,
      }),
    );

    expect(screen.getByTestId("history-offline-badge")).toBeDefined();
    fireEvent.changeText(screen.getByTestId("history-search-input"), "12+");
    expect(onSearchChange).toHaveBeenCalledWith("12+");

    fireEvent.press(screen.getByTestId("history-open-h-1"));
    expect(onOpenEntry).toHaveBeenCalledWith(entry);

    fireEvent.press(screen.getByTestId("history-pin-h-1"));
    expect(onTogglePin).toHaveBeenCalledWith("h-1");

    fireEvent.press(screen.getByTestId("history-delete-h-1"));
    expect(onDeleteEntry).toHaveBeenCalledWith("h-1");
  });
});
