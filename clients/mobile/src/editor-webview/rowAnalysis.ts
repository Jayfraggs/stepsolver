import {
  BRIDGE_PROTOCOL_VERSION,
  DEFAULT_EXPRESSION_MAX_CHARS,
  sanitizeLatexInput,
  type BridgeInboundMessage,
  type BridgeOutboundMessage,
  type EditorContentSnapshot,
  type EditorRowSnapshot,
} from "../bridge/protocol";
import type { EditorCommandName } from "../keypad/types";
import type { MathJsonNode } from "../types/generated/contracts";

export interface MathJsonParser {
  parse(latex: string): MathJsonNode | null;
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

export interface RowAdapter {
  getLatex(): string;
  setLatex(latex: string): void;
  insertLatex(latex: string): void;
  executeCommand(name: EditorCommandName): void;
  focus(): void;
}

export interface MultiRowHostOptions {
  readonly mathliveVersion: string;
  readonly parser: MathJsonParser;
  readonly createRowAdapter: (initialLatex: string, index: number) => RowAdapter;
  readonly onRemoveRowAdapter?: (index: number) => void;
  readonly postMessage: (message: BridgeInboundMessage) => void;
  readonly debounceMs?: number;
  readonly maxRows?: number;
  readonly expressionMaxChars?: number;
}

const DEFAULT_DEBOUNCE_MS = 75;
const DEFAULT_MAX_ROWS = 8;

export class MultiRowEditorHost {
  private readonly mathliveVersion: string;
  private readonly parser: MathJsonParser;
  private readonly createRowAdapter: (initialLatex: string, index: number) => RowAdapter;
  private readonly onRemoveRowAdapter: ((index: number) => void) | undefined;
  private readonly postMessage: (message: BridgeInboundMessage) => void;
  private readonly debounceMs: number;
  private maxRows: number;
  private expressionMaxChars: number;

  private rows: RowAdapter[] = [];
  private activeRow = 0;
  private debounceTimer: ReturnType<typeof setTimeout> | null = null;
  private eventSeq = 0;

  public constructor(options: MultiRowHostOptions) {
    this.mathliveVersion = options.mathliveVersion;
    this.parser = options.parser;
    this.createRowAdapter = options.createRowAdapter;
    this.onRemoveRowAdapter = options.onRemoveRowAdapter;
    this.postMessage = options.postMessage;
    this.debounceMs = options.debounceMs ?? DEFAULT_DEBOUNCE_MS;
    this.maxRows = options.maxRows ?? DEFAULT_MAX_ROWS;
    this.expressionMaxChars = options.expressionMaxChars ?? DEFAULT_EXPRESSION_MAX_CHARS;

    this.rows.push(this.createRowAdapter("", 0));
  }

  public emitReady(): void {
    this.postMessage({
      v: BRIDGE_PROTOCOL_VERSION,
      id: `ready-${String(++this.eventSeq)}`,
      type: "ready",
      payload: {
        mathliveVersion: this.mathliveVersion,
        bridgeVersion: BRIDGE_PROTOCOL_VERSION,
      },
    });
  }

  public notifyRowFocus(index: number, focused: boolean): void {
    if (index >= 0 && index < this.rows.length) {
      this.activeRow = index;
    }
    this.postMessage({
      v: BRIDGE_PROTOCOL_VERSION,
      id: `focus-${String(++this.eventSeq)}`,
      type: "focus",
      payload: { activeRow: this.activeRow, focused },
    });
  }

  public notifyUserEdited(index: number): void {
    if (index >= 0 && index < this.rows.length) {
      this.activeRow = index;
    }
    this.scheduleContentEmit();
  }

  public getRowCount(): number {
    return this.rows.length;
  }

  public getActiveRow(): number {
    return this.activeRow;
  }

  public getMaxRows(): number {
    return this.maxRows;
  }

  public computeContentSnapshot(): EditorContentSnapshot {
    return {
      rows: this.rows.map((row, idx) => analyzeEditorRow(idx, row.getLatex(), this.parser)),
      activeRow: this.activeRow,
    };
  }

  public handleInboundRaw(rawJson: string): void {
    let parsed: unknown;
    try {
      parsed = JSON.parse(rawJson);
    } catch {
      this.emitError("malformed_json", "Bridge payload is not valid JSON");
      return;
    }
    if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
      this.emitError("invalid_envelope", "Bridge payload must be an object");
      return;
    }
    const obj = parsed as Record<string, unknown>;
    if (obj["v"] !== BRIDGE_PROTOCOL_VERSION) {
      this.emitError(
        "unknown_protocol_version",
        `Unsupported protocol version: ${String(obj["v"])}`,
      );
      return;
    }
    const message = parsed as BridgeOutboundMessage;
    this.handleMessage(message);
  }

