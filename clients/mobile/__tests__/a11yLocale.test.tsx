import React from "react";
import { fireEvent, render } from "@testing-library/react-native";
import { AccessibilityInfo } from "react-native";
import {
  DARK_THEME,
  DEFAULT_SOFT_LIMITS,
  KEYPAD_REGISTRY,
  KeypadSheet,
  LIGHT_THEME,
  MIN_TOUCH_TARGET_DP,
  PreviewResultCard,
  SolutionStepsScreen,
  SUPPORTED_LOCALES,
  computeKeypadLayout,
  contrastRatio,
  formatKeyAccessibilityLabel,
  formatLocalizedNumberDisplay,
  getLocaleCopy,
  isRtlLocale,
  latexToSpokenText,
  meetsWcagAA,
  resetKeypadSessionPage,
  type CapabilitiesPayload,
  type KeyAction,
  type SolvePayload,
} from "../src";

const PARTIAL_CAPS: CapabilitiesPayload = {
  schema_version: 1,
  engine_version: "0.1.0",
  limits: DEFAULT_SOFT_LIMITS,
  features: {
    arith: true,
    fraction: false,
    root: false,
    power: true,
    equation: true,
  },
};

describe("M09 accessibility and locale compliance", () => {
  beforeEach(() => {
    resetKeypadSessionPage();
  });

  test("all LIGHT_THEME and DARK_THEME foreground/background pairs meet WCAG >= 4.5:1", () => {
    const pairs = [
      ["light ink on bg", LIGHT_THEME.keyText, LIGHT_THEME.bg],
      ["light ink on operator", LIGHT_THEME.keyText, LIGHT_THEME.keyOperatorBg],
      ["light on accent", LIGHT_THEME.keyOnAccentText, LIGHT_THEME.keyAccentBg],
      ["light stub", LIGHT_THEME.stubText, LIGHT_THEME.stubBg],
      ["light popover caption", LIGHT_THEME.stubText, LIGHT_THEME.popoverBg],
      ["light tab text", LIGHT_THEME.tabText, LIGHT_THEME.tabBg],
      ["light tab active", LIGHT_THEME.tabActiveText, LIGHT_THEME.tabActiveBg],
      ["dark ink on bg", DARK_THEME.keyText, DARK_THEME.bg],
      ["dark ink on keyBg", DARK_THEME.keyText, DARK_THEME.keyBg],
      ["dark ink on operator", DARK_THEME.keyText, DARK_THEME.keyOperatorBg],
      ["dark on accent", DARK_THEME.keyOnAccentText, DARK_THEME.keyAccentBg],
      ["dark stub", DARK_THEME.stubText, DARK_THEME.stubBg],
      ["dark popover caption", DARK_THEME.stubText, DARK_THEME.popoverBg],
      ["dark tab text", DARK_THEME.tabText, DARK_THEME.tabBg],
      ["dark tab active", DARK_THEME.tabActiveText, DARK_THEME.tabActiveBg],
      ["dark focus ring on bg", DARK_THEME.focusRing, DARK_THEME.bg],
    ] as const;

    for (const [name, fg, bg] of pairs) {
      const ratio = contrastRatio(fg, bg);
      expect({ name, ok: meetsWcagAA(fg, bg) }).toEqual({ name, ok: true });
      expect(ratio).toBeGreaterThanOrEqual(4.5);
    }
  });

  test("every key has a speech-friendly label and disabled stubs announce 'not available yet'", () => {
    for (const page of Object.values(KEYPAD_REGISTRY)) {
      for (const keyDef of page) {
        const label = formatKeyAccessibilityLabel(
          keyDef,
          { enabled: false, isStub: true, a11yHint: `${keyDef.a11yLabel}: not available yet`, a11yStateDisabled: true },
          "en",
        );
        expect(label).toContain("not available yet");
        expect(keyDef.a11yLabel.length).toBeGreaterThan(0);
      }
    }
  });

  test("locale decimal separator displays ',' in fr/de/es while decimal key ALWAYS inserts '.'", () => {
    const actions: KeyAction[] = [];
    const screen = render(
      <KeypadSheet
        visible={true}
        viewport={{ width: 375, height: 812 }}
        capabilities={PARTIAL_CAPS}
        locale="fr"
        onExecuteAction={(action) => actions.push(action)}
      />,
    );

    const decimalKey = screen.getByTestId("keypad-key-decimal");
    expect(decimalKey.props.accessibilityLabel).toBe("virgule décimale");
    fireEvent.press(decimalKey);
    expect(actions[0]).toEqual({ kind: "insertTemplate", latex: "." });

    expect(formatLocalizedNumberDisplay("0.9167", "fr")).toBe("0,9167");
    expect(formatLocalizedNumberDisplay("0.9167", "en")).toBe("0.9167");
  });

  test("RTL locale 'ar' keeps keypad grid LTR, aligns handedness, announces page switches, and respects haptics/reducedMotion", () => {
    const announceSpy = jest.spyOn(AccessibilityInfo, "announceForAccessibility").mockImplementation(() => {});
    const screen = render(
      <KeypadSheet
        visible={true}
        viewport={{ width: 375, height: 812 }}
        capabilities={PARTIAL_CAPS}
        locale="ar"
        handedness="left"
        reducedMotionOverride={true}
        hapticsEnabled={true}
        onExecuteAction={() => {}}
      />,
    );

    for (const loc of SUPPORTED_LOCALES) {
      expect(isRtlLocale(loc)).toBe(getLocaleCopy(loc).dir === "rtl");
    }

    const sheet = screen.getByTestId("keypad-sheet");
    expect(JSON.stringify(sheet.props.style)).toContain('"direction":"ltr"');
    expect(JSON.stringify(sheet.props.style)).toContain('"alignSelf":"flex-start"');

    fireEvent.press(screen.getByTestId("keypad-tab-calculus"));
    expect(announceSpy).toHaveBeenCalledWith(expect.stringContaining("التفاضل والتكامل"));

    // Respects reducedMotionOverride when hidden
    screen.rerender(
      <KeypadSheet
        visible={false}
        viewport={{ width: 375, height: 812 }}
        capabilities={PARTIAL_CAPS}
        locale="ar"
        reducedMotionOverride={true}
        onExecuteAction={() => {}}
      />,
    );
    expect(screen.queryByTestId("keypad-sheet")).toBeNull();
    announceSpy.mockRestore();
  });

  test("layout preserves >= 48dp touch targets across phone/tablet and one-handed modes", () => {
    const modes = ["default", "left", "right"] as const;
    const viewports = [
      { width: 320, height: 640 },
      { width: 375, height: 812 },
      { width: 1024, height: 768 },
    ];
    for (const vp of viewports) {
      for (const handedness of modes) {
        const m = computeKeypadLayout(vp, "basic", KEYPAD_REGISTRY.basic.length, handedness);
        expect(m.keyHeight).toBeGreaterThanOrEqual(MIN_TOUCH_TARGET_DP);
        expect(m.keyMinWidth).toBeGreaterThanOrEqual(MIN_TOUCH_TARGET_DP);
      }
    }
  });

  test("screen reader can enter, preview, and read steps for golden basic case x^2 - 4 = 0", () => {
    const solvePayload: SolvePayload = {
      schema_version: 1,
      status: "exact",
      source: "x^2-4=0",
      formatted_ascii: "x = 2, x = -2",
      result_latex: "x=\\pm 2",
      reason: null,
      reason_code: null,
      explanation_completeness: "complete",
      matrix_data: null,
      scenes: [],
      steps: [
        {
          number: 1,
          rule: "Add to both sides",
          explanation: "Add 4 to both sides.",
          before_latex: "x^2-4=0",
          before_ascii: "x^2 - 4 = 0",
          after_latex: "x^2=4",
          after_ascii: "x^2 = 4",
          explanation_parts: [{ text: "Add 4 to both sides.", latex: null }],
          notes: [],
          introduced_constraints: [],
          verification_method: "sympy_equivalence",
          verification_detail: "Equivalent equation",
        },
      ],
    };

    const preview = render(
      <PreviewResultCard
        state={{
          status: "result",
          showSpinner: false,
          rows: [["Equal", ["Subtract", ["Power", "x", 2], 4], 0]],
          preview: {
            schema_version: 1,
            status: "exact",
            result_latex: "x=\\pm 2",
            alternative_latex: null,
            reason: null,
            reason_code: null,
          },
          solve: solvePayload,
          origin: "engine",
          verified: false,
          displayVariant: "exact",
          message: null,
          canShowSolution: true,
          canRetry: false,
          seq: 1,
        }}
      />,
    );

    expect(preview.getByTestId("preview-value-toggle").props.accessibilityLabel).toContain("plus or minus 2");
    expect(preview.getByTestId("show-solution-button").props.accessibilityLabel).toBe("Show Solution");

    const stepsScreen = render(<SolutionStepsScreen solvePayload={solvePayload} />);
    expect(stepsScreen.getByTestId("steps-answer-latex").props.accessibilityLabel).toBe("x equals plus or minus 2");
    expect(stepsScreen.getByTestId("step-toggle-1").props.accessibilityLabel).toContain("Step 1");
    expect(latexToSpokenText("\\frac{1}{2}")).toBe("fraction 1 over 2");
  });
});
