import type {
  AppOrigin,
  ExplanationCompleteness,
  MathJsonNode,
  ProblemRequestOptions,
  SolvePayload,
  StepPayload,
} from "../types/generated/contracts";

export const SQLITE_HISTORY_SCHEMA_VERSION = 2;

export interface HistoryEntry {
  readonly id: string;
  readonly latex: string;
  readonly rows: readonly MathJsonNode[];
  readonly options: ProblemRequestOptions;
  readonly steps: readonly StepPayload[];
  readonly result_latex: string | null;
  readonly formatted_ascii: string;
  readonly status: string;
  readonly origin: AppOrigin;
  readonly verified: boolean;
  readonly schema_version: number;
  readonly explanation_completeness: ExplanationCompleteness;
  readonly timestampMs: number;
  readonly pinned: boolean;
}

export function buildHistoryEntryFromSolve(params: {
  readonly id?: string;
  readonly latex: string;
  readonly rows: readonly MathJsonNode[];
  readonly options?: ProblemRequestOptions;
  readonly origin?: AppOrigin;
  readonly verified?: boolean;
  readonly payload: SolvePayload;
  readonly timestampMs?: number;
  readonly pinned?: boolean;
}): HistoryEntry {
  const ts = params.timestampMs ?? Date.now();
  return {
    id: params.id ?? `hist-${String(ts)}-${Math.random().toString(36).slice(2, 8)}`,
    latex: params.latex,
    rows: params.rows,
    options: params.options ?? { angle_mode: "rad" },
    steps: params.payload.steps,
    result_latex: params.payload.result_latex,
    formatted_ascii: params.payload.formatted_ascii,
    status: params.payload.status,
    origin: params.origin ?? "engine",
    verified: Boolean(params.verified),
    schema_version: params.payload.schema_version,
    explanation_completeness: params.payload.explanation_completeness,
    timestampMs: ts,
    pinned: Boolean(params.pinned),
  };
}

export interface SqliteExecutor {
  executeSql(
    sql: string,
    params?: readonly (string | number | null)[],
  ): Promise<{ readonly rows: readonly Readonly<Record<string, unknown>>[] }>;
}

const SQL_MIGRATION_V1 = `
CREATE TABLE IF NOT EXISTS history_entries (
  id TEXT PRIMARY KEY NOT NULL,
  latex TEXT NOT NULL,
  rows_json TEXT NOT NULL,
  options_json TEXT NOT NULL,
  steps_json TEXT NOT NULL,
  result_latex TEXT,
  formatted_ascii TEXT NOT NULL,
  status TEXT NOT NULL,
  origin TEXT NOT NULL,
  verified INTEGER NOT NULL DEFAULT 0,
  schema_version INTEGER NOT NULL DEFAULT 1,
  timestamp_ms INTEGER NOT NULL,
  pinned INTEGER NOT NULL DEFAULT 0
);
`;

const SQL_MIGRATION_V2_ALTER = `
ALTER TABLE history_entries ADD COLUMN explanation_completeness TEXT NOT NULL DEFAULT 'complete';
`;

const SQL_MIGRATION_V2_INDEX = `
CREATE INDEX IF NOT EXISTS idx_history_pinned_ts ON history_entries (pinned DESC, timestamp_ms DESC);
`;

function readStringCol(row: Readonly<Record<string, unknown>>, key: string, fallback: string): string {
  const val = row[key];
  return typeof val === "string" ? val : fallback;
}

