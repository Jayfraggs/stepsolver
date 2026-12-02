import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { ComputeEngine } from "@cortex-js/compute-engine";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const frontendDir = resolve(scriptDir, "..");

const goldenCases = JSON.parse(
  readFileSync(resolve(frontendDir, "fixtures/golden_cases.json"), "utf8"),
);
const contractsSource = readFileSync(
  resolve(frontendDir, "src/types/generated/contracts.ts"),
  "utf8",
);
const registrySource = readFileSync(resolve(frontendDir, "src/keypad/registry.ts"), "utf8");

if (!Array.isArray(goldenCases) || goldenCases.length < 50) {
  throw new Error(`Expected >= 50 golden cases, found ${Array.isArray(goldenCases) ? goldenCases.length : 0}`);
}

const featureMatch = contractsSource.match(/FEATURE_IDS\s*=\s*\[([\s\S]*?)\]\s*as const/);
if (!featureMatch) {
  throw new Error("Could not parse FEATURE_IDS from generated contracts.ts");
}
const canonicalFeatures = [...featureMatch[1].matchAll(/"([a-z0-9_]+)"/g)].map((m) => m[1]);
const referencedFeatures = new Set(
  [...registrySource.matchAll(/featureId:\s*"([a-z0-9_]+)"/g)].map((m) => m[1]),
);

const missingFeatures = canonicalFeatures.filter((fid) => !referencedFeatures.has(fid));
if (missingFeatures.length > 0) {
  throw new Error(`Capability drift: canonical FeatureIds unmapped in KEYPAD_REGISTRY: ${missingFeatures.join(", ")}`);
}

if (!referencedFeatures.has("trig_reciprocal")) {
  throw new Error("Decision D1 violation: trig_reciprocal must be mapped cleanly in KEYPAD_REGISTRY");
}

const ce = new ComputeEngine();
const unparsed = [];
for (const entry of goldenCases) {
  if (!Array.isArray(entry.rows) || entry.rows.length === 0) {
    unparsed.push(`${entry.id}: empty rows`);
    continue;
  }
  for (const rowLatex of entry.rows) {
    const parsed = ce.parse(rowLatex, { form: "raw" });
    if (!parsed || parsed.json === null || parsed.json === undefined) {
      unparsed.push(`${entry.id}: failed parse on ${rowLatex}`);
    }
  }
}

if (unparsed.length > 0) {
  throw new Error(`Golden cases parse drift:\n${unparsed.join("\n")}`);
}

console.log(
  `[golden:check] Verified ${canonicalFeatures.length} canonical FeatureIds (no drift) and ${goldenCases.length} golden cases via ComputeEngine.`,
);
