import {
  BRIDGE_PROTOCOL_VERSION,
  parseBridgeInboundMessage,
  sanitizeLatexInput,
  serializeBridgeOutboundMessage,
} from "../src/bridge/protocol";
import {
  analyzeEditorRow,
  containsMathJsonError,
  isLatexIncomplete,
  type MathJsonParser,
} from "../src/editor-webview/rowAnalysis";

describe("bridge protocol v1", () => {
  test("parses valid inbound ready, ack, content, focus, error, and log messages", () => {
    const ready = parseBridgeInboundMessage(
      JSON.stringify({
        v: BRIDGE_PROTOCOL_VERSION,
        id: "r-1",
        type: "ready",
        payload: { mathliveVersion: "0.110.0", bridgeVersion: 1 },
      }),
    );
    expect(ready).toEqual({
      ok: true,
      message: {
        v: 1,
        id: "r-1",
        type: "ready",
        payload: { mathliveVersion: "0.110.0", bridgeVersion: 1 },
      },
    });

    const ack = parseBridgeInboundMessage(
      JSON.stringify({
        v: 1,
        id: "m-1",
        type: "ack",
        payload: { ok: true },
      }),
    );
    expect(ack.ok).toBe(true);

    const content = parseBridgeInboundMessage(
      JSON.stringify({
        v: 1,
        id: "c-1",
        type: "content",
        payload: {
          activeRow: 0,
          rows: [
            {
              index: 0,
              latex: "x+1",
              mathjson: ["Add", "x", 1],
              hasError: false,
              incomplete: false,
            },
          ],
        },
      }),
    );
    expect(content.ok).toBe(true);

    const focus = parseBridgeInboundMessage(
      JSON.stringify({
        v: 1,
        id: "f-1",
        type: "focus",
        payload: { activeRow: 1, focused: true },
      }),
    );
    expect(focus.ok).toBe(true);

    const err = parseBridgeInboundMessage(
      JSON.stringify({
        v: 1,
        id: "e-1",
        type: "error",
        payload: { code: "max_rows", message: "limit reached" },
      }),
    );
    expect(err.ok).toBe(true);

    const log = parseBridgeInboundMessage(
      JSON.stringify({
        v: 1,
        id: "l-1",
        type: "log",
        payload: { level: "warn", message: "minor note" },
      }),
    );
    expect(log.ok).toBe(true);
  });

  test("rejects malformed JSON, unknown protocol version, and unknown message types", () => {
    expect(parseBridgeInboundMessage("{bad-json")).toEqual({
      ok: false,
      reason: "malformed_json",
    });

    expect(
      parseBridgeInboundMessage(
        JSON.stringify({ v: 2, id: "1", type: "ready", payload: {} }),
      ),
    ).toEqual({
      ok: false,
      reason: "unknown_protocol_version",
      version: 2,
    });

    expect(
      parseBridgeInboundMessage(
        JSON.stringify({ v: 1, id: "1", type: "bogus", payload: {} }),
      ),
    ).toEqual({
      ok: false,
      reason: "unknown_message_type:bogus",
    });

    expect(parseBridgeInboundMessage("[]")).toEqual({
      ok: false,
      reason: "not_an_object",
    });
  });

  test("serializes outbound messages and sanitizes hostile paste input", () => {
    const raw = serializeBridgeOutboundMessage({
      v: BRIDGE_PROTOCOL_VERSION,
      id: "msg-1",
      type: "insert",
      payload: { latex: "\\frac{#@}{#?}" },
    });
    expect(JSON.parse(raw)).toEqual({
      v: 1,
      id: "msg-1",
      type: "insert",
      payload: { latex: "\\frac{#@}{#?}" },
    });

    const sanitized = sanitizeLatexInput("  <script>alert(1)</script>2x+javascript:3\x00\x07  ", 16);
    expect(sanitized).toBe("alert(1)2x+3");
  });
});

describe("rowAnalysis helpers", () => {
  test("detects Error nodes recursively in MathJSON", () => {
    expect(containsMathJsonError(null)).toBe(false);
    expect(containsMathJsonError(["Add", "x", 1])).toBe(false);
    expect(containsMathJsonError(["Error", "syntax-error"])).toBe(true);
    expect(containsMathJsonError(["Add", "x", ["Error", "missing"]])).toBe(true);
  });

  test("identifies incomplete expressions reliably", () => {
    expect(isLatexIncomplete("")).toBe(true);
    expect(isLatexIncomplete("\\frac{#?}{2}")).toBe(true);
    expect(isLatexIncomplete("\\sqrt{\\placeholder{}}")).toBe(true);
    expect(isLatexIncomplete("x +")).toBe(true);
    expect(isLatexIncomplete("\\frac{1}{2")).toBe(true);
    expect(isLatexIncomplete("\\frac{1}{2}")).toBe(false);
    expect(isLatexIncomplete("12+7\\cdot 3")).toBe(false);
  });

  test("analyzes complete and broken rows cleanly", () => {
    const parser: MathJsonParser = {
      parse(latex: string) {
        if (latex.includes("BAD")) {
          return ["Error", "syntax-error"];
        }
        return ["Add", "x", 1];
      },
    };
    const okRow = analyzeEditorRow(0, "x+1", parser);
    expect(okRow.hasError).toBe(false);
    expect(okRow.incomplete).toBe(false);
    expect(okRow.mathjson).toEqual(["Add", "x", 1]);

    const badRow = analyzeEditorRow(1, "BAD", parser);
    expect(badRow.hasError).toBe(true);

    const emptyRow = analyzeEditorRow(0, "   ", parser);
    expect(emptyRow).toEqual({
      index: 0,
      latex: "",
      mathjson: null,
      hasError: false,
      incomplete: true,
    });
  });
});