function rowToHistoryEntry(row: Readonly<Record<string, unknown>>): HistoryEntry {
  const completenessRaw = row["explanation_completeness"];
  const explanationCompleteness: ExplanationCompleteness =
    completenessRaw === "complete" ||
    completenessRaw === "partial" ||
    completenessRaw === "answer_only" ||
    completenessRaw === "not_requested"
      ? completenessRaw
      : "complete";

  return {
    id: readStringCol(row, "id", ""),
    latex: readStringCol(row, "latex", ""),
    rows: JSON.parse(readStringCol(row, "rows_json", "[]")) as readonly MathJsonNode[],
    options: JSON.parse(readStringCol(row, "options_json", "{}")) as ProblemRequestOptions,
    steps: JSON.parse(readStringCol(row, "steps_json", "[]")) as readonly StepPayload[],
    result_latex: typeof row["result_latex"] === "string" ? row["result_latex"] : null,
    formatted_ascii: readStringCol(row, "formatted_ascii", ""),
    status: readStringCol(row, "status", "exact"),
    origin: row["origin"] === "llm" ? "llm" : "engine",
    verified: Number(row["verified"] ?? 0) === 1,
    schema_version: Number(row["schema_version"] ?? 1),
    explanation_completeness: explanationCompleteness,
    timestampMs: Number(row["timestamp_ms"] ?? 0),
    pinned: Number(row["pinned"] ?? 0) === 1,
  };
}

export class SqliteHistoryStore {
  private readonly db: SqliteExecutor;
  private initializedVersion = 0;

  public constructor(db: SqliteExecutor) {
    this.db = db;
  }

  public async getSchemaVersion(): Promise<number> {
    const res = await this.db.executeSql("PRAGMA user_version");
    const first = res.rows[0];
    const ver = first?.["user_version"];
    return typeof ver === "number" ? ver : 0;
  }

  public async migrate(): Promise<number> {
    let version = await this.getSchemaVersion();
    if (version < 1) {
      await this.db.executeSql(SQL_MIGRATION_V1.trim());
      await this.db.executeSql("PRAGMA user_version = 1");
      version = 1;
    }
    if (version < 2) {
      await this.db.executeSql(SQL_MIGRATION_V2_ALTER.trim());
      await this.db.executeSql(SQL_MIGRATION_V2_INDEX.trim());
      await this.db.executeSql("PRAGMA user_version = 2");
      version = 2;
    }
    this.initializedVersion = version;
    return version;
  }

  private async ensureMigrated(): Promise<void> {
    if (this.initializedVersion < SQLITE_HISTORY_SCHEMA_VERSION) {
      await this.migrate();
    }
  }

