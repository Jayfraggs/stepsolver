import type { HandednessMode } from "../a11y/preferences";
import type { KeyDef, KeypadPageId } from "./types";

export const MIN_TOUCH_TARGET_DP = 48;
export const TABLET_MIN_SIDE_DP = 600;
export const TABLET_MAX_TRAY_WIDTH_DP = 880;

export interface SafeAreaInsets {
  readonly top: number;
  readonly bottom: number;
  readonly left: number;
  readonly right: number;
}

export interface ViewportMetrics {
  readonly width: number;
  readonly height: number;
  readonly safeArea?: SafeAreaInsets;
}

export type DeviceFormFactor = "phone-portrait" | "phone-landscape" | "tablet";

export interface KeypadLayoutMetrics {
  readonly formFactor: DeviceFormFactor;
  readonly trayWidth: number;
  readonly trayHeight: number;
  readonly columns: number;
  readonly keyHeight: number;
  readonly keyMinWidth: number;
  readonly gap: number;
  readonly horizontalPadding: number;
  readonly bottomPadding: number;
  readonly tabBarHeight: number;
  readonly twoColumnGroups: boolean;
  readonly isCompact: boolean;
}

export function classifyFormFactor(width: number, height: number): DeviceFormFactor {
  const minSide = Math.min(width, height);
  if (minSide >= TABLET_MIN_SIDE_DP) {
    return "tablet";
  }
  return width > height ? "phone-landscape" : "phone-portrait";
}

export function computeKeypadLayout(
  viewport: ViewportMetrics,
  page: KeypadPageId,
  keysCount: number,
  handedness: HandednessMode = "default",
): KeypadLayoutMetrics {
  const safe = viewport.safeArea ?? { top: 0, bottom: 0, left: 0, right: 0 };
  const formFactor = classifyFormFactor(viewport.width, viewport.height);
  const horizontalPadding = Math.max(8, safe.left, safe.right);
  const bottomPadding = Math.max(8, safe.bottom);
  const oneHandedScale = handedness === "left" || handedness === "right" ? 0.88 : 1;

  if (formFactor === "phone-portrait") {
    // M03 target: phone portrait keypad occupies ~40-45% of screen height.
    const targetTrayHeight = Math.round(viewport.height * 0.43);
    const columns = page === "basic" ? 5 : 4;
    const rows = Math.max(1, Math.ceil(keysCount / columns));
    const gap = 6;
    const tabBarHeight = 48;
    const availableHeight = Math.max(
      rows * MIN_TOUCH_TARGET_DP + (rows - 1) * gap,
      targetTrayHeight - tabBarHeight - bottomPadding - 16,
    );
    const keyHeight = Math.max(
      MIN_TOUCH_TARGET_DP,
      Math.min(58, Math.floor((availableHeight - (rows - 1) * gap) / rows)),
    );
    const minTrayWidth =
      horizontalPadding * 2 + columns * MIN_TOUCH_TARGET_DP + (columns - 1) * gap;
    const trayWidth = Math.min(
      viewport.width,
      Math.max(minTrayWidth, Math.round(viewport.width * oneHandedScale)),
    );
    const usableWidth = trayWidth - horizontalPadding * 2 - (columns - 1) * gap;
    const keyMinWidth = Math.max(MIN_TOUCH_TARGET_DP, Math.floor(usableWidth / columns));
    const trayHeight = Math.min(
      Math.round(viewport.height * 0.45),
      Math.max(Math.round(viewport.height * 0.4), tabBarHeight + bottomPadding + 16 + rows * keyHeight + (rows - 1) * gap),
    );

    return {
      formFactor,
      trayWidth,
      trayHeight,
      columns,
      keyHeight,
      keyMinWidth,
      gap,
      horizontalPadding,
      bottomPadding,
      tabBarHeight,
      twoColumnGroups: false,
      isCompact: false,
    };
  }

  if (formFactor === "phone-landscape") {
    const columns = page === "basic" ? 8 : 6;
    const gap = 6;
    const tabBarHeight = 48;
    const keyHeight = MIN_TOUCH_TARGET_DP;
    const trayWidth = viewport.width;
    const usableWidth = trayWidth - horizontalPadding * 2 - (columns - 1) * gap;
    const keyMinWidth = Math.max(MIN_TOUCH_TARGET_DP, Math.floor(usableWidth / columns));
    const maxLandscapeTray = Math.round(viewport.height * 0.56);

    return {
      formFactor,
      trayWidth,
      trayHeight: Math.max(MIN_TOUCH_TARGET_DP * 2 + tabBarHeight, maxLandscapeTray),
      columns,
      keyHeight,
      keyMinWidth,
      gap,
      horizontalPadding,
      bottomPadding,
      tabBarHeight,
      twoColumnGroups: false,
      isCompact: true,
    };
  }

  // Tablet: wider keys and two-column page grouping.
  const trayWidth = Math.min(viewport.width, TABLET_MAX_TRAY_WIDTH_DP);
  const columns = page === "basic" ? 6 : 6;
  const rows = Math.max(1, Math.ceil(keysCount / columns));
  const gap = 8;
  const tabBarHeight = 52;
  const keyHeight = 56;
  const usableWidth = trayWidth - horizontalPadding * 2 - (columns - 1) * gap;
  const keyMinWidth = Math.max(60, Math.floor(usableWidth / columns));
  const trayHeight = Math.min(
    Math.round(viewport.height * 0.44),
    tabBarHeight + bottomPadding + 20 + rows * keyHeight + (rows - 1) * gap,
  );

  return {
    formFactor,
    trayWidth,
    trayHeight: Math.max(trayHeight, tabBarHeight + bottomPadding + 20 + MIN_TOUCH_TARGET_DP * 3),
    columns,
    keyHeight,
    keyMinWidth,
    gap,
    horizontalPadding,
    bottomPadding,
    tabBarHeight,
    twoColumnGroups: true,
    isCompact: false,
  };
}

export function splitKeysIntoTwoColumns(
  keys: readonly KeyDef[],
): readonly [readonly KeyDef[], readonly KeyDef[]] {
  const midpoint = Math.ceil(keys.length / 2);
  return [keys.slice(0, midpoint), keys.slice(midpoint)];
}
