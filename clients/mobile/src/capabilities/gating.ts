import {
  FEATURE_IDS,
  KNOWN_SCHEMA_VERSION,
  type CapabilitiesPayload,
  type CapabilityLimits,
  type FeatureId,
  type FeatureMap,
} from "../types/generated/contracts";
import type { KeyAction, KeyDef } from "../keypad/types";

export type CapabilitiesStateStatus = "loading" | "ready" | "failed";

export const DEFAULT_SOFT_LIMITS: CapabilityLimits = {
  max_rows: 8,
  request_bytes: 4096,
  expression_characters: 2048,
  ast_nodes: 256,
  ast_depth: 32,
  symbols: 64,
  matrix_rows: 8,
  matrix_columns: 8,
  steps: 64,
};

export const STUB_ANNOUNCEMENT = "not available yet";

const KNOWN_FEATURES_SET: ReadonlySet<string> = new Set(FEATURE_IDS);

export interface CapabilitiesLogger {
  warn(message: string): void;
}

const defaultLogger: CapabilitiesLogger = {
  warn(message: string): void {
    console.warn(message);
  },
};

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readPositiveInt(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isInteger(value) && value >= 1 ? value : fallback;
}

export function parseCapabilitiesResponse(
  raw: unknown,
  logger: CapabilitiesLogger = defaultLogger,
): CapabilitiesPayload | null {
  if (!isPlainRecord(raw)) {
    return null;
  }

  const schemaVersion = raw["schema_version"];
  if (typeof schemaVersion !== "number" || !Number.isInteger(schemaVersion) || schemaVersion < 1) {
    return null;
  }

  if (schemaVersion > KNOWN_SCHEMA_VERSION) {
    logger.warn(
      `[capabilities] Received schema_version ${String(schemaVersion)} higher than known ${String(KNOWN_SCHEMA_VERSION)}; continuing in tolerant mode.`,
    );
  }

  const engineVersion =
    typeof raw["engine_version"] === "string" ? raw["engine_version"] : "unknown";

  const rawLimits = isPlainRecord(raw["limits"]) ? raw["limits"] : {};
  const limits: CapabilityLimits = {
    max_rows: readPositiveInt(rawLimits["max_rows"], DEFAULT_SOFT_LIMITS.max_rows),
    request_bytes: readPositiveInt(rawLimits["request_bytes"], DEFAULT_SOFT_LIMITS.request_bytes),
    expression_characters: readPositiveInt(
      rawLimits["expression_characters"],
      DEFAULT_SOFT_LIMITS.expression_characters,
    ),
    ast_nodes: readPositiveInt(rawLimits["ast_nodes"], DEFAULT_SOFT_LIMITS.ast_nodes),
    ast_depth: readPositiveInt(rawLimits["ast_depth"], DEFAULT_SOFT_LIMITS.ast_depth),
    symbols: readPositiveInt(rawLimits["symbols"], DEFAULT_SOFT_LIMITS.symbols),
    matrix_rows: readPositiveInt(rawLimits["matrix_rows"], DEFAULT_SOFT_LIMITS.matrix_rows),
    matrix_columns: readPositiveInt(rawLimits["matrix_columns"], DEFAULT_SOFT_LIMITS.matrix_columns),
    steps: readPositiveInt(rawLimits["steps"], DEFAULT_SOFT_LIMITS.steps),
  };

  const rawFeatures = isPlainRecord(raw["features"]) ? raw["features"] : {};
  const features: Partial<Record<FeatureId, boolean>> = {};
  for (const [key, value] of Object.entries(rawFeatures)) {
    // Ignore unknown FeatureIds cleanly; never branch on engine_version.
    if (KNOWN_FEATURES_SET.has(key) && typeof value === "boolean") {
      features[key as FeatureId] = value;
    }
  }

  return {
    schema_version: schemaVersion,
    engine_version: engineVersion,
    limits,
    features,
  };
}

export function isKeyEnabled(
  featureId: FeatureId | null,
  capabilities: CapabilitiesPayload | null,
  devOverrides?: FeatureMap,
): boolean {
  if (featureId === null) {
    return true;
  }
  if (devOverrides && Object.prototype.hasOwnProperty.call(devOverrides, featureId)) {
    return devOverrides[featureId] === true;
  }
  if (capabilities === null) {
    return false;
  }
  return capabilities.features[featureId] === true;
}

export function getEffectiveFeatures(
  capabilities: CapabilitiesPayload | null,
  devOverrides?: FeatureMap,
): FeatureMap {
  const result: Partial<Record<FeatureId, boolean>> = {};
  for (const id of FEATURE_IDS) {
    result[id] = isKeyEnabled(id, capabilities, devOverrides);
  }
  return result;
}

export function getCapabilityLimits(capabilities: CapabilitiesPayload | null): CapabilityLimits {
  return capabilities?.limits ?? DEFAULT_SOFT_LIMITS;
}

export interface KeyPressHandlers {
  readonly onExecute: (action: KeyAction, key: KeyDef) => void;
  readonly onStubPress: (key: KeyDef, hint: string) => void;
}

export interface KeyEvaluation {
  readonly enabled: boolean;
  readonly isStub: boolean;
  readonly a11yStateDisabled: boolean;
  readonly a11yHint: string;
}

export function evaluateKeyState(
  key: KeyDef,
  capabilities: CapabilitiesPayload | null,
  devOverrides?: FeatureMap,
): KeyEvaluation {
  const enabled = isKeyEnabled(key.featureId, capabilities, devOverrides);
  const isStub = !enabled;
  return {
    enabled,
    isStub,
    a11yStateDisabled: isStub,
    a11yHint: isStub ? `${key.a11yLabel}: ${STUB_ANNOUNCEMENT}` : key.a11yHint,
  };
}

export function handleKeyPress(
  key: KeyDef,
  capabilities: CapabilitiesPayload | null,
  handlers: KeyPressHandlers,
  devOverrides?: FeatureMap,
): boolean {
  if (!isKeyEnabled(key.featureId, capabilities, devOverrides)) {
    handlers.onStubPress(key, `${key.a11yLabel} is ${STUB_ANNOUNCEMENT}.`);
    return false;
  }
  handlers.onExecute(key.action, key);
  return true;
}
