import { PERFORMANCE_BUDGETS, type PerfMonitor } from "../perf/perfMonitor";
import type {
  GraphMarker,
  GraphResampleFn,
  GraphResponsePayload,
  GraphScenePayload,
  GraphSeries,
  GraphValueTableRow,
  GraphViewport,
  TraceReadout,
} from "./types";

export const DEFAULT_GRAPH_VIEWPORT: GraphViewport = {
  x_min: -10,
  x_max: 10,
  y_min: -10,
  y_max: 10,
};

export const GRAPH_FIRST_DRAW_BUDGET_MS = PERFORMANCE_BUDGETS.graphFirstDrawMs;
const RESAMPLE_DEBOUNCE_MS = 120;

export function explainGraphMarker(marker: GraphMarker): string {
  const coords = `(${marker.x.toFixed(3).replace(/\.?0+$/, "")}, ${marker.y.toFixed(3).replace(/\.?0+$/, "")})`;
  const detail = marker.analysis_ref ? ` — ${marker.analysis_ref}` : "";
  switch (marker.kind) {
    case "root":
      return `Root (zero) at ${coords}${detail}`;
    case "vertex":
    case "extremum":
      return `Vertex / local extremum at ${coords}${detail}`;
    case "hole":
      return `Removable discontinuity (hole) at ${coords}${detail}`;
    case "intersection":
      return `Intersection at ${coords}${detail}`;
    default:
      return `${marker.kind} at ${coords}${detail}`;
  }
}

export function evaluateSeriesAtX(series: GraphSeries, targetX: number): number | null {
  for (const segment of series.segments) {
    for (let i = 0; i < segment.length - 1; i += 1) {
      const p1 = segment[i];
      const p2 = segment[i + 1];
      if (!p1 || !p2) {
        continue;
      }
      const minX = Math.min(p1[0], p2[0]);
      const maxX = Math.max(p1[0], p2[0]);
      if (targetX >= minX && targetX <= maxX) {
        const span = p2[0] - p1[0];
        if (Math.abs(span) < 1e-12) {
          return p1[1];
        }
        const t = (targetX - p1[0]) / span;
        return p1[1] + t * (p2[1] - p1[1]);
      }
    }
  }
  return null;
}

export interface GraphViewerState {
  readonly expressions: readonly string[];
  readonly viewport: GraphViewport;
  readonly scene: GraphScenePayload | null;
  readonly fallbackSvg: string;
  readonly useSvgFallback: boolean;
  readonly isLoading: boolean;
  readonly errorMessage: string | null;
  readonly selectedMarkerIndex: number | null;
  readonly markerExplanation: string | null;
  readonly traceX: number | null;
  readonly traceReadout: TraceReadout | null;
  readonly showTable: boolean;
  readonly valueTable: readonly GraphValueTableRow[];
}

export interface GraphControllerOptions {
  readonly expressions?: readonly string[];
  readonly viewport?: GraphViewport;
  readonly resampleDebounceMs?: number;
  readonly fetchGraph?: GraphResampleFn;
  readonly perfMonitor?: PerfMonitor;
  readonly onStateChange?: (state: GraphViewerState) => void;
}

export class GraphViewerController {
  private expressions: string[];
  private viewport: GraphViewport;
  private scene: GraphScenePayload | null = null;
  private fallbackSvg = "";
  private useSvgFallback = false;
  private isLoading = false;
  private errorMessage: string | null = null;
  private selectedMarkerIndex: number | null = null;
  private traceX: number | null = null;
  private showTable = false;

  private readonly resampleDebounceMs: number;
  private readonly fetchGraph: GraphResampleFn | undefined;
  private readonly perfMonitor: PerfMonitor | undefined;
  private readonly onStateChange: ((state: GraphViewerState) => void) | undefined;

  private debounceTimer: ReturnType<typeof setTimeout> | null = null;
  private abortController: AbortController | null = null;
  private seq = 0;
  private readonly listeners = new Set<(state: GraphViewerState) => void>();

  public constructor(options: GraphControllerOptions = {}) {
    this.expressions = [...(options.expressions ?? ["y=x^2-4"])];
    this.viewport = options.viewport ?? DEFAULT_GRAPH_VIEWPORT;
    this.resampleDebounceMs = options.resampleDebounceMs ?? RESAMPLE_DEBOUNCE_MS;
    this.fetchGraph = options.fetchGraph;
    this.perfMonitor = options.perfMonitor;
    this.onStateChange = options.onStateChange;
  }

