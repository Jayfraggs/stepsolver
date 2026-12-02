import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { build } from "esbuild";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const frontendDir = resolve(scriptDir, "..");
const goldenRulesPath = resolve(frontendDir, "fixtures/golden_rules.json");
const ruleCopyPath = resolve(frontendDir, "src/steps/ruleCopy.ts");

const compiled = await build({
  entryPoints: [ruleCopyPath],
  bundle: true,
  format: "esm",
  write: false,
  target: "es2022",
});

const bundledCode = compiled.outputFiles[0]?.text;
if (!bundledCode) {
  throw new Error("Failed to compile ruleCopy.ts for coverage check");
}

const { RULE_COPY } = await import(
  `data:text/javascript;base64,${Buffer.from(bundledCode, "utf8").toString("base64")}`
);

const goldenRules = JSON.parse(readFileSync(goldenRulesPath, "utf8"));
const missing = [];

for (const ruleId of goldenRules) {
  const entry = RULE_COPY[ruleId];
  if (!entry || !entry.title.trim() || !entry.simpleExplanation.trim()) {
    missing.push(ruleId);
  }
}

if (missing.length > 0) {
  console.error(`Missing RULE_COPY entries for ${missing.length} golden rule(s):`);
  for (const r of missing) {
    console.error(`  - ${r}`);
  }
  process.exit(1);
}

console.log(`Rule copy check passed (${goldenRules.length}/${goldenRules.length} golden rules covered).`);
