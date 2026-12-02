import type { BridgeInboundMessage } from "../bridge/protocol";
import type { EditorCommandName } from "../keypad/types";
import type { MathJsonNode } from "../types/generated/contracts";
import { MultiRowEditorHost, type RowAdapter } from "./rowAnalysis";

interface MathLiveFieldElement extends HTMLElement {
  value: string;
  readOnly: boolean;
  smartFence: boolean;
  mathVirtualKeyboardPolicy: string;
  insert(
    latex: string,
    options?: {
      format?: string;
      mode?: string;
      selectionMode?: string;
      insertionMode?: string;
      scrollIntoView?: boolean;
    },
  ): boolean;
  executeCommand(command: string): boolean;
}

interface ComputeEngineConstructor {
  new (): {
    parse(latex: string, options?: { form?: string }): { json: MathJsonNode };
  };
}

interface MathLiveWindow extends Window {
  StepSolverVendor?: {
    ComputeEngine: ComputeEngineConstructor;
    MathfieldElement: {
      fontsDirectory: string;
      soundsDirectory: string | null;
    };
  };
  ReactNativeWebView?: {
    postMessage(data: string): void;
  };
  __stepSolverReceiveBridgeMessage?: (rawJson: string) => void;
}

function mapCommandName(name: EditorCommandName): string {
  switch (name) {
    case "moveLeft":
      return "moveToPreviousChar";
    case "moveRight":
      return "moveToNextChar";
    case "deleteBackward":
      return "deleteBackward";
    case "nextPlaceholder":
      return "moveToNextPlaceholder";
    case "prevPlaceholder":
      return "moveToPreviousPlaceholder";
    case "undo":
      return "undo";
    case "redo":
      return "redo";
    case "clear":
    case "newRow":
    case "openGraph":
      return name;
  }
}

export function bootstrapMobileEditorWebView(): void {
  const win = window as MathLiveWindow;
  const vendor = win.StepSolverVendor;
  const container = document.getElementById("editor-rows");
  if (!vendor || !container) {
    return;
  }
  container.setAttribute("dir", "ltr");

  vendor.MathfieldElement.fontsDirectory = "./fonts/";
  vendor.MathfieldElement.soundsDirectory = null;
  const computeEngine = new vendor.ComputeEngine();

  const postToRN = (message: BridgeInboundMessage): void => {
    win.ReactNativeWebView?.postMessage(JSON.stringify(message));
  };

  const fields: MathLiveFieldElement[] = [];

  const host = new MultiRowEditorHost({
    mathliveVersion: "0.110.0",
    parser: {
      parse(latex: string): MathJsonNode | null {
        const parsed = computeEngine.parse(latex, { form: "raw" });
        return parsed.json;
      },
    },
    postMessage: postToRN,
    createRowAdapter(initialLatex: string, index: number): RowAdapter {
      const rowWrap = document.createElement("div");
      rowWrap.className = "editor-row";

      const field = document.createElement("math-field") as MathLiveFieldElement;
      field.className = "math-row-field";
      field.mathVirtualKeyboardPolicy = "manual";
      field.smartFence = true;
      field.setAttribute("math-virtual-keyboard-policy", "manual");
      field.setAttribute("inputmode", "none");
      field.setAttribute("virtual-keyboard-mode", "off");
      field.value = initialLatex;

      field.addEventListener("focus", () => {
        (win as { mathVirtualKeyboard?: { hide(): void } }).mathVirtualKeyboard?.hide();
        const rowIndex = fields.indexOf(field);
        host.notifyRowFocus(rowIndex >= 0 ? rowIndex : index, true);
      });

      field.addEventListener("input", () => {
        const rowIndex = fields.indexOf(field);
        host.notifyUserEdited(rowIndex >= 0 ? rowIndex : index);
      });

      rowWrap.append(field);
      container.append(rowWrap);
      fields.push(field);

      return {
        getLatex: () => field.value,
        setLatex: (latex: string) => {
          field.value = latex;
        },
        insertLatex: (latex: string) => {
          field.insert(latex, {
            format: "latex",
            mode: "math",
            selectionMode: "placeholder",
            insertionMode: "replaceSelection",
            scrollIntoView: false,
          });
        },
        executeCommand: (name: EditorCommandName) => {
          if (name === "clear") {
            field.value = "";
            return;
          }
          field.executeCommand(mapCommandName(name));
        },
        focus: () => {
          field.focus({ preventScroll: true });
          (win as { mathVirtualKeyboard?: { hide(): void } }).mathVirtualKeyboard?.hide();
        },
      };
    },
    onRemoveRowAdapter(index: number): void {
      const removed = fields.splice(index, 1)[0];
      removed?.parentElement?.remove();
    },
  });

  win.__stepSolverReceiveBridgeMessage = (rawJson: string): void => {
    host.handleInboundRaw(rawJson);
  };

  win.addEventListener("message", (event: MessageEvent) => {
    if (typeof event.data === "string") {
      host.handleInboundRaw(event.data);
    }
  });

  host.emitReady();
}

if (typeof window !== "undefined" && typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapMobileEditorWebView);
  } else {
    bootstrapMobileEditorWebView();
  }
}
