import {
  DEFAULT_SOFT_LIMITS,
  FEATURE_IDS,
  KEYPAD_REGISTRY,
  STUB_ANNOUNCEMENT,
  evaluateKeyState,
  getCapabilityLimits,
  handleKeyPress,
  isKeyEnabled,
  parseCapabilitiesResponse,
  type CapabilitiesPayload,
  type FeatureId,
  type KeyDef,
} from "../src";

function makeCapabilities(
  overrides: Partial<Record<FeatureId, boolean>> = {},
  schemaVersion = 1,
  engineVersion = "0.1.0",
): CapabilitiesPayload {
  return {
    schema_version: schemaVersion,
    engine_version: engineVersion,
    limits: { ...DEFAULT_SOFT_LIMITS, max_rows: 10 },
    features: overrides,
  };
}

describe("capability gating matrix", () => {
  it("enables null keys in every state and requires explicit === true for gated keys", () => {
    const readyCaps = makeCapabilities({ arith: true, fraction: false });

    // Loading / failed without cache (capabilities === null)
    expect(isKeyEnabled(null, null)).toBe(true);
    expect(isKeyEnabled("arith", null)).toBe(false);
    expect(isKeyEnabled("fraction", null)).toBe(false);
    expect(isKeyEnabled("integral", null)).toBe(false);

    // Ready
    expect(isKeyEnabled(null, readyCaps)).toBe(true);
    expect(isKeyEnabled("arith", readyCaps)).toBe(true);
    expect(isKeyEnabled("fraction", readyCaps)).toBe(false);
    expect(isKeyEnabled("integral", readyCaps)).toBe(false);
  });

  it("ignores unknown flags, never branches on engine_version, and logs higher schema_version", () => {
    const warnings: string[] = [];
    const parsed = parseCapabilitiesResponse(
      {
        schema_version: 99,
        engine_version: "9.9.9-experimental",
        limits: { ...DEFAULT_SOFT_LIMITS, max_rows: 12 },
        features: {
          arith: true,
          unknown_future_flag: true,
          trig: "not-a-boolean",
        },
        extra_server_field: "ignored",
      },
      {
        warn(msg: string) {
          warnings.push(msg);
        },
      },
    );

    expect(parsed).not.toBeNull();
    expect(parsed?.schema_version).toBe(99);
    expect(parsed?.features).toEqual({ arith: true });
    expect(warnings.length).toBe(1);
    expect(warnings[0]).toContain("99");
    expect(getCapabilityLimits(parsed).max_rows).toBe(12);
    expect(getCapabilityLimits(null)).toEqual(DEFAULT_SOFT_LIMITS);
  });

  it("makes stub key presses inert to the editor and announces 'not available yet'", () => {
    const fractionKey = KEYPAD_REGISTRY.basic.find((k): k is KeyDef => k.id === "fraction");
    const backspaceKey = KEYPAD_REGISTRY.basic.find((k): k is KeyDef => k.id === "backspace");
    expect(fractionKey).toBeDefined();
    expect(backspaceKey).toBeDefined();
    if (!fractionKey || !backspaceKey) return;

    const caps = makeCapabilities({ fraction: false });
    const executed: string[] = [];
    const stubHints: string[] = [];

    const stubState = evaluateKeyState(fractionKey, caps);
    expect(stubState.enabled).toBe(false);
    expect(stubState.isStub).toBe(true);
    expect(stubState.a11yStateDisabled).toBe(true);
    expect(stubState.a11yHint).toContain(STUB_ANNOUNCEMENT);

    const ranStub = handleKeyPress(fractionKey, caps, {
      onExecute: (action) => executed.push(action.kind),
      onStubPress: (_key, hint) => stubHints.push(hint),
    });
    expect(ranStub).toBe(false);
    expect(executed).toEqual([]);
    expect(stubHints).toEqual([`fraction is ${STUB_ANNOUNCEMENT}.`]);

    const ranNull = handleKeyPress(backspaceKey, null, {
      onExecute: (action) => executed.push(action.kind),
      onStubPress: (_key, hint) => stubHints.push(hint),
    });
    expect(ranNull).toBe(true);
    expect(executed).toEqual(["command"]);
  });

  it("exposes all canonical FeatureIds in DEFAULT_SOFT_LIMITS / FEATURE_IDS", () => {
    expect(FEATURE_IDS.length).toBe(42);
    expect(FEATURE_IDS).toContain("graph");
  });
});
