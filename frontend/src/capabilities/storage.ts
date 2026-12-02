import type { CapabilitiesPayload } from "../types/generated/contracts";
import { parseCapabilitiesResponse } from "./gating";

export interface CapabilitiesCacheStorage {
  get(schemaVersion: number): Promise<CapabilitiesPayload | null>;
  set(payload: CapabilitiesPayload): Promise<void>;
  clear(schemaVersion?: number): Promise<void>;
}

const KEY_PREFIX = "stepsolver:capabilities:v";

export function cacheStorageKey(schemaVersion: number): string {
  return `${KEY_PREFIX}${String(schemaVersion)}`;
}

export interface KeyValueStorageAdapter {
  getItem(key: string): Promise<string | null> | string | null;
  setItem(key: string, value: string): Promise<void> | void;
  removeItem(key: string): Promise<void> | void;
}

export class PersistedCapabilitiesStorage implements CapabilitiesCacheStorage {
  private readonly adapter: KeyValueStorageAdapter;

  public constructor(adapter: KeyValueStorageAdapter) {
    this.adapter = adapter;
  }

  public async get(schemaVersion: number): Promise<CapabilitiesPayload | null> {
    try {
      const raw = await this.adapter.getItem(cacheStorageKey(schemaVersion));
      if (!raw) {
        return null;
      }
      const parsed: unknown = JSON.parse(raw);
      return parseCapabilitiesResponse(parsed);
    } catch {
      return null;
    }
  }

  public async set(payload: CapabilitiesPayload): Promise<void> {
    try {
      await this.adapter.setItem(cacheStorageKey(payload.schema_version), JSON.stringify(payload));
    } catch {
      // Storage may be unavailable in privacy-restricted browsing contexts.
    }
  }

  public async clear(schemaVersion?: number): Promise<void> {
    if (schemaVersion !== undefined) {
      try {
        await this.adapter.removeItem(cacheStorageKey(schemaVersion));
      } catch {
        // Ignore storage restrictions.
      }
    }
  }
}

export class MemoryCapabilitiesStorage implements CapabilitiesCacheStorage {
  private readonly entries = new Map<string, CapabilitiesPayload>();

  public get(schemaVersion: number): Promise<CapabilitiesPayload | null> {
    return Promise.resolve(this.entries.get(cacheStorageKey(schemaVersion)) ?? null);
  }

  public set(payload: CapabilitiesPayload): Promise<void> {
    this.entries.set(cacheStorageKey(payload.schema_version), payload);
    return Promise.resolve();
  }

  public clear(schemaVersion?: number): Promise<void> {
    if (schemaVersion === undefined) {
      this.entries.clear();
    } else {
      this.entries.delete(cacheStorageKey(schemaVersion));
    }
    return Promise.resolve();
  }
}

export function createBrowserCapabilitiesStorage(): CapabilitiesCacheStorage {
  if (typeof window !== "undefined") {
    try {
      const ls = window.localStorage;
      return new PersistedCapabilitiesStorage({
        getItem: (key) => ls.getItem(key),
        setItem: (key, value) => {
          ls.setItem(key, value);
        },
        removeItem: (key) => {
          ls.removeItem(key);
        },
      });
    } catch {
      // Fall back to in-memory cache when storage is blocked.
    }
  }
  return new MemoryCapabilitiesStorage();
}
