import type { EditorCommandName, KeyAction } from "../keypad/types";
import type { MathJsonNode } from "../types/generated/contracts";
import {
  analyzeEditorRow,
  DEFAULT_EXPRESSION_MAX_CHARS,
  mapCommandNameToMathLive,
  sanitizeLatexInput,
  type EditorContentSnapshot,
  type MathJsonParser,
} from "./rowAnalysis";

export interface WebRowAdapter {
  getLatex(): string;
  setLatex(latex: string): void;
  insertLatex(latex: string): void;
  executeMathLiveCommand(command: string): void;
  focus(): void;
  getElement?(): HTMLElement | null;
  destroy?(): void;
}

export interface MultiRowWebEditorOptions {
  readonly parser: MathJsonParser;
  readonly createRowAdapter: (initialLatex: string, index: number, callbacks: {
    readonly onFocus: () => void;
    readonly onInput: () => void;
    readonly onRemove: () => void;
  }) => WebRowAdapter;
  readonly onContentChange?: (snapshot: EditorContentSnapshot) => void;
  readonly onActiveRowChange?: (index: number, element: HTMLElement | null) => void;
  readonly onLimitReached?: (message: string) => void;
  readonly onRowRemoved?: (index: number) => void;
  readonly debounceMs?: number;
  readonly maxRows?: number;
  readonly expressionMaxChars?: number;
}

export interface SolveSubmissionPayload {
  readonly latex: string;
  readonly math_json: MathJsonNode | null;
}

const DEFAULT_DEBOUNCE_MS = 75;
const DEFAULT_MAX_ROWS = 8;

interface RowRecord {
  adapter: WebRowAdapter;
}

export class MultiRowWebEditor {
  private readonly parser: MathJsonParser;
  private readonly createRowAdapter: MultiRowWebEditorOptions["createRowAdapter"];
  private readonly onContentChange: ((snapshot: EditorContentSnapshot) => void) | undefined;
  private readonly onActiveRowChange:
    | ((index: number, element: HTMLElement | null) => void)
    | undefined;
  private readonly onLimitReached: ((message: string) => void) | undefined;
  private readonly onRowRemoved: ((index: number) => void) | undefined;
  private readonly debounceMs: number;

  private maxRows: number;
  private expressionMaxChars: number;
  private readonly rows: RowRecord[] = [];
  private activeRow = 0;
  private debounceTimer: ReturnType<typeof setTimeout> | null = null;
  private latestSnapshot: EditorContentSnapshot = {
    rows: [],
    activeRow: 0,
  };

  public constructor(options: MultiRowWebEditorOptions) {
    this.parser = options.parser;
    this.createRowAdapter = options.createRowAdapter;
    this.onContentChange = options.onContentChange;
    this.onActiveRowChange = options.onActiveRowChange;
    this.onLimitReached = options.onLimitReached;
    this.onRowRemoved = options.onRowRemoved;
    this.debounceMs = options.debounceMs ?? DEFAULT_DEBOUNCE_MS;
    this.maxRows = options.maxRows ?? DEFAULT_MAX_ROWS;
    this.expressionMaxChars = options.expressionMaxChars ?? DEFAULT_EXPRESSION_MAX_CHARS;

    this.rows.push({
      adapter: this.spawnAdapter("", 0),
    });
  }

