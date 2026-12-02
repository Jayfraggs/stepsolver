export interface CrashBreadcrumb {
  readonly category: string;
  readonly message: string;
  readonly timestampMs: number;
}

export interface CrashReportEntry {
  readonly name: string;
  readonly message: string;
  readonly stack: string | undefined;
  readonly componentStack: string | undefined;
  readonly breadcrumbs: readonly CrashBreadcrumb[];
  readonly recordedAtMs: number;
}

export type CrashTransport = (entry: CrashReportEntry) => void;

/**
 * Zero-network client crash & breadcrumb reporter. Delegates to an external
 * transport (e.g., Sentry/Crashlytics) when wired by the host app.
 */
export class CrashReporter {
  private readonly breadcrumbs: CrashBreadcrumb[] = [];
  private readonly reports: CrashReportEntry[] = [];
  private readonly maxBreadcrumbs: number;
  private readonly onReport: CrashTransport | undefined;

  public constructor(options: { readonly maxBreadcrumbs?: number; readonly onReport?: CrashTransport } = {}) {
    this.maxBreadcrumbs = Math.max(5, options.maxBreadcrumbs ?? 40);
    this.onReport = options.onReport;
  }

  public addBreadcrumb(category: string, message: string, nowMs = Date.now()): void {
    if (this.breadcrumbs.length >= this.maxBreadcrumbs) {
      this.breadcrumbs.shift();
    }
    this.breadcrumbs.push({ category, message, timestampMs: nowMs });
  }

  public captureError(error: unknown, componentStack?: string, nowMs = Date.now()): CrashReportEntry {
    const err = error instanceof Error ? error : new Error(typeof error === "string" ? error : "Unknown error");
    const entry: CrashReportEntry = {
      name: err.name,
      message: err.message,
      stack: err.stack,
      componentStack,
      breadcrumbs: [...this.breadcrumbs],
      recordedAtMs: nowMs,
    };
    this.reports.push(entry);
    this.onReport?.(entry);
    return entry;
  }

  public getReports(): readonly CrashReportEntry[] {
    return [...this.reports];
  }

  public getBreadcrumbs(): readonly CrashBreadcrumb[] {
    return [...this.breadcrumbs];
  }

  public clear(): void {
    this.breadcrumbs.length = 0;
    this.reports.length = 0;
  }
}
