import React, { act } from "react";
import { render } from "@testing-library/react-native";
import { ComputeEngine } from "@cortex-js/compute-engine";
import {
  BRIDGE_PROTOCOL_VERSION,
  serializeBridgeOutboundMessage,
  type EditorContentSnapshot,
} from "../src/bridge/protocol";
import { WebViewBridge } from "../src/bridge/WebViewBridge";
import {
  buildBridgeInjectionScript,
  isAllowedEditorUrl,
  MathEditorWebView,
} from "../src/components/MathEditorWebView";
import { KeypadSheet } from "../src/components/KeypadSheet";
import { MultiRowEditorHost, type RowAdapter } from "../src/editor-webview/rowAnalysis";
import { flattenKeys, KEYPAD_REGISTRY } from "../src/keypad/registry";
import type { EditorCommandName, KeyDef } from "../src/keypad/types";
import type { CapabilitiesPayload, MathJsonNode } from "../src/types/generated/contracts";
import { getLatestMockWebView, resetMockWebViews } from "./mocks/react-native-webview";

const ALL_KEYS = flattenKeys(KEYPAD_REGISTRY);

function findKey(id: string): KeyDef {
  const found = ALL_KEYS.find((k) => k.id === id);
  if (!found) {
    throw new Error(`Missing key "${id}" in KEYPAD_REGISTRY`);
  }
  return found;
}

class FakeRowAdapter implements RowAdapter {
  public latex: string;
  public focusCount = 0;

  public constructor(initialLatex: string) {
    this.latex = initialLatex;
  }

  public getLatex(): string {
    return this.latex;
  }

  public setLatex(latex: string): void {
    this.latex = latex;
  }

  public insertLatex(latex: string): void {
    if (latex === "\\frac{#@}{#?}") {
      this.latex += "\\frac{1}{2}";
      return;
    }
    this.latex += latex;
  }

  public executeCommand(name: EditorCommandName): void {
    switch (name) {
      case "deleteBackward":
        if (this.latex.length > 0) {
          this.latex = this.latex.slice(0, -1);
        }
        return;
      case "clear":
        this.latex = "";
        return;
      case "moveLeft":
      case "moveRight":
      case "nextPlaceholder":
      case "prevPlaceholder":
      case "undo":
      case "redo":
      case "newRow":
        return;
    }
  }

  public focus(): void {
    this.focusCount += 1;
  }
}

function createFakeEngineHarness(maxRows = 4): {
  bridge: WebViewBridge;
  host: MultiRowEditorHost;
  switchHost: (nextHost: MultiRowEditorHost) => void;
  parseSpy: jest.Mock<MathJsonNode | null, [string]>;
  snapshots: EditorContentSnapshot[];
  errors: Array<{ code: string; message: string }>;
  unknownVersions: Array<number | undefined>;
} {
  const ce = new ComputeEngine();
  const parseSpy = jest.fn<MathJsonNode | null, [string]>((latex: string) => {
    return ce.parse(latex, { form: "raw" }).json as MathJsonNode;
  });
  const snapshots: EditorContentSnapshot[] = [];
  const errors: Array<{ code: string; message: string }> = [];
  const unknownVersions: Array<number | undefined> = [];

  let bridgeRef: WebViewBridge | null = null;
  const host = new MultiRowEditorHost({
    mathliveVersion: "0.110.0",
    parser: { parse: (latex) => parseSpy(latex) },
    createRowAdapter: (initial) => new FakeRowAdapter(initial),
    postMessage: (msg) => {
      bridgeRef?.handleRawMessage(JSON.stringify(msg));
    },
    debounceMs: 75,
    maxRows,
  });
  let activeHost = host;

  const bridge = new WebViewBridge(
    {
      sendRaw(rawJson: string): void {
        activeHost.handleInboundRaw(rawJson);
      },
    },
    {
      onContent: (snapshot) => {
        snapshots.push(snapshot);
      },
      onError: (err) => {
        errors.push(err);
      },
      onUnknownVersion: (version) => {
        unknownVersions.push(version);
      },
    },
    { warn: jest.fn(), error: jest.fn() },
  );
  bridgeRef = bridge;

  return {
    bridge,
    host,
    switchHost: (nextHost: MultiRowEditorHost) => {
      activeHost = nextHost;
    },
    parseSpy,
    snapshots,
    errors,
    unknownVersions,
  };
}

