import type { MathJsonNode, ProblemRequestOptions } from "../types/generated/contracts";

export interface PreviewCacheEntry<T> {
  readonly value: T;
  readonly cachedAtMs: number;
}

export function buildPreviewCacheKey(
  rows: readonly MathJsonNode[],
  options: ProblemRequestOptions = { angle_mode: "rad" },
): string {
  const normalizedOptions = {
    angle_mode: options.angle_mode ?? "rad",
    ...(options.domain !== undefined ? { domain: options.domain } : {}),
    ...(options.variable !== undefined ? { variable: options.variable } : {}),
  };
  return JSON.stringify({ rows, options: normalizedOptions });
}

export class PreviewLruCache<T> {
  private readonly maxEntries: number;
  private readonly entries = new Map<string, PreviewCacheEntry<T>>();

  public constructor(maxEntries = 100) {
    this.maxEntries = Math.max(1, maxEntries);
  }

  public get size(): number {
    return this.entries.size;
  }

  public get(key: string): T | undefined {
    const existing = this.entries.get(key);
    if (!existing) {
      return undefined;
    }
    // Refresh recency cleanly via Map insertion order.
    this.entries.delete(key);
    this.entries.set(key, existing);
    return existing.value;
  }

  public set(key: string, value: T, nowMs: number = Date.now()): void {
    if (this.entries.has(key)) {
      this.entries.delete(key);
    } else if (this.entries.size >= this.maxEntries) {
      const oldestKey = this.entries.keys().next().value;
      if (oldestKey !== undefined) {
        this.entries.delete(oldestKey);
      }
    }
    this.entries.set(key, { value, cachedAtMs: nowMs });
  }

  public clear(): void {
    this.entries.clear();
  }
}