  public handleMessage(message: BridgeOutboundMessage): void {
    const { id } = message;
    switch (message.type) {
      case "insert": {
        const sanitized = sanitizeLatexInput(message.payload.latex, this.expressionMaxChars);
        const current = this.rows[this.activeRow];
        if (!current) {
          this.emitAck(id, false, "No active row");
          return;
        }
        current.insertLatex(sanitized);
        this.emitAck(id, true);
        this.scheduleContentEmit();
        return;
      }
      case "command": {
        const current = this.rows[this.activeRow];
        if (!current) {
          this.emitAck(id, false, "No active row");
          return;
        }
        if (message.payload.name === "newRow") {
          const added = this.addRow();
          this.emitAck(id, added, added ? undefined : "Maximum row limit reached");
          this.scheduleContentEmit();
          return;
        }
        if (
          message.payload.name === "deleteBackward" &&
          current.getLatex().trim() === "" &&
          this.rows.length > 1
        ) {
          this.removeRow(this.activeRow);
          this.emitAck(id, true);
          this.scheduleContentEmit();
          return;
        }
        current.executeCommand(message.payload.name);
        this.emitAck(id, true);
        this.scheduleContentEmit();
        return;
      }
      case "newRow": {
        if (message.payload.maxRows !== undefined && message.payload.maxRows >= 1) {
          this.maxRows = message.payload.maxRows;
        }
        const added = this.addRow();
        this.emitAck(id, added, added ? undefined : "Maximum row limit reached");
        this.scheduleContentEmit();
        return;
      }
      case "deleteRow": {
        const targetIndex = message.payload.index ?? this.activeRow;
        const removed = this.removeRow(targetIndex);
        this.emitAck(id, removed, removed ? undefined : "Invalid row index");
        this.scheduleContentEmit();
        return;
      }
      case "focusRow": {
        const idx = message.payload.index;
        if (idx < 0 || idx >= this.rows.length) {
          this.emitAck(id, false, "Row index out of bounds");
          return;
        }
        this.activeRow = idx;
        this.rows[idx]?.focus();
        this.emitAck(id, true);
        this.notifyRowFocus(idx, true);
        return;
      }
      case "setContent": {
        const nextRows = message.payload.rows.slice(0, this.maxRows);
        const safeRows = nextRows.length > 0 ? nextRows : [""];
        while (this.rows.length > safeRows.length) {
          const removeIdx = this.rows.length - 1;
          this.rows.pop();
          this.onRemoveRowAdapter?.(removeIdx);
        }
        for (let i = 0; i < safeRows.length; i += 1) {
          const safeLatex = sanitizeLatexInput(safeRows[i] ?? "", this.expressionMaxChars);
          const existing = this.rows[i];
          if (existing) {
            existing.setLatex(safeLatex);
          } else {
            this.rows.push(this.createRowAdapter(safeLatex, i));
          }
        }
        this.activeRow = Math.min(this.activeRow, this.rows.length - 1);
        this.emitAck(id, true);
        this.flushContentNow();
        return;
      }
      case "getContent": {
        this.emitAck(id, true);
        this.flushContentNow();
        return;
      }
      case "configure": {
        if (message.payload.maxRows >= 1) {
          this.maxRows = message.payload.maxRows;
        }
        if (
          message.payload.expressionMaxChars !== undefined &&
          message.payload.expressionMaxChars >= 64
        ) {
          this.expressionMaxChars = message.payload.expressionMaxChars;
        }
        this.emitAck(id, true);
        return;
      }
    }
  }

  public flushContentNow(): void {
    this.clearDebounceTimer();
    const snapshot = this.computeContentSnapshot();
    this.postMessage({
      v: BRIDGE_PROTOCOL_VERSION,
      id: `content-${String(++this.eventSeq)}`,
      type: "content",
      payload: snapshot,
    });
  }

  public destroy(): void {
    this.clearDebounceTimer();
  }

  private addRow(): boolean {
    if (this.rows.length >= this.maxRows) {
      this.emitError("max_rows", `Cannot add more than ${String(this.maxRows)} rows`);
      return false;
    }
    const nextIndex = this.rows.length;
    const adapter = this.createRowAdapter("", nextIndex);
    this.rows.push(adapter);
    this.activeRow = nextIndex;
    adapter.focus();
    return true;
  }

  private removeRow(index: number): boolean {
    if (index < 0 || index >= this.rows.length) {
      return false;
    }
    if (this.rows.length === 1) {
      this.rows[0]?.setLatex("");
      this.activeRow = 0;
      return true;
    }
    this.rows.splice(index, 1);
    this.onRemoveRowAdapter?.(index);
    this.activeRow = Math.max(0, Math.min(this.activeRow, this.rows.length - 1));
    this.rows[this.activeRow]?.focus();
    return true;
  }

  private scheduleContentEmit(): void {
    this.clearDebounceTimer();
    this.debounceTimer = setTimeout(() => {
      this.flushContentNow();
    }, this.debounceMs);
  }

  private clearDebounceTimer(): void {
    if (this.debounceTimer !== null) {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = null;
    }
  }

  private emitAck(id: string, ok: boolean, error?: string): void {
    this.postMessage({
      v: BRIDGE_PROTOCOL_VERSION,
      id,
      type: "ack",
      payload: error !== undefined ? { ok, error } : { ok },
    });
  }

  private emitError(code: string, message: string): void {
    this.postMessage({
      v: BRIDGE_PROTOCOL_VERSION,
      id: `err-${String(++this.eventSeq)}`,
      type: "error",
      payload: { code, message },
    });
  }
}
