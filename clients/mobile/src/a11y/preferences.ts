import { normalizeLocale, type SupportedLocale } from "./locale";

export const HANDEDNESS_MODES = ["default", "left", "right"] as const;
export type HandednessMode = (typeof HANDEDNESS_MODES)[number];

export interface A11yPreferences {
  readonly locale: SupportedLocale;
  readonly handedness: HandednessMode;
  readonly reducedMotion: boolean;
  readonly hapticsEnabled: boolean;
}

export const DEFAULT_A11Y_PREFERENCES: A11yPreferences = {
  locale: "en",
  handedness: "default",
  reducedMotion: false,
  hapticsEnabled: false,
};

export function normalizeHandedness(v: string | null | undefined): HandednessMode {
  return v === "left" || v === "right" ? v : "default";
}

export function normalizeA11yPreferences(raw: unknown): A11yPreferences {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return DEFAULT_A11Y_PREFERENCES;
  }
  const r = raw as Record<string, unknown>;
  return {
    locale: normalizeLocale(typeof r["locale"] === "string" ? r["locale"] : "en"),
    handedness: normalizeHandedness(typeof r["handedness"] === "string" ? r["handedness"] : "default"),
    reducedMotion: r["reducedMotion"] === true,
    hapticsEnabled: r["hapticsEnabled"] === true,
  };
}