  public subscribe(listener: (state: GraphViewerState) => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  public getState(): GraphViewerState {
    const marker =
      this.selectedMarkerIndex !== null && this.scene
        ? (this.scene.markers[this.selectedMarkerIndex] ?? null)
        : null;
    return {
      expressions: [...this.expressions],
      viewport: this.viewport,
      scene: this.scene,
      fallbackSvg: this.fallbackSvg,
      useSvgFallback: this.useSvgFallback,
      isLoading: this.isLoading,
      errorMessage: this.errorMessage,
      selectedMarkerIndex: this.selectedMarkerIndex,
      markerExplanation: marker ? explainGraphMarker(marker) : null,
      traceX: this.traceX,
      traceReadout: this.computeTraceReadout(),
      showTable: this.showTable,
      valueTable: this.buildValueTable(9),
    };
  }

  public setSceneData(payload: GraphResponsePayload): void {
    this.perfMonitor?.markStart("graph_first_draw");
    this.scene = payload.scene;
    this.fallbackSvg = payload.fallback_svg;
    this.isLoading = false;
    this.errorMessage = null;
    this.emit();
    this.perfMonitor?.measureEnd("graph_first_draw", GRAPH_FIRST_DRAW_BUDGET_MS);
  }

  public setExpressions(nextExpressions: readonly string[]): void {
    const cleaned = nextExpressions.map((e) => e.trim()).filter((e) => e.length > 0);
    if (cleaned.length === 0) {
      return;
    }
    this.expressions = cleaned;
    this.selectedMarkerIndex = null;
    this.scheduleResample();
  }

  public addOverlayExpression(expression: string): void {
    const trimmed = expression.trim();
    if (!trimmed || this.expressions.includes(trimmed)) {
      return;
    }
    this.expressions = [...this.expressions, trimmed];
    this.scheduleResample();
  }

  public removeOverlayExpression(expression: string): void {
    if (this.expressions.length <= 1) {
      return;
    }
    this.expressions = this.expressions.filter((item) => item !== expression);
    this.selectedMarkerIndex = null;
    this.scheduleResample();
  }

  public zoomBy(factor: number): void {
    if (!(factor > 0)) {
      return;
    }
    const cx = (this.viewport.x_min + this.viewport.x_max) / 2;
    const cy = (this.viewport.y_min + this.viewport.y_max) / 2;
    const halfW = ((this.viewport.x_max - this.viewport.x_min) / 2) * factor;
    const halfH = ((this.viewport.y_max - this.viewport.y_min) / 2) * factor;
    this.viewport = {
      x_min: cx - halfW,
      x_max: cx + halfW,
      y_min: cy - halfH,
      y_max: cy + halfH,
    };
    this.emit();
    this.scheduleResample();
  }

  public panByFraction(dxFraction: number, dyFraction: number): void {
    const width = this.viewport.x_max - this.viewport.x_min;
    const height = this.viewport.y_max - this.viewport.y_min;
    const dx = dxFraction * width;
    const dy = dyFraction * height;
    this.viewport = {
      x_min: this.viewport.x_min + dx,
      x_max: this.viewport.x_max + dx,
      y_min: this.viewport.y_min + dy,
      y_max: this.viewport.y_max + dy,
    };
    this.emit();
    this.scheduleResample();
  }

  public resetViewport(): void {
    this.viewport = DEFAULT_GRAPH_VIEWPORT;
    this.selectedMarkerIndex = null;
    this.traceX = null;
    this.emit();
    this.scheduleResample();
  }

  public setTraceX(x: number | null): void {
    this.traceX = x;
    this.emit();
  }

  public stepTraceFraction(deltaFraction: number): void {
    const span = this.viewport.x_max - this.viewport.x_min;
    const baseX = this.traceX ?? (this.viewport.x_min + this.viewport.x_max) / 2;
    const nextX = Math.max(
      this.viewport.x_min,
      Math.min(this.viewport.x_max, baseX + deltaFraction * span),
    );
    this.setTraceX(nextX);
  }

  public selectMarker(index: number | null): void {
    this.selectedMarkerIndex = index;
    this.emit();
  }

  public toggleValueTable(): void {
    this.showTable = !this.showTable;
    this.emit();
  }

  public setUseSvgFallback(enabled: boolean): void {
    this.useSvgFallback = enabled;
    this.emit();
  }

  public async resampleNow(): Promise<void> {
    if (!this.fetchGraph) {
      return;
    }
    this.clearTimers();
    this.abortController?.abort();
    const ac = new AbortController();
    this.abortController = ac;
    this.seq += 1;
    const mySeq = this.seq;
    this.isLoading = true;
    this.errorMessage = null;
    this.emit();

    try {
      const response = await this.fetchGraph(this.expressions, this.viewport, ac.signal);
      if (mySeq !== this.seq || ac.signal.aborted) {
        return;
      }
      this.setSceneData(response);
    } catch (error: unknown) {
      if (mySeq !== this.seq || ac.signal.aborted) {
        return;
      }
      this.isLoading = false;
      this.errorMessage = error instanceof Error ? error.message : "Unable to plot graph.";
      this.emit();
    }
  }

  public buildValueTable(count = 9): readonly GraphValueTableRow[] {
    if (!this.scene || this.scene.series.length === 0 || count < 2) {
      return [];
    }
    const { x_min: xMin, x_max: xMax } = this.viewport;
    const rows: GraphValueTableRow[] = [];
    for (let i = 0; i < count; i += 1) {
      const x = xMin + (i / (count - 1)) * (xMax - xMin);
      rows.push({
        x,
        values: this.scene.series.map((s) => evaluateSeriesAtX(s, x)),
      });
    }
    return rows;
  }

  public dispose(): void {
    this.clearTimers();
    this.abortController?.abort();
    this.abortController = null;
  }

  private scheduleResample(): void {
    if (!this.fetchGraph) {
      return;
    }
    this.clearTimers();
    this.debounceTimer = setTimeout(() => {
      void this.resampleNow();
    }, this.resampleDebounceMs);
  }

  private clearTimers(): void {
    if (this.debounceTimer !== null) {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = null;
    }
  }

  private computeTraceReadout(): TraceReadout | null {
    if (this.traceX === null || !this.scene) {
      return null;
    }
    const targetX = this.traceX;
    return {
      x: targetX,
      values: this.scene.series.map((s) => ({
        expression: s.expression,
        styleKey: s.style_key,
        y: evaluateSeriesAtX(s, targetX),
      })),
    };
  }

  private emit(): void {
    const next = this.getState();
    this.onStateChange?.(next);
    for (const listener of this.listeners) {
      listener(next);
    }
  }
}