  public async save(entry: HistoryEntry): Promise<void> {
    await this.ensureMigrated();
    await this.db.executeSql(
      `INSERT OR REPLACE INTO history_entries (
        id, latex, rows_json, options_json, steps_json,
        result_latex, formatted_ascii, status, origin, verified,
        schema_version, explanation_completeness, timestamp_ms, pinned
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      [
        entry.id,
        entry.latex,
        JSON.stringify(entry.rows),
        JSON.stringify(entry.options),
        JSON.stringify(entry.steps),
        entry.result_latex,
        entry.formatted_ascii,
        entry.status,
        entry.origin,
        entry.verified ? 1 : 0,
        entry.schema_version,
        entry.explanation_completeness,
        entry.timestampMs,
        entry.pinned ? 1 : 0,
      ],
    );
  }

  public async getById(id: string): Promise<HistoryEntry | null> {
    await this.ensureMigrated();
    const res = await this.db.executeSql("SELECT * FROM history_entries WHERE id = ?", [id]);
    const row = res.rows[0];
    return row ? rowToHistoryEntry(row) : null;
  }

  public async list(query?: string): Promise<readonly HistoryEntry[]> {
    await this.ensureMigrated();
    const res = await this.db.executeSql(
      "SELECT * FROM history_entries ORDER BY pinned DESC, timestamp_ms DESC",
    );
    const needle = (query ?? "").trim().toLowerCase();
    const entries = res.rows.map(rowToHistoryEntry).filter((entry) => {
      if (!needle) {
        return true;
      }
      return (
        entry.latex.toLowerCase().includes(needle) ||
        entry.formatted_ascii.toLowerCase().includes(needle) ||
        (entry.result_latex ?? "").toLowerCase().includes(needle)
      );
    });
    entries.sort((a, b) => {
      if (a.pinned !== b.pinned) {
        return a.pinned ? -1 : 1;
      }
      return b.timestampMs - a.timestampMs;
    });
    return entries;
  }

  public async togglePin(id: string): Promise<HistoryEntry | null> {
    await this.ensureMigrated();
    const existing = await this.getById(id);
    if (!existing) {
      return null;
    }
    const updated: HistoryEntry = { ...existing, pinned: !existing.pinned };
    await this.save(updated);
    return updated;
  }

  public async remove(id: string): Promise<boolean> {
    await this.ensureMigrated();
    const existing = await this.getById(id);
    if (!existing) {
      return false;
    }
    await this.db.executeSql("DELETE FROM history_entries WHERE id = ?", [id]);
    return true;
  }
}

/**
 * Lightweight SQLite-subset executor for Node unit/migration tests.
 * Executes real PRAGMA user_version + CREATE/ALTER/INSERT/SELECT/DELETE semantics cleanly.
 */
export class InMemorySqliteExecutor implements SqliteExecutor {
  public userVersion = 0;
  public columns = new Set<string>();
  public readonly table = new Map<string, Record<string, unknown>>();
  public readonly indexes = new Set<string>();

  public executeSql(
    sql: string,
    params: readonly (string | number | null)[] = [],
  ): Promise<{ readonly rows: readonly Readonly<Record<string, unknown>>[] }> {
    const normalized = sql.trim();

    if (normalized === "PRAGMA user_version") {
      return Promise.resolve({ rows: [{ user_version: this.userVersion }] });
    }
    const pragmaSet = /^PRAGMA user_version\s*=\s*(\d+)$/i.exec(normalized);
    if (pragmaSet?.[1]) {
      this.userVersion = Number(pragmaSet[1]);
      return Promise.resolve({ rows: [] });
    }
    if (normalized.startsWith("CREATE TABLE IF NOT EXISTS history_entries")) {
      for (const col of [
        "id",
        "latex",
        "rows_json",
        "options_json",
        "steps_json",
        "result_latex",
        "formatted_ascii",
        "status",
        "origin",
        "verified",
        "schema_version",
        "timestamp_ms",
        "pinned",
      ]) {
        this.columns.add(col);
      }
      return Promise.resolve({ rows: [] });
    }
    if (normalized.startsWith("ALTER TABLE history_entries ADD COLUMN explanation_completeness")) {
      if (this.columns.has("explanation_completeness")) {
        throw new Error("duplicate column name: explanation_completeness");
      }
      this.columns.add("explanation_completeness");
      for (const row of this.table.values()) {
        row["explanation_completeness"] ??= "complete";
      }
      return Promise.resolve({ rows: [] });
    }
    if (normalized.startsWith("CREATE INDEX IF NOT EXISTS idx_history_pinned_ts")) {
      this.indexes.add("idx_history_pinned_ts");
      return Promise.resolve({ rows: [] });
    }
    if (normalized.startsWith("INSERT OR REPLACE INTO history_entries")) {
      const id = String(params[0] ?? "");
      this.table.set(id, {
        id,
        latex: params[1] ?? "",
        rows_json: params[2] ?? "[]",
        options_json: params[3] ?? "{}",
        steps_json: params[4] ?? "[]",
        result_latex: params[5] ?? null,
        formatted_ascii: params[6] ?? "",
        status: params[7] ?? "exact",
        origin: params[8] ?? "engine",
        verified: params[9] ?? 0,
        schema_version: params[10] ?? 1,
        explanation_completeness: params[11] ?? "complete",
        timestamp_ms: params[12] ?? 0,
        pinned: params[13] ?? 0,
      });
      return Promise.resolve({ rows: [] });
    }
    if (normalized.startsWith("SELECT * FROM history_entries WHERE id = ?")) {
      const id = String(params[0] ?? "");
      const found = this.table.get(id);
      return Promise.resolve({ rows: found ? [{ ...found }] : [] });
    }
    if (normalized.startsWith("SELECT * FROM history_entries")) {
      return Promise.resolve({
        rows: Array.from(this.table.values()).map((r) => ({ ...r })),
      });
    }
    if (normalized.startsWith("DELETE FROM history_entries WHERE id = ?")) {
      const id = String(params[0] ?? "");
      this.table.delete(id);
      return Promise.resolve({ rows: [] });
    }
    throw new Error(`Unsupported SQL in InMemorySqliteExecutor: ${normalized}`);
  }
}
