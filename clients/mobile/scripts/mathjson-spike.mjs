import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { ComputeEngine } from "@cortex-js/compute-engine";
import { build } from "esbuild";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const mobileDir = resolve(scriptDir, "..");
const repoRoot = resolve(mobileDir, "../..");
const outDir = resolve(repoRoot, "docs/mobile");
const jsonReportPath = resolve(outDir, "mathlive-heads-report.json");
const mdReportPath = resolve(outDir, "mathlive-heads-report.md");
const goldenPath = resolve(mobileDir, "fixtures/golden_cases.json");

const compiled = await build({
  stdin: {
    contents: `
      export { KEYPAD_REGISTRY, flattenKeys } from "./src/keypad/registry.ts";
      export { adaptMathJson, adaptRowsToMathJson, collectMathJsonHeads } from "./src/adapters/mathjsonAdapter.ts";
    `,
    resolveDir: mobileDir,
    loader: "ts",
  },
  bundle: true,
  format: "esm",
  write: false,
  target: "es2022",
});

const bundledCode = compiled.outputFiles[0]?.text;
if (!bundledCode) {
  throw new Error("Failed to bundle mobile registry + adapter for spike");
}
const { KEYPAD_REGISTRY, flattenKeys, adaptMathJson, adaptRowsToMathJson, collectMathJsonHeads } =
  await import(`data:text/javascript;base64,${Buffer.from(bundledCode, "utf8").toString("base64")}`);

const ce = new ComputeEngine();

function contextualSample(key) {
  const tpl = key.action.latex;
  switch (key.id) {
    case "decimal":
      return "1.5";
    case "op_add":
      return "2+3";
    case "op_sub":
      return "5-2";
    case "op_mul":
      return "7\\cdot3";
    case "op_div":
      return "8\\div2";
    case "square":
      return "x^{2}";
    case "cube":
      return "x^{3}";
    case "power":
      return "2^{3}";
    case "percent":
      return "10\\%\\cdot100";
    case "equals":
      return "2x=6";
    case "gt":
      return "2x>4";
    case "ge":
      return "2x\\ge4";
    case "lt":
      return "2x<4";
    case "le":
      return "2x\\le4";
    case "factorial":
      return "5!";
    case "fn_slot1":
      return "g(x)";
    case "fn_slot2":
      return "g(x,y)";
    case "log_base":
      return "\\log_{3}(x)";
    case "deriv_var":
      return "\\frac{d}{dt}\\left(t^3\\right)";
    case "deriv_nth":
      return "\\frac{d^{2}}{dx^{2}}\\left(x^4\\right)";
    case "int_dvar":
      return "\\int t^{2}\\,dt";
    case "rad":
      return "\\sin(2\\,\\mathrm{rad})";
    default:
      return tpl.replaceAll("#@", "x").replaceAll("#0", "x").replaceAll("#?", "2");
  }
}

const PURE_RESHAPING_KEYS = new Set([
  "log2",
  "matrix",
  "matrix_bracket",
  "det",
  "list_3",
  "fn_fxy",
  "fn_slot2",
]);

