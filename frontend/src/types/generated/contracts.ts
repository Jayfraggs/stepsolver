// AUTO-GENERATED FILE — DO NOT EDIT BY HAND.
// Regenerate with: npm run contracts:generate

export const KNOWN_SCHEMA_VERSION = 1 as const;

export const FEATURE_IDS = [
  "arith",
  "fraction",
  "mixed_number",
  "power",
  "root",
  "percent",
  "pi_e",
  "infinity",
  "abs",
  "factorial",
  "inequality",
  "equation",
  "system",
  "log",
  "ln_exp",
  "trig",
  "trig_reciprocal",
  "trig_inverse",
  "hyperbolic",
  "hyperbolic_inverse",
  "degrees",
  "dms",
  "function_def",
  "sign",
  "list",
  "subscript",
  "sequence",
  "limit",
  "limit_one_sided",
  "derivative",
  "derivative_var",
  "derivative_nth",
  "integral",
  "integral_definite",
  "sum",
  "ode",
  "combinatorics",
  "complex",
  "conjugate",
  "matrix",
  "determinant",
  "graph",
] as const;

export type FeatureId = (typeof FEATURE_IDS)[number];

export const SOLVER_STATUSES = [
  "exact",
  "numeric",
  "divergent",
  "undefined",
  "singular",
  "unsolved",
] as const;

export type SolverStatus = (typeof SOLVER_STATUSES)[number];

export const EXPLANATION_COMPLETENESS_VALUES = [
  "complete",
  "partial",
  "answer_only",
  "not_requested",
] as const;

export type ExplanationCompleteness = (typeof EXPLANATION_COMPLETENESS_VALUES)[number];

export type SolutionDomain = "real" | "complex";
export type AngleMode = "rad";

export interface CapabilityLimits {
  readonly max_rows: number;
  readonly request_bytes: number;
  readonly expression_characters: number;
  readonly ast_nodes: number;
  readonly ast_depth: number;
  readonly symbols: number;
  readonly matrix_rows: number;
  readonly matrix_columns: number;
  readonly steps: number;
}

export type FeatureMap = Readonly<Partial<Record<FeatureId, boolean>>>;

export interface CapabilitiesPayload {
  readonly schema_version: number;
  readonly engine_version: string;
  readonly limits: CapabilityLimits;
  readonly features: FeatureMap;
}

export type MathJsonPrimitive = string | number | boolean | null;
export type MathJsonNode =
  | MathJsonPrimitive
  | readonly MathJsonNode[]
  | { readonly [key: string]: MathJsonNode };

export interface ProblemRequestOptions {
  readonly domain?: SolutionDomain;
  readonly variable?: string;
  readonly angle_mode?: AngleMode;
}

export interface ProblemRequest {
  readonly rows: readonly MathJsonNode[];
  readonly options?: ProblemRequestOptions;
}

export interface ExplanationPartPayload {
  readonly text: string | null;
  readonly latex: string | null;
}

export interface StepNotePayload {
  readonly label: string;
  readonly expression_ascii: string;
  readonly expression_latex: string;
}

export interface StepConstraintPayload {
  readonly explanation: string;
  readonly expression_ascii: string;
  readonly expression_latex: string;
}

export interface StepPayload {
  readonly number: number;
  readonly rule: string;
  readonly explanation: string;
  readonly explanation_parts: readonly ExplanationPartPayload[];
  readonly before_ascii: string;
  readonly after_ascii: string;
  readonly before_latex: string;
  readonly after_latex: string;
  readonly verification_method: string;
  readonly verification_detail: string;
  readonly notes: readonly StepNotePayload[];
  readonly introduced_constraints: readonly StepConstraintPayload[];
}

export interface MatrixPayload {
  readonly rows: readonly (readonly string[])[];
  readonly rows_latex: readonly (readonly string[])[];
  readonly row_count: number;
  readonly col_count: number;
  readonly ascii: string;
  readonly latex: string;
  readonly schema_version?: number;
}

export interface SolvePayload {
  readonly schema_version: number;
  readonly status: SolverStatus;
  readonly source: string;
  readonly formatted_ascii: string;
  readonly result_latex: string | null;
  readonly reason: string | null;
  readonly reason_code: string | null;
  readonly explanation_completeness: ExplanationCompleteness;
  readonly steps: readonly StepPayload[];
  readonly matrix_data: MatrixPayload | null;
  readonly scenes: readonly Readonly<Record<string, unknown>>[];
}

export interface PreviewPayload {
  readonly schema_version: number;
  readonly status: SolverStatus;
  readonly result_latex: string | null;
  readonly alternative_latex: string | null;
  readonly reason: string | null;
  readonly reason_code: string | null;
}

export interface ErrorDetail {
  readonly code: string;
  readonly message: string;
  readonly detail?: string | null;
}

export interface ErrorPayload {
  readonly schema_version: 1;
  readonly ok: false;
  readonly error: ErrorDetail;
}

export type AppOrigin = "engine" | "llm";

export interface SolveEnvelope {
  readonly origin: AppOrigin;
  readonly verified?: boolean;
  readonly payload: SolvePayload;
}

export interface PreviewEnvelope {
  readonly origin: "engine";
  readonly payload: PreviewPayload;
}
