import React, { act } from "react";
import { fireEvent, render } from "@testing-library/react-native";
import {
  DEFAULT_SOFT_LIMITS,
  KEYPAD_PAGES,
  KEYPAD_REGISTRY,
  KeypadSheet,
  getLastKeypadPage,
  resetKeypadSessionPage,
  type CapabilitiesPayload,
  type KeyAction,
} from "../src";
import { __setReducedMotionMock } from "./mocks/react-native-reanimated";

const ALL_ENABLED_CAPS: CapabilitiesPayload = {
  schema_version: 1,
  engine_version: "0.1.0",
  limits: DEFAULT_SOFT_LIMITS,
  features: {
    arith: true,
    fraction: true,
    mixed_number: true,
    power: true,
    root: true,
    percent: true,
    pi_e: true,
    infinity: true,
    abs: true,
    factorial: true,
    inequality: true,
    equation: true,
    system: true,
    log: true,
    ln_exp: true,
    trig: true,
    trig_reciprocal: false,
    trig_inverse: true,
    hyperbolic: true,
    hyperbolic_inverse: true,
    degrees: true,
    dms: true,
    function_def: true,
    sign: true,
    list: false,
    subscript: true,
    sequence: false,
    limit: true,
    limit_one_sided: true,
    derivative: true,
    derivative_var: true,
    derivative_nth: true,
    integral: true,
    integral_definite: true,
    sum: true,
    ode: true,
    combinatorics: true,
    complex: true,
    conjugate: true,
    matrix: true,
    determinant: true,
  },
};

const PHONE_PORTRAIT = { width: 375, height: 812, safeArea: { top: 44, bottom: 34, left: 0, right: 0 } };
const TABLET_LANDSCAPE = { width: 1024, height: 768 };