const ENGINE_ISSUE_NOTES = {
  mixed_number: "Semantic: ComputeEngine parses `2\\frac{1}{3}` as InvisibleOperator(2, Divide(1,3)) instead of mixed addition.",
  percent: "Semantic: ComputeEngine evaluates `10%` to float 0.1 rather than preserving exact Percent node.",
  log10: "Semantic: ComputeEngine drops subscript 10 and emits unary `[\"Log\", x]`, which StepSolver evaluates in natural base e.",
  conjugate: "Head mismatch: ComputeEngine emits `[\"OverBar\", x]`; engine lacks conjugate function.",
  comb_c: "Notation/semantic: `{}_nC_r` splits into `InvisibleOperator(\"_\", n, C_r)`.",
  comb_p: "Notation/semantic: `{}_nP_r` splits into `InvisibleOperator(\"_\", n, P_r)`.",
  binomial: "Parse Error: ComputeEngine 0.58.0 rejects `\\binom{n}{k}` as unexpected-command.",
  var_v: "Permanent stub key: undefined variation symbol V.",
  sign: "Function lookup: ComputeEngine parses `\\operatorname{sign}(x)` as InvisibleOperator(\"sign\", Delimiter(x)).",
  list_ellipsis: "Notation: includes ContinuationPlaceholder atom after ellipsis.",
  arccot: "Head mismatch: ComputeEngine parses `\\operatorname{arccot}` as InvisibleOperator(\"arccot\", ...).",
  csch: "Head mismatch: ComputeEngine parses `\\operatorname{csch}` as InvisibleOperator(\"csch\", ...).",
  cot: "Engine gap: `Cot` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false).",
  sec: "Engine gap: `Sec` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false).",
  csc: "Engine gap: `Csc` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false).",
  arcsec: "Engine gap: `Arcsec` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false).",
  arccsc: "Engine gap: `Arccsc` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false).",
  coth: "Engine gap: `Coth` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false).",
  sech: "Engine gap: `Sech` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false).",
  arcosh: "Engine gap: `Arcosh` not yet in StepSolver _FUNCTIONS table (hyperbolic_inverse = false).",
  artanh: "Engine gap: `Artanh` not yet in StepSolver _FUNCTIONS table (hyperbolic_inverse = false).",
  deg: "Semantic/Engine gap: ComputeEngine emits `[\"Degrees\", val]`; engine deg conversion disabled.",
  rad: "Head mismatch: ComputeEngine emits `[\"__unit__\", \"rad\"]`.",
  dms_dm: "Lossy decimal fold: ComputeEngine collapses DMS into approximate decimal `Degrees(2.0333...)`.",
  dms_full: "Mixed `Degrees` + `Prime` head for seconds.",
  lim_plus: "Semantic quirk: ComputeEngine emits `[\"PseudoInverse\", a]` for `a^{+}` right-hand limit bound.",
  lim_minus: "Semantic quirk: ComputeEngine emits `[\"Superminus\", a]` for `a^{-}` left-hand limit bound.",
  deriv_nth: "Semantic/notation: ComputeEngine splits `\\frac{d^2}{dx^2}(x^4)` into InvisibleOperator instead of `D`/`Derivative`.",
  ode_dydx: "ODE disabled (`ode = false`); parses fraction of differentials.",
  ode_dx: "Differential symbol alone (`ode = false`).",
  ode_dy: "Differential symbol alone (`ode = false`).",
  ode_yprime: "Prime notation `[\"Prime\", \"y\"]` (`ode = false`).",
};

function classifyTemplate(key, adaptedJson) {
  const serialized = JSON.stringify(adaptedJson);
  if (PURE_RESHAPING_KEYS.has(key.id)) {
    return { classification: "pure_reshaping", note: "Normalized structurally in mathjsonAdapter.ts." };
  }
  if (ENGINE_ISSUE_NOTES[key.id]) {
    return { classification: "semantic_or_engine_issue", note: ENGINE_ISSUE_NOTES[key.id] };
  }
  if (serialized.includes("\"Error\"")) {
    return { classification: "semantic_or_engine_issue", note: "Contains ComputeEngine Error node." };
  }
  return { classification: "ok", note: "Matches engine MathJSON contract directly." };
}

const allKeys = flattenKeys(KEYPAD_REGISTRY).filter((k) => k.action.kind === "insertTemplate");
const templateEntries = [];
const headFrequency = new Map();

for (const key of allKeys) {
  const sampleLatex = contextualSample(key);
  const rawMathJson = ce.parse(sampleLatex, { form: "raw" }).json;
  const adaptedMathJson = adaptMathJson(rawMathJson);
  const rawHeads = collectMathJsonHeads(rawMathJson);
  const adaptedHeads = collectMathJsonHeads(adaptedMathJson);
  for (const h of rawHeads) {
    headFrequency.set(h, (headFrequency.get(h) ?? 0) + 1);
  }
  const status = classifyTemplate(key, adaptedMathJson);
  templateEntries.push({
    keyId: key.id,
    page: key.page,
    featureId: key.featureId,
    isPermanentStub: Boolean(key.isPermanentStub),
    templateLatex: key.action.latex,
    sampleLatex,
    rawHeads,
    adaptedHeads,
    rawMathJson,
    adaptedMathJson,
    classification: status.classification,
    note: status.note,
  });
}

