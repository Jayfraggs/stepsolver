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

const A11Y_KEY = "stepsolver-a11y-prefs-v1";

export function normalizeHandedness(v: string | null | undefined): HandednessMode {
  return v === "left" || v === "right" ? v : "default";
}

export function normalizeA11yPreferences(raw: unknown): A11yPreferences {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return DEFAULT_A11Y_PREFERENCES;
  const r = raw as Record<string, unknown>;
  return {
    locale: normalizeLocale(typeof r["locale"] === "string" ? r["locale"] : "en"),
    handedness: normalizeHandedness(typeof r["handedness"] === "string" ? r["handedness"] : "default"),
    reducedMotion: r["reducedMotion"] === true,
    hapticsEnabled: r["hapticsEnabled"] === true,
  };
}

export function loadA11yPreferences(): A11yPreferences {
  try {
    if (typeof window === "undefined") return DEFAULT_A11Y_PREFERENCES;
    const raw = window.localStorage.getItem(A11Y_KEY);
    return raw ? normalizeA11yPreferences(JSON.parse(raw)) : DEFAULT_A11Y_PREFERENCES;
  } catch {
    return DEFAULT_A11Y_PREFERENCES;
  }
}

export function saveA11yPreferences(prefs: A11yPreferences): void {
  try {
    if (typeof window !== "undefined") window.localStorage.setItem(A11Y_KEY, JSON.stringify(prefs));
  } catch {
    // Ignore private-mode storage errors.
  }
}