  public configure(limits: { readonly maxRows?: number; readonly expressionMaxChars?: number }): void {
    if (limits.maxRows !== undefined && limits.maxRows >= 1) {
      this.maxRows = limits.maxRows;
    }
    if (limits.expressionMaxChars !== undefined && limits.expressionMaxChars >= 64) {
      this.expressionMaxChars = limits.expressionMaxChars;
    }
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

  public getActiveElement(): HTMLElement | null {
    return this.rows[this.activeRow]?.adapter.getElement?.() ?? null;
  }

  public getRowLatex(index: number): string {
    return this.rows[index]?.adapter.getLatex() ?? "";
  }

  public hasAnyNonEmptyRow(): boolean {
    return this.rows.some((row) => row.adapter.getLatex().trim().length > 0);
  }

  public computeContentSnapshot(): EditorContentSnapshot {
    const snapshot: EditorContentSnapshot = {
      rows: this.rows.map((row, idx) =>
        analyzeEditorRow(idx, row.adapter.getLatex(), this.parser),
      ),
      activeRow: this.activeRow,
    };
    this.latestSnapshot = snapshot;
    return snapshot;
  }

  public getLatestSnapshot(): EditorContentSnapshot {
    return this.latestSnapshot;
  }

  public flushContentNow(): EditorContentSnapshot {
    this.clearDebounceTimer();
    const snapshot = this.computeContentSnapshot();
    this.onContentChange?.(snapshot);
    return snapshot;
  }

  public focusRow(index: number): boolean {
    if (index < 0 || index >= this.rows.length) {
      return false;
    }
    this.activeRow = index;
    const record = this.rows[index];
    if (!record) {
      return false;
    }
    record.adapter.focus();
    this.onActiveRowChange?.(index, record.adapter.getElement?.() ?? null);
    return true;
  }

  public addRow(initialLatex = ""): boolean {
    if (this.rows.length >= this.maxRows) {
      this.onLimitReached?.(`Row limit reached (${String(this.maxRows)} max rows)`);
      return false;
    }
    const nextIndex = this.rows.length;
    const safeLatex = sanitizeLatexInput(initialLatex, this.expressionMaxChars);
    const adapter = this.spawnAdapter(safeLatex, nextIndex);
    this.rows.push({ adapter });
    this.activeRow = nextIndex;
    adapter.focus();
    this.onActiveRowChange?.(nextIndex, adapter.getElement?.() ?? null);
    this.scheduleContentEmit();
    return true;
  }

  public removeRow(index: number): boolean {
    if (index < 0 || index >= this.rows.length) {
      return false;
    }
    if (this.rows.length === 1) {
      this.rows[0]?.adapter.setLatex("");
      this.activeRow = 0;
      this.scheduleContentEmit();
      return true;
    }
    if (index === 0) {
      // Shift second row into row 0 so the primary #expression-field remains row 0.
      const second = this.rows[1];
      this.rows[0]?.adapter.setLatex(second?.adapter.getLatex() ?? "");
      this.rows.splice(1, 1);
      second?.adapter.destroy?.();
      this.onRowRemoved?.(1);
      this.activeRow = 0;
      this.rows[0]?.adapter.focus();
      this.onActiveRowChange?.(0, this.rows[0]?.adapter.getElement?.() ?? null);
      this.scheduleContentEmit();
      return true;
    }
    const [removed] = this.rows.splice(index, 1);
    removed?.adapter.destroy?.();
    this.onRowRemoved?.(index);
    this.activeRow = Math.max(0, Math.min(this.activeRow, this.rows.length - 1));
    const focused = this.rows[this.activeRow];
    focused?.adapter.focus();
    this.onActiveRowChange?.(this.activeRow, focused?.adapter.getElement?.() ?? null);
    this.scheduleContentEmit();
    return true;
  }

  public deleteEmptyActiveSecondaryRow(): boolean {
    const active = this.rows[this.activeRow];
    if (!active || this.rows.length <= 1 || this.activeRow === 0) {
      return false;
    }
    if (active.adapter.getLatex().trim() !== "") {
      return false;
    }
    return this.removeRow(this.activeRow);
  }

  public setSingleExpression(latex: string): void {
    while (this.rows.length > 1) {
      const idx = this.rows.length - 1;
      const removed = this.rows.pop();
      removed?.adapter.destroy?.();
      this.onRowRemoved?.(idx);
    }
    this.activeRow = 0;
    const sanitized = sanitizeLatexInput(latex, this.expressionMaxChars);
    this.rows[0]?.adapter.setLatex(sanitized);
    this.onActiveRowChange?.(0, this.rows[0]?.adapter.getElement?.() ?? null);
    this.flushContentNow();
  }

  public insertTemplate(latex: string): void {
    const current = this.rows[this.activeRow];
    if (!current) {
      return;
    }
    const sanitized = sanitizeLatexInput(latex, this.expressionMaxChars);
    current.adapter.insertLatex(sanitized);
    this.scheduleContentEmit();
  }

  public executeCommand(name: EditorCommandName): boolean {
    const current = this.rows[this.activeRow];
    if (!current) {
      return false;
    }
    if (name === "newRow") {
      return this.addRow();
    }
    if (name === "clear") {
      current.adapter.setLatex("");
      this.scheduleContentEmit();
      return true;
    }
    if (name === "deleteBackward" && this.deleteEmptyActiveSecondaryRow()) {
      return true;
    }
    current.adapter.executeMathLiveCommand(mapCommandNameToMathLive(name));
    this.scheduleContentEmit();
    return true;
  }

  public dispatchKeypadAction(action: KeyAction): void {
    switch (action.kind) {
      case "insertTemplate":
        this.insertTemplate(action.latex);
        return;
      case "command":
        this.executeCommand(action.name);
        return;
      case "composite":
        for (const step of action.steps) {
          this.dispatchKeypadAction(step);
        }
        return;
      case "navigatePage":
        return;
    }
  }

  public buildSubmissionPayload(): SolveSubmissionPayload {
    const nonEmpty = this.rows
      .map((row) => row.adapter.getLatex().trim())
      .filter((latex) => latex.length > 0);
    if (nonEmpty.length === 0) {
      return { latex: "", math_json: null };
    }
    if (nonEmpty.length === 1) {
      const single = nonEmpty[0] ?? "";
      return {
        latex: single,
        math_json: this.parser.parse(single),
      };
    }
    const combinedLatex = `\\begin{cases}${nonEmpty.join("\\\\")}\\end{cases}`;
    const parsedRows: MathJsonNode[] = [];
    for (const item of nonEmpty) {
      const node = this.parser.parse(item);
      if (node !== null) {
        parsedRows.push(node);
      }
    }
    return {
      latex: combinedLatex,
      math_json: ["List", ...parsedRows],
    };
  }

  public notifyInput(rowIndex: number): void {
    if (rowIndex >= 0 && rowIndex < this.rows.length) {
      this.activeRow = rowIndex;
    }
    this.scheduleContentEmit();
  }

  public destroy(): void {
    this.clearDebounceTimer();
  }

  private spawnAdapter(initialLatex: string, index: number): WebRowAdapter {
    let adapterRef: WebRowAdapter | null = null;
    const findIndex = (): number => {
      if (!adapterRef) {
        return index;
      }
      const idx = this.rows.findIndex((r) => r.adapter === adapterRef);
      return idx >= 0 ? idx : index;
    };

    adapterRef = this.createRowAdapter(initialLatex, index, {
      onFocus: () => {
        const idx = findIndex();
        this.activeRow = idx;
        this.onActiveRowChange?.(idx, adapterRef?.getElement?.() ?? null);
      },
      onInput: () => {
        this.notifyInput(findIndex());
      },
      onRemove: () => {
        const idx = findIndex();
        if (idx > 0) {
          this.removeRow(idx);
        }
      },
    });
    return adapterRef;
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
}

export interface MathLiveDomElement extends HTMLElement {
  value: string;
  smartFence?: boolean;
  mathVirtualKeyboardPolicy?: string;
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

export interface DomMultiRowMountOptions {
  readonly rowsContainer: HTMLElement;
  readonly primaryField: MathLiveDomElement;
  readonly parser: MathJsonParser;
  readonly addRowButton?: HTMLButtonElement | null;
  readonly statusElement?: HTMLElement | null;
  readonly onActiveRowChange?: (index: number, element: HTMLElement | null) => void;
  readonly onContentChange?: (snapshot: EditorContentSnapshot) => void;
  readonly maxRows?: number;
  readonly expressionMaxChars?: number;
  readonly hideVirtualKeyboard?: () => void;
}

export function createDomMultiRowEditor(options: DomMultiRowMountOptions): MultiRowWebEditor {
  const doc = options.rowsContainer.ownerDocument;
  const rowWrappers = new Map<number, HTMLElement>();

  const syncRowLabels = (): void => {
    const children = Array.from(options.rowsContainer.children);
    children.forEach((child, idx) => {
      child.setAttribute("data-row-index", String(idx));
      child.classList.toggle("is-active", idx === editor.getActiveRow());
      const removeBtn = child.querySelector(".editor-row-remove");
      if (removeBtn) {
        removeBtn.setAttribute("aria-label", `Remove equation row ${String(idx + 1)}`);
      }
    });
    if (options.addRowButton) {
      const atMax = editor.getRowCount() >= editor.getMaxRows();
      options.addRowButton.disabled = atMax;
      options.addRowButton.setAttribute("aria-disabled", String(atMax));
    }
  };

  const setStatus = (msg: string): void => {
    if (options.statusElement) {
      options.statusElement.textContent = msg;
    }
  };

  const editor = new MultiRowWebEditor({
    parser: options.parser,
    ...(options.maxRows !== undefined ? { maxRows: options.maxRows } : {}),
    ...(options.expressionMaxChars !== undefined
      ? { expressionMaxChars: options.expressionMaxChars }
      : {}),
    onContentChange: (snapshot) => {
      options.onContentChange?.(snapshot);
    },
    onActiveRowChange: (index, element) => {
      syncRowLabels();
      options.onActiveRowChange?.(index, element);
    },
    onLimitReached: (message) => {
      setStatus(message);
    },
    onRowRemoved: () => {
      setStatus("");
      syncRowLabels();
    },
    createRowAdapter: (initialLatex, index, callbacks): WebRowAdapter => {
      if (index === 0) {
        const primary = options.primaryField;
        const wrap = primary.closest(".editor-row") ?? options.rowsContainer;
        rowWrappers.set(0, wrap as HTMLElement);
        primary.addEventListener("focus", () => {
          options.hideVirtualKeyboard?.();
          callbacks.onFocus();
        });
        primary.addEventListener("input", () => {
          setStatus("");
          callbacks.onInput();
        });
        return {
          getLatex: () => primary.value,
          setLatex: (latex) => {
            primary.value = latex;
          },
          insertLatex: (latex) => {
            primary.insert(latex, {
              format: "latex",
              mode: "math",
              selectionMode: "placeholder",
              insertionMode: "replaceSelection",
              scrollIntoView: false,
            });
          },
          executeMathLiveCommand: (command) => {
            primary.executeCommand(command);
          },
          focus: () => {
            primary.focus({ preventScroll: true });
          },
          getElement: () => primary,
        };
      }

      const rowEl = doc.createElement("div");
      rowEl.className = "editor-row";
      rowEl.setAttribute("data-row-index", String(index));

      const field = doc.createElement("math-field") as MathLiveDomElement;
      field.className = "primary-math-field secondary-math-field";
      field.mathVirtualKeyboardPolicy = "manual";
      field.smartFence = true;
      field.setAttribute("math-virtual-keyboard-policy", "manual");
      field.setAttribute("smart-fence", "");
      field.setAttribute("aria-label", `Equation row ${String(index + 1)}`);
      field.value = initialLatex;

      field.addEventListener("focus", () => {
        options.hideVirtualKeyboard?.();
        callbacks.onFocus();
      });
      field.addEventListener("input", () => {
        setStatus("");
        callbacks.onInput();
      });
      field.addEventListener("beforeinput", (ev) => {
        if (
          ev.inputType === "deleteContentBackward" &&
          field.value.trim() === ""
        ) {
          ev.preventDefault();
          callbacks.onRemove();
        } else if (
          ev.inputType === "insertLineBreak" ||
          ev.inputType === "insertParagraph"
        ) {
          ev.preventDefault();
          editor.addRow();
        }
      });

      const removeBtn = doc.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "editor-row-remove";
      removeBtn.setAttribute("aria-label", `Remove equation row ${String(index + 1)}`);
      removeBtn.textContent = "×";
      removeBtn.addEventListener("click", () => {
        callbacks.onRemove();
      });

      rowEl.append(field, removeBtn);
      options.rowsContainer.append(rowEl);
      rowWrappers.set(index, rowEl);

      return {
        getLatex: () => field.value,
        setLatex: (latex) => {
          field.value = latex;
        },
        insertLatex: (latex) => {
          field.insert(latex, {
            format: "latex",
            mode: "math",
            selectionMode: "placeholder",
            insertionMode: "replaceSelection",
            scrollIntoView: false,
          });
        },
        executeMathLiveCommand: (command) => {
          field.executeCommand(command);
        },
        focus: () => {
          field.focus({ preventScroll: true });
        },
        getElement: () => field,
        destroy: () => {
          rowEl.remove();
        },
      };
    },
  });

  if (options.addRowButton) {
    options.addRowButton.addEventListener("click", () => {
      setStatus("");
      editor.addRow();
      syncRowLabels();
    });
  }

  syncRowLabels();
  return editor;
}