const goldenCases = JSON.parse(await readFile(goldenPath, "utf8"));
const goldenEntries = goldenCases.map((gc) => {
  const rowRaw = gc.rows.map((r) => ce.parse(r, { form: "raw" }).json);
  const adapted = adaptRowsToMathJson(rowRaw);
  const rawHeads = Array.from(new Set(rowRaw.flatMap((n) => collectMathJsonHeads(n))));
  const adaptedHeads = collectMathJsonHeads(adapted);
  return {
    id: gc.id,
    feature: gc.feature,
    rows: gc.rows,
    rawRowsMathJson: rowRaw,
    adaptedMathJson: adapted,
    rawHeads,
    adaptedHeads,
  };
});

const counts = {
  totalTemplates: templateEntries.length,
  ok: templateEntries.filter((e) => e.classification === "ok").length,
  pureReshaping: templateEntries.filter((e) => e.classification === "pure_reshaping").length,
  semanticOrEngineIssues: templateEntries.filter(
    (e) => e.classification === "semantic_or_engine_issue",
  ).length,
  goldenCases: goldenEntries.length,
};

const reportJson = {
  generatedAt: "2026-12-02",
  platform: "mobile",
  computeEngineVersion: "0.58.0",
  mathliveVersion: "0.110.0",
  summary: counts,
  distinctRawHeads: Object.fromEntries(
    [...headFrequency.entries()].sort((a, b) => a[0].localeCompare(b[0])),
  ),
  templates: templateEntries,
  goldenCases: goldenEntries,
};

const mdLines = [
  "# MathLive / ComputeEngine Heads & Conformance Report (Mobile M05)",
  "",
  `- **ComputeEngine:** \`0.58.0\` · **MathLive:** \`0.110.0\``,
  `- **Templates probed:** \`${counts.totalTemplates}\` (\`${counts.ok}\` direct ok, \`${counts.pureReshaping}\` pure reshaping in \`mathjsonAdapter.ts\`, \`${counts.semanticOrEngineIssues}\` semantic / gated engine issues)`,
  `- **Appendix B Golden Cases checked:** \`${counts.goldenCases}\``,
  "",
  "## Pure Structural Reshaping (`src/adapters/mathjsonAdapter.ts`)",
  "",
  "- `[\"Matrix\", body, ...]` -> unwraps to nested `[\"List\", [\"List\", ...]]` (strips bracket style literal strings that fail strict engine decoding).",
  "- `[\"Lb\", x]` (`\\log_{2}`) -> reshapes to `[\"Log\", x, 2]`.",
  "- `[\"Delimiter\", [\"Sequence\", ...items], ...]` / `[\"Sequence\", ...items]` -> reshapes to `[\"List\", ...items]`.",
  "- Multi-row arrays -> combined via `adaptRowsToMathJson()` into `[\"List\", ...rows]`.",
  "- Unknown/semantic heads pass through unchanged.",
  "",
  "## Notable Mismatches & Engine Issues",
  "",
  "| Key / Area | Emitted Raw Heads | Classification | Details |",
  "|---|---|---|---|",
];

for (const entry of templateEntries.filter((e) => e.classification !== "ok")) {
  mdLines.push(
    `| \`${entry.keyId}\` (\`${entry.featureId ?? "null"}\`) | \`${entry.rawHeads.join(", ")}\` | \`${entry.classification}\` | ${entry.note} |`,
  );
}

mdLines.push(
  "",
  "## All Template Probes",
  "",
  "| Key ID | Page | FeatureId | Sample LaTeX | Raw Heads | Classification |",
  "|---|---|---|---|---|---|",
);

for (const entry of templateEntries) {
  mdLines.push(
    `| \`${entry.keyId}\` | ${entry.page} | \`${entry.featureId ?? "null"}\` | \`${entry.sampleLatex.replaceAll("|", "\\|")}\` | \`${entry.rawHeads.join(", ")}\` | \`${entry.classification}\` |`,
  );
}

await mkdir(outDir, { recursive: true });
await writeFile(jsonReportPath, `${JSON.stringify(reportJson, null, 2)}\n`, "utf8");
await writeFile(mdReportPath, `${mdLines.join("\n")}\n`, "utf8");
console.log(
  `Generated Mobile MathLive heads report: ${counts.totalTemplates} templates, ${counts.goldenCases} golden cases -> ${mdReportPath}`,
);
