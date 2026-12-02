import type { MathJsonNode } from "../types/generated/contracts";

function isMathJsonArray(value: MathJsonNode): value is readonly MathJsonNode[] {
  return Array.isArray(value);
}

function isMathJsonRecord(
  value: MathJsonNode,
): value is { readonly [key: string]: MathJsonNode } {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function unwrapSequence(node: MathJsonNode): readonly MathJsonNode[] | null {
  if (!isMathJsonArray(node)) {
    return null;
  }
  const head = node[0];
  if (head === "Sequence") {
    return node.slice(1);
  }
  return null;
}

/**
 * Pure structural MathJSON adapter matching the engine contract.
 *
 * Rules:
 * - Reshapes unambiguous structural wrappers (`Matrix`, `Lb`, `Delimiter(Sequence)` / `Sequence`).
 * - Never guesses mathematical intent or rewrites semantic ambiguities.
 * - Unknown heads (including `Error`, `Degrees`, `Prime`, `OverBar`, etc.) pass through unchanged.
 */
export function adaptMathJson(node: MathJsonNode): MathJsonNode {
  if (isMathJsonRecord(node)) {
    const out: Record<string, MathJsonNode> = {};
    for (const [key, value] of Object.entries(node)) {
      out[key] = adaptMathJson(value);
    }
    return out;
  }
  if (!isMathJsonArray(node)) {
    return node;
  }
  if (node.length === 0) {
    return [];
  }

  const head = node[0];
  if (head === undefined) {
    return [];
  }
  const args = node.slice(1);

  // ComputeEngine wraps matrices as ["Matrix", ["List", ["List", ...], ...], "'[]'"].
  // The engine expects nested ["List", ["List", ...], ...].
  if (head === "Matrix" && args.length >= 1) {
    const body = args[0];
    if (body !== undefined) {
      return adaptMathJson(body);
    }
  }

  // ComputeEngine emits ["Lb", x] for \log_{2}(x). StepSolver expects ["Log", x, 2].
  if (head === "Lb" && args.length === 1) {
    const arg = args[0];
    if (arg !== undefined) {
      return ["Log", adaptMathJson(arg), 2];
    }
  }

  // ComputeEngine emits ["Delimiter", ["Sequence", ...items], "','"] for comma lists.
  if (head === "Delimiter" && args.length >= 1 && args[0] !== undefined) {
    const seq = unwrapSequence(args[0]);
    if (seq !== null) {
      return ["List", ...seq.map(adaptMathJson)];
    }
  }

  // Standalone Sequence wrapper -> engine List (SequenceExpression).
  if (head === "Sequence") {
    return ["List", ...args.map(adaptMathJson)];
  }

  return [adaptMathJson(head), ...args.map(adaptMathJson)];
}

export function adaptRowsToMathJson(rows: readonly (MathJsonNode | null)[]): MathJsonNode | null {
  const adapted = rows
    .filter((row): row is MathJsonNode => row !== null)
    .map(adaptMathJson);

  if (adapted.length === 0) {
    return null;
  }
  if (adapted.length === 1) {
    return adapted[0] ?? null;
  }
  return ["List", ...adapted];
}

export function collectMathJsonHeads(node: MathJsonNode | null): string[] {
  const seen = new Set<string>();
  const visit = (current: MathJsonNode | null): void => {
    if (current === null) {
      return;
    }
    if (isMathJsonArray(current)) {
      const head = current[0];
      if (typeof head === "string") {
        seen.add(head);
      }
      for (let i = 1; i < current.length; i += 1) {
        const child = current[i];
        if (child !== undefined) {
          visit(child);
        }
      }
      return;
    }
    if (isMathJsonRecord(current)) {
      for (const val of Object.values(current)) {
        visit(val);
      }
    }
  };
  visit(node);
  return Array.from(seen);
}
