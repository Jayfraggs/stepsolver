import {
  SOLVER_STATUSES,
  type AppOrigin,
  type CapabilitiesPayload,
  type MathJsonNode,
  type PreviewPayload,
  type ProblemRequest,
  type ProblemRequestOptions,
  type SolvePayload,
  type SolverStatus,
} from "../types/generated/contracts";

export type CalcClientErrorCode =
  | "invalid_input"
  | "limit_exceeded"
  | "timeout"
  | "offline"
  | "aborted"
  | "http_error"
  | "invalid_response";

export class CalcServiceError extends Error {
  public readonly code: CalcClientErrorCode;
  public readonly detail: string | null;
  public readonly httpStatus: number | undefined;

  public constructor(
    code: CalcClientErrorCode,
    message: string,
    detail: string | null = null,
    httpStatus?: number,
  ) {
    super(message);
    this.name = "CalcServiceError";
    this.code = code;
    this.detail = detail;
    this.httpStatus = httpStatus;
  }
}

export interface NormalizedPreviewResult {
  readonly origin: "engine";
  readonly payload: PreviewPayload;
  readonly knownStatus: boolean;
  readonly rawStatus: string;
}

export interface NormalizedSolveResult {
  readonly origin: AppOrigin;
  /** Strictly honors explicit boolean from proxy/server; never inferred client-side. */
  readonly verified: boolean;
  readonly payload: SolvePayload;
  readonly knownStatus: boolean;
  readonly rawStatus: string;
}

export type FetchLike = (input: string, init?: RequestInit) => Promise<Response>;

export interface CalcClientConfig {
  readonly baseUrl?: string;
  readonly fetchImpl?: FetchLike;
  readonly previewTimeoutMs?: number;
  readonly solveTimeoutMs?: number;
}

export const DEFAULT_SOLVE_OPTIONS: ProblemRequestOptions = {
  angle_mode: "rad",
};

const KNOWN_STATUS_SET: ReadonlySet<string> = new Set(SOLVER_STATUSES);

