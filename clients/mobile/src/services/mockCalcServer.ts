import type {
  MathJsonNode,
  PreviewEnvelope,
  PreviewPayload,
  ProblemRequest,
  SolveEnvelope,
} from "../types/generated/contracts";
import type { FetchLike } from "./calcClient";

export interface MockGoldenSeedCase {
  readonly id: string;
  readonly rows: readonly string[];
  readonly mathJson?: MathJsonNode;
  readonly expected: string;
  readonly status: "exact" | "numeric" | "divergent" | "undefined" | "singular" | "unsolved";
  readonly alternativeLatex?: string;
}

const BUILTIN_LATEX_RESULTS: Readonly<Record<string, Partial<PreviewPayload>>> = {
  "12+7\\cdot3": {
    status: "exact",
    result_latex: "33",
    alternative_latex: null,
  },
  "12+7\\cdot 3": {
    status: "exact",
    result_latex: "33",
    alternative_latex: null,
  },
  "\\frac{3}{4}+\\frac{1}{6}": {
    status: "exact",
    result_latex: "\\frac{11}{12}",
    alternative_latex: "0.9167",
  },
  "\\sin(\\pi/6)": {
    status: "exact",
    result_latex: "\\frac{1}{2}",
    alternative_latex: "0.5",
  },
  "2x+3=11": {
    status: "exact",
    result_latex: "x = 4",
    alternative_latex: null,
  },
};

function canonicalKey(node: MathJsonNode): string {
  return JSON.stringify(node);
}

const KNOWN_MATHJSON_RESPONSES = new Map<string, Partial<PreviewPayload>>([
  [
    canonicalKey(["Add", 12, ["Multiply", 7, 3]]),
    { status: "exact", result_latex: "33", alternative_latex: null },
  ],
  [
    canonicalKey(["Add", ["Divide", 3, 4], ["Divide", 1, 6]]),
    { status: "exact", result_latex: "\\frac{11}{12}", alternative_latex: "0.9167" },
  ],
  [
    canonicalKey(["Equal", ["Add", ["Multiply", 2, "x"], 3], 11]),
    { status: "exact", result_latex: "x = 4", alternative_latex: null },
  ],
  [
    canonicalKey(["Equal", ["Add", ["InvisibleOperator", 2, "x"], 3], 11]),
    { status: "exact", result_latex: "x = 4", alternative_latex: null },
  ],
]);

export interface MockProxyHandlerOptions {
  readonly seeds?: readonly MockGoldenSeedCase[];
  readonly delayMs?: number;
  readonly overrideHandler?: (
    path: string,
    body: ProblemRequest | null,
  ) => { readonly status: number; readonly json: unknown } | undefined;
}

function makeResponse(status: number, body: unknown): Response {
  const text = JSON.stringify(body);
  return {
    ok: status >= 200 && status < 300,
    status,
    text: () => Promise.resolve(text),
    json: () => Promise.resolve(body),
  } as Response;
}

export function createMockCalcFetch(options: MockProxyHandlerOptions = {}): FetchLike {
  const seedLookup = new Map<string, Partial<PreviewPayload>>();
  for (const seed of options.seeds ?? []) {
    if (seed.mathJson !== undefined) {
      seedLookup.set(canonicalKey(seed.mathJson), {
        status: seed.status,
        result_latex: seed.status === "exact" ? seed.expected : null,
        alternative_latex: seed.alternativeLatex ?? null,
      });
    }
  }

  return async (input: string, init?: RequestInit): Promise<Response> => {
    const signal = init?.signal;
    if (signal?.aborted) {
      const abortErr = new Error("Aborted");
      abortErr.name = "AbortError";
      throw abortErr;
    }

    if (options.delayMs && options.delayMs > 0) {
      await new Promise<void>((resolve, reject) => {
        const timer = setTimeout(resolve, options.delayMs);
        signal?.addEventListener(
          "abort",
          () => {
            clearTimeout(timer);
            const abortErr = new Error("Aborted");
            abortErr.name = "AbortError";
            reject(abortErr);
          },
          { once: true },
        );
      });
    }

    const bodyRaw = typeof init?.body === "string" ? init.body : null;
    const req = bodyRaw ? (JSON.parse(bodyRaw) as ProblemRequest) : null;
    const custom = options.overrideHandler?.(input, req);
    if (custom) {
      return makeResponse(custom.status, custom.json);
    }

    if (input.endsWith("/v1/preview")) {
      const first = req?.rows[0];
      const key = first !== undefined ? canonicalKey(first) : "";
      const seeded =
        seedLookup.get(key) ??
        KNOWN_MATHJSON_RESPONSES.get(key) ??
        (typeof first === "string" ? BUILTIN_LATEX_RESULTS[first] : undefined);

      const envelope: PreviewEnvelope = {
        origin: "engine",
        payload: {
          schema_version: 1,
          status: seeded?.status ?? "unsolved",
          result_latex: seeded?.result_latex ?? null,
          alternative_latex: seeded?.alternative_latex ?? null,
          reason: seeded ? null : "Preview unavailable for mock expression",
          reason_code: seeded ? null : "unsolved",
        },
      };
      return makeResponse(200, envelope);
    }

    if (input.endsWith("/v1/solve")) {
      const first = req?.rows[0];
      const key = first !== undefined ? canonicalKey(first) : "";
      const seeded = seedLookup.get(key) ?? KNOWN_MATHJSON_RESPONSES.get(key);
      const resultLatex = seeded?.result_latex ?? "33";
      const envelope: SolveEnvelope = {
        origin: "engine",
        payload: {
          schema_version: 1,
          status: seeded?.status ?? "exact",
          source: key,
          formatted_ascii: resultLatex,
          result_latex: resultLatex,
          reason: null,
          reason_code: null,
          explanation_completeness: "complete",
          steps: [
            {
              number: 1,
              rule: "Evaluate arithmetic",
              explanation: "Evaluate the expression step by step.",
              explanation_parts: [{ text: "Evaluate the expression step by step.", latex: null }],
              before_ascii: "12+7*3",
              after_ascii: resultLatex,
              before_latex: "12+7\\cdot 3",
              after_latex: resultLatex,
              verification_method: "sympy_equivalence",
              verification_detail: "Verified symbolically",
              notes: [],
              introduced_constraints: [],
            },
          ],
          matrix_data: null,
          scenes: [],
        },
      };
      return makeResponse(200, envelope);
    }

    return makeResponse(404, {
      schema_version: 1,
      ok: false,
      error: { code: "not_found", message: `Unknown mock endpoint: ${input}` },
    });
  };
}
