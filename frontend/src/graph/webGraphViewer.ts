import type { PerfMonitor } from "../perf/perfMonitor";
import { GraphViewerController, type GraphViewerState } from "./graphController";
import type { GraphResampleFn, GraphViewport } from "./types";

const SVG_NS = "http://www.w3.org/2000/svg";
const SERIES_COLORS = ["#c91f32", "#1d4ed8", "#047857", "#9333ea", "#b45309"] as const;
const SVG_W = 640;
const SVG_H = 380;

function svgEl<K extends keyof SVGElementTagNameMap>(
  doc: Document,
  tag: K,
  attrs: Readonly<Record<string, string>>,
): SVGElementTagNameMap[K] {
  const el = doc.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, v);
  }
  return el;
}

export interface MountWebGraphOptions {
  readonly container: HTMLElement;
  readonly doc?: Document;
  readonly initialExpressions?: readonly string[];
  readonly fetchGraph?: GraphResampleFn;
  readonly perfMonitor?: PerfMonitor;
}

export interface MountedWebGraphViewer {
  readonly controller: GraphViewerController;
  plotExpressions(expressions: readonly string[]): void;
  destroy(): void;
}

function mapX(x: number, vp: GraphViewport): number {
  return ((x - vp.x_min) / (vp.x_max - vp.x_min)) * SVG_W;
}

function mapY(y: number, vp: GraphViewport): number {
  return SVG_H - ((y - vp.y_min) / (vp.y_max - vp.y_min)) * SVG_H;
}

