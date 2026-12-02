import { cp, mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { build } from "esbuild";

const frontendDirectory = dirname(fileURLToPath(import.meta.url));
const assetDirectory = resolve(frontendDirectory, "../src/stepsolver/web_assets");
const fontDirectory = resolve(assetDirectory, "fonts");
const vendorPath = resolve(assetDirectory, "vendor.mjs");
const vendorLegalPath = resolve(assetDirectory, "vendor.mjs.LEGAL.txt");
const keypadBundlePath = resolve(assetDirectory, "keypad.mjs");
const graphBundlePath = resolve(assetDirectory, "graph.mjs");

await mkdir(assetDirectory, { recursive: true });
await rm(fontDirectory, { force: true, recursive: true });
await cp(resolve(frontendDirectory, "node_modules/mathlive/fonts"), fontDirectory, {
  recursive: true
});

await build({
  bundle: true,
  entryPoints: [resolve(frontendDirectory, "vendor-entry.mjs")],
  format: "esm",
  legalComments: "external",
  minify: true,
  outfile: vendorPath,
  target: "es2022"
});

await build({
  bundle: true,
  entryPoints: [resolve(frontendDirectory, "src/index.ts")],
  format: "esm",
  minify: false,
  outfile: keypadBundlePath,
  target: "es2022"
});

await build({
  bundle: true,
  entryPoints: [resolve(frontendDirectory, "src/graph/entry.ts")],
  format: "esm",
  minifyWhitespace: true,
  outfile: graphBundlePath,
  target: "es2022"
});

const vendorSource = await readFile(vendorPath, "utf8");
await writeFile(vendorPath, vendorSource.replace(/[\t ]+$/gm, ""), "utf8");
const keypadSource = await readFile(keypadBundlePath, "utf8");
await writeFile(keypadBundlePath, `${keypadSource.replace(/[\t ]+$/gm, "").trimEnd()}\n`, "utf8");
const graphSource = await readFile(graphBundlePath, "utf8");
await writeFile(graphBundlePath, `${graphSource.replace(/[\t ]+$/gm, "").trimEnd()}\n`, "utf8");
const vendorLegalSource = await readFile(vendorLegalPath, "utf8");
await writeFile(vendorLegalPath, vendorLegalSource.replace(/[\t ]+$/gm, ""), "utf8");

const dependencies = [
  ["MathLive 0.110.0", "mathlive/LICENSE.txt"],
  ["CortexJS Compute Engine 0.58.0", "@cortex-js/compute-engine/LICENSE"]
];
const notices = [
  "Third-party software bundled with the StepSolver web interface",
  ""
];
for (const [name, licensePath] of dependencies) {
  notices.push(name, "=".repeat(name.length), "");
  notices.push(
    await readFile(resolve(frontendDirectory, "node_modules", licensePath), "utf8"),
    ""
  );
}
notices.push(
  await readFile(resolve(assetDirectory, "vendor.mjs.LEGAL.txt"), "utf8")
);
await writeFile(
  resolve(assetDirectory, "THIRD_PARTY_NOTICES.txt"),
  `${notices.join("\n").trim().replace(/[\t ]+$/gm, "")}\n`,
  "utf8"
);
