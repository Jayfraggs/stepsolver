export type ThemeMode = "light" | "dark";

export interface KeypadThemeTokens {
  readonly mode: ThemeMode;
  readonly bg: string;
  readonly trayBg: string;
  readonly trayBorder: string;
  readonly tabBg: string;
  readonly tabActiveBg: string;
  readonly tabText: string;
  readonly tabActiveText: string;
  readonly keyBg: string;
  readonly keyOperatorBg: string;
  readonly keyAccentBg: string;
  readonly keyPressedBg: string;
  readonly keyBorder: string;
  readonly keyText: string;
  readonly keyOnAccentText: string;
  readonly stubBg: string;
  readonly stubBorder: string;
  readonly stubText: string;
  readonly popoverBg: string;
  readonly popoverBorder: string;
  readonly popoverScrim: string;
  readonly toastBg: string;
  readonly toastText: string;
  readonly focusRing: string;
}

export const LIGHT_THEME: KeypadThemeTokens = {
  mode: "light",
  bg: "#FFFFFF",
  trayBg: "#F4F5F7",
  trayBorder: "#D8DBE2",
  tabBg: "#EAECEF",
  tabActiveBg: "#C91F32",
  tabText: "#18191C",
  tabActiveText: "#FFFFFF",
  keyBg: "#FFFFFF",
  keyOperatorBg: "#E9EDF4",
  keyAccentBg: "#C91F32",
  keyPressedBg: "#DCE2EC",
  keyBorder: "#D0D5DF",
  keyText: "#18191C",
  keyOnAccentText: "#FFFFFF",
  stubBg: "#ECEDF0",
  stubBorder: "#C5C9D3",
  stubText: "#555963",
  popoverBg: "#FFFFFF",
  popoverBorder: "#BFC5D2",
  popoverScrim: "rgba(24, 25, 28, 0.28)",
  toastBg: "#18191C",
  toastText: "#FFFFFF",
  focusRing: "#C91F32",
};

export const DARK_THEME: KeypadThemeTokens = {
  mode: "dark",
  bg: "#141518",
  trayBg: "#1D1E22",
  trayBorder: "#343741",
  tabBg: "#262830",
  tabActiveBg: "#C91F32",
  tabText: "#F3F4F6",
  tabActiveText: "#FFFFFF",
  keyBg: "#272930",
  keyOperatorBg: "#31343F",
  keyAccentBg: "#C91F32",
  keyPressedBg: "#3D414F",
  keyBorder: "#3C404C",
  keyText: "#F3F4F6",
  keyOnAccentText: "#FFFFFF",
  stubBg: "#202228",
  stubBorder: "#353844",
  stubText: "#9499A6",
  popoverBg: "#2C2F38",
  popoverBorder: "#4B5060",
  popoverScrim: "rgba(0, 0, 0, 0.52)",
  toastBg: "#F3F4F6",
  toastText: "#141518",
  focusRing: "#FF6B78",
};

export function getKeypadTheme(mode: ThemeMode): KeypadThemeTokens {
  return mode === "dark" ? DARK_THEME : LIGHT_THEME;
}

export const SPACING = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
} as const;

export const MOTION = {
  pressMs: 40,
  sheetMs: 220,
} as const;
