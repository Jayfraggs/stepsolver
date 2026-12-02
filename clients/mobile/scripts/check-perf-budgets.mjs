import { statSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { build } from "esbuild";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const mobileDir = resolve(scriptDir, "..");

const BUDGETS = {
  vendorJsMaxBytes: 2_200_000,
  bridgeRuntimeJsMaxBytes: 25_000,
  mobileSdkMinifiedMaxBytes: 500_000,
  tsCompileAndBundleMs: 5_000,
};

const vendorPath = resolve(mobileDir, "assets/editor/vendor.js");
const bridgePath = resolve(mobileDir, "assets/editor/bridge-runtime.js");

const vendorBytes = statSync(vendorPath).size;
const bridgeBytes = statSync(bridgePath).size;

const t0 = performance.now();
const bundle = await build({
  entryPoints: [resolve(mobileDir, "src/index.ts")],
  bundle: true,
  minify: true,
  format: "esm",
  write: false,
  target: "es2022",
  external: [
    "react",
    "react-native",
    "react-native-reanimated",
    "react-native-svg",
    "react-native-webview",
    "@cortex-js/compute-engine",
    "mathlive",
  ],
});
const bundleMs = performance.now() - t0;
const sdkBytes = Buffer.byteLength(bundle.outputFiles[0]?.text ?? "", "utf8");

const checks = [
  { name: "assets/editor/vendor.js bytes", value: vendorBytes, max: BUDGETS.vendorJsMaxBytes },
  {
    name: "assets/editor/bridge-runtime.js bytes",
    value: bridgeBytes,
    max: BUDGETS.bridgeRuntimeJsMaxBytes,
  },
  { name: "mobile SDK minified bytes", value: sdkBytes, max: BUDGETS.mobileSdkMinifiedMaxBytes },
  { name: "SDK bundle build time (ms)", value: Math.round(bundleMs), max: BUDGETS.tsCompileAndBundleMs },
];

const failures = [];
for (const c of checks) {
  const ok = c.value <= c.max;
  console.log(`[perf:check] ${c.name}: ${c.value} <= ${c.max} (${ok ? "PASS" : "FAIL"})`);
  if (!ok) {
    failures.push(`${c.name}: ${c.value} exceeded budget ${c.max}`);
  }
}

if (failures.length > 0) {
  console.error("Performance budget violations:\n" + failures.join("\n"));
  process.exit(1);
}

console.log("All mobile bundle & performance CI budgets passed.");
