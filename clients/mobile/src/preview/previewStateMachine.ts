import { adaptMathJson } from "../adapters/mathjsonAdapter";
import type { EditorContentSnapshot } from "../bridge/protocol";
import { checkSoftLimits } from "../perf/softLimits";
import type { PerfMonitor } from "../perf/perfMonitor";
import type {
  AppOrigin,
  CapabilityLimits,
  MathJsonNode,
  PreviewPayload,
  ProblemRequestOptions,
  SolvePayload,
} from "../types/generated/contracts";
import {
  CalcServiceError,
  type CalcClient,
  type NormalizedPreviewResult,
  type NormalizedSolveResult,
} from "../services/calcClient";
import { buildPreviewCacheKey, PreviewLruCache } from "../services/previewCache";

export type PreviewUiStateKind =
  | "idle"
  | "typing"
  | "loading"
  | "result"
  | "unsolved"
  | "invalid_input"
  | "limit_exceeded"
  | "timeout"
  | "offline"
  | "unknown_status";

export type DisplayVariant = "exact" | "alternative";

export interface PreviewState {
  readonly status: PreviewUiStateKind;
  readonly showSpinner: boolean;
  readonly rows: readonly MathJsonNode[];
  readonly preview: PreviewPayload | null;
  readonly solve: SolvePayload | null;
  readonly origin: AppOrigin;
  /** True only when proxy explicitly declares verified === true. Never inferred. */
  readonly verified: boolean;
  readonly displayVariant: DisplayVariant;
  readonly message: string | null;
  readonly canShowSolution: boolean;
  readonly canRetry: boolean;
  readonly seq: number;
}

export interface PreviewControllerOptions {
  readonly client: Pick<CalcClient, "preview" | "solve">;
  readonly cache?: PreviewLruCache<NormalizedPreviewResult>;
  readonly debounceMs?: number;
  readonly spinnerDelayMs?: number;
  readonly limits?: CapabilityLimits;
  readonly perfMonitor?: PerfMonitor;
  readonly onStateChange?: (state: PreviewState) => void;
}

const DEFAULT_DEBOUNCE_MS = 250;
const DEFAULT_SPINNER_DELAY_MS = 150;

export function canStatusShowSolution(
  status: PreviewUiStateKind,
  preview: PreviewPayload | null,
  solve: SolvePayload | null,
): boolean {
  if (solve && solve.steps.length > 0) {
    return true;
  }
  if (!preview) {
    return false;
  }
  if (status === "result") {
    return (
      preview.status === "exact" ||
      preview.status === "numeric" ||
      preview.status === "divergent" ||
      preview.status === "undefined" ||
      preview.status === "singular"
    );
  }
  return false;
}

function makeInitialState(): PreviewState {
  return {
    status: "idle",
    showSpinner: false,
    rows: [],
    preview: null,
    solve: null,
    origin: "engine",
    verified: false,
    displayVariant: "exact",
    message: null,
    canShowSolution: false,
    canRetry: false,
    seq: 0,
  };
}

export class PreviewController {
  private readonly client: Pick<CalcClient, "preview" | "solve">;
  private readonly cache: PreviewLruCache<NormalizedPreviewResult>;
  private readonly debounceMs: number;
  private readonly spinnerDelayMs: number;
  private readonly onStateChange: ((state: PreviewState) => void) | undefined;
  private readonly perfMonitor: PerfMonitor | undefined;

  private limits: CapabilityLimits | undefined;
  private backgrounded = false;
  private state: PreviewState = makeInitialState();
  private seq = 0;
  private offline = false;
  private debounceTimer: ReturnType<typeof setTimeout> | null = null;
  private spinnerTimer: ReturnType<typeof setTimeout> | null = null;
  private inFlightController: AbortController | null = null;
  private lastAdaptedRows: readonly MathJsonNode[] = [];
  private lastOptions: ProblemRequestOptions = { angle_mode: "rad" };