export function isKnownSolverStatus(status: string): status is SolverStatus {
  return KNOWN_STATUS_SET.has(status);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function mapErrorCode(rawCode: string, httpStatus: number): CalcClientErrorCode {
  switch (rawCode) {
    case "invalid_input":
      return "invalid_input";
    case "limit_exceeded":
      return "limit_exceeded";
    case "timeout":
      return "timeout";
    default:
      if (httpStatus === 413) {
        return "limit_exceeded";
      }
      if (httpStatus === 408 || httpStatus === 504) {
        return "timeout";
      }
      if (httpStatus === 400 || httpStatus === 422) {
        return "invalid_input";
      }
      return "http_error";
  }
}

export function buildProblemRequest(
  rows: readonly MathJsonNode[],
  options: ProblemRequestOptions = {},
): ProblemRequest {
  return {
    rows,
    options: {
      angle_mode: "rad",
      ...(options.domain !== undefined ? { domain: options.domain } : {}),
      ...(options.variable !== undefined ? { variable: options.variable } : {}),
    },
  };
}

export function normalizePreviewResponse(raw: unknown): NormalizedPreviewResult {
  if (!isRecord(raw)) {
    throw new CalcServiceError("invalid_response", "Preview response must be an object");
  }
  const inner = isRecord(raw["payload"]) ? raw["payload"] : raw;
  const rawStatusValue = inner["status"];
  if (typeof rawStatusValue !== "string") {
    throw new CalcServiceError("invalid_response", "Preview payload missing status string");
  }
  const knownStatus = isKnownSolverStatus(rawStatusValue);
  const status: SolverStatus = knownStatus ? rawStatusValue : "unsolved";
  const schemaVersion = typeof inner["schema_version"] === "number" ? inner["schema_version"] : 1;
  const resultLatex = typeof inner["result_latex"] === "string" ? inner["result_latex"] : null;
  const alternativeLatex =
    typeof inner["alternative_latex"] === "string" ? inner["alternative_latex"] : null;
  const reason = typeof inner["reason"] === "string" ? inner["reason"] : null;
  const reasonCode = typeof inner["reason_code"] === "string" ? inner["reason_code"] : null;

  return {
    origin: "engine",
    knownStatus,
    rawStatus: rawStatusValue,
    payload: {
      schema_version: schemaVersion,
      status,
      result_latex: resultLatex,
      alternative_latex: alternativeLatex,
      reason: knownStatus
        ? reason
        : (reason ?? `Unsupported solver status: ${rawStatusValue}`),
      reason_code: reasonCode,
    },
  };
}

export function normalizeSolveResponse(raw: unknown): NormalizedSolveResult {
  if (!isRecord(raw)) {
    throw new CalcServiceError("invalid_response", "Solve response must be an object");
  }
  const rawOrigin = raw["origin"] === "llm" ? "llm" : "engine";
  const verified = raw["verified"] === true;
  const inner = isRecord(raw["payload"]) ? raw["payload"] : raw;

  const rawStatusValue = inner["status"];
  if (typeof rawStatusValue !== "string") {
    throw new CalcServiceError("invalid_response", "Solve payload missing status string");
  }
  const knownStatus = isKnownSolverStatus(rawStatusValue);
  const status: SolverStatus = knownStatus ? rawStatusValue : "unsolved";
  const schemaVersion = typeof inner["schema_version"] === "number" ? inner["schema_version"] : 1;
  const source = typeof inner["source"] === "string" ? inner["source"] : "";
  const formattedAscii =
    typeof inner["formatted_ascii"] === "string" ? inner["formatted_ascii"] : "";
  const resultLatex = typeof inner["result_latex"] === "string" ? inner["result_latex"] : null;
  const reason = typeof inner["reason"] === "string" ? inner["reason"] : null;
  const reasonCode = typeof inner["reason_code"] === "string" ? inner["reason_code"] : null;
  const completenessRaw = inner["explanation_completeness"];
  const explanationCompleteness =
    completenessRaw === "complete" ||
    completenessRaw === "partial" ||
    completenessRaw === "answer_only" ||
    completenessRaw === "not_requested"
      ? completenessRaw
      : "not_requested";
  const rawSteps = Array.isArray(inner["steps"])
    ? (inner["steps"] as readonly Record<string, unknown>[])
    : [];
  const rawScenes = Array.isArray(inner["scenes"])
    ? (inner["scenes"] as readonly Readonly<Record<string, unknown>>[])
    : [];
  const rawMatrix = isRecord(inner["matrix_data"]) ? inner["matrix_data"] : null;

  return {
    origin: rawOrigin,
    verified,
    knownStatus,
    rawStatus: rawStatusValue,
    payload: {
      schema_version: schemaVersion,
      status,
      source,
      formatted_ascii: formattedAscii,
      result_latex: resultLatex,
      reason: knownStatus
        ? reason
        : (reason ?? `Unsupported solver status: ${rawStatusValue}`),
      reason_code: reasonCode,
      explanation_completeness: explanationCompleteness,
      steps: rawSteps as unknown as SolvePayload["steps"],
      matrix_data: rawMatrix as unknown as SolvePayload["matrix_data"],
      scenes: rawScenes,
    },
  };
}

export class CalcClient {
  private readonly baseUrl: string;
  private readonly fetchImpl: FetchLike;
  private readonly previewTimeoutMs: number;
  private readonly solveTimeoutMs: number;

  public constructor(config: CalcClientConfig = {}) {
    this.baseUrl = (config.baseUrl ?? "").replace(/\/+$/, "");
    this.fetchImpl = config.fetchImpl ?? fetch;
    this.previewTimeoutMs = config.previewTimeoutMs ?? 4000;
    this.solveTimeoutMs = config.solveTimeoutMs ?? 12000;
  }

  public async capabilities(signal?: AbortSignal): Promise<CapabilitiesPayload> {
    const raw = await this.requestJson(
      `${this.baseUrl}/v1/capabilities`,
      { method: "GET" },
      this.previewTimeoutMs,
      signal,
    );
    if (!isRecord(raw) || !isRecord(raw["features"]) || !isRecord(raw["limits"])) {
      throw new CalcServiceError("invalid_response", "Invalid capabilities response");
    }
    return raw as unknown as CapabilitiesPayload;
  }

  public async preview(
    request: ProblemRequest,
    signal?: AbortSignal,
  ): Promise<NormalizedPreviewResult> {
    const body = JSON.stringify(buildProblemRequest(request.rows, request.options));
    const raw = await this.requestJson(
      `${this.baseUrl}/v1/preview`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
      },
      this.previewTimeoutMs,
      signal,
    );
    return normalizePreviewResponse(raw);
  }

  public async solve(
    request: ProblemRequest,
    signal?: AbortSignal,
  ): Promise<NormalizedSolveResult> {
    const body = JSON.stringify(buildProblemRequest(request.rows, request.options));
    const raw = await this.requestJson(
      `${this.baseUrl}/v1/solve`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
      },
      this.solveTimeoutMs,
      signal,
    );
    return normalizeSolveResponse(raw);
  }

  private async requestJson(
    url: string,
    init: RequestInit,
    timeoutMs: number,
    externalSignal?: AbortSignal,
  ): Promise<unknown> {
    if (externalSignal?.aborted) {
      throw new CalcServiceError("aborted", "Request aborted");
    }
    const controller = new AbortController();
    const timerState = { timedOut: false };

    const onExternalAbort = (): void => {
      controller.abort();
    };
    externalSignal?.addEventListener("abort", onExternalAbort, { once: true });

    const timeoutHandle = setTimeout(() => {
      timerState.timedOut = true;
      controller.abort();
    }, timeoutMs);

    try {
      const response = await this.fetchImpl(url, { ...init, signal: controller.signal });
      const text = await response.text();
      let decoded: unknown = null;
      if (text) {
        try {
          decoded = JSON.parse(text);
        } catch {
          throw new CalcServiceError(
            "invalid_response",
            "Server returned non-JSON payload",
            null,
            response.status,
          );
        }
      }

      if (isRecord(decoded) && decoded["ok"] === false && isRecord(decoded["error"])) {
        const errObj = decoded["error"];
        const rawCode = typeof errObj["code"] === "string" ? errObj["code"] : "http_error";
        const msg =
          typeof errObj["message"] === "string" ? errObj["message"] : "Request failed";
        const detail = typeof errObj["detail"] === "string" ? errObj["detail"] : null;
        throw new CalcServiceError(mapErrorCode(rawCode, response.status), msg, detail, response.status);
      }

      if (!response.ok) {
        throw new CalcServiceError(
          mapErrorCode("http_error", response.status),
          `HTTP ${String(response.status)} from calc proxy`,
          null,
          response.status,
        );
      }

      return decoded;
    } catch (error: unknown) {
      if (error instanceof CalcServiceError) {
        throw error;
      }
      if (timerState.timedOut) {
        throw new CalcServiceError("timeout", "Request timed out");
      }
      if (externalSignal?.aborted || (error instanceof Error && error.name === "AbortError")) {
        throw new CalcServiceError("aborted", "Request cancelled");
      }
      const msg = error instanceof Error ? error.message : "Network request failed";
      throw new CalcServiceError("offline", msg);
    } finally {
      clearTimeout(timeoutHandle);
      externalSignal?.removeEventListener("abort", onExternalAbort);
    }
  }
}
