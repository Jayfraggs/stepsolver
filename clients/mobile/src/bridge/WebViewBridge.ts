import { adaptRowsToMathJson } from "../adapters/mathjsonAdapter";
import type { EditorCommandName, KeyAction } from "../keypad/types";
import type { ThemeMode } from "../theme/tokens";
import type { MathJsonNode } from "../types/generated/contracts";
import {
  BRIDGE_PROTOCOL_VERSION,
  serializeBridgeOutboundMessage,
  parseBridgeInboundMessage,
  type BridgeInboundMessage,
  type BridgeOutboundMessage,
  type EditorContentSnapshot,
} from "./protocol";

export interface WebViewTransport {
  sendRaw(rawJson: string): void;
}

export interface BridgeLogger {
  warn(message: string): void;
  error(message: string): void;
}

const defaultLogger: BridgeLogger = {
  warn(message: string): void {
    console.warn(message);
  },
  error(message: string): void {
    console.error(message);
  },
};

export interface BridgeConfigOptions {
  readonly maxRows: number;
  readonly expressionMaxChars?: number;
  readonly pasteEnabled?: boolean;
  readonly theme?: ThemeMode;
}

interface PendingAck {
  readonly resolve: () => void;
  readonly reject: (reason: Error) => void;
}

export interface WebViewBridgeEvents {
  readonly onReady?: (payload: { mathliveVersion: string; bridgeVersion: number }) => void;
  readonly onContent?: (snapshot: EditorContentSnapshot) => void;
  readonly onFocus?: (payload: { activeRow: number; focused: boolean }) => void;
  readonly onError?: (payload: { code: string; message: string }) => void;
  readonly onUnknownVersion?: (version: number | undefined, reason: string) => void;
}

export class WebViewBridge {
  private readonly transport: WebViewTransport;
  private readonly logger: BridgeLogger;
  private readonly events: WebViewBridgeEvents;

  private seq = 0;
  private ready = false;
  private hasBeenReadyOnce = false;
  private queue: BridgeOutboundMessage[] = [];
  private pendingAcks = new Map<string, PendingAck>();

  private lastContent: EditorContentSnapshot = {
    rows: [{ index: 0, latex: "", mathjson: null, hasError: false, incomplete: true }],
    activeRow: 0,
  };
  private lastConfig: BridgeConfigOptions = { maxRows: 8 };

  public constructor(
    transport: WebViewTransport,
    events: WebViewBridgeEvents = {},
    logger: BridgeLogger = defaultLogger,
  ) {
    this.transport = transport;
    this.events = events;
    this.logger = logger;
  }

  public isReady(): boolean {
    return this.ready;
  }

  public getQueuedCount(): number {
    return this.queue.length;
  }

  public getLastContent(): EditorContentSnapshot {
    return this.lastContent;
  }

  public getSubmissionPayload(): { readonly latex: string; readonly math_json: MathJsonNode | null } {
    const nonEmpty = this.lastContent.rows.filter((row) => row.latex.trim().length > 0);
    if (nonEmpty.length === 0) {
      return { latex: "", math_json: null };
    }
    const latex =
      nonEmpty.length === 1
        ? (nonEmpty[0]?.latex.trim() ?? "")
        : `\\begin{cases}${nonEmpty.map((r) => r.latex.trim()).join("\\\\")}\\end{cases}`;
    return {
      latex,
      math_json: adaptRowsToMathJson(nonEmpty.map((r) => r.mathjson)),
    };
  }

  public handleRawMessage(rawJson: string): void {
    const parsed = parseBridgeInboundMessage(rawJson);
    if (!parsed.ok) {
      if (parsed.reason === "unknown_protocol_version") {
        this.logger.warn(
          `[bridge] Rejecting inbound message with unknown protocol version: ${String(parsed.version)}`,
        );
        this.events.onUnknownVersion?.(parsed.version, parsed.reason);
      } else {
        this.logger.warn(`[bridge] Ignored malformed inbound message: ${parsed.reason}`);
      }
      return;
    }

    this.handleMessage(parsed.message);
  }

  public handleMessage(message: BridgeInboundMessage): void {
    switch (message.type) {
      case "ready": {
        const isReload = this.hasBeenReadyOnce;
        this.ready = true;
        this.hasBeenReadyOnce = true;

        if (isReload) {
          this.restoreAfterReload();
        }
        this.flushQueue();
        this.events.onReady?.(message.payload);
        return;
      }
      case "ack": {
        const pending = this.pendingAcks.get(message.id);
        if (!pending) {
          return;
        }
        this.pendingAcks.delete(message.id);
        if (message.payload.ok) {
          pending.resolve();
        } else {
          pending.reject(new Error(message.payload.error ?? "Bridge command failed"));
        }
        return;
      }
      case "content": {
        this.lastContent = message.payload;
        this.events.onContent?.(message.payload);
        return;
      }
      case "focus": {
        this.events.onFocus?.(message.payload);
        return;
      }
      case "error": {
        this.events.onError?.(message.payload);
        return;
      }
      case "log": {
        if (message.payload.level === "error") {
          this.logger.error(`[webview] ${message.payload.message}`);
        } else {
          this.logger.warn(`[webview] ${message.payload.message}`);
        }
        return;
      }
    }
  }

