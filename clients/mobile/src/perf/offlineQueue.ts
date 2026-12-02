import { CalcServiceError, type NormalizedSolveResult } from "../services/calcClient";
import type { MathJsonNode, ProblemRequest, ProblemRequestOptions } from "../types/generated/contracts";

export interface RetryBackoffOptions {
  readonly maxRetries?: number;
  readonly baseDelayMs?: number;
  readonly maxDelayMs?: number;
  readonly signal?: AbortSignal;
}

function isRetryableError(error: unknown): boolean {
  if (!(error instanceof CalcServiceError)) {
    return false;
  }
  return error.code === "timeout" || error.code === "http_error" || error.code === "offline";
}

function waitAbortable(ms: number, signal?: AbortSignal): Promise<void> {
  if (signal?.aborted) {
    return Promise.reject(new CalcServiceError("aborted", "Retry cancelled"));
  }
  return new Promise<void>((resolve, reject) => {
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);

    const onAbort = (): void => {
      clearTimeout(timer);
      reject(new CalcServiceError("aborted", "Retry cancelled"));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

export async function withRetryBackoff<T>(
  operation: () => Promise<T>,
  options: RetryBackoffOptions = {},
): Promise<T> {
  const maxRetries = Math.max(0, options.maxRetries ?? 2);
  const baseDelayMs = Math.max(10, options.baseDelayMs ?? 200);
  const maxDelayMs = Math.max(baseDelayMs, options.maxDelayMs ?? 3000);

  let attempt = 0;
  for (;;) {
    try {
      return await operation();
    } catch (error: unknown) {
      if (attempt >= maxRetries || !isRetryableError(error) || options.signal?.aborted) {
        throw error;
      }
      const backoff = Math.min(maxDelayMs, baseDelayMs * 2 ** attempt);
      attempt += 1;
      await waitAbortable(backoff, options.signal);
    }
  }
}

export interface QueuedSolveRequest {
  readonly id: string;
  readonly latex: string;
  readonly rows: readonly MathJsonNode[];
  readonly options: ProblemRequestOptions;
  readonly queuedAtMs: number;
}

export interface QueuedSolveFlushResult {
  readonly id: string;
  readonly ok: boolean;
  readonly result?: NormalizedSolveResult;
  readonly error?: Error;
}

/**
 * Explicit "Solve when back online" queue. Never fabricates offline results.
 */
export class OfflineSolveQueue {
  private readonly items: QueuedSolveRequest[] = [];
  private readonly maxItems: number;

  public constructor(maxItems = 25) {
    this.maxItems = Math.max(1, maxItems);
  }

  public enqueue(params: {
    readonly id?: string;
    readonly latex: string;
    readonly rows: readonly MathJsonNode[];
    readonly options?: ProblemRequestOptions;
    readonly nowMs?: number;
  }): QueuedSolveRequest {
    const now = params.nowMs ?? Date.now();
    const item: QueuedSolveRequest = {
      id: params.id ?? `q-${String(now)}-${String(this.items.length)}`,
      latex: params.latex,
      rows: params.rows,
      options: params.options ?? { angle_mode: "rad" },
      queuedAtMs: now,
    };
    if (this.items.length >= this.maxItems) {
      this.items.shift();
    }
    this.items.push(item);
    return item;
  }

  public list(): readonly QueuedSolveRequest[] {
    return [...this.items];
  }

  public get size(): number {
    return this.items.length;
  }

  public remove(id: string): boolean {
    const idx = this.items.findIndex((i) => i.id === id);
    if (idx < 0) {
      return false;
    }
    this.items.splice(idx, 1);
    return true;
  }

  public clear(): void {
    this.items.length = 0;
  }

  public async flush(
    solveFn: (request: ProblemRequest) => Promise<NormalizedSolveResult>,
  ): Promise<readonly QueuedSolveFlushResult[]> {
    const pending = [...this.items];
    const results: QueuedSolveFlushResult[] = [];
    for (const item of pending) {
      try {
        const res = await solveFn({ rows: item.rows, options: item.options });
        this.remove(item.id);
        results.push({ id: item.id, ok: true, result: res });
      } catch (error: unknown) {
        results.push({
          id: item.id,
          ok: false,
          error: error instanceof Error ? error : new Error("Failed to replay queued solve"),
        });
      }
    }
    return results;
  }
}
