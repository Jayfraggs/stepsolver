import { cp, mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { build } from "esbuild";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const mobileRoot = resolve(scriptDir, "..");
const outDir = resolve(mobileRoot, "assets/editor");
const fontDir = resolve(outDir, "fonts");
const vendorPath = resolve(outDir, "vendor.js");
const vendorLegalPath = resolve(outDir, "vendor.js.LEGAL.txt");
const bridgePath = resolve(outDir, "bridge-runtime.js");

await mkdir(outDir, { recursive: true });
await rm(fontDir, { force: true, recursive: true });
await cp(resolve(mobileRoot, "node_modules/mathlive/fonts"), fontDir, {
  recursive: true,
});

await build({
  bundle: true,
  entryPoints: [resolve(mobileRoot, "src/editor-webview/vendor-entry.ts")],
  format: "iife",
  legalComments: "external",
  minify: true,
  outfile: vendorPath,
  target: "es2022",
});

await build({
  bundle: true,
  entryPoints: [resolve(mobileRoot, "src/editor-webview/runtime.ts")],
  format: "iife",
  minify: true,
  outfile: bridgePath,
  target: "es2022",
});

const vendorSource = await readFile(vendorPath, "utf8");
await writeFile(vendorPath, vendorSource.replace(/[\t ]+$/gm, ""), "utf8");
const bridgeSource = await readFile(bridgePath, "utf8");
await writeFile(bridgePath, `${bridgeSource.replace(/[\t ]+$/gm, "").trimEnd()}\n`, "utf8");
const vendorLegalSource = await readFile(vendorLegalPath, "utf8");
await writeFile(vendorLegalPath, vendorLegalSource.replace(/[\t ]+$/gm, ""), "utf8");

const editorHtml = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta
      name="viewport"
      content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover"
    />
    <meta
      http-equiv="Content-Security-Policy"
      content="default-src 'self' file: data:; style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self' file: data:; connect-src 'none';"
    />
    <title>StepSolver Math Editor</title>
    <style>
      * { box-sizing: border-box; }
      html, body {
        margin: 0;
        padding: 0;
        background: transparent;
        font-family: system-ui, -apple-system, sans-serif;
        overflow-x: hidden;
      }
      #editor-rows {
        display: flex;
        flex-direction: column;
        gap: 8px;
        padding: 10px 12px;
      }
      .editor-row {
        border-bottom: 1.5px solid #d0d5df;
        padding: 4px 0;
      }
      math-field.math-row-field {
        display: block;
        width: 100%;
        font-size: 28px;
        outline: none;
        border: 0;
        background: transparent;
      }
      math-field.math-row-field::part(virtual-keyboard-toggle) {
        display: none;
      }
    </style>
    <script defer src="./vendor.js"></script>
    <script defer src="./bridge-runtime.js"></script>
  </head>
  <body>
    <main id="editor-rows" aria-label="Mathematics editor rows"></main>
  </body>
</html>
`;

await writeFile(resolve(outDir, "editor.html"), editorHtml, "utf8");

const dependencies = [
  ["MathLive 0.110.0", "mathlive/LICENSE.txt"],
  ["CortexJS Compute Engine 0.58.0", "@cortex-js/compute-engine/LICENSE"],
];
const notices = [
  "Third-party software bundled offline with the StepSolver Mobile Editor",
  "",
];
for (const [name, licensePath] of dependencies) {
  notices.push(name, "=".repeat(name.length), "");
  notices.push(
    await readFile(resolve(mobileRoot, "node_modules", licensePath), "utf8"),
    "",
  );
}
notices.push(await readFile(vendorLegalPath, "utf8"));
await writeFile(
  resolve(outDir, "THIRD_PARTY_NOTICES.txt"),
  `${notices.join("\n").trim().replace(/[\t ]+$/gm, "")}\n`,
  "utf8",
);

console.log(`Built offline mobile editor assets in ${outDir}`);