  public constructor(options: PreviewControllerOptions) {
    this.client = options.client;
    this.cache = options.cache ?? new PreviewLruCache<NormalizedPreviewResult>(100);
    this.debounceMs = options.debounceMs ?? DEFAULT_DEBOUNCE_MS;
    this.spinnerDelayMs = options.spinnerDelayMs ?? DEFAULT_SPINNER_DELAY_MS;
    this.limits = options.limits;
    this.perfMonitor = options.perfMonitor;
    this.onStateChange = options.onStateChange;
  }

  public getState(): PreviewState {
    return this.state;
  }

  public setLimits(limits: CapabilityLimits | undefined): void {
    this.limits = limits;
  }

  public setAppBackgrounded(nextBackgrounded: boolean): void {
    this.backgrounded = nextBackgrounded;
    if (nextBackgrounded) {
      this.seq += 1;
      this.cancelTimersAndInFlight();
      if (this.state.status === "loading" || this.state.status === "typing") {
        this.emitState({
          ...this.state,
          status: this.lastAdaptedRows.length > 0 ? "idle" : this.state.status,
          showSpinner: false,
        });
      }
    }
  }

  public setOffline(nextOffline: boolean): void {
    this.offline = nextOffline;
    if (nextOffline) {
      this.cancelTimersAndInFlight();
      this.emitState({
        ...this.state,
        status: "offline",
        showSpinner: false,
        message: "Offline: live preview paused. Saved history stays available.",
        canRetry: this.lastAdaptedRows.length > 0,
      });
    } else if (this.lastAdaptedRows.length > 0) {
      this.retry();
    } else {
      this.emitState({
        ...makeInitialState(),
        seq: this.seq,
      });
    }
  }

  public toggleDisplayVariant(): void {
    const preview = this.state.preview;
    if (!preview?.alternative_latex) {
      return;
    }
    this.emitState({
      ...this.state,
      displayVariant: this.state.displayVariant === "exact" ? "alternative" : "exact",
    });
  }

  public handleEditorSnapshot(
    snapshot: EditorContentSnapshot,
    options: ProblemRequestOptions = { angle_mode: "rad" },
  ): void {
    this.seq += 1;
    const currentSeq = this.seq;
    this.cancelTimersAndInFlight();

    const nonEmptyRows = snapshot.rows.filter((r) => r.latex.trim().length > 0);
    if (nonEmptyRows.length === 0) {
      this.lastAdaptedRows = [];
      this.emitState({
        ...makeInitialState(),
        seq: currentSeq,
      });
      return;
    }

    // Never preview incomplete rows (placeholders, unbalanced braces, trailing operators, or syntax Error).
    const hasIncomplete = nonEmptyRows.some(
      (r) => r.incomplete || r.hasError || r.mathjson === null,
    );
    if (hasIncomplete) {
      this.lastAdaptedRows = [];
      this.emitState({
        ...makeInitialState(),
        seq: currentSeq,
      });
      return;
    }

    const adaptedRows = nonEmptyRows.map((r) => adaptMathJson(r.mathjson));
    this.lastAdaptedRows = adaptedRows;
    this.lastOptions = {
      angle_mode: "rad",
      ...(options.domain !== undefined ? { domain: options.domain } : {}),
      ...(options.variable !== undefined ? { variable: options.variable } : {}),
    };

    const softCheck = checkSoftLimits(
      nonEmptyRows.map((r) => r.latex),
      adaptedRows,
      this.limits,
    );
    if (!softCheck.ok) {
      this.emitState({
        status: "limit_exceeded",
        showSpinner: false,
        rows: adaptedRows,
        preview: null,
        solve: null,
        origin: "engine",
        verified: false,
        displayVariant: "exact",
        message: softCheck.reason ?? "Expression exceeds solver limits.",
        canShowSolution: false,
        canRetry: false,
        seq: currentSeq,
      });
      return;
    }

    if (this.offline) {
      this.emitState({
        ...this.state,
        status: "offline",
        showSpinner: false,
        rows: adaptedRows,
        message: "Offline: live preview paused. Saved history stays available.",
        canRetry: true,
        seq: currentSeq,
      });
      return;
    }

    if (this.backgrounded) {
      return;
    }

    const cacheKey = buildPreviewCacheKey(adaptedRows, this.lastOptions);
    const cached = this.cache.get(cacheKey);
    if (cached) {
      this.perfMonitor?.record("preview_cache_hit", 0, 50);
      this.applyPreviewResult(cached, adaptedRows, currentSeq);
      return;
    }

    this.emitState({
      ...this.state,
      status: "typing",
      showSpinner: false,
      rows: adaptedRows,
      canRetry: false,
      seq: currentSeq,
    });

    this.debounceTimer = setTimeout(() => {
      void this.executePreview(adaptedRows, this.lastOptions, cacheKey, currentSeq);
    }, this.debounceMs);
  }

