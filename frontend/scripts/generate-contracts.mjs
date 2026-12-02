import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const rootDir = resolve(scriptDir, "..");
const schemaDir = resolve(rootDir, "contracts/schemas");
const outputFile = resolve(rootDir, "src/types/generated/contracts.ts");

function readSchema(name) {
  const path = resolve(schemaDir, `${name}.schema.json`);
  return JSON.parse(readFileSync(path, "utf8"));
}

const capabilitiesSchema = readSchema("capabilities");
const requestSchema = readSchema("request");
const solveSchema = readSchema("solve");
const previewSchema = readSchema("preview");
const errorSchema = readSchema("error");

const featureIds = Object.keys(capabilitiesSchema.properties.features.properties);
const schemaVersion = capabilitiesSchema.properties.schema_version.const;
const statuses = solveSchema.properties.status.enum;
const previewStatuses = previewSchema.properties.status.enum;
const completenessValues = solveSchema.properties.explanation_completeness.enum;
const domains = requestSchema.properties.options.properties.domain.enum;
const angleModes = requestSchema.properties.options.properties.angle_mode.enum;
const limitKeys = Object.keys(capabilitiesSchema.properties.limits.properties);

if (JSON.stringify(statuses) !== JSON.stringify(previewStatuses)) {
  throw new Error("solve.schema.json and preview.schema.json status enums diverged");
}

const lines = [
  "// AUTO-GENERATED FILE — DO NOT EDIT BY HAND.",
  "// Regenerate with: npm run contracts:generate",
  "",
  `export const KNOWN_SCHEMA_VERSION = ${schemaVersion} as const;`,
  "",
  "export const FEATURE_IDS = [",
  ...featureIds.map((id) => `  "${id}",`),
  "] as const;",
  "",
  "export type FeatureId = (typeof FEATURE_IDS)[number];",
  "",
  "export const SOLVER_STATUSES = [",
  ...statuses.map((s) => `  "${s}",`),
  "] as const;",
  "",
  "export type SolverStatus = (typeof SOLVER_STATUSES)[number];",
  "",
  "export const EXPLANATION_COMPLETENESS_VALUES = [",
  ...completenessValues.map((v) => `  "${v}",`),
  "] as const;",
  "",
  "export type ExplanationCompleteness = (typeof EXPLANATION_COMPLETENESS_VALUES)[number];",
  "",
  "export type SolutionDomain = " + domains.map((d) => `"${d}"`).join(" | ") + ";",
  "export type AngleMode = " + angleModes.map((m) => `"${m}"`).join(" | ") + ";",
  "",
  "export interface CapabilityLimits {",
  ...limitKeys.map((key) => `  readonly ${key}: number;`),
  "}",
  "",
  "export type FeatureMap = Readonly<Partial<Record<FeatureId, boolean>>>;",
  "",
  "export interface CapabilitiesPayload {",
  "  readonly schema_version: number;",
  "  readonly engine_version: string;",
  "  readonly limits: CapabilityLimits;",
  "  readonly features: FeatureMap;",
  "}",
  "",
  "export type MathJsonPrimitive = string | number | boolean | null;",
  "export type MathJsonNode =",
  "  | MathJsonPrimitive",
  "  | readonly MathJsonNode[]",
  "  | { readonly [key: string]: MathJsonNode };",
  "",
  "export interface ProblemRequestOptions {",
  "  readonly domain?: SolutionDomain;",
  "  readonly variable?: string;",
  "  readonly angle_mode?: AngleMode;",
  "}",
  "",
  "export interface ProblemRequest {",
  "  readonly rows: readonly MathJsonNode[];",
  "  readonly options?: ProblemRequestOptions;",
  "}",
  "",
  "export interface ExplanationPartPayload {",
  "  readonly text: string | null;",
  "  readonly latex: string | null;",
  "}",
  "",
  "export interface StepNotePayload {",
  "  readonly label: string;",
  "  readonly expression_ascii: string;",
  "  readonly expression_latex: string;",
  "}",
  "",
  "export interface StepConstraintPayload {",
  "  readonly explanation: string;",
  "  readonly expression_ascii: string;",
  "  readonly expression_latex: string;",
  "}",
  "",
  "export interface StepPayload {",
  "  readonly number: number;",
  "  readonly rule: string;",
  "  readonly explanation: string;",
  "  readonly explanation_parts: readonly ExplanationPartPayload[];",
  "  readonly before_ascii: string;",
  "  readonly after_ascii: string;",
  "  readonly before_latex: string;",
  "  readonly after_latex: string;",
  "  readonly verification_method: string;",
  "  readonly verification_detail: string;",
  "  readonly notes: readonly StepNotePayload[];",
  "  readonly introduced_constraints: readonly StepConstraintPayload[];",
  "}",
  "",
  "export interface MatrixPayload {",
  "  readonly rows: readonly (readonly string[])[];",
  "  readonly rows_latex: readonly (readonly string[])[];",
  "  readonly row_count: number;",
  "  readonly col_count: number;",
  "  readonly ascii: string;",
  "  readonly latex: string;",
  "  readonly schema_version?: number;",
  "}",
  "",
  "export interface SolvePayload {",
  "  readonly schema_version: number;",
  "  readonly status: SolverStatus;",
  "  readonly source: string;",
  "  readonly formatted_ascii: string;",
  "  readonly result_latex: string | null;",
  "  readonly reason: string | null;",
  "  readonly reason_code: string | null;",
  "  readonly explanation_completeness: ExplanationCompleteness;",
  "  readonly steps: readonly StepPayload[];",
  "  readonly matrix_data: MatrixPayload | null;",
  "  readonly scenes: readonly Readonly<Record<string, unknown>>[];",
  "}",
  "",
  "export interface PreviewPayload {",
  "  readonly schema_version: number;",
  "  readonly status: SolverStatus;",
  "  readonly result_latex: string | null;",
  "  readonly alternative_latex: string | null;",
  "  readonly reason: string | null;",
  "  readonly reason_code: string | null;",
  "}",
  "",
  "export interface ErrorDetail {",
  "  readonly code: string;",
  "  readonly message: string;",
  "  readonly detail?: string | null;",
  "}",
  "",
  "export interface ErrorPayload {",
  `  readonly schema_version: ${errorSchema.properties.schema_version.const};`,
  "  readonly ok: false;",
  "  readonly error: ErrorDetail;",
  "}",
  "",
  "export type AppOrigin = \"engine\" | \"llm\";",
  "",
  "export interface SolveEnvelope {",
  "  readonly origin: AppOrigin;",
  "  readonly verified?: boolean;",
  "  readonly payload: SolvePayload;",
  "}",
  "",
  "export interface PreviewEnvelope {",
  "  readonly origin: \"engine\";",
  "  readonly payload: PreviewPayload;",
  "}",
  "",
];

const generated = lines.join("\n");
const isCheck = process.argv.includes("--check");

if (isCheck) {
  let existing = "";
  try {
    existing = readFileSync(outputFile, "utf8");
  } catch {
    console.error(`Generated contracts file missing: ${outputFile}`);
    process.exit(1);
  }
  if (existing !== generated) {
    console.error("Contract drift detected: run `npm run contracts:generate`.");
    process.exit(1);
  }
  console.log("Contracts are up to date.");
} else {
  mkdirSync(dirname(outputFile), { recursive: true });
  writeFileSync(outputFile, generated, "utf8");
  console.log(`Generated ${outputFile} (${featureIds.length} FeatureIds).`);
}
