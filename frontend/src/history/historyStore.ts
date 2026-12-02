import type {
  AppOrigin,
  ExplanationCompleteness,
  MathJsonNode,
  ProblemRequestOptions,
  SolvePayload,
  StepPayload,
} from "../types/generated/contracts";

export const HISTORY_SCHEMA_VERSION = 2;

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

export interface LegacyHistoryEntryV1 {
  readonly id: string;
  readonly latex?: string;
  readonly rows: readonly MathJsonNode[];
  readonly options?: ProblemRequestOptions;
  readonly steps: readonly StepPayload[];
  readonly result_latex?: string | null;
  readonly formatted_ascii?: string;
  readonly status?: string;
  readonly origin?: AppOrigin;
  readonly verified?: boolean;
  readonly schema_version?: number;
  readonly timestampMs: number;
  readonly pinned?: boolean;
}

export function migrateHistoryRecordV1ToV2(v1: LegacyHistoryEntryV1): HistoryEntry {
  return {
    id: v1.id,
    latex: v1.latex ?? "",
    rows: v1.rows,
    options: v1.options ?? { angle_mode: "rad" },
    steps: v1.steps,
    result_latex: v1.result_latex ?? null,
    formatted_ascii: v1.formatted_ascii ?? "",
    status: v1.status ?? "exact",
    origin: v1.origin === "llm" ? "llm" : "engine",
    verified: Boolean(v1.verified),
    schema_version: v1.schema_version ?? 1,
    explanation_completeness: "complete",
    timestampMs: v1.timestampMs,
    pinned: Boolean(v1.pinned),
  };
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

export interface HistoryStore {
  save(entry: HistoryEntry): Promise<void>;
  getById(id: string): Promise<HistoryEntry | null>;
  list(query?: string): Promise<readonly HistoryEntry[]>;
  togglePin(id: string): Promise<HistoryEntry | null>;
  remove(id: string): Promise<boolean>;
  clear(): Promise<void>;
}

function sortAndFilterEntries(
  entries: Iterable<HistoryEntry>,
  query?: string,
): readonly HistoryEntry[] {
  const needle = (query ?? "").trim().toLowerCase();
  const filtered = Array.from(entries).filter((item) => {
    if (!needle) {
      return true;
    }
    return (
      item.latex.toLowerCase().includes(needle) ||
      item.formatted_ascii.toLowerCase().includes(needle) ||
      (item.result_latex ?? "").toLowerCase().includes(needle)
    );
  });
  filtered.sort((a, b) => {
    if (a.pinned !== b.pinned) {
      return a.pinned ? -1 : 1;
    }
    return b.timestampMs - a.timestampMs;
  });
  return filtered;
}

export class MemoryHistoryStore implements HistoryStore {
  private readonly records = new Map<string, HistoryEntry>();

  public constructor(initialRecords: readonly HistoryEntry[] = []) {
    for (const rec of initialRecords) {
      this.records.set(rec.id, rec);
    }
  }

  public save(entry: HistoryEntry): Promise<void> {
    this.records.set(entry.id, entry);
    return Promise.resolve();
  }

  public getById(id: string): Promise<HistoryEntry | null> {
    return Promise.resolve(this.records.get(id) ?? null);
  }

  public list(query?: string): Promise<readonly HistoryEntry[]> {
    return Promise.resolve(sortAndFilterEntries(this.records.values(), query));
  }

  public togglePin(id: string): Promise<HistoryEntry | null> {
    const existing = this.records.get(id);
    if (!existing) {
      return Promise.resolve(null);
    }
    const updated: HistoryEntry = { ...existing, pinned: !existing.pinned };
    this.records.set(id, updated);
    return Promise.resolve(updated);
  }

  public remove(id: string): Promise<boolean> {
    return Promise.resolve(this.records.delete(id));
  }

  public clear(): Promise<void> {
    this.records.clear();
    return Promise.resolve();
  }
}

export class IndexedDbHistoryStore implements HistoryStore {
  private readonly dbName: string;
  private readonly storeName = "history_entries";
  private dbPromise: Promise<IDBDatabase> | null = null;

  public constructor(dbName = "stepsolver-history") {
    this.dbName = dbName;
  }

  public async save(entry: HistoryEntry): Promise<void> {
    const db = await this.openDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readwrite");
      tx.objectStore(this.storeName).put(entry);
      tx.oncomplete = () => {
        resolve();
      };
      tx.onerror = () => {
        reject(tx.error instanceof Error ? tx.error : new Error("IndexedDB write failed"));
      };
    });
  }

  public async getById(id: string): Promise<HistoryEntry | null> {
    const db = await this.openDb();
    return new Promise<HistoryEntry | null>((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readonly");
      const req = tx.objectStore(this.storeName).get(id);
      req.onsuccess = () => {
        resolve((req.result as HistoryEntry | undefined) ?? null);
      };
      req.onerror = () => {
        reject(req.error instanceof Error ? req.error : new Error("IndexedDB read failed"));
      };
    });
  }

  public async list(query?: string): Promise<readonly HistoryEntry[]> {
    const db = await this.openDb();
    const all = await new Promise<HistoryEntry[]>((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readonly");
      const req = tx.objectStore(this.storeName).getAll();
      req.onsuccess = () => {
        resolve((req.result as HistoryEntry[] | undefined) ?? []);
      };
      req.onerror = () => {
        reject(req.error instanceof Error ? req.error : new Error("IndexedDB getAll failed"));
      };
    });
    return sortAndFilterEntries(all, query);
  }

  public async togglePin(id: string): Promise<HistoryEntry | null> {
    const existing = await this.getById(id);
    if (!existing) {
      return null;
    }
    const updated: HistoryEntry = { ...existing, pinned: !existing.pinned };
    await this.save(updated);
    return updated;
  }

  public async remove(id: string): Promise<boolean> {
    const existing = await this.getById(id);
    if (!existing) {
      return false;
    }
    const db = await this.openDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readwrite");
      tx.objectStore(this.storeName).delete(id);
      tx.oncomplete = () => {
        resolve();
      };
      tx.onerror = () => {
        reject(tx.error instanceof Error ? tx.error : new Error("IndexedDB delete failed"));
      };
    });
    return true;
  }

  public async clear(): Promise<void> {
    const db = await this.openDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readwrite");
      tx.objectStore(this.storeName).clear();
      tx.oncomplete = () => {
        resolve();
      };
      tx.onerror = () => {
        reject(tx.error instanceof Error ? tx.error : new Error("IndexedDB clear failed"));
      };
    });
  }

  private openDb(): Promise<IDBDatabase> {
    this.dbPromise ??= new Promise<IDBDatabase>((resolve, reject) => {
      const req = indexedDB.open(this.dbName, HISTORY_SCHEMA_VERSION);
      req.onupgradeneeded = (event) => {
        const db = req.result;
        const oldVersion = event.oldVersion;
        if (!db.objectStoreNames.contains(this.storeName)) {
          const store = db.createObjectStore(this.storeName, { keyPath: "id" });
          store.createIndex("by_timestamp", "timestampMs");
          store.createIndex("by_pinned_ts", ["pinned", "timestampMs"]);
        } else if (oldVersion < 2) {
          const tx = req.transaction;
          if (tx) {
            const store = tx.objectStore(this.storeName);
            if (!store.indexNames.contains("by_pinned_ts")) {
              store.createIndex("by_pinned_ts", ["pinned", "timestampMs"]);
            }
          }
        }
      };
      req.onsuccess = () => {
        resolve(req.result);
      };
      req.onerror = () => {
        reject(req.error instanceof Error ? req.error : new Error("Failed to open IndexedDB"));
      };
    });
    return this.dbPromise;
  }
}

export function createWebHistoryStore(): HistoryStore {
  if (typeof indexedDB !== "undefined") {
    return new IndexedDbHistoryStore();
  }
  return new MemoryHistoryStore();
}