describe("KeypadSheet native keypad UI", () => {
  beforeEach(() => {
    resetKeypadSessionPage();
    __setReducedMotionMock(false);
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it("renders all 4 pages from KEYPAD_REGISTRY and remembers last page per session", () => {
    const actions: KeyAction[] = [];
    const { getByTestId, unmount } = render(
      <KeypadSheet
        visible={true}
        viewport={PHONE_PORTRAIT}
        capabilities={ALL_ENABLED_CAPS}
        onExecuteAction={(action) => actions.push(action)}
      />,
    );

    expect(getByTestId("keypad-page-basic")).toBeTruthy();

    for (const page of KEYPAD_PAGES) {
      fireEvent.press(getByTestId(`keypad-tab-${page}`));
      expect(getByTestId(`keypad-page-${page}`)).toBeTruthy();
      for (const keyDef of KEYPAD_REGISTRY[page]) {
        expect(getByTestId(`keypad-key-${keyDef.id}`)).toBeTruthy();
      }
      expect(getLastKeypadPage()).toBe(page);
    }

    unmount();

    // New session mount restores last page ("calculus")
    const second = render(
      <KeypadSheet
        visible={true}
        viewport={PHONE_PORTRAIT}
        capabilities={ALL_ENABLED_CAPS}
        onExecuteAction={(action) => actions.push(action)}
      />,
    );
    expect(second.getByTestId("keypad-page-calculus")).toBeTruthy();
  });

  it("types fast expression taps in exact order and keeps stub keys inert", () => {
    const actions: KeyAction[] = [];
    const partialCaps: CapabilitiesPayload = {
      ...ALL_ENABLED_CAPS,
      features: { arith: true, fraction: false },
    };

    const { getByTestId } = render(
      <KeypadSheet
        visible={true}
        viewport={PHONE_PORTRAIT}
        capabilities={partialCaps}
        onExecuteAction={(action) => actions.push(action)}
      />,
    );

    for (const keyId of ["digit_1", "digit_2", "op_add", "digit_7", "op_mul", "digit_3"]) {
      fireEvent.press(getByTestId(`keypad-key-${keyId}`));
    }
    expect(actions).toEqual([
      { kind: "insertTemplate", latex: "1" },
      { kind: "insertTemplate", latex: "2" },
      { kind: "insertTemplate", latex: "+" },
      { kind: "insertTemplate", latex: "7" },
      { kind: "insertTemplate", latex: "\\cdot" },
      { kind: "insertTemplate", latex: "3" },
    ]);

    // Tapping disabled stub key does nothing to editor and shows toast
    fireEvent.press(getByTestId("keypad-key-fraction"));
    expect(actions).toHaveLength(6);
    expect(getByTestId("keypad-stub-toast")).toBeTruthy();
  });

  it("opens long-press alternates popover and gates alternates by capability", () => {
    const actions: KeyAction[] = [];
    const caps: CapabilitiesPayload = {
      ...ALL_ENABLED_CAPS,
      features: { ...ALL_ENABLED_CAPS.features, mixed_number: false },
    };

    const { getByTestId, queryByTestId } = render(
      <KeypadSheet
        visible={true}
        viewport={PHONE_PORTRAIT}
        capabilities={caps}
        onExecuteAction={(action) => actions.push(action)}
      />,
    );

    fireEvent(getByTestId("keypad-key-square"), "longPress");
    expect(getByTestId("keypad-alternates-popover")).toBeTruthy();
    fireEvent.press(getByTestId("keypad-key-power"));
    expect(actions).toEqual([{ kind: "insertTemplate", latex: "^{#?}" }]);
    expect(queryByTestId("keypad-alternates-popover")).toBeNull();

    // Long-press on fraction opens mixed_number (disabled stub in caps)
    fireEvent(getByTestId("keypad-key-fraction"), "longPress");
    fireEvent.press(getByTestId("keypad-key-mixed_number"));
    expect(actions).toHaveLength(1);
    expect(getByTestId("keypad-stub-toast")).toBeTruthy();
  });

  it("supports hold-to-repeat on backspace and stops on pressOut", () => {
    jest.useFakeTimers();
    const actions: KeyAction[] = [];

    const { getByTestId } = render(
      <KeypadSheet
        visible={true}
        viewport={PHONE_PORTRAIT}
        capabilities={ALL_ENABLED_CAPS}
        onExecuteAction={(action) => actions.push(action)}
      />,
    );

    const backspace = getByTestId("keypad-key-backspace");
    act(() => {
      fireEvent(backspace, "pressIn");
      jest.advanceTimersByTime(350 + 110 * 2);
      fireEvent(backspace, "pressOut");
    });

    expect(actions.length).toBeGreaterThanOrEqual(3);
    expect(actions.every((a) => a.kind === "command" && a.name === "deleteBackward")).toBe(true);
  });

  it("uses two-column split on tablets and respects reduced motion when hidden", () => {
    const { getByTestId, rerender, queryByTestId } = render(
      <KeypadSheet
        visible={true}
        viewport={TABLET_LANDSCAPE}
        capabilities={ALL_ENABLED_CAPS}
        onExecuteAction={() => {}}
      />,
    );
    expect(getByTestId("keypad-tablet-split-basic")).toBeTruthy();

    __setReducedMotionMock(true);
    rerender(
      <KeypadSheet
        visible={false}
        viewport={TABLET_LANDSCAPE}
        capabilities={ALL_ENABLED_CAPS}
        onExecuteAction={() => {}}
      />,
    );
    expect(queryByTestId("keypad-sheet")).toBeNull();
  });

  it.each(["light", "dark"] as const)(
    "matches visual snapshots across all 4 pages in %s theme",
    (themeMode) => {
      for (const page of KEYPAD_PAGES) {
        const tree = render(
          <KeypadSheet
            visible={true}
            viewport={PHONE_PORTRAIT}
            capabilities={ALL_ENABLED_CAPS}
            themeMode={themeMode}
            initialPage={page}
            onExecuteAction={() => {}}
          />,
        ).toJSON();
        expect(tree).toMatchSnapshot(`keypad-${themeMode}-${page}`);
      }
    },
  );
});
