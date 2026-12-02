export interface CrashReportEntry {
  readonly message: string;
  readonly breadcrumbs: readonly string[];
  readonly recordedAtMs: number;
}

export class CrashReporter {
  private readonly crumbs: string[] = [];
  private readonly reports: CrashReportEntry[] = [];

  public addBreadcrumb(msg: string): void {
    if (this.crumbs.length >= 30) this.crumbs.shift();
    this.crumbs.push(msg);
  }

  public captureError(err: unknown): CrashReportEntry {
    const message = err instanceof Error ? err.message : typeof err === "string" ? err : "Unknown error";
    const entry: CrashReportEntry = { message, breadcrumbs: [...this.crumbs], recordedAtMs: Date.now() };
    this.reports.push(entry);
    return entry;
  }

  public getReports(): readonly CrashReportEntry[] {
    return [...this.reports];
  }

  public getBreadcrumbs(): readonly string[] {
    return [...this.crumbs];
  }
}
