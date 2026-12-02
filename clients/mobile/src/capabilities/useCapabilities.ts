import { useCallback, useEffect, useMemo, useRef, useState } from "react";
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
import { MemoryCapabilitiesStorage, type CapabilitiesCacheStorage } from "./storage";

export type CapabilitiesFetcher = (signal: AbortSignal) => Promise<unknown>;

export interface ReconnectSubscription {
  (onReconnect: () => void): () => void;
}

export interface UseCapabilitiesOptions {
  readonly fetcher: CapabilitiesFetcher;
  readonly storage?: CapabilitiesCacheStorage;
  readonly subscribeReconnect?: ReconnectSubscription;
  readonly devOverrides?: DevOverrideController;
  readonly logger?: CapabilitiesLogger;
  readonly isDev?: boolean;
}

export interface UseCapabilitiesResult {
  readonly status: CapabilitiesStateStatus;
  readonly capabilities: CapabilitiesPayload | null;
  readonly limits: CapabilityLimits;
  readonly features: FeatureMap;
  readonly fromCache: boolean;
  readonly error: string | null;
  readonly isEnabled: (featureId: FeatureId | null) => boolean;
  readonly refresh: () => Promise<void>;
}

export function useCapabilities(options: UseCapabilitiesOptions): UseCapabilitiesResult {
  const storage = useMemo(
    () => options.storage ?? new MemoryCapabilitiesStorage(),
    [options.storage],
  );
  const devController = useMemo(
    () => options.devOverrides ?? createDevOverrideController(options.isDev ?? false),
    [options.devOverrides, options.isDev],
  );

  const [status, setStatus] = useState<CapabilitiesStateStatus>("loading");
  const [capabilities, setCapabilities] = useState<CapabilitiesPayload | null>(null);
  const [fromCache, setFromCache] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [overrideSnapshot, setOverrideSnapshot] = useState<FeatureMap>(() =>
    devController.getOverrides(),
  );

  const mountedRef = useRef(true);
  const requestSeqRef = useRef(0);
  const activeAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    setOverrideSnapshot(devController.getOverrides());
    return devController.subscribe(() => {
      setOverrideSnapshot(devController.getOverrides());
    });
  }, [devController]);

  const loadCapabilities = useCallback(async (): Promise<void> => {
    const seq = ++requestSeqRef.current;
    activeAbortRef.current?.abort();
    const controller = new AbortController();
    activeAbortRef.current = controller;

    setStatus("loading");
    setError(null);

    const isStale = (): boolean => !mountedRef.current || seq !== requestSeqRef.current;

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
      setCapabilities(parsed);
      setFromCache(false);
      setStatus("ready");
    } catch (err) {
      if (isStale()) {
        return;
      }
      const cached = await storage.get(KNOWN_SCHEMA_VERSION);
      if (isStale()) {
        return;
      }
      const message = err instanceof Error ? err.message : "Failed to load capabilities";
      setError(message);
      if (cached) {
        setCapabilities(cached);
        setFromCache(true);
      } else {
        setFromCache(false);
      }
      setStatus("failed");
    }
  }, [options.fetcher, options.logger, storage]);

  useEffect(() => {
    mountedRef.current = true;
    void loadCapabilities();

    const unsubscribeReconnect = options.subscribeReconnect?.(() => {
      void loadCapabilities();
    });

    return () => {
      mountedRef.current = false;
      activeAbortRef.current?.abort();
      unsubscribeReconnect?.();
    };
  }, [loadCapabilities, options.subscribeReconnect]);

  const isEnabled = useCallback(
    (featureId: FeatureId | null): boolean =>
      isKeyEnabled(featureId, capabilities, overrideSnapshot),
    [capabilities, overrideSnapshot],
  );

  const limits = useMemo(() => getCapabilityLimits(capabilities), [capabilities]);
  const features = useMemo(
    () => getEffectiveFeatures(capabilities, overrideSnapshot),
    [capabilities, overrideSnapshot],
  );

  return {
    status,
    capabilities,
    limits,
    features,
    fromCache,
    error,
    isEnabled,
    refresh: loadCapabilities,
  };
}
