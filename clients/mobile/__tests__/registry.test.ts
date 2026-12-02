import {
  FEATURE_IDS,
  KEYPAD_REGISTRY,
  assertValidKeyRegistry,
  flattenKeys,
  getReferencedFeatureIds,
  validateKeyRegistry,
  type FeatureId,
  type KeyDef,
  type KeypadPageId,
} from "../src";

describe("KEYPAD_REGISTRY", () => {
  it("passes startup validation with zero errors", () => {
    expect(validateKeyRegistry(KEYPAD_REGISTRY)).toEqual([]);
    expect(() => {
      assertValidKeyRegistry(KEYPAD_REGISTRY);
    }).not.toThrow();
  });

  it("covers all four pages and all canonical FeatureIds including trig_reciprocal (D1)", () => {
    expect(Object.keys(KEYPAD_REGISTRY)).toEqual(["basic", "functions", "trig", "calculus"]);
    const referenced = getReferencedFeatureIds(KEYPAD_REGISTRY);
    for (const featureId of FEATURE_IDS) {
      expect(referenced.has(featureId)).toBe(true);
    }
    expect(referenced.has("trig_reciprocal")).toBe(true);
    expect(flattenKeys(KEYPAD_REGISTRY).length).toBeGreaterThanOrEqual(75);
  });

  it("rejects duplicate ids, missing a11y metadata, unknown featureIds, and page mismatches", () => {
    const validKey: KeyDef = {
      id: "k1",
      label: { text: "1", glyphId: "k1" },
      a11yLabel: "one",
      a11yHint: "Inserts 1",
      featureId: "arith",
      action: { kind: "insertTemplate", latex: "1" },
      page: "basic",
      group: "digits",
    };
    const badRegistry: Record<KeypadPageId, readonly KeyDef[]> = {
      basic: [
        validKey,
        {
          ...validKey,
          id: "k1",
          a11yLabel: " ",
          a11yHint: "",
          featureId: "not_a_real_feature" as FeatureId,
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
    expect(codes.has("duplicate_id")).toBe(true);
    expect(codes.has("missing_a11y_label")).toBe(true);
    expect(codes.has("missing_a11y_hint")).toBe(true);
    expect(codes.has("unknown_feature_id")).toBe(true);
    expect(codes.has("invalid_span")).toBe(true);
    expect(codes.has("page_mismatch")).toBe(true);
  });
});
