import type { CapabilityLimits, MathJsonNode } from "../types/generated/contracts";

export interface SoftLimitCheckResult {
  readonly ok: boolean;
  readonly reason: string | null;
}

function measureAstStats(node: MathJsonNode): { readonly nodes: number; readonly depth: number } {
  if (node === null || typeof node !== "object") {
    return { nodes: 1, depth: 1 };
  }
  if (Array.isArray(node)) {
    const arr: readonly MathJsonNode[] = node;
    let totalNodes = 1;
    let maxChildDepth = 0;
    for (const child of arr) {
      const childStats = measureAstStats(child);
      totalNodes += childStats.nodes;
      if (childStats.depth > maxChildDepth) {
        maxChildDepth = childStats.depth;
      }
    }
    return { nodes: totalNodes, depth: 1 + maxChildDepth };
  }
  const obj = node as { readonly [key: string]: MathJsonNode };
  let totalNodes = 1;
  let maxChildDepth = 0;
  for (const val of Object.values(obj)) {
    const valStats = measureAstStats(val);
    totalNodes += valStats.nodes;
    if (valStats.depth > maxChildDepth) {
      maxChildDepth = valStats.depth;
    }
  }
  return { nodes: totalNodes, depth: 1 + maxChildDepth };
}

function utf8ByteLength(text: string): number {
  if (typeof TextEncoder !== "undefined") {
    return new TextEncoder().encode(text).length;
  }
  return text.length * 2;
}

/**
 * Advisory client-side limit pre-check derived from capabilities().limits.
 * Prevents hopeless requests from wasting battery/bandwidth while keeping
 * server validation authoritative.
 */
export function checkSoftLimits(
  latexRows: readonly string[],
  mathjsonRows: readonly MathJsonNode[],
  limits: CapabilityLimits | undefined,
): SoftLimitCheckResult {
  if (!limits) {
    return { ok: true, reason: null };
  }
  if (mathjsonRows.length > limits.max_rows || latexRows.length > limits.max_rows) {
    return {
      ok: false,
      reason: `Too many expression rows (maximum ${String(limits.max_rows)}).`,
    };
  }

  const totalChars = latexRows.reduce((acc, row) => acc + row.length, 0);
  if (totalChars > limits.expression_characters) {
    return {
      ok: false,
      reason: `Expression exceeds soft character limit (${String(limits.expression_characters)}).`,
    };
  }

  let totalAstNodes = 0;
  let maxAstDepth = 0;
  for (const node of mathjsonRows) {
    const stats = measureAstStats(node);
    totalAstNodes += stats.nodes;
    if (stats.depth > maxAstDepth) {
      maxAstDepth = stats.depth;
    }
  }

  if (totalAstNodes > limits.ast_nodes) {
    return {
      ok: false,
      reason: `Expression structure is too complex (${String(totalAstNodes)}/${String(limits.ast_nodes)} AST nodes).`,
    };
  }
  if (maxAstDepth > limits.ast_depth) {
    return {
      ok: false,
      reason: `Expression nesting is too deep (depth ${String(maxAstDepth)}/${String(limits.ast_depth)}).`,
    };
  }

  const requestBytes = utf8ByteLength(JSON.stringify({ rows: mathjsonRows }));
  if (requestBytes > limits.request_bytes) {
    return {
      ok: false,
      reason: `Request size (${String(requestBytes)} B) exceeds limit (${String(limits.request_bytes)} B).`,
    };
  }

  return { ok: true, reason: null };
}
