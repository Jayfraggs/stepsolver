export interface GraphViewport {
  readonly x_min: number;
  readonly x_max: number;
  readonly y_min: number;
  readonly y_max: number;
}

export interface GraphMarker {
  readonly kind: string;
  readonly x: number;
  readonly y: number;
  readonly exactness?: string;
  readonly analysis_ref?: string | null;
}

export interface GraphAnnotation {
  readonly kind: string;
  readonly x1?: number | null;
  readonly y1?: number | null;
  readonly x2?: number | null;
  readonly y2?: number | null;
  readonly label?: string | null;
}

export interface GraphSeries {
  readonly expression: string;
  readonly style_key: number;
  readonly segments: readonly (readonly (readonly [number, number])[])[];
  readonly line_style?: string;
  readonly kind?: string;
}

export interface GraphScenePayload {
  readonly version: number;
  readonly viewport: GraphViewport;
  readonly series: readonly GraphSeries[];
  readonly markers: readonly GraphMarker[];
  readonly annotations: readonly GraphAnnotation[];
  readonly scene_kind?: string;
}

export interface GraphResponsePayload {
  readonly scene: GraphScenePayload;
  readonly fallback_svg: string;
}

export interface TraceSeriesValue {
  readonly expression: string;
  readonly styleKey: number;
  readonly y: number | null;
}

export interface TraceReadout {
  readonly x: number;
  readonly values: readonly TraceSeriesValue[];
}

export interface GraphValueTableRow {
  readonly x: number;
  readonly values: readonly (number | null)[];
}

export type GraphResampleFn = (
  expressions: readonly string[],
  viewport: GraphViewport,
  signal: AbortSignal,
) => Promise<GraphResponsePayload>;