  public retry(): void {
    if (this.lastAdaptedRows.length === 0) {
      return;
    }
    this.seq += 1;
    const currentSeq = this.seq;
    this.cancelTimersAndInFlight();
    if (this.offline) {
      this.emitState({
        ...this.state,
        status: "offline",
        showSpinner: false,
        message: "Offline: live preview paused. Saved history stays available.",
        canRetry: true,
        seq: currentSeq,
      });
      return;
    }
    const cacheKey = buildPreviewCacheKey(this.lastAdaptedRows, this.lastOptions);
    void this.executePreview(this.lastAdaptedRows, this.lastOptions, cacheKey, currentSeq);
  }

  public async requestSolve(): Promise<NormalizedSolveResult | null> {
    if (this.lastAdaptedRows.length === 0) {
      return null;
    }
    if (this.offline) {
      this.emitState({
        ...this.state,
        status: "offline",
        showSpinner: false,
        message: "Offline: cannot fetch full solution right now.",
        canRetry: true,
      });
      return null;
    }

    this.seq += 1;
    const requestSeq = this.seq;
    this.cancelTimersAndInFlight();

    const controller = new AbortController();
    this.inFlightController = controller;
    this.scheduleSpinner(requestSeq);

    try {
      const normalized = await this.client.solve(
        { rows: this.lastAdaptedRows, options: this.lastOptions },
        controller.signal,
      );
      if (requestSeq !== this.seq) {
        return null;
      }
      this.clearSpinnerTimer();
      const previewEquivalent: PreviewPayload = {
        schema_version: normalized.payload.schema_version,
        status: normalized.payload.status,
        result_latex: normalized.payload.result_latex,
        alternative_latex: this.state.preview?.alternative_latex ?? null,
        reason: normalized.payload.reason,
        reason_code: normalized.payload.reason_code,
      };
      const uiStatus: PreviewUiStateKind = !normalized.knownStatus
        ? "unknown_status"
        : normalized.payload.status === "unsolved"
          ? "unsolved"
          : "result";
      this.emitState({
        ...this.state,
        status: uiStatus,
        showSpinner: false,
        rows: this.lastAdaptedRows,
        preview: previewEquivalent,
        solve: normalized.payload,
        origin: normalized.origin,
        verified: normalized.origin === "llm" ? normalized.verified : false,
        message: normalized.payload.reason,
        canShowSolution: canStatusShowSolution(uiStatus, previewEquivalent, normalized.payload),
        canRetry: false,
        seq: requestSeq,
      });
      return normalized;
    } catch (error: unknown) {
      if (requestSeq !== this.seq) {
        return null;
      }
      this.clearSpinnerTimer();
      this.handleCalcError(error, this.lastAdaptedRows, requestSeq);
      return null;
    } finally {
      if (this.inFlightController === controller) {
        this.inFlightController = null;
      }
    }
  }

  public destroy(): void {
    this.seq += 1;
    this.cancelTimersAndInFlight();
  }

