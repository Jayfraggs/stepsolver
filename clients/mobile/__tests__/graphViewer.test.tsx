import React, { act } from "react";
import { fireEvent, render } from "@testing-library/react-native";
import {
  DEFAULT_GRAPH_VIEWPORT,
  DEFAULT_SOFT_LIMITS,
  GRAPH_FIRST_DRAW_BUDGET_MS,
  GraphViewerController,
  KEYPAD_REGISTRY,
  NativeGraphViewer,
  PerfMonitor,
  evaluateSeriesAtX,
  isKeyEnabled,
  type CapabilitiesPayload,
  type GraphResponsePayload,
  type GraphViewport,
} from "../src";

function makeQuadraticPayload(viewport: GraphViewport = DEFAULT_GRAPH_VIEWPORT): GraphResponsePayload {
  const seg: (readonly [number, number])[] = [];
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
        { kind: "vertex", x: 0, y: -4, exactness: "exact", analysis_ref: "extremum at (0, -4)" },
      ],
      annotations: [],
      scene_kind: "function",
    },
    fallback_svg: '<svg xmlns="http://www.w3.org/2000/svg"><polyline points="0,0 10,10"/></svg>',
  };
}

function makePolePayload(viewport: GraphViewport = DEFAULT_GRAPH_VIEWPORT): GraphResponsePayload {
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
      scene_kind: "function",
    },
    fallback_svg: '<svg xmlns="http://www.w3.org/2000/svg"><line x1="2" y1="0" x2="2" y2="10"/></svg>',
  };
}

describe("M11 Optional Graph Viewer", () => {
  it("gates the graph_plot key behind capabilities.features.graph", () => {
    const graphKey = KEYPAD_REGISTRY.functions.find((k) => k.id === "graph_plot");
    expect(graphKey).toBeDefined();
    expect(graphKey?.featureId).toBe("graph");

    const disabledCaps: CapabilitiesPayload = {
      schema_version: 1,
      engine_version: "0.1.0",
      limits: { ...DEFAULT_SOFT_LIMITS },
      features: { graph: false },
    };
    const enabledCaps: CapabilitiesPayload = {
      ...disabledCaps,
      features: { graph: true },
    };

    expect(isKeyEnabled("graph", null)).toBe(false);
    expect(isKeyEnabled("graph", disabledCaps)).toBe(false);
    expect(isKeyEnabled("graph", enabledCaps)).toBe(true);
  });

  it("renders y=x^2-4 with roots, vertex tap explanation, trace readout, value table, and <300ms budget", async () => {
    const perfMonitor = new PerfMonitor();
    const fetchGraph = jest.fn((_exprs: readonly string[], viewport: GraphViewport) =>
      Promise.resolve(makeQuadraticPayload(viewport)),
    );

    const screen = render(
      <NativeGraphViewer
        initialExpressions={["y=x^2-4"]}
        fetchGraph={fetchGraph}
        perfMonitor={perfMonitor}
      />,
    );

    await act(async () => {
      await Promise.resolve();
    });

    fireEvent.press(screen.getByTestId("graph-marker-0"));
    expect(screen.getByTestId("graph-marker-explanation").props.children).toContain("Root (zero) at (-2, 0)");

    fireEvent.press(screen.getByTestId("graph-marker-2"));
    expect(screen.getByTestId("graph-marker-explanation").props.children).toContain(
      "Vertex / local extremum at (0, -4)",
    );

    fireEvent.press(screen.getByTestId("graph-trace-center"));
    expect(screen.getByTestId("graph-trace-readout").props.children).toContain("y=x^2-4: -4.000");

    fireEvent.press(screen.getByTestId("graph-table-toggle"));
    expect(screen.getByTestId("graph-value-table")).toBeTruthy();

    const drawEntries = perfMonitor.getEntries().filter((e) => e.name === "graph_first_draw");
    expect(drawEntries.length).toBe(1);
    expect(drawEntries[0]?.budgetMs).toBe(GRAPH_FIRST_DRAW_BUDGET_MS);
    expect(drawEntries[0]?.withinBudget).toBe(true);
  });

  it("renders 1/(x-2) pole segment break, asymptote, cached zoom/pan resample, multi-function overlay, and SVG fallback", async () => {
    jest.useFakeTimers();
    const fetchGraph = jest.fn(
      (exprs: readonly string[], viewport: GraphViewport): Promise<GraphResponsePayload> => {
        const payload = makePolePayload(viewport);
        if (exprs.length > 1) {
          return Promise.resolve({
            ...payload,
            scene: {
              ...payload.scene,
              series: [
                ...payload.scene.series,
                {
                  expression: exprs[1] ?? "2*x",
                  style_key: 1,
                  segments: [[[-4, -8], [4, 8]]] as const,
                  line_style: "solid",
                  kind: "curve",
                },
              ],
            },
          });
        }
        return Promise.resolve(payload);
      },
    );

    const controller = new GraphViewerController({
      expressions: ["1/(x-2)"],
      resampleDebounceMs: 60,
      fetchGraph,
    });

    const screen = render(<NativeGraphViewer controller={controller} />);
    await act(async () => {
      await controller.resampleNow();
    });

    const poleSeries = controller.getState().scene?.series[0];
    expect(poleSeries?.segments.length).toBe(2);
    expect(poleSeries ? evaluateSeriesAtX(poleSeries, 2) : -1).toBeNull();
    expect(poleSeries ? evaluateSeriesAtX(poleSeries, 3) : null).toBe(1);
    expect(controller.getState().scene?.annotations[0]?.label).toBe("x = 2");

    // Zoom + pan retain cached segments immediately and coalesce into one debounced resample
    fireEvent.press(screen.getByTestId("graph-zoom-in"));
    fireEvent.press(screen.getByTestId("graph-pan-right"));
    expect(controller.getState().scene?.series.length).toBe(1);
    expect(fetchGraph).toHaveBeenCalledTimes(1);

    await act(async () => {
      jest.advanceTimersByTime(80);
      await Promise.resolve();
    });
    expect(fetchGraph).toHaveBeenCalledTimes(2);

    // Add multi-function overlay
    fireEvent.changeText(screen.getByTestId("graph-overlay-input"), "2*x");
    fireEvent.press(screen.getByTestId("graph-overlay-add"));
    await act(async () => {
      jest.advanceTimersByTime(80);
      await Promise.resolve();
    });
    expect(fetchGraph).toHaveBeenCalledTimes(3);
    expect(controller.getState().expressions).toEqual(["1/(x-2)", "2*x"]);

    // Toggle deterministic SVG fallback
    fireEvent.press(screen.getByTestId("graph-svg-fallback-toggle"));
    expect(screen.getByTestId("graph-svg-fallback-box")).toBeTruthy();

    controller.dispose();
    jest.useRealTimers();
  });
});
