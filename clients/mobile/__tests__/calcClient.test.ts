import {
  CalcClient,
  CalcServiceError,
  buildProblemRequest,
  buildPreviewCacheKey,
  normalizePreviewResponse,
  normalizeSolveResponse,
  PreviewLruCache,
} from "../src";

function makeJsonResponse(status: number, body: unknown): Response {
  const text = JSON.stringify(body);
  return {
    ok: status >= 200 && status < 300,
    status,
    text: () => Promise.resolve(text),
    json: () => Promise.resolve(body),
  } as Response;
}

describe("PreviewLruCache", () => {
  test("keys by canonical rows + options and evicts oldest least-recently-used entry", () => {
    const cache = new PreviewLruCache<string>(2);
    const k1 = buildPreviewCacheKey([["Add", 1, 2]], { angle_mode: "rad" });
    const k2 = buildPreviewCacheKey([["Add", 3, 4]], { angle_mode: "rad" });
    const k3 = buildPreviewCacheKey([["Add", 5, 6]], { domain: "complex" });

    cache.set(k1, "3", 10);
    cache.set(k2, "7", 20);
    expect(cache.get(k1)).toBe("3"); // Touch k1 so k2 is now LRU.
    cache.set(k3, "11", 30);

    expect(cache.size).toBe(2);
    expect(cache.get(k1)).toBe("3");
    expect(cache.get(k2)).toBeUndefined();
    expect(cache.get(k3)).toBe("11");
  });
});

describe("CalcClient & response tolerance", () => {
  test("builds ProblemRequest with radians fixed default and optional domain", () => {
    expect(buildProblemRequest([["Add", 1, 2]])).toEqual({
      rows: [["Add", 1, 2]],
      options: { angle_mode: "rad" },
    });
    expect(buildProblemRequest([["Equal", ["Power", "x", 2], -1]], { domain: "complex" })).toEqual({
      rows: [["Equal", ["Power", "x", 2], -1]],
      options: { angle_mode: "rad", domain: "complex" },
    });
  });

  test("ignores unknown fields and maps unknown statuses to unsolved safely", () => {
    const preview = normalizePreviewResponse({
      origin: "engine",
      extra_banner: "ignored",
      payload: {
        schema_version: 2,
        status: "future_quantum_status",
        result_latex: null,
        future_field: 123,
      },
    });
    expect(preview.knownStatus).toBe(false);
    expect(preview.rawStatus).toBe("future_quantum_status");
    expect(preview.payload.status).toBe("unsolved");
    expect(preview.payload.reason).toContain("future_quantum_status");

    const solve = normalizeSolveResponse({
      origin: "llm",
      verified: false,
      payload: {
        schema_version: 1,
        status: "exact",
        source: "x=1",
        formatted_ascii: "x = 1",
        result_latex: "x = 1",
        explanation_completeness: "complete",
        steps: [],
      },
    });
    expect(solve.origin).toBe("llm");
    expect(solve.verified).toBe(false);
  });

  test("maps structured error responses cleanly (invalid_input, limit_exceeded, timeout, offline)", async () => {
    const cases: Array<{ status: number; code: string; expected: string }> = [
      { status: 422, code: "invalid_input", expected: "invalid_input" },
      { status: 413, code: "limit_exceeded", expected: "limit_exceeded" },
      { status: 504, code: "timeout", expected: "timeout" },
    ];
    for (const c of cases) {
      const client = new CalcClient({
        fetchImpl: () =>
          Promise.resolve(
            makeJsonResponse(c.status, {
              schema_version: 1,
              ok: false,
              error: { code: c.code, message: `msg:${c.code}` },
            }),
          ),
      });
      await expect(client.preview({ rows: ["x"] })).rejects.toMatchObject({
        code: c.expected,
        message: `msg:${c.code}`,
      });
    }

    const networkClient = new CalcClient({
      fetchImpl: () => Promise.reject(new Error("ECONNREFUSED")),
    });
    await expect(networkClient.preview({ rows: ["x"] })).rejects.toBeInstanceOf(CalcServiceError);
    await expect(networkClient.preview({ rows: ["x"] })).rejects.toMatchObject({
      code: "offline",
    });
  });
});
