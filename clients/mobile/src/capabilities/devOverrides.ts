import type { FeatureId, FeatureMap } from "../types/generated/contracts";

export interface DevOverrideController {
  getOverrides(): FeatureMap;
  setOverride(featureId: FeatureId, value: boolean | undefined): void;
  reset(): void;
  subscribe(listener: () => void): () => void;
}

export function createDevOverrideController(isDev: boolean): DevOverrideController {
  let overrides: Partial<Record<FeatureId, boolean>> = {};
  const listeners = new Set<() => void>();

  const notify = (): void => {
    for (const listener of listeners) {
      listener();
    }
  };

  return {
    getOverrides(): FeatureMap {
      return isDev ? overrides : {};
    },
    setOverride(featureId: FeatureId, value: boolean | undefined): void {
      if (!isDev) {
        return;
      }
      const next: Partial<Record<FeatureId, boolean>> = {};
      for (const [key, entry] of Object.entries(overrides)) {
        if (key !== featureId && typeof entry === "boolean") {
          next[key as FeatureId] = entry;
        }
      }
      if (value !== undefined) {
        next[featureId] = value;
      }
      overrides = next;
      notify();
    },
    reset(): void {
      if (!isDev) {
        return;
      }
      overrides = {};
      notify();
    },
    subscribe(listener: () => void): () => void {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
  };
}
