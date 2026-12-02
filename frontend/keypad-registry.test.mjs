import assert from "node:assert/strict";
import test from "node:test";

import {
  FEATURE_IDS,
  KEYPAD_REGISTRY,
  assertValidKeyRegistry,
  flattenKeys,
  getReferencedFeatureIds,
  validateKeyRegistry,
} from "../src/stepsolver/web_assets/keypad.mjs";

test("web KEYPAD_REGISTRY passes startup validation with zero errors", () => {
  assert.deepEqual(validateKeyRegistry(KEYPAD_REGISTRY), []);
  assert.doesNotThrow(() => assertValidKeyRegistry(KEYPAD_REGISTRY));
});

test("web KEYPAD_REGISTRY covers all 4 pages and all 41 FeatureIds including trig_reciprocal (D1)", () => {
  assert.deepEqual(Object.keys(KEYPAD_REGISTRY), ["basic", "functions", "trig", "calculus"]);
  const referenced = getReferencedFeatureIds(KEYPAD_REGISTRY);
  for (const featureId of FEATURE_IDS) {
    assert.equal(referenced.has(featureId), true, `missing FeatureId in registry: ${featureId}`);
  }
  assert.equal(referenced.has("trig_reciprocal"), true);
  assert.ok(flattenKeys(KEYPAD_REGISTRY).length >= 75);
});

test("web validateKeyRegistry catches duplicate ids, missing a11y metadata, unknown featureIds, and page mismatches", () => {
  const validKey = {
    id: "k1",
    label: { text: "1", glyphId: "k1" },
    a11yLabel: "one",
    a11yHint: "Inserts 1",
    featureId: "arith",
    action: { kind: "insertTemplate", latex: "1" },
    page: "basic",
    group: "digits",
  };
  const badRegistry = {
    basic: [
      validKey,
      {
        ...validKey,
        id: "k1",
        a11yLabel: " ",
        a11yHint: "",
        featureId: "unknown_flag_xyz",
        span: 0,
        page: "trig",
      },
    ],
    functions: [],
    trig: [],
    calculus: [],
  };

  const errors = validateKeyRegistry(badRegistry);
  const codes = new Set(errors.map((e) => e.code));
  assert.equal(codes.has("duplicate_id"), true);
  assert.equal(codes.has("missing_a11y_label"), true);
  assert.equal(codes.has("missing_a11y_hint"), true);
  assert.equal(codes.has("unknown_feature_id"), true);
  assert.equal(codes.has("invalid_span"), true);
  assert.equal(codes.has("page_mismatch"), true);
});
