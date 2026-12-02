import { statSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const frontendDir = resolve(scriptDir, "..");
const assetsDir = resolve(frontendDir, "../src/stepsolver/web_assets");

const BUDGETS = {
  vendorMjsMaxBytes: 2_200_000,
  keypadMjsMaxBytes: 150_000,
  graphMjsMaxBytes: 50_000,
  appJsMaxBytes: 60_000,
  styleCssMaxBytes: 40_000,
};

const checks = [
  { name: "vendor.mjs bytes", path: resolve(assetsDir, "vendor.mjs"), max: BUDGETS.vendorMjsMaxBytes },
  { name: "keypad.mjs bytes", path: resolve(assetsDir, "keypad.mjs"), max: BUDGETS.keypadMjsMaxBytes },
  { name: "graph.mjs bytes", path: resolve(assetsDir, "graph.mjs"), max: BUDGETS.graphMjsMaxBytes },
  { name: "app.js bytes", path: resolve(assetsDir, "app.js"), max: BUDGETS.appJsMaxBytes },
  { name: "style.css bytes", path: resolve(assetsDir, "style.css"), max: BUDGETS.styleCssMaxBytes },
];

const failures = [];
for (const c of checks) {
  const bytes = statSync(c.path).size;
  const ok = bytes <= c.max;
  console.log(`[perf:check] ${c.name}: ${bytes} <= ${c.max} (${ok ? "PASS" : "FAIL"})`);
  if (!ok) {
    failures.push(`${c.name}: ${bytes} exceeded budget ${c.max}`);
  }
}

if (failures.length > 0) {
  console.error("Web bundle budget violations:\n" + failures.join("\n"));
  process.exit(1);
}

console.log("All Web asset size CI budgets passed.");
