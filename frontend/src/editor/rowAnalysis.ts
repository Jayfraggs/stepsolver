import type { EditorCommandName } from "../keypad/types";
import type { MathJsonNode } from "../types/generated/contracts";

export const DEFAULT_EXPRESSION_MAX_CHARS = 2048;

export interface MathJsonParser {
  parse(latex: string): MathJsonNode | null;
}

export interface EditorRowSnapshot {
  readonly index: number;
  readonly latex: string;
  readonly mathjson: MathJsonNode | null;
  readonly hasError: boolean;
  readonly incomplete: boolean;
}

export interface EditorContentSnapshot {
  readonly rows: readonly EditorRowSnapshot[];
  readonly activeRow: number;
}

export function sanitizeLatexInput(
  raw: string,
  maxChars: number = DEFAULT_EXPRESSION_MAX_CHARS,
): string {
  let cleaned = "";
  for (let i = 0; i < raw.length; i += 1) {
    const code = raw.charCodeAt(i);
    if (code >= 0x20 && code !== 0x7f) {
      cleaned += raw[i] ?? "";
    }
  }
  const stripped = cleaned
    .replace(/<[^>]*>/g, "")
    .replace(/javascript:/gi, "")
    .trim();
  return stripped.length > maxChars ? stripped.slice(0, maxChars) : stripped;
}

export function containsMathJsonError(node: MathJsonNode | null): boolean {
  if (node === null) {
    return false;
  }
  if (typeof node === "string") {
    return node === "Error";
  }
  if (Array.isArray(node)) {
    const arr: readonly MathJsonNode[] = node;
    if (arr[0] === "Error") {
      return true;
    }
    return arr.some((item) => containsMathJsonError(item));
  }
  if (typeof node === "object") {
    return Object.values(node).some((val) => containsMathJsonError(val));
  }
  return false;
}

const TRAILING_OPERATOR_RE = /(?:[+\-*/^_=<>]|\\cdot|\\div|\\le|\\ge|\\to)\s*$/;

function hasBalancedBraces(latex: string): boolean {
  let depth = 0;
  for (let i = 0; i < latex.length; i += 1) {
    const ch = latex[i];
    if (ch === "\\" && i + 1 < latex.length) {
      i += 1;
      continue;
    }
    if (ch === "{") {
      depth += 1;
    } else if (ch === "}") {
      depth -= 1;
      if (depth < 0) {
        return false;
      }
    }
  }
  return depth === 0;
}

export function isLatexIncomplete(latex: string): boolean {
  const trimmed = latex.trim();
  if (!trimmed) {
    return true;
  }
  if (trimmed.includes("\\placeholder") || trimmed.includes("#?")) {
    return true;
  }
  if (TRAILING_OPERATOR_RE.test(trimmed)) {
    return true;
  }
  return !hasBalancedBraces(trimmed);
}

export function analyzeEditorRow(
  index: number,
  latex: string,
  parser: MathJsonParser,
): EditorRowSnapshot {
  const trimmed = latex.trim();
  const incomplete = isLatexIncomplete(trimmed);
  if (!trimmed) {
    return {
      index,
      latex: "",
      mathjson: null,
      hasError: false,
      incomplete: true,
    };
  }
  let mathjson: MathJsonNode | null = null;
  let parserThrew = false;
  try {
    mathjson = parser.parse(trimmed);
  } catch {
    parserThrew = true;
  }
  const hasError = parserThrew || mathjson === null || containsMathJsonError(mathjson);
  return {
    index,
    latex: trimmed,
    mathjson,
    hasError,
    incomplete,
  };
}

export function mapCommandNameToMathLive(name: EditorCommandName): string {
  switch (name) {
    case "moveLeft":
      return "moveToPreviousChar";
    case "moveRight":
      return "moveToNextChar";
    case "deleteBackward":
      return "deleteBackward";
    case "nextPlaceholder":
      return "moveToNextPlaceholder";
    case "prevPlaceholder":
      return "moveToPreviousPlaceholder";
    case "undo":
      return "undo";
    case "redo":
      return "redo";
    case "clear":
    case "newRow":
    case "openGraph":
      return name;
  }
}
