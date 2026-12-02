import type { EditorCommandName } from "../keypad/types";
import type { ThemeMode } from "../theme/tokens";
import type { MathJsonNode } from "../types/generated/contracts";

export const BRIDGE_PROTOCOL_VERSION = 1;
export const DEFAULT_EXPRESSION_MAX_CHARS = 2048;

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

export type BridgeOutboundMessage =
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "insert";
      readonly payload: { readonly latex: string };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "command";
      readonly payload: { readonly name: EditorCommandName };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "newRow";
      readonly payload: { readonly maxRows?: number };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "deleteRow";
      readonly payload: { readonly index?: number };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "focusRow";
      readonly payload: { readonly index: number };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "setContent";
      readonly payload: { readonly rows: readonly string[] };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "getContent";
      readonly payload: Readonly<Record<string, never>>;
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "configure";
      readonly payload: {
        readonly maxRows: number;
        readonly expressionMaxChars?: number;
        readonly pasteEnabled?: boolean;
        readonly theme?: ThemeMode;
      };
    };

export type BridgeOutboundType = BridgeOutboundMessage["type"];

export type BridgeInboundMessage =
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "ready";
      readonly payload: { readonly mathliveVersion: string; readonly bridgeVersion: number };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "ack";
      readonly payload: { readonly ok: boolean; readonly error?: string };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "content";
      readonly payload: EditorContentSnapshot;
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "focus";
      readonly payload: { readonly activeRow: number; readonly focused: boolean };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "error";
      readonly payload: { readonly code: string; readonly message: string };
    }
  | {
      readonly v: typeof BRIDGE_PROTOCOL_VERSION;
      readonly id: string;
      readonly type: "log";
      readonly payload: { readonly level: "info" | "warn" | "error"; readonly message: string };
    };

export type BridgeInboundParseResult =
  | { readonly ok: true; readonly message: BridgeInboundMessage }
  | { readonly ok: false; readonly reason: string; readonly version?: number };

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isRowSnapshot(value: unknown): value is EditorRowSnapshot {
  if (!isRecord(value)) {
    return false;
  }
  return (
    typeof value["index"] === "number" &&
    typeof value["latex"] === "string" &&
    "mathjson" in value &&
    typeof value["hasError"] === "boolean" &&
    typeof value["incomplete"] === "boolean"
  );
}

export function parseBridgeInboundMessage(raw: string): BridgeInboundParseResult {
  let decoded: unknown;
  try {
    decoded = JSON.parse(raw);
  } catch {
    return { ok: false, reason: "malformed_json" };
  }

  if (!isRecord(decoded)) {
    return { ok: false, reason: "not_an_object" };
  }

  const version = decoded["v"];
  if (version !== BRIDGE_PROTOCOL_VERSION) {
    return {
      ok: false,
      reason: "unknown_protocol_version",
      ...(typeof version === "number" ? { version } : {}),
    };
  }

  const id = decoded["id"];
  const type = decoded["type"];
  const payload = decoded["payload"];
  if (typeof id !== "string" || typeof type !== "string" || !isRecord(payload)) {
    return { ok: false, reason: "invalid_envelope" };
  }

  switch (type) {
    case "ready": {
      const mathliveVersion = payload["mathliveVersion"];
      const bridgeVersion = payload["bridgeVersion"];
      if (typeof mathliveVersion !== "string" || typeof bridgeVersion !== "number") {
        return { ok: false, reason: "invalid_ready_payload" };
      }
      return {
        ok: true,
        message: { v: BRIDGE_PROTOCOL_VERSION, id, type: "ready", payload: { mathliveVersion, bridgeVersion } },
      };
    }
    case "ack": {
      const ok = payload["ok"];
      const error = payload["error"];
      if (typeof ok !== "boolean" || (error !== undefined && typeof error !== "string")) {
        return { ok: false, reason: "invalid_ack_payload" };
      }
      return {
        ok: true,
        message: {
          v: BRIDGE_PROTOCOL_VERSION,
          id,
          type: "ack",
          payload: error !== undefined ? { ok, error } : { ok },
        },
      };
    }
    case "content": {
      const rows = payload["rows"];
      const activeRow = payload["activeRow"];
      if (!Array.isArray(rows) || !rows.every(isRowSnapshot) || typeof activeRow !== "number") {
        return { ok: false, reason: "invalid_content_payload" };
      }
      return {
        ok: true,
        message: {
          v: BRIDGE_PROTOCOL_VERSION,
          id,
          type: "content",
          payload: { rows, activeRow },
        },
      };
    }
    case "focus": {
      const activeRow = payload["activeRow"];
      const focused = payload["focused"];
      if (typeof activeRow !== "number" || typeof focused !== "boolean") {
        return { ok: false, reason: "invalid_focus_payload" };
      }
      return {
        ok: true,
        message: { v: BRIDGE_PROTOCOL_VERSION, id, type: "focus", payload: { activeRow, focused } },
      };
    }
    case "error": {
      const code = payload["code"];
      const message = payload["message"];
      if (typeof code !== "string" || typeof message !== "string") {
        return { ok: false, reason: "invalid_error_payload" };
      }
      return {
        ok: true,
        message: { v: BRIDGE_PROTOCOL_VERSION, id, type: "error", payload: { code, message } },
      };
    }
    case "log": {
      const level = payload["level"];
      const message = payload["message"];
      if (
        (level !== "info" && level !== "warn" && level !== "error") ||
        typeof message !== "string"
      ) {
        return { ok: false, reason: "invalid_log_payload" };
      }
      return {
        ok: true,
        message: { v: BRIDGE_PROTOCOL_VERSION, id, type: "log", payload: { level, message } },
      };
    }
    default:
      return { ok: false, reason: `unknown_message_type:${type}` };
  }
}

export function serializeBridgeOutboundMessage(message: BridgeOutboundMessage): string {
  return JSON.stringify(message);
}

export function sanitizeLatexInput(
  raw: string,
  maxChars: number = DEFAULT_EXPRESSION_MAX_CHARS,
): string {
  // Strip HTML tags, ASCII control chars, and javascript: URIs; enforce bounded length.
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