  private async executePreview(
    rows: readonly MathJsonNode[],
    options: ProblemRequestOptions,
    cacheKey: string,
    requestSeq: number,
  ): Promise<void> {
    const controller = new AbortController();
    this.inFlightController = controller;
    this.scheduleSpinner(requestSeq);

    try {
      const normalized = await this.client.preview({ rows, options }, controller.signal);
      if (requestSeq !== this.seq) {
        return;
      }
      this.clearSpinnerTimer();
      this.cache.set(cacheKey, normalized);
      this.applyPreviewResult(normalized, rows, requestSeq);
    } catch (error: unknown) {
      if (requestSeq !== this.seq) {
        return;
      }
      this.clearSpinnerTimer();
      this.handleCalcError(error, rows, requestSeq);
    } finally {
      if (this.inFlightController === controller) {
        this.inFlightController = null;
      }
    }
  }

  private applyPreviewResult(
    normalized: NormalizedPreviewResult,
    rows: readonly MathJsonNode[],
    requestSeq: number,
  ): void {
    const uiStatus: PreviewUiStateKind = !normalized.knownStatus
      ? "unknown_status"
      : normalized.payload.status === "unsolved"
        ? "unsolved"
        : "result";

    this.emitState({
      status: uiStatus,
      showSpinner: false,
      rows,
      preview: normalized.payload,
      solve: null,
      origin: "engine",
      verified: false,
      displayVariant: "exact",
      message: normalized.payload.reason,
      canShowSolution: canStatusShowSolution(uiStatus, normalized.payload, null),
      canRetry: false,
      seq: requestSeq,
    });
  }

  private handleCalcError(
    error: unknown,
    rows: readonly MathJsonNode[],
    requestSeq: number,
  ): void {
    if (error instanceof CalcServiceError) {
      if (error.code === "aborted") {
        return;
      }
      const mappedStatus: PreviewUiStateKind =
        error.code === "invalid_input"
          ? "invalid_input"
          : error.code === "limit_exceeded"
            ? "limit_exceeded"
            : error.code === "timeout"
              ? "timeout"
              : "offline";

      const friendlyMessage =
        mappedStatus === "limit_exceeded"
          ? "Expression is too large for the solver limit."
          : mappedStatus === "timeout"
            ? "Preview timed out. Tap Retry to run again."
            : mappedStatus === "invalid_input"
              ? error.message
              : "Network unavailable. Saved history stays accessible.";

      this.emitState({
        status: mappedStatus,
        showSpinner: false,
        rows,
        preview: null,
        solve: null,
        origin: "engine",
        verified: false,
        displayVariant: "exact",
        message: friendlyMessage,
        canShowSolution: false,
        canRetry: mappedStatus === "timeout" || mappedStatus === "offline",
        seq: requestSeq,
      });
      return;
    }

    this.emitState({
      status: "offline",
      showSpinner: false,
      rows,
      preview: null,
      solve: null,
      origin: "engine",
      verified: false,
      displayVariant: "exact",
      message: error instanceof Error ? error.message : "Unexpected preview failure",
      canShowSolution: false,
      canRetry: true,
      seq: requestSeq,
    });
  }

  private scheduleSpinner(requestSeq: number): void {
    this.clearSpinnerTimer();
    this.spinnerTimer = setTimeout(() => {
      if (requestSeq === this.seq) {
        this.emitState({
          ...this.state,
          status: "loading",
          showSpinner: true,
        });
      }
    }, this.spinnerDelayMs);
  }

  private cancelTimersAndInFlight(): void {
    if (this.debounceTimer !== null) {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = null;
    }
    this.clearSpinnerTimer();
    if (this.inFlightController !== null) {
      this.inFlightController.abort();
      this.inFlightController = null;
    }
  }

  private clearSpinnerTimer(): void {
    if (this.spinnerTimer !== null) {
      clearTimeout(this.spinnerTimer);
      this.spinnerTimer = null;
    }
  }

  private emitState(next: PreviewState): void {
    this.state = next;
    this.onStateChange?.(next);
  }
}