export function mountWebGraphViewer(options: MountWebGraphOptions): MountedWebGraphViewer {
  const doc = options.doc ?? options.container.ownerDocument;
  const root = options.container;

  const toolbar = doc.createElement("div");
  toolbar.className = "graph-toolbar";

  const exprInput = doc.createElement("input");
  exprInput.type = "text";
  exprInput.className = "graph-expr-input";
  exprInput.setAttribute("aria-label", "Add function to overlay");
  exprInput.placeholder = "Overlay e.g. 2*x";

  const addBtn = doc.createElement("button");
  addBtn.type = "button";
  addBtn.className = "graph-btn";
  addBtn.textContent = "+ Overlay";

  const zoomInBtn = doc.createElement("button");
  zoomInBtn.type = "button";
  zoomInBtn.className = "graph-btn";
  zoomInBtn.textContent = "Zoom +";

  const zoomOutBtn = doc.createElement("button");
  zoomOutBtn.type = "button";
  zoomOutBtn.className = "graph-btn";
  zoomOutBtn.textContent = "Zoom -";

  const panLeftBtn = doc.createElement("button");
  panLeftBtn.type = "button";
  panLeftBtn.className = "graph-btn";
  panLeftBtn.textContent = "←";
  panLeftBtn.setAttribute("aria-label", "Pan left");

  const panRightBtn = doc.createElement("button");
  panRightBtn.type = "button";
  panRightBtn.className = "graph-btn";
  panRightBtn.textContent = "→";
  panRightBtn.setAttribute("aria-label", "Pan right");

  const resetBtn = doc.createElement("button");
  resetBtn.type = "button";
  resetBtn.className = "graph-btn";
  resetBtn.textContent = "Reset";

  const tableBtn = doc.createElement("button");
  tableBtn.type = "button";
  tableBtn.className = "graph-btn";
  tableBtn.textContent = "Table";

  const fallbackBtn = doc.createElement("button");
  fallbackBtn.type = "button";
  fallbackBtn.className = "graph-btn";
  fallbackBtn.textContent = "SVG Fallback";

  toolbar.append(
    exprInput,
    addBtn,
    panLeftBtn,
    panRightBtn,
    zoomInBtn,
    zoomOutBtn,
    resetBtn,
    tableBtn,
    fallbackBtn,
  );

  const legend = doc.createElement("div");
  legend.className = "graph-legend";

  const canvasHost = doc.createElement("div");
  canvasHost.className = "graph-canvas-host";
  canvasHost.setAttribute("dir", "ltr");

  const traceSlider = doc.createElement("input");
  traceSlider.type = "range";
  traceSlider.className = "graph-trace-slider";
  traceSlider.min = "0";
  traceSlider.max = "100";
  traceSlider.value = "50";
  traceSlider.setAttribute("aria-label", "Trace crosshair along x axis");

  const readoutEl = doc.createElement("div");
  readoutEl.className = "graph-readout";
  readoutEl.setAttribute("aria-live", "polite");

  const markerPanel = doc.createElement("div");
  markerPanel.className = "graph-marker-panel";

  const tableHost = doc.createElement("div");
  tableHost.className = "graph-table-host hidden";

  root.replaceChildren(toolbar, legend, canvasHost, traceSlider, readoutEl, markerPanel, tableHost);

  const renderState = (state: GraphViewerState): void => {
    legend.replaceChildren();
    state.expressions.forEach((expr, idx) => {
      const chip = doc.createElement("span");
      chip.className = "graph-legend-item";
      const color = SERIES_COLORS[idx % SERIES_COLORS.length] ?? "#c91f32";
      chip.style.borderLeftColor = color;
      chip.textContent = expr;
      legend.append(chip);
    });

    if (state.errorMessage) {
      readoutEl.textContent = state.errorMessage;
    } else if (state.traceReadout) {
      const vals = state.traceReadout.values
        .map((v) => `${v.expression}: ${v.y === null ? "undef" : v.y.toFixed(3)}`)
        .join(" | ");
      readoutEl.textContent = `Trace x = ${state.traceReadout.x.toFixed(3)} → ${vals}`;
    } else if (state.isLoading) {
      readoutEl.textContent = "Resampling viewport…";
    } else {
      readoutEl.textContent = "Tap a marker or drag slider to trace values.";
    }

    markerPanel.textContent = state.markerExplanation ?? "";

    if (state.useSvgFallback && state.fallbackSvg) {
      const fallbackFrame = doc.createElement("pre");
      fallbackFrame.className = "graph-fallback-svg-raw";
      fallbackFrame.setAttribute("data-testid", "graph-fallback-svg");
      fallbackFrame.textContent = state.fallbackSvg;
      canvasHost.replaceChildren(fallbackFrame);
    } else if (state.scene) {
      try {
        const vp = state.viewport;
        const svg = svgEl(doc, "svg", {
          viewBox: `0 0 ${String(SVG_W)} ${String(SVG_H)}`,
          class: "graph-svg",
          role: "img",
          "aria-label": `Graph of ${state.expressions.join(", ")}`,
        });

        const x0 = mapX(0, vp);
        const y0 = mapY(0, vp);
        svg.append(
          svgEl(doc, "line", { x1: "0", y1: String(y0), x2: String(SVG_W), y2: String(y0), stroke: "#94a3b8", "stroke-width": "1" }),
          svgEl(doc, "line", { x1: String(x0), y1: "0", x2: String(x0), y2: String(SVG_H), stroke: "#94a3b8", "stroke-width": "1" }),
        );

        for (const ann of state.scene.annotations) {
          if (ann.x1 != null && ann.y1 != null && ann.x2 != null && ann.y2 != null) {
            svg.append(
              svgEl(doc, "line", {
                x1: String(mapX(ann.x1, vp)),
                y1: String(mapY(ann.y1, vp)),
                x2: String(mapX(ann.x2, vp)),
                y2: String(mapY(ann.y2, vp)),
                stroke: "#64748b",
                "stroke-dasharray": "5,4",
                "stroke-width": "1.5",
              }),
            );
          }
        }

        for (const s of state.scene.series) {
          const color = SERIES_COLORS[s.style_key % SERIES_COLORS.length] ?? "#c91f32";
          for (const seg of s.segments) {
            if (seg.length < 2) continue;
            const pts = seg.map(([x, y]) => `${mapX(x, vp).toFixed(2)},${mapY(y, vp).toFixed(2)}`).join(" ");
            svg.append(
              svgEl(doc, "polyline", {
                points: pts,
                fill: "none",
                stroke: color,
                "stroke-width": "2.4",
              }),
            );
          }
        }

        if (state.traceX !== null) {
          const tx = mapX(state.traceX, vp);
          svg.append(
            svgEl(doc, "line", {
              x1: String(tx),
              y1: "0",
              x2: String(tx),
              y2: String(SVG_H),
              stroke: "#18191c",
              "stroke-dasharray": "3,3",
              "stroke-width": "1",
            }),
          );
        }

        state.scene.markers.forEach((m, idx) => {
          const circle = svgEl(doc, "circle", {
            cx: String(mapX(m.x, vp)),
            cy: String(mapY(m.y, vp)),
            r: state.selectedMarkerIndex === idx ? "7" : "5",
            fill: m.kind === "hole" ? "#ffffff" : "#c91f32",
            stroke: "#18191c",
            "stroke-width": "1.6",
            role: "button",
            tabindex: "0",
            "aria-label": `${m.kind} marker at ${m.x.toFixed(2)}, ${m.y.toFixed(2)}`,
          });
          circle.addEventListener("click", () => {
            controller.selectMarker(idx);
          });
          svg.append(circle);
        });

        canvasHost.replaceChildren(svg);
      } catch {
        controller.setUseSvgFallback(true);
      }
    }

    tableHost.classList.toggle("hidden", !state.showTable);
    if (state.showTable) {
      const table = doc.createElement("table");
      table.className = "graph-value-table";
      for (const row of state.valueTable) {
        const tr = doc.createElement("tr");
        const tdX = doc.createElement("td");
        tdX.textContent = row.x.toFixed(2);
        tr.append(tdX);
        for (const val of row.values) {
          const tdY = doc.createElement("td");
          tdY.textContent = val === null ? "—" : val.toFixed(3);
          tr.append(tdY);
        }
        table.append(tr);
      }
      tableHost.replaceChildren(table);
    }
  };

  const controller = new GraphViewerController({
    ...(options.initialExpressions ? { expressions: options.initialExpressions } : {}),
    ...(options.fetchGraph ? { fetchGraph: options.fetchGraph } : {}),
    ...(options.perfMonitor ? { perfMonitor: options.perfMonitor } : {}),
    onStateChange: renderState,
  });

  addBtn.addEventListener("click", () => {
    if (exprInput.value.trim()) {
      controller.addOverlayExpression(exprInput.value);
      exprInput.value = "";
    }
  });
  zoomInBtn.addEventListener("click", () => {
    controller.zoomBy(0.6);
  });
  zoomOutBtn.addEventListener("click", () => {
    controller.zoomBy(1.6);
  });
  panLeftBtn.addEventListener("click", () => {
    controller.panByFraction(-0.2, 0);
  });
  panRightBtn.addEventListener("click", () => {
    controller.panByFraction(0.2, 0);
  });
  resetBtn.addEventListener("click", () => {
    controller.resetViewport();
  });
  tableBtn.addEventListener("click", () => {
    controller.toggleValueTable();
  });
  fallbackBtn.addEventListener("click", () => {
    controller.setUseSvgFallback(!controller.getState().useSvgFallback);
  });
  traceSlider.addEventListener("input", () => {
    const vp = controller.getState().viewport;
    const ratio = Number(traceSlider.value) / 100;
    controller.setTraceX(vp.x_min + ratio * (vp.x_max - vp.x_min));
  });

  if (options.fetchGraph) {
    void controller.resampleNow();
  }

  return {
    controller,
    plotExpressions(expressions: readonly string[]): void {
      controller.setExpressions(expressions);
      void controller.resampleNow();
    },
    destroy(): void {
      controller.dispose();
    },
  };
}
