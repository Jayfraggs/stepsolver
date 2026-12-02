import {
  KEYPAD_REGISTRY,
  MIN_TOUCH_TARGET_DP,
  TABLET_MAX_TRAY_WIDTH_DP,
  classifyFormFactor,
  computeKeypadLayout,
} from "../src";

describe("responsive keypad layout", () => {
  it("keeps phone portrait height within 40-45% and enforces >= 48dp touch targets with safe areas", () => {
    const metrics = computeKeypadLayout(
      { width: 375, height: 812, safeArea: { top: 44, bottom: 34, left: 0, right: 0 } },
      "basic",
      KEYPAD_REGISTRY.basic.length,
    );

    expect(metrics.formFactor).toBe("phone-portrait");
    expect(metrics.twoColumnGroups).toBe(false);
    expect(metrics.keyHeight).toBeGreaterThanOrEqual(MIN_TOUCH_TARGET_DP);
    expect(metrics.keyMinWidth).toBeGreaterThanOrEqual(MIN_TOUCH_TARGET_DP);
    expect(metrics.bottomPadding).toBeGreaterThanOrEqual(34);
    const ratio = metrics.trayHeight / 812;
    expect(ratio).toBeGreaterThanOrEqual(0.4);
    expect(ratio).toBeLessThanOrEqual(0.45);
  });

  it("switches to compact layout in phone landscape so editor stays visible", () => {
    const metrics = computeKeypadLayout(
      { width: 812, height: 375, safeArea: { top: 0, bottom: 21, left: 44, right: 44 } },
      "basic",
      KEYPAD_REGISTRY.basic.length,
    );

    expect(metrics.formFactor).toBe("phone-landscape");
    expect(metrics.isCompact).toBe(true);
    expect(metrics.columns).toBeGreaterThanOrEqual(6);
    expect(metrics.keyHeight).toBeGreaterThanOrEqual(MIN_TOUCH_TARGET_DP);
    expect(metrics.horizontalPadding).toBeGreaterThanOrEqual(44);
  });

  it("enables wider keys and two-column groups on tablets in both orientations", () => {
    const portrait = computeKeypadLayout(
      { width: 768, height: 1024 },
      "functions",
      KEYPAD_REGISTRY.functions.length,
    );
    const landscape = computeKeypadLayout(
      { width: 1280, height: 800 },
      "calculus",
      KEYPAD_REGISTRY.calculus.length,
    );

    expect(classifyFormFactor(768, 1024)).toBe("tablet");
    expect(portrait.twoColumnGroups).toBe(true);
    expect(portrait.keyMinWidth).toBeGreaterThanOrEqual(60);
    expect(landscape.twoColumnGroups).toBe(true);
    expect(landscape.trayWidth).toBeLessThanOrEqual(TABLET_MAX_TRAY_WIDTH_DP);
  });
});
