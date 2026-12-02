import assert from "node:assert/strict";
import test from "node:test";

import {
  DEFAULT_SOFT_LIMITS,
  FEATURE_IDS,
  KEYPAD_REGISTRY,
  KNOWN_SCHEMA_VERSION,
  MemoryCapabilitiesStorage,
  STUB_ANNOUNCEMENT,
  createCapabilitiesStore,
  createDevOverrideController,
  evaluateKeyState,
  getCapabilityLimits,
  handleKeyPress,
  isKeyEnabled,
  parseCapabilitiesResponse,
} from "../src/stepsolver/web_assets/keypad.mjs";

function makeCaps(features = {}, schemaVersion = 1, engineVersion = "0.1.0") {
  return {
    schema_version: schemaVersion,
    engine_version: engineVersion,
    limits: { ...DEFAULT_SOFT_LIMITS, max_rows: 10 },
    features,
  };
}

test("web gating matrix: null always enabled, gated requires explicit === true", () => {
  const ready = makeCaps({ arith: true, fraction: false });

  assert.equal(isKeyEnabled(null, null), true);
  assert.equal(isKeyEnabled("arith", null), false);
  assert.equal(isKeyEnabled("fraction", null), false);
  assert.equal(isKeyEnabled("integral", null), false);

  assert.equal(isKeyEnabled(null, ready), true);
  assert.equal(isKeyEnabled("arith", ready), true);
  assert.equal(isKeyEnabled("fraction", ready), false);
  assert.equal(isKeyEnabled("integral", ready), false);
  assert.equal(FEATURE_IDS.length, 42);
  assert.ok(FEATURE_IDS.includes("graph"));
});

test("web parseCapabilitiesResponse ignores unknown flags and warns on higher schema_version", () => {
  const warnings = [];
  const parsed = parseCapabilitiesResponse(
    {
      schema_version: 99,
      engine_version: "9.9.9",
      limits: { ...DEFAULT_SOFT_LIMITS, max_rows: 12 },
      features: { arith: true, future_flag: true, trig: "bad" },
      extra_field: "ignored",
    },
    { warn: (msg) => warnings.push(msg) },
  );

  assert.ok(parsed);
  assert.equal(parsed.schema_version, 99);
  assert.deepEqual(parsed.features, { arith: true });
  assert.equal(warnings.length, 1);
  assert.ok(warnings[0].includes("99"));
  assert.equal(getCapabilityLimits(parsed).max_rows, 12);
});

test("web stub key press is inert and announces 'not available yet'", () => {
  const fractionKey = KEYPAD_REGISTRY.basic.find((k) => k.id === "fraction");
  const backspaceKey = KEYPAD_REGISTRY.basic.find((k) => k.id === "backspace");
  assert.ok(fractionKey && backspaceKey);

  const caps = makeCaps({ fraction: false });
  const executed = [];
  const stubHints = [];

  const stubState = evaluateKeyState(fractionKey, caps);
  assert.equal(stubState.enabled, false);
  assert.equal(stubState.isStub, true);
  assert.equal(stubState.a11yStateDisabled, true);
  assert.ok(stubState.a11yHint.includes(STUB_ANNOUNCEMENT));

  const ranStub = handleKeyPress(fractionKey, caps, {
    onExecute: (action) => executed.push(action.kind),
    onStubPress: (_key, hint) => stubHints.push(hint),
  });
  assert.equal(ranStub, false);
  assert.deepEqual(executed, []);
  assert.deepEqual(stubHints, [`fraction is ${STUB_ANNOUNCEMENT}.`]);

  const ranNull = handleKeyPress(backspaceKey, null, {
    onExecute: (action) => executed.push(action.kind),
    onStubPress: (_key, hint) => stubHints.push(hint),
  });
  assert.equal(ranNull, true);
  assert.deepEqual(executed, ["command"]);
});

test("web capabilities store handles loading, cache fallback on reconnect, and dev overrides", async () => {
  const storage = new MemoryCapabilitiesStorage();
  const devOverrides = createDevOverrideController(true);
  let reconnect = null;
  let shouldFail = false;

  const store = createCapabilitiesStore({
    storage,
    devOverrides,
    subscribeReconnect: (cb) => {
      reconnect = cb;
      return () => {
        reconnect = null;
      };
    },
    fetcher: async () => {
      if (shouldFail) throw new Error("offline");
      return {
        schema_version: KNOWN_SCHEMA_VERSION,
        engine_version: "0.1.0",
        limits: { ...DEFAULT_SOFT_LIMITS, max_rows: 6 },
        features: { arith: true, equation: true, integral: false },
      };
    },
  });

  assert.equal(store.getSnapshot().status, "loading");
  assert.equal(store.isEnabled(null), true);
  assert.equal(store.isEnabled("arith"), false);

  await store.refresh();
  assert.equal(store.getSnapshot().status, "ready");
  assert.equal(store.isEnabled("arith"), true);
  assert.equal(store.isEnabled("integral"), false);
  assert.equal(store.getSnapshot().limits.max_rows, 6);

  devOverrides.setOverride("integral", true);
  assert.equal(store.isEnabled("integral"), true);
  devOverrides.reset();
  assert.equal(store.isEnabled("integral"), false);

  shouldFail = true;
  assert.ok(reconnect);
  reconnect();
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(store.getSnapshot().status, "failed");
  assert.equal(store.getSnapshot().fromCache, true);
  assert.equal(store.isEnabled("arith"), true);
  assert.equal(store.isEnabled("integral"), false);

  store.destroy();
});
