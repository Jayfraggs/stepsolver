import assert from "node:assert/strict";
import test from "node:test";

import {
  DEFAULT_GRAPH_VIEWPORT,
  GRAPH_FIRST_DRAW_BUDGET_MS,
  GraphViewerController,
  evaluateSeriesAtX,
  explainGraphMarker,
} from "../src/stepsolver/web_assets/graph.mjs";
import { PerfMonitor } from "../src/stepsolver/web_assets/keypad.mjs";

function makeQuadraticPayload(viewport = DEFAULT_GRAPH_VIEWPORT) {
  const seg = [];
  for (let i = 0; i <= 20; i += 1) {
    const x = -5 + i * 0.5;
    seg.push([x, x * x - 4]);
  }
  return {
    scene: {
      version: 1,
      viewport,
      series: [
        {
          expression: "y=x^2-4",
          style_key: 0,
          segments: [seg],
          line_style: "solid",
          kind: "curve",
        },
      ],
      markers: [
        { kind: "root", x: -2, y: 0, exactness: "exact", analysis_ref: "root at x=-2" },
        { kind: "root", x: 2, y: 0, exactness: "exact", analysis_ref: "root at x=2" },
        { kind: "vertex", x: 0, y: -4, exactness: "exact", analysis_ref: "local extremum at x=0" },
      ],
      annotations: [],
      scene_kind: "cartesian_2d",
    },
    fallback_svg: '<svg xmlns="http://www.w3.org/2000/svg"><polyline points="0,0 10,10"/></svg>',
  };
}

function makePolePayload(viewport = DEFAULT_GRAPH_VIEWPORT) {
  return {
    scene: {
      version: 1,
      viewport,
      series: [
        {
          expression: "1/(x-2)",
          style_key: 0,
          segments: [
            [
              [-2, -0.25],
              [0, -0.5],
              [1.5, -2],
            ],
            [
              [2.5, 2],
              [3, 1],
              [6, 0.25],
            ],
          ],
          line_style: "solid",
          kind: "curve",
        },
      ],
      markers: [],
      annotations: [{ kind: "asymptote", x1: 2, y1: -10, x2: 2, y2: 10, label: "x = 2" }],
      scene_kind: "cartesian_2d",
    },
    fallback_svg: '<svg xmlns="http://www.w3.org/2000/svg"><line x1="2" y1="0" x2="2" y2="10"/></svg>',
  };
}

test("GraphViewerController plots y=x^2-4 with roots, vertex, trace readout, value table, and <300ms draw budget", () => {
  const perfMonitor = new PerfMonitor();
  const controller = new GraphViewerController({
    expressions: ["y=x^2-4"],
    perfMonitor,
  });

  controller.setSceneData(makeQuadraticPayload());
  const state = controller.getState();

  assert.equal(state.scene?.markers.length, 3);
  controller.selectMarker(0);
  assert.match(controller.getState().markerExplanation ?? "", /Root \(zero\) at \(-2, 0\)/);
  controller.selectMarker(2);
  assert.match(controller.getState().markerExplanation ?? "", /Vertex \/ local extremum at \(0, -4\)/);

  controller.setTraceX(2);
  const trace = controller.getState().traceReadout;
  assert.ok(trace);
  assert.equal(trace.x, 2);
  assert.equal(trace.values[0]?.y, 0);

  controller.toggleValueTable();
  const afterTable = controller.getState();
  assert.equal(afterTable.showTable, true);
  assert.equal(afterTable.valueTable.length, 9);

  const firstDrawRecords = perfMonitor.getEntries().filter((r) => r.name === "graph_first_draw");
  assert.equal(firstDrawRecords.length, 1);
  assert.equal(firstDrawRecords[0]?.budgetMs, GRAPH_FIRST_DRAW_BUDGET_MS);
  assert.ok((firstDrawRecords[0]?.durationMs ?? Infinity) < 300);

  controller.dispose();
});

test("GraphViewerController preserves 1/(x-2) pole gap & asymptote annotation and supports SVG fallback", () => {
  const controller = new GraphViewerController({ expressions: ["1/(x-2)"] });
  controller.setSceneData(makePolePayload());

  const state = controller.getState();
  const series = state.scene?.series[0];
  assert.ok(series);
  assert.equal(series.segments.length, 2);
  assert.equal(evaluateSeriesAtX(series, 2), null);
  assert.equal(evaluateSeriesAtX(series, 3), 1);
  assert.equal(state.scene?.annotations[0]?.label, "x = 2");

  controller.setUseSvgFallback(true);
  assert.equal(controller.getState().useSvgFallback, true);
  assert.match(controller.getState().fallbackSvg, /<svg/);
  assert.match(explainGraphMarker({ kind: "hole", x: 1, y: 2, analysis_ref: "x=1" }), /Removable discontinuity/);
  controller.dispose();
});

test("GraphViewerController keeps cached scene during zoom/pan and debounces resample + multi-function overlay", async () => {
  const calls = [];
  const controller = new GraphViewerController({
    expressions: ["y=x^2-4"],
    resampleDebounceMs: 25,
    fetchGraph: async (expressions, viewport) => {
      calls.push({ expressions: [...expressions], viewport });
      return makeQuadraticPayload(viewport);
    },
  });

  await controller.resampleNow();
  assert.equal(calls.length, 1);

  controller.zoomBy(0.5);
  controller.panByFraction(0.25, 0);
  // Cached segments stay rendered immediately while viewport updates before debounce fires
  const midState = controller.getState();
  assert.ok(midState.scene !== null);
  assert.equal(midState.viewport.x_min, -2.5);
  assert.equal(midState.viewport.x_max, 7.5);
  assert.equal(calls.length, 1);

  await new Promise((r) => setTimeout(r, 60));
  assert.equal(calls.length, 2);

  controller.addOverlayExpression("2*x");
  await new Promise((r) => setTimeout(r, 60));
  assert.equal(calls.length, 3);
  assert.deepEqual(calls[2]?.expressions, ["y=x^2-4", "2*x"]);

  controller.dispose();
});