describe("WebViewBridge + MultiRowEditorHost integration", () => {
  beforeEach(() => {
    jest.useFakeTimers();
    resetMockWebViews();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  test("queues outbound commands FIFO before ready and resolves acks in order once ready", async () => {
    const { bridge, host, snapshots, parseSpy } = createFakeEngineHarness();
    const order: string[] = [];

    const p1 = bridge.insert("12").then(() => order.push("p1"));
    const p2 = bridge.insert("+7").then(() => order.push("p2"));
    const p3 = bridge.insert("\\cdot 3").then(() => order.push("p3"));

    expect(bridge.isReady()).toBe(false);
    expect(bridge.getQueuedCount()).toBe(3);

    host.emitReady();
    await Promise.all([p1, p2, p3]);

    expect(bridge.isReady()).toBe(true);
    expect(bridge.getQueuedCount()).toBe(0);
    expect(order).toEqual(["p1", "p2", "p3"]);

    // MathJSON must NOT be eagerly parsed during keystroke bursts before the 75 ms idle window.
    expect(parseSpy).not.toHaveBeenCalled();

    jest.advanceTimersByTime(75);
    expect(parseSpy).toHaveBeenCalledTimes(1);

    const latest = snapshots[snapshots.length - 1];
    expect(latest?.rows[0]?.latex).toBe("12+7\\cdot 3");
    expect(latest?.rows[0]?.mathjson).toEqual(["Add", 12, ["Multiply", 7, 3]]);
    expect(latest?.rows[0]?.hasError).toBe(false);

    host.destroy();
    bridge.dispose();
  });

  test("enforces maxRows cap and removes empty secondary row on deleteBackward", async () => {
    const { bridge, host, snapshots, errors } = createFakeEngineHarness(2);
    host.emitReady();

    await bridge.insert("2x+y=5");
    await bridge.newRow();
    expect(host.getRowCount()).toBe(2);

    await expect(bridge.newRow()).rejects.toThrow("Maximum row limit reached");
    expect(errors).toEqual([{ code: "max_rows", message: "Cannot add more than 2 rows" }]);

    // Backspace on an empty secondary row deletes that row instead of leaving a dead blank row.
    await bridge.command("deleteBackward");
    expect(host.getRowCount()).toBe(1);
    expect(host.getActiveRow()).toBe(0);

    // Re-add second row and enter second equation.
    await bridge.newRow();
    await bridge.insert("x-y=1");
    jest.advanceTimersByTime(75);

    const latest = snapshots[snapshots.length - 1];
    expect(latest?.rows).toHaveLength(2);
    expect(latest?.rows[0]?.latex).toBe("2x+y=5");
    expect(latest?.rows[1]?.latex).toBe("x-y=1");

    host.destroy();
    bridge.dispose();
  });

  test("restores configure, rows, and focus cleanly after crash or reload", async () => {
    const { bridge, host, switchHost, snapshots } = createFakeEngineHarness(4);
    host.emitReady();

    await bridge.configure({ maxRows: 4, theme: "dark" });
    await bridge.insert("x+1=2");
    await bridge.newRow();
    await bridge.insert("x-1=0");
    jest.advanceTimersByTime(75);

    // Simulate OS WebView termination creating a fresh empty WebView host.
    bridge.handleCrashOrReload();
    expect(bridge.isReady()).toBe(false);

    const freshCe = new ComputeEngine();
    const freshHost = new MultiRowEditorHost({
      mathliveVersion: "0.110.0",
      parser: {
        parse: (latex) => freshCe.parse(latex, { form: "raw" }).json as MathJsonNode,
      },
      createRowAdapter: (initial) => new FakeRowAdapter(initial),
      postMessage: (msg) => {
        bridge.handleRawMessage(JSON.stringify(msg));
      },
      debounceMs: 75,
      maxRows: 4,
    });
    switchHost(freshHost);

    freshHost.emitReady();
    jest.advanceTimersByTime(75);

    const restored = freshHost.computeContentSnapshot();
    expect(restored.rows.map((r) => r.latex)).toEqual(["x+1=2", "x-1=0"]);
    expect(restored.activeRow).toBe(1);
    expect(snapshots[snapshots.length - 1]?.rows.map((r) => r.latex)).toEqual([
      "x+1=2",
      "x-1=0",
    ]);

    host.destroy();
    freshHost.destroy();
    bridge.dispose();
  });

  test("ignores unknown protocol version inbound messages safely", () => {
    const { bridge, unknownVersions } = createFakeEngineHarness();
    bridge.handleRawMessage(
      JSON.stringify({ v: 99, id: "x", type: "ready", payload: {} }),
    );
    expect(unknownVersions).toEqual([99]);
    bridge.dispose();
  });
});

describe("MathEditorWebView component + KeypadSheet bridge", () => {
  beforeEach(() => {
    jest.useFakeTimers();
    resetMockWebViews();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  test("mounts single local-origin WebView, builds eval-free injection scripts, and drives multi-row input from KeypadSheet", async () => {
    expect(isAllowedEditorUrl("file:///android_asset/editor/editor.html")).toBe(true);
    expect(isAllowedEditorUrl("about:blank")).toBe(true);
    expect(isAllowedEditorUrl("https://evil.example.com")).toBe(false);

    const outboundRaw = serializeBridgeOutboundMessage({
      v: BRIDGE_PROTOCOL_VERSION,
      id: "k-1",
      type: "insert",
      payload: { latex: "x^2" },
    });
    const script = buildBridgeInjectionScript(outboundRaw);
    expect(script).not.toContain("eval(");
    expect(script).toContain("__stepSolverReceiveBridgeMessage");

    const ce = new ComputeEngine();
    let readyBridge: WebViewBridge | null = null;
    const contentEvents: EditorContentSnapshot[] = [];
    const caps: CapabilitiesPayload = {
      schema_version: 1,
      engine_version: "0.1.0",
      features: {
        arith: true,
        equation: true,
        system: true,
      },
      limits: {
        max_rows: 4,
        request_bytes: 65536,
        expression_characters: 2048,
        ast_nodes: 256,
        ast_depth: 32,
        symbols: 32,
        matrix_rows: 6,
        matrix_columns: 6,
        steps: 200,
      },
    };

    const screen = render(
      React.createElement(
        React.Fragment,
        null,
        React.createElement(MathEditorWebView, {
          themeMode: "light",
          config: { maxRows: 4, pasteEnabled: true },
          onBridgeReady: (bridge) => {
            readyBridge = bridge;
          },
          onContentChange: (snap) => {
            contentEvents.push(snap);
          },
        }),
        React.createElement(KeypadSheet, {
          visible: true,
          viewport: {
            width: 390,
            height: 844,
            safeArea: { top: 0, bottom: 16, left: 0, right: 0 },
          },
          capabilities: caps,
          onExecuteAction: (action) => {
            if (readyBridge) {
              void readyBridge.dispatchKeypadAction(action);
            }
          },
        }),
      ),
    );

    const mockWv = getLatestMockWebView();
    expect(mockWv).toBeDefined();
    expect(mockWv?.props.originWhitelist).toEqual(["file://*", "about:blank"]);
    expect(mockWv?.props.keyboardDisplayRequiresUserAction).toBe(true);
    expect(mockWv?.props.onShouldStartLoadWithRequest?.({ url: "https://cdn.example.com" })).toBe(
      false,
    );
    expect(
      mockWv?.props.onShouldStartLoadWithRequest?.({
        url: "file:///android_asset/editor/editor.html",
      }),
    ).toBe(true);

    const host = new MultiRowEditorHost({
      mathliveVersion: "0.110.0",
      parser: {
        parse: (latex) => ce.parse(latex, { form: "raw" }).json as MathJsonNode,
      },
      createRowAdapter: (initial) => new FakeRowAdapter(initial),
      postMessage: (msg) => {
        mockWv?.props.onMessage?.({ nativeEvent: { data: JSON.stringify(msg) } });
      },
      debounceMs: 75,
      maxRows: 4,
    });

    await act(async () => {
      host.emitReady();
      await Promise.resolve();
    });
    expect(readyBridge).not.toBeNull();

    const processScripts = (fromIdx: number): number => {
      const scripts = mockWv?.injectedScripts ?? [];
      for (let i = fromIdx; i < scripts.length; i += 1) {
        const match = /__stepSolverReceiveBridgeMessage\((".+")\)/.exec(scripts[i] ?? "");
        if (match?.[1]) {
          const innerJson = JSON.parse(match[1]) as string;
          host.handleInboundRaw(innerJson);
        }
      }
      return scripts.length;
    };

    let cursor = processScripts(0);
    const typedPromises: Array<Promise<void>> = [];
    await act(async () => {
      const keys = ["digit_1", "digit_2", "op_add", "digit_7", "op_mul", "digit_3"] as const;
      for (const keyId of keys) {
        if (readyBridge) {
          typedPromises.push(readyBridge.dispatchKeypadAction(findKey(keyId).action));
        }
      }
      cursor = processScripts(cursor);
      await Promise.all(typedPromises);
      jest.advanceTimersByTime(75);
    });
    expect(cursor).toBeGreaterThan(1);
    const finalSnapshot = contentEvents[contentEvents.length - 1];
    expect(finalSnapshot?.rows[0]?.latex).toBe("12+7\\cdot3");
    expect(finalSnapshot?.rows[0]?.mathjson).toEqual(["Add", 12, ["Multiply", 7, 3]]);

    // Simulate OS render-process crash -> WebView reload requested.
    act(() => {
      mockWv?.props.onRenderProcessGone?.();
    });
    expect(mockWv?.reloadCount).toBe(1);

    screen.unmount();
    host.destroy();
  });
});
