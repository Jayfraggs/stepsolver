import type { FeatureId } from "../types/generated/contracts";

export const KEYPAD_PAGES = ["basic", "functions", "trig", "calculus"] as const;
export type KeypadPageId = (typeof KEYPAD_PAGES)[number];

export type EditorCommandName =
  | "moveLeft"
  | "moveRight"
  | "deleteBackward"
  | "clear"
  | "newRow"
  | "nextPlaceholder"
  | "prevPlaceholder"
  | "undo"
  | "redo"
  | "openGraph";

export type KeyAction =
  | { readonly kind: "insertTemplate"; readonly latex: string }
  | { readonly kind: "command"; readonly name: EditorCommandName }
  | { readonly kind: "navigatePage"; readonly page: KeypadPageId }
  | { readonly kind: "composite"; readonly steps: readonly KeyAction[] };

export interface KeyLabel {
  readonly text: string;
  readonly latex?: string;
  readonly glyphId: string;
}

export interface KeyDef {
  readonly id: string;
  readonly label: KeyLabel;
  readonly a11yLabel: string;
  readonly a11yHint: string;
  readonly featureId: FeatureId | null;
  readonly action: KeyAction;
  readonly page: KeypadPageId;
  readonly group: string;
  readonly longPress?: readonly KeyDef[];
  readonly repeatOnHold?: boolean;
  readonly span?: number;
  readonly isPermanentStub?: boolean;
}

export interface KeyRegistryValidationError {
  readonly code:
    | "duplicate_id"
    | "missing_a11y_label"
    | "missing_a11y_hint"
    | "unknown_feature_id"
    | "invalid_span"
    | "empty_composite"
    | "page_mismatch";
  readonly keyId: string;
  readonly message: string;
}
