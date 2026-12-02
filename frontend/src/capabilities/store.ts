import {
  KNOWN_SCHEMA_VERSION,
  type CapabilitiesPayload,
  type CapabilityLimits,
  type FeatureId,
  type FeatureMap,
} from "../types/generated/contracts";
import { createDevOverrideController, type DevOverrideController } from "./devOverrides";
import {
  getCapabilityLimits,
  getEffectiveFeatures,
  isKeyEnabled,
  parseCapabilitiesResponse,
  type CapabilitiesLogger,
  type CapabilitiesStateStatus,
} from "./gating";
import { createBrowserCapabilitiesStorage, type CapabilitiesCacheStorage } from "./storage";

export type CapabilitiesFetcher = (signal: AbortSignal) => Promise<unknown>;

export interface ReconnectSubscription {
  (onReconnect: () => void): () => void;
}

export interface CapabilitiesSnapshot {
  readonly status: CapabilitiesStateStatus;
  readonly capabilities: CapabilitiesPayload | null;
  readonly limits: CapabilityLimits;
  readonly features: FeatureMap;
  readonly overrides: FeatureMap;
  readonly fromCache: boolean;
  readonly error: string | null;
}

export interface CreateCapabilitiesStoreOptions {
  readonly fetcher: CapabilitiesFetcher;
  readonly storage?: CapabilitiesCacheStorage;
  readonly subscribeReconnect?: ReconnectSubscription;
  readonly devOverrides?: DevOverrideController;
  readonly logger?: CapabilitiesLogger;
  readonly isDev?: boolean;
}

export interface CapabilitiesStore {
  getSnapshot(): CapabilitiesSnapshot;
  isEnabled(featureId: FeatureId | null): boolean;
  refresh(): Promise<void>;
  subscribe(listener: (snapshot: CapabilitiesSnapshot) => void): () => void;
  destroy(): void;
  readonly devOverrides: DevOverrideController;
}

export function subscribeBrowserOnline(onReconnect: () => void): () => void {
  if (typeof window === "undefined") {
    return () => {};
  }
  window.addEventListener("online", onReconnect);
  return () => {
    window.removeEventListener("online", onReconnect);
  };
}

export function createCapabilitiesStore(
  options: CreateCapabilitiesStoreOptions,
): CapabilitiesStore {
  const storage = options.storage ?? createBrowserCapabilitiesStorage();
  const devOverrides = options.devOverrides ?? createDevOverrideController(options.isDev ?? false);
  const listeners = new Set<(snapshot: CapabilitiesSnapshot) => void>();

  let status: CapabilitiesStateStatus = "loading";
  let capabilities: CapabilitiesPayload | null = null;
  let fromCache = false;
  let error: string | null = null;
  let destroyed = false;
  let requestSeq = 0;
  let activeAbort: AbortController | null = null;

  const buildSnapshot = (): CapabilitiesSnapshot => {
    const overrides = devOverrides.getOverrides();
    return {
      status,
      capabilities,
      limits: getCapabilityLimits(capabilities),
      features: getEffectiveFeatures(capabilities, overrides),
      overrides,
      fromCache,
      error,
    };
  };

  let snapshot = buildSnapshot();

  const emit = (): void => {
    snapshot = buildSnapshot();
    for (const listener of listeners) {
      listener(snapshot);
    }
  };

  const unsubscribeOverrides = devOverrides.subscribe(() => {
    emit();
  });

  const refresh = async (): Promise<void> => {
    const seq = ++requestSeq;
    activeAbort?.abort();
    const controller = new AbortController();
    activeAbort = controller;

    status = "loading";
    error = null;
    emit();

    const isStale = (): boolean => destroyed || seq !== requestSeq;

    try {
      const raw = await options.fetcher(controller.signal);
      if (isStale()) {
        return;
      }
      const parsed = parseCapabilitiesResponse(raw, options.logger);
      if (!parsed) {
        throw new Error("Invalid capabilities payload");
      }
      await storage.set(parsed);
      if (isStale()) {
        return;
      }
      capabilities = parsed;
      fromCache = false;
      status = "ready";
      emit();
    } catch (err) {
      if (isStale()) {
        return;
      }
      const cached = await storage.get(KNOWN_SCHEMA_VERSION);
      if (isStale()) {
        return;
      }
      error = err instanceof Error ? err.message : "Failed to load capabilities";
      if (cached) {
        capabilities = cached;
        fromCache = true;
      } else {
        fromCache = false;
      }
      status = "failed";
      emit();
    }
  };

  const unsubscribeReconnect = (options.subscribeReconnect ?? subscribeBrowserOnline)(() => {
    void refresh();
  });

  return {
    getSnapshot(): CapabilitiesSnapshot {
      return snapshot;
    },
    isEnabled(featureId: FeatureId | null): boolean {
      return isKeyEnabled(featureId, capabilities, devOverrides.getOverrides());
    },
    refresh,
    subscribe(listener: (next: CapabilitiesSnapshot) => void): () => void {
      listeners.add(listener);
      listener(snapshot);
      return () => {
        listeners.delete(listener);
      };
    },
    destroy(): void {
      destroyed = true;
      activeAbort?.abort();
      unsubscribeOverrides();
      unsubscribeReconnect();
      listeners.clear();
    },
    devOverrides,
  };
}
