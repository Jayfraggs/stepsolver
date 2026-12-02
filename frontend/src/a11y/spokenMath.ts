import { formatLocalizedNumberDisplay, type SupportedLocale } from "./locale";

interface BracedGroupResult {
  readonly content: string;
  readonly nextIndex: number;
}

function readGroup(text: string, startIdx: number): BracedGroupResult | null {
  let idx = startIdx;
  while (idx < text.length && text[idx] === " ") idx += 1;
  if (idx >= text.length) return null;
  if (text[idx] !== "{") return { content: text[idx] ?? "", nextIndex: idx + 1 };
  let depth = 0;
  const start = idx + 1;
  for (let i = idx; i < text.length; i += 1) {
    if (text[i] === "{") depth += 1;
    else if (text[i] === "}" && --depth === 0) return { content: text.slice(start, i), nextIndex: i + 1 };
  }
  return { content: text.slice(start), nextIndex: text.length };
}

function replaceStructured(input: string, locale: SupportedLocale): string {
  let out = "";
  let idx = 0;
  while (idx < input.length) {
    if (input.startsWith("\\frac", idx)) {
      const n = readGroup(input, idx + 5);
      const d = n ? readGroup(input, n.nextIndex) : null;
      if (n && d) {
        out += ` fraction ${latexToSpokenText(n.content, locale)} over ${latexToSpokenText(d.content, locale)} `;
        idx = d.nextIndex;
        continue;
      }
    }
    if (input.startsWith("\\sqrt", idx)) {
      let c = idx + 5;
      while (c < input.length && input[c] === " ") c += 1;
      if (input[c] === "[") {
        const end = input.indexOf("]", c + 1);
        if (end !== -1) {
          const r = readGroup(input, end + 1);
          if (r) {
            out += ` ${latexToSpokenText(input.slice(c + 1, end), locale)} root of ${latexToSpokenText(r.content, locale)} `;
            idx = r.nextIndex;
            continue;
          }
        }
      }
      const r = readGroup(input, c);
      if (r) {
        out += ` square root of ${latexToSpokenText(r.content, locale)} `;
        idx = r.nextIndex;
        continue;
      }
    }
    const ch = input[idx] ?? "";
    if (ch === "^") {
      const exp = readGroup(input, idx + 1);
      if (exp) {
        const t = exp.content.trim();
        out += t === "2" ? " squared " : t === "3" ? " cubed " : ` to the power of ${latexToSpokenText(t, locale)} `;
        idx = exp.nextIndex;
        continue;
      }
    }
    if (ch === "_") {
      const sub = readGroup(input, idx + 1);
      if (sub) {
        out += ` subscript ${latexToSpokenText(sub.content, locale)} `;
        idx = sub.nextIndex;
        continue;
      }
    }
    out += ch;
    idx += 1;
  }
  return out;
}

const SPEECH_TOKENS: readonly (readonly [RegExp, string])[] = [
  [/\\int/g, " integral "], [/\\lim/g, " limit "], [/\\sum/g, " sum "],
  [/\\to/g, " approaches "], [/\\infty/g, " infinity "],
  [/\\arcsin/g, " arc sine "], [/\\arccos/g, " arc cosine "], [/\\arctan/g, " arc tangent "],
  [/\\sin/g, " sine "], [/\\cos/g, " cosine "], [/\\tan/g, " tangent "],
  [/\\ln/g, " natural log "], [/\\log/g, " log "], [/\\pi/g, " pi "], [/\\theta/g, " theta "],
  [/\\approx/g, " approximately equals "], [/\\pm/g, " plus or minus "],
  [/\\leq|\\le/g, " less than or equal to "], [/\\geq|\\ge/g, " greater than or equal to "],
  [/\\neq|\\ne/g, " does not equal "], [/\\times|\\cdot|\*/g, " times "], [/\\div/g, " divided by "],
  [/[=]/g, " equals "], [/[+]/g, " plus "], [/-/g, " minus "], [/\//g, " over "],
  [/\(/g, " open parenthesis "], [/\)/g, " close parenthesis "], [/[{}\\]/g, " "],
];

export function latexToSpokenText(latex: string, locale: SupportedLocale = "en"): string {
  if (!latex || !latex.trim()) return "";
  let s = latex.trim()
    .replace(/\\left|\\right/g, "")
    .replace(/\\placeholder\{\}/g, " blank ")
    .replace(/\\mathrm\{([^}]+)\}/g, "$1")
    .replace(/\\text\{([^}]+)\}/g, " $1 ");
  s = replaceStructured(s, locale);
  for (const [pattern, repl] of SPEECH_TOKENS) s = s.replace(pattern, repl);
  return formatLocalizedNumberDisplay(s.replace(/\s+/g, " ").trim(), locale);
}

export interface MathFieldSpeechLike {
  readonly spoken?: string;
}

export function getMathFieldSpokenText(
  field: MathFieldSpeechLike | null | undefined,
  fallbackLatex: string,
  locale: SupportedLocale = "en",
): string {
  const nativeSpeech = field && typeof field.spoken === "string" ? field.spoken.trim() : "";
  return nativeSpeech.length > 0 && locale === "en" ? nativeSpeech : latexToSpokenText(fallbackLatex, locale);
}
