import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { ComputeEngine } from "@cortex-js/compute-engine";
import {
  KEYPAD_REGISTRY,
  adaptMathJson,
  adaptRowsToMathJson,
  collectMathJsonHeads,
  flattenKeys,
  type MathJsonNode,
} from "../src";
import { WebViewBridge } from "../src/bridge/WebViewBridge";

interface GoldenCaseFixture {
  readonly id: string;
  readonly feature: string;
  readonly rows: readonly string[];
  readonly op: string;
  readonly expected: string;
  readonly compare: string;
  readonly status: string;
}

const goldenCases = JSON.parse(
  readFileSync(resolve(__dirname, "../fixtures/golden_cases.json"), "utf8"),
) as readonly GoldenCaseFixture[];

describe("mathjsonAdapter + Appendix B golden conformance (mobile M05)", () => {
  const ce = new ComputeEngine();

  test("reshapes Matrix wrappers and bracket options into nested Lists", () => {
    const raw: MathJsonNode = [
      "Multiply",
      ["Matrix", ["List", ["List", 1, 2], ["List", 3, 4]], "'[]'"],
      ["Matrix", ["List", ["List", 0, 1], ["List", 1, 0]], "'[]'"],
    ];
    expect(adaptMathJson(raw)).toEqual([
      "Multiply",
      ["List", ["List", 1, 2], ["List", 3, 4]],
      ["List", ["List", 0, 1], ["List", 1, 0]],
    ]);
  });

  test("reshapes Lb to base-2 Log and comma Delimiter(Sequence) to List", () => {
    expect(adaptMathJson(["Lb", 8])).toEqual(["Log", 8, 2]);
    expect(adaptMathJson(["Delimiter", ["Sequence", 1, 2, 3], "','"])).toEqual(["List", 1, 2, 3]);
    expect(adaptMathJson(["D", ["Delimiter", ["Power", "x", 2]], "x"])).toEqual([
      "D",
      ["Delimiter", ["Power", "x", 2]],
      "x",
    ]);
  });

  test("passes unknown or semantic heads through without guessing", () => {
    const unknownNodes: readonly MathJsonNode[] = [
      ["Degrees", 30],
      ["OverBar", ["Add", 3, ["InvisibleOperator", 4, "i"]]],
      ["PseudoInverse", 0],
      ["Superminus", 0],
      ["__unit__", "rad"],
      ["Error", "'unexpected-command'", ["LatexString", "'\\binom'"]],
    ];
    for (const node of unknownNodes) {
      expect(adaptMathJson(node)).toEqual(node);
    }
  });

  test("adaptRowsToMathJson handles empty, single, and multi-row snapshots and integrates into WebViewBridge.getSubmissionPayload", () => {
    expect(adaptRowsToMathJson([])).toBeNull();
    expect(adaptRowsToMathJson([["Add", "x", 1]])).toEqual(["Add", "x", 1]);

    const bridge = new WebViewBridge(
      { sendRaw: jest.fn() },
      {},
      { warn: jest.fn(), error: jest.fn() },
    );
    bridge.handleRawMessage(
      JSON.stringify({
        v: 1,
        id: "c-1",
        type: "content",
        payload: {
          activeRow: 0,
          rows: [
            {
              index: 0,
              latex: "\\log_{2}(8)=3",
              mathjson: ["Equal", ["Lb", 8], 3],
              hasError: false,
              incomplete: false,
            },
            {
              index: 1,
              latex: "x-y=1",
              mathjson: ["Equal", ["Subtract", "x", "y"], 1],
              hasError: false,
              incomplete: false,
            },
          ],
        },
      }),
    );
    expect(bridge.getSubmissionPayload()).toEqual({
      latex: "\\begin{cases}\\log_{2}(8)=3\\\\x-y=1\\end{cases}",
      math_json: [
        "List",
        ["Equal", ["Log", 8, 2], 3],
        ["Equal", ["Subtract", "x", "y"], 1],
      ],
    });
    bridge.dispose();
  });

  test("collectMathJsonHeads collects unique heads in tree traversal order", () => {
    expect(
      collectMathJsonHeads(["Add", ["Lb", 8], ["Delimiter", ["Multiply", 2, "x"]]]),
    ).toEqual(["Add", "Lb", "Delimiter", "Multiply"]);
  });

  test("parses and adapts all 54 Appendix B golden fixtures without throwing", () => {
    expect(goldenCases).toHaveLength(54);
    for (const gc of goldenCases) {
      const rowNodes = gc.rows.map((r) => ce.parse(r, { form: "raw" }).json as MathJsonNode);
      const adapted = adaptRowsToMathJson(rowNodes);
      expect(adapted).not.toBeNull();
    }
  });

  test("generated docs/mobile/mathlive-heads-report.json matches all KEYPAD_REGISTRY templates and 54 golden cases", () => {
    const report = JSON.parse(
      readFileSync(resolve(__dirname, "../../../docs/mobile/mathlive-heads-report.json"), "utf8"),
    ) as {
      readonly templates: readonly unknown[];
      readonly goldenCases: readonly unknown[];
    };
    const templateKeys = flattenKeys(KEYPAD_REGISTRY).filter(
      (k) => k.action.kind === "insertTemplate",
    );
    expect(report.templates).toHaveLength(templateKeys.length);
    expect(report.goldenCases).toHaveLength(54);
  });
});