  public handleCrashOrReload(): void {
    this.ready = false;
    for (const [id, pending] of this.pendingAcks.entries()) {
      this.pendingAcks.delete(id);
      pending.reject(new Error("WebView reloaded before command was acknowledged"));
    }
  }

  public configure(config: BridgeConfigOptions): Promise<void> {
    this.lastConfig = config;
    return this.enqueueOrSend("configure", config);
  }

  public insert(latex: string): Promise<void> {
    return this.enqueueOrSend("insert", { latex });
  }

  public command(name: EditorCommandName): Promise<void> {
    return this.enqueueOrSend("command", { name });
  }

  public newRow(maxRows?: number): Promise<void> {
    return this.enqueueOrSend("newRow", maxRows !== undefined ? { maxRows } : {});
  }

  public deleteRow(index?: number): Promise<void> {
    return this.enqueueOrSend("deleteRow", index !== undefined ? { index } : {});
  }

  public focusRow(index: number): Promise<void> {
    return this.enqueueOrSend("focusRow", { index });
  }

  public setContent(rows: readonly string[]): Promise<void> {
    const safeRows = rows.length > 0 ? rows : [""];
    this.lastContent = {
      rows: safeRows.map((latex, index) => ({
        index,
        latex,
        mathjson: null,
        hasError: false,
        incomplete: latex.trim().length === 0,
      })),
      activeRow: Math.min(this.lastContent.activeRow, safeRows.length - 1),
    };
    return this.enqueueOrSend("setContent", { rows: safeRows });
  }

  public getContent(): Promise<void> {
    return this.enqueueOrSend("getContent", {});
  }

  public async dispatchKeypadAction(action: KeyAction): Promise<void> {
    switch (action.kind) {
      case "insertTemplate":
        await this.insert(action.latex);
        return;
      case "command":
        await this.command(action.name);
        return;
      case "composite":
        for (const step of action.steps) {
          await this.dispatchKeypadAction(step);
        }
        return;
      case "navigatePage":
        return;
    }
  }

  public dispose(): void {
    this.ready = false;
    this.queue = [];
    for (const [id, pending] of this.pendingAcks.entries()) {
      this.pendingAcks.delete(id);
      pending.reject(new Error("WebViewBridge disposed"));
    }
  }

  private nextId(): string {
    this.seq += 1;
    return `msg-${String(this.seq)}`;
  }

  private enqueueOrSend<T extends BridgeOutboundMessage["type"]>(
    type: T,
    payload: Extract<BridgeOutboundMessage, { type: T }>["payload"],
  ): Promise<void> {
    const message = {
      v: BRIDGE_PROTOCOL_VERSION,
      id: this.nextId(),
      type,
      payload,
    } as BridgeOutboundMessage;

    const promise = new Promise<void>((resolve, reject) => {
      this.pendingAcks.set(message.id, { resolve, reject });
    });

    if (!this.ready) {
      this.queue.push(message);
      return promise;
    }

    this.transport.sendRaw(serializeBridgeOutboundMessage(message));
    return promise;
  }

  private flushQueue(): void {
    if (!this.ready || this.queue.length === 0) {
      return;
    }
    const pending = this.queue;
    this.queue = [];
    for (const msg of pending) {
      this.transport.sendRaw(serializeBridgeOutboundMessage(msg));
    }
  }

  private restoreAfterReload(): void {
    const restoreConfig: BridgeOutboundMessage = {
      v: BRIDGE_PROTOCOL_VERSION,
      id: this.nextId(),
      type: "configure",
      payload: this.lastConfig,
    };
    const restoreContent: BridgeOutboundMessage = {
      v: BRIDGE_PROTOCOL_VERSION,
      id: this.nextId(),
      type: "setContent",
      payload: {
        rows: this.lastContent.rows.map((row) => row.latex),
      },
    };
    const restoreFocus: BridgeOutboundMessage = {
      v: BRIDGE_PROTOCOL_VERSION,
      id: this.nextId(),
      type: "focusRow",
      payload: { index: this.lastContent.activeRow },
    };

    this.transport.sendRaw(serializeBridgeOutboundMessage(restoreConfig));
    this.transport.sendRaw(serializeBridgeOutboundMessage(restoreContent));
    this.transport.sendRaw(serializeBridgeOutboundMessage(restoreFocus));
  }
}
