export const PERFORMANCE_BUDGETS = {
  keypressFeedbackMs: 50,
  pageSwitchMs: 100,
  keypressToEditorMs: 100,
  previewDebounceMs: 250,
  warmOpenMs: 500,
  stepList64RenderMs: 500,
  graphFirstDrawMs: 300,
  vendorJsMaxBytes: 2_200_000,
  bridgeRuntimeJsMaxBytes: 25_000,
  mobileBundleMaxBytes: 500_000,
} as const;

export interface PerfMetricEntry {
  readonly name: string;
  readonly durationMs: number;
  readonly budgetMs: number | undefined;
  readonly withinBudget: boolean;
  readonly recordedAtMs: number;
}

function nowMs(): number {
  if (typeof performance !== "undefined" && typeof performance.now === "function") {
    return performance.now();
  }
  return Date.now();
}

export class PerfMonitor {
  private readonly marks = new Map<string, number>();
  private readonly entries: PerfMetricEntry[] = [];
  private readonly maxEntries: number;

  public constructor(maxEntries = 200) {
    this.maxEntries = Math.max(10, maxEntries);
  }

  public markStart(label: string): void {
    this.marks.set(label, nowMs());
  }

  public measureEnd(label: string, budgetMs?: number): PerfMetricEntry {
    const start = this.marks.get(label);
    const end = nowMs();
    this.marks.delete(label);
    const durationMs = start !== undefined ? Math.max(0, end - start) : 0;
    return this.record(label, durationMs, budgetMs);
  }

  public record(name: string, durationMs: number, budgetMs?: number): PerfMetricEntry {
    const withinBudget = budgetMs === undefined || durationMs <= budgetMs;
    const entry: PerfMetricEntry = {
      name,
      durationMs,
      budgetMs,
      withinBudget,
      recordedAtMs: Date.now(),
    };
    if (this.entries.length >= this.maxEntries) {
      this.entries.shift();
    }
    this.entries.push(entry);
    return entry;
  }

  public getEntries(): readonly PerfMetricEntry[] {
    return [...this.entries];
  }

  public getViolations(): readonly PerfMetricEntry[] {
    return this.entries.filter((e) => !e.withinBudget);
  }

  public clear(): void {
    this.marks.clear();
    this.entries.length = 0;
  }
}
