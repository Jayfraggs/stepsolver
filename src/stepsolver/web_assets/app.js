"use strict";

import { createSolverClient } from "./runtime.mjs";
import { chooseRandomProblem } from "./random-problems.mjs";
import {
  CrashReporter,
  OfflineSolveQueue,
  PERFORMANCE_BUDGETS,
  PerfMonitor,
  PreviewController,
  StepsViewController,
  adaptRowsToMathJson,
  buildHistoryEntryFromSolve,
  checkSoftLimits,
  createCapabilitiesStore,
  createDomMultiRowEditor,
  createWebHistoryStore,
  formatCompletenessNotice,
  formatLocalizedNumberDisplay,
  formatStepsAsLatex,
  formatStepsAsText,
  getLocaleCopy,
  getMathFieldSpokenText,
  latexToSpokenText,
  loadA11yPreferences,
  mountWebKeypad,
  normalizeHandedness,
  normalizeLocale,
  normalizePreviewResponse,
  resolveRuleCopy,
  saveA11yPreferences,
  withRetryBackoff,
} from "./keypad.mjs";
import { ComputeEngine, MathfieldElement } from "./vendor.mjs";

MathfieldElement.fontsDirectory = new URL("./fonts/", import.meta.url).href;
MathfieldElement.soundsDirectory = null;

const computeEngine = new ComputeEngine();
const solverClient = createSolverClient();
const form = document.querySelector("#solve-form");
const mathKeypad = document.querySelector("#math-keypad");
const keypadToggle = document.querySelector("#keypad-toggle");
const editorRowsContainer = document.querySelector("#editor-rows");
const addRowButton = document.querySelector("#add-row-button");
const editorRowStatus = document.querySelector("#editor-row-status");
const livePreviewCard = document.querySelector("#live-preview-card");
const livePreviewStatus = document.querySelector("#live-preview-status");
const livePreviewBadges = document.querySelector("#live-preview-badges");
const livePreviewMath = document.querySelector("#live-preview-math");
const livePreviewAltToggle = document.querySelector("#live-preview-alt-toggle");
const livePreviewMessage = document.querySelector("#live-preview-message");
const livePreviewRetry = document.querySelector("#live-preview-retry");
const expressionField = document.querySelector("#expression-field");
const mobileKeyboardProxy = document.querySelector("#mobile-keyboard-proxy");
const mathKeyboardButton = document.querySelector("#math-keyboard-button");
const randomProblemButton = document.querySelector("#random-problem");
const solveButton = document.querySelector("#solve-button");
const solverProgress = document.querySelector("#solver-progress");
const solverProgressHeading = document.querySelector("#solver-progress-heading");
const solverProgressCount = document.querySelector("#solver-progress-count");
const runtimeStatusText = document.querySelector("#runtime-status-text");
const runtimeProgress = document.querySelector("#runtime-progress");
const runtimeSteps = document.querySelector("#runtime-steps");
const resultSection = document.querySelector("#result-section");
const statusText = document.querySelector("#status-text");
const answerBlock = document.querySelector("#answer-block");
const workingBlock = document.querySelector("#working-block");
const resultLatex = document.querySelector("#result-latex");
const stepsContainer = document.querySelector("#steps");
const stepsModeToggle = document.querySelector("#steps-mode-toggle");
const stepsNextButton = document.querySelector("#steps-next-button");
const stepsCompletenessNotice = document.querySelector("#steps-completeness-notice");
const copyStepsTextButton = document.querySelector("#copy-steps-text");
const copyStepsLatexButton = document.querySelector("#copy-steps-latex");
const historySearchInput = document.querySelector("#history-search");
const historyList = document.querySelector("#history-list");
const historyEmpty = document.querySelector("#history-empty");
const asciiPanel = document.querySelector("#ascii-panel");
const asciiOutput = document.querySelector("#ascii-output");
const errorBox = document.querySelector("#error-box");
const themeToggle = document.querySelector("#theme-toggle");
const localeSelect = document.querySelector("#locale-select");
const handednessSelect = document.querySelector("#handedness-select");
const reducedMotionToggle = document.querySelector("#reduced-motion-toggle");
const hapticsToggle = document.querySelector("#haptics-toggle");
const graphToggle = document.querySelector("#graph-toggle");
const graphPanel = document.querySelector("#graph-panel");
const graphCloseButton = document.querySelector("#graph-close");
const graphViewerRoot = document.querySelector("#graph-viewer-root");
const themePreference = window.matchMedia("(prefers-color-scheme: dark)");
const motionPreference = window.matchMedia?.("(prefers-reduced-motion: reduce)");
const themeStorageKey = "stepsolver-theme";
let a11yPrefs = loadA11yPreferences();
if (motionPreference?.matches && !a11yPrefs.reducedMotion) {
  a11yPrefs = { ...a11yPrefs, reducedMotion: true };
}
let latestRuntimeStatus;
let solveInProgress = false;

function renderRuntimeStatus(status) {
  latestRuntimeStatus = status;
  if (!solveInProgress || status.state !== "loading") return;
  solverProgress.classList.remove("hidden");
  solverProgressHeading.textContent = "Preparing the Python solver";
  solverProgressCount.textContent = `Step ${status.stage} of ${status.total}`;
  runtimeStatusText.textContent = status.message;
  runtimeProgress.hidden = false;
  runtimeProgress.max = status.total;
  runtimeProgress.value = status.stage;
  runtimeProgress.setAttribute("aria-valuetext", `${status.message}, step ${status.stage} of ${status.total}`);
  runtimeSteps.hidden = false;
  runtimeSteps.replaceChildren();
  for (const [index, label] of status.steps.entries()) {
    const item = document.createElement("li");
    item.textContent = label;
    if (index + 1 < status.stage) item.className = "is-complete";
    else if (index + 1 === status.stage) {
      item.className = "is-current";
      item.setAttribute("aria-current", "step");
    }
    runtimeSteps.append(item);
  }
}

function renderSolveActivity(message) {
  solverProgress.classList.remove("hidden");
  solverProgressHeading.textContent = "Solving your problem";
  solverProgressCount.textContent = "";
  runtimeStatusText.textContent = message;
  runtimeProgress.hidden = true;
  runtimeSteps.hidden = true;
}

function hideSolverProgress() {
  solverProgress.classList.add("hidden");
}

solverClient.subscribeRuntimeStatus(renderRuntimeStatus);
void solverClient.warmup().catch(() => {});

function storedTheme() {
  try {
    const theme = window.localStorage.getItem(themeStorageKey);
    return theme === "light" || theme === "dark" ? theme : null;
  } catch (_) {
    return null;
  }
}

function effectiveTheme() {
  return document.documentElement.dataset.theme ?? (themePreference.matches ? "dark" : "light");
}

function updateThemeToggle() {
  const dark = effectiveTheme() === "dark";
  const label = dark ? "Switch to light theme" : "Switch to dark theme";
  themeToggle.setAttribute("aria-pressed", String(dark));
  themeToggle.setAttribute("aria-label", label);
  themeToggle.title = label;
}

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  try {
    window.localStorage.setItem(themeStorageKey, theme);
  } catch (_) {
    // The selected theme still applies for the current page.
  }
  updateThemeToggle();
}

themeToggle.addEventListener("click", () => {
  setTheme(effectiveTheme() === "dark" ? "light" : "dark");
});

themePreference.addEventListener("change", () => {
  if (storedTheme() === null) updateThemeToggle();
});

window.addEventListener("storage", (event) => {
  if (event.key !== themeStorageKey) return;
  if (event.newValue === "light" || event.newValue === "dark") {
    document.documentElement.dataset.theme = event.newValue;
  } else {
    delete document.documentElement.dataset.theme;
  }
  updateThemeToggle();
});

updateThemeToggle();

function hideMathVirtualKeyboard() {
  window.mathVirtualKeyboard?.hide();
  mathKeyboardButton.setAttribute("aria-pressed", "false");
}

const mobileKeyboardQuery = window.matchMedia("(hover: none) and (pointer: coarse)");
const nativeMathTemplates = new Map([
  ["^", "^{#0}"],
  ["_", "_{#0}"]
]);
const mobileKeyboardSentinel = "\u2060";
let composingNativeText = false;
let lastNativeEnterAt = 0;

function usesMobileKeyboard() {
  return mobileKeyboardQuery.matches;
}

function isSpecializedKeypadOpen() {
  return typeof keypadController !== "undefined" && keypadController.isVisible();
}

function syncMobileKeyboardSuppression() {
  const open = isSpecializedKeypadOpen();
  document.documentElement.dataset.keypadOpen = String(open);
  expressionField.setAttribute("inputmode", "none");
  if (open) {
    mobileKeyboardProxy.inputMode = "none";
    mobileKeyboardProxy.setAttribute("aria-hidden", "true");
    mobileKeyboardProxy.tabIndex = -1;
    if (document.activeElement === mobileKeyboardProxy) {
      mobileKeyboardProxy.blur();
    }
    hideMathVirtualKeyboard();
  } else {
    mobileKeyboardProxy.inputMode = "text";
    mobileKeyboardProxy.removeAttribute("aria-hidden");
    mobileKeyboardProxy.tabIndex = 0;
  }
}

function focusMobileKeyboard() {
  if (!usesMobileKeyboard()) return;
  hideMathVirtualKeyboard();
  if (isSpecializedKeypadOpen()) {
    mobileKeyboardProxy.blur();
    showNativeCaret(true);
    return;
  }
  mobileKeyboardProxy.focus({ preventScroll: true });
  resetMobileKeyboardProxy();
}

function insertNativeCharacter(character) {
  const template = nativeMathTemplates.get(character);
  expressionField.insert(template ?? character, {
    insertionMode: "replaceSelection",
    selectionMode: template ? "placeholder" : "after"
  });
}

function insertNativeText(text) {
  if (!text) return;
  for (const character of text) insertNativeCharacter(character);
  showNativeCaret(true);
}

function mobileProxyText() {
  return mobileKeyboardProxy.value.startsWith(mobileKeyboardSentinel)
    ? mobileKeyboardProxy.value.slice(mobileKeyboardSentinel.length)
    : mobileKeyboardProxy.value;
}

function resetMobileKeyboardProxy() {
  mobileKeyboardProxy.value = mobileKeyboardSentinel;
  mobileKeyboardProxy.setSelectionRange(
    mobileKeyboardSentinel.length,
    mobileKeyboardSentinel.length
  );
}

function addSystemRow() {
  const added = expressionField.executeCommand("addRowAfter");
  if (added) showNativeCaret(true);
  return added;
}

function currentMathCellIsEmpty() {
  // MathLive 0.110 has no public current-cell API. Keep this adapter isolated.
  const model = expressionField._mathfield?.model;
  let atom = model?.at(model.position);
  while (atom && !Array.isArray(atom.parentBranch)) atom = atom.parent;
  if (!atom || !Array.isArray(atom.parentBranch)) return false;
  const [row, column] = atom.parentBranch;
  const cell = atom.parent?.getCell?.(row, column);
  return (
    Array.isArray(cell) &&
    cell.every((cellAtom) => cellAtom.type === "first" || cellAtom.type === "placeholder")
  );
}

function removeEmptySystemRow() {
  return currentMathCellIsEmpty() && expressionField.executeCommand("removeRow");
}

function handleNativeEnter() {
  const now = window.performance.now();
  if (now - lastNativeEnterAt < 250) return;
  lastNativeEnterAt = now;
  const addedRow = addSystemRow();
  resetMobileKeyboardProxy();
  if (!addedRow) form.requestSubmit();
}

function showNativeCaret(show) {
  const mathfieldContent = expressionField.shadowRoot?.querySelector('[part="content"]');
  mathfieldContent?.classList.toggle("ML__focused", show);
  if (!show) return;
  window.requestAnimationFrame(() => {
    const renderedContent = expressionField.shadowRoot?.querySelector('[part="content"]');
    renderedContent?.classList.add("ML__focused");
  });
}

expressionField.addEventListener("pointerup", focusMobileKeyboard);
expressionField.addEventListener("beforeinput", (event) => {
  if (usesMobileKeyboard()) return;
  if (event.inputType === "insertLineBreak" || event.inputType === "insertParagraph") {
    if (addSystemRow()) event.preventDefault();
    return;
  }
  if (
    (event.inputType === "deleteContentBackward" ||
      event.inputType === "deleteContentForward") &&
    removeEmptySystemRow()
  ) {
    event.preventDefault();
  }
});
mobileKeyboardProxy.addEventListener("pointerdown", (event) => {
  const offset = expressionField.getOffsetFromPoint(event.clientX, event.clientY, { bias: 0 });
  expressionField.position = offset >= 0 ? offset : expressionField.lastOffset;
  showNativeCaret(true);
});
mobileKeyboardProxy.addEventListener("focus", () => {
  if (isSpecializedKeypadOpen()) {
    mobileKeyboardProxy.blur();
    hideMathVirtualKeyboard();
    showNativeCaret(true);
    return;
  }
  expressionField.classList.add("is-mobile-editing");
  resetMobileKeyboardProxy();
  showNativeCaret(true);
  hideMathVirtualKeyboard();
});
mobileKeyboardProxy.addEventListener("blur", () => {
  expressionField.classList.remove("is-mobile-editing");
  showNativeCaret(false);
  resetMobileKeyboardProxy();
});
mobileKeyboardProxy.addEventListener("compositionstart", () => {
  composingNativeText = true;
});
mobileKeyboardProxy.addEventListener("compositionend", (event) => {
  composingNativeText = false;
  insertNativeText(event.data || mobileProxyText());
  resetMobileKeyboardProxy();
});
mobileKeyboardProxy.addEventListener("beforeinput", (event) => {
  if (event.inputType === "insertCompositionText" || composingNativeText) return;
  if (event.inputType === "insertLineBreak" || event.inputType === "insertParagraph") {
    event.preventDefault();
    handleNativeEnter();
    return;
  }
  if (event.inputType === "deleteContentBackward") {
    event.preventDefault();
    if (!removeEmptySystemRow()) expressionField.executeCommand("deleteBackward");
    resetMobileKeyboardProxy();
    showNativeCaret(true);
    return;
  }
  if (event.inputType === "deleteContentForward") {
    event.preventDefault();
    if (!removeEmptySystemRow()) expressionField.executeCommand("deleteForward");
    resetMobileKeyboardProxy();
    showNativeCaret(true);
    return;
  }
  if (event.inputType === "historyUndo" || event.inputType === "historyRedo") {
    event.preventDefault();
    expressionField.executeCommand(event.inputType === "historyUndo" ? "undo" : "redo");
    resetMobileKeyboardProxy();
    showNativeCaret(true);
    return;
  }
  if (event.inputType.startsWith("insert") && event.data) {
    event.preventDefault();
    insertNativeText(event.data);
    resetMobileKeyboardProxy();
  }
});
mobileKeyboardProxy.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.isComposing) return;
  event.preventDefault();
  handleNativeEnter();
});
mobileKeyboardProxy.addEventListener("input", () => {
  if (composingNativeText) return;
  const text = mobileProxyText();
  if (!mobileKeyboardProxy.value) expressionField.executeCommand("deleteBackward");
  else insertNativeText(text);
  resetMobileKeyboardProxy();
  showNativeCaret(true);
});
mobileKeyboardProxy.addEventListener("paste", (event) => {
  const text = event.clipboardData?.getData("text/plain");
  if (!text) return;
  event.preventDefault();
  insertNativeText(text);
  resetMobileKeyboardProxy();
});

mathKeyboardButton.addEventListener("click", () => {
  mobileKeyboardProxy.blur();
  expressionField.focus({ preventScroll: true });
  window.mathVirtualKeyboard?.show();
  mathKeyboardButton.setAttribute("aria-pressed", "true");
});

function createReadonlyMath(latex, className) {
  const field = document.createElement("math-field");
  field.className = className;
  field.readOnly = true;
  field.value = latex;
  return field;
}

function createInlineMath(latex, className) {
  const math = document.createElement("math-span");
  math.className = className;
  math.textContent = latex;
  return math;
}

function enableTouchMathScrolling(viewport) {
  let gesture = null;
  const finishGesture = (event) => {
    if (gesture?.pointerId !== event.pointerId) return;
    if (viewport.hasPointerCapture(event.pointerId)) {
      viewport.releasePointerCapture(event.pointerId);
    }
    gesture = null;
  };
  viewport.addEventListener("pointerdown", (event) => {
    if (event.pointerType !== "touch") return;
    gesture = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      startScrollLeft: viewport.scrollLeft,
      horizontal: null
    };
  });
  viewport.addEventListener("pointermove", (event) => {
    if (gesture?.pointerId !== event.pointerId) return;
    const deltaX = event.clientX - gesture.startX;
    const deltaY = event.clientY - gesture.startY;
    if (gesture.horizontal === null) {
      if (Math.max(Math.abs(deltaX), Math.abs(deltaY)) < 6) return;
      gesture.horizontal = Math.abs(deltaX) > Math.abs(deltaY);
      if (!gesture.horizontal) {
        gesture = null;
        return;
      }
      viewport.setPointerCapture(event.pointerId);
    }
    viewport.scrollLeft = gesture.startScrollLeft - deltaX;
  });
  viewport.addEventListener("pointerup", finishGesture);
  viewport.addEventListener("pointercancel", finishGesture);
  viewport.addEventListener("lostpointercapture", finishGesture);
}

function createMathViewport(field, className) {
  const viewport = document.createElement("div");
  viewport.className = `math-viewport ${className}`;
  viewport.tabIndex = 0;
  viewport.append(field);
  enableTouchMathScrolling(viewport);
  return viewport;
}

enableTouchMathScrolling(document.querySelector(".result-viewport"));

function createNotes(step) {
  const notes = document.createElement("div");
  notes.className = "step-notes";
  const derivativeNotes = new Map(
    step.notes
      .filter((note) => note.label.endsWith(" factor derivative"))
      .map((note) => [note.label, note])
  );
  if (step.rule === "Apply the product rule" && derivativeNotes.size === 2) {
    const table = document.createElement("table");
    table.className = "derivative-table";
    const caption = document.createElement("caption");
    caption.textContent = "Differentiate each factor once";
    const header = document.createElement("tr");
    for (const label of ["Factor", "Derivative"]) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = label;
      header.append(cell);
    }
    const head = document.createElement("thead");
    head.append(header);
    const body = document.createElement("tbody");
    for (const [label, note] of derivativeNotes) {
      const row = document.createElement("tr");
      const name = document.createElement("th");
      name.scope = "row";
      name.textContent = label.startsWith("First") ? "First" : "Second";
      const derivative = document.createElement("td");
      derivative.append(
        createMathViewport(
          createReadonlyMath(note.expression_latex, "step-note-math"),
          "step-note-viewport"
        )
      );
      row.append(name, derivative);
      body.append(row);
    }
    table.append(caption, head, body);
    notes.append(table);
  }
  for (const note of step.notes) {
    if (derivativeNotes.has(note.label)) continue;
    const noteBlock = document.createElement("div");
    noteBlock.className = "step-note";
    if (note.label === "General power rule") noteBlock.classList.add("is-wide");
    const noteLabel = document.createElement("div");
    noteLabel.className = "step-note-label";
    noteLabel.textContent = note.label;
    const noteMath = createReadonlyMath(note.expression_latex, "step-note-math");
    noteBlock.append(noteLabel, createMathViewport(noteMath, "step-note-viewport"));
    notes.append(noteBlock);
  }
  return notes;
}

function createConstraints(step) {
  const constraints = document.createElement("div");
  constraints.className = "step-constraints";
  const heading = document.createElement("h4");
  heading.textContent = "Domain restrictions introduced here";
  constraints.append(heading);
  for (const constraint of step.introduced_constraints) {
    const item = document.createElement("div");
    item.className = "step-constraint";
    const math = createReadonlyMath(constraint.expression_latex, "step-constraint-math");
    const explanation = document.createElement("p");
    explanation.textContent = constraint.explanation;
    item.append(createMathViewport(math, "step-note-viewport"), explanation);
    constraints.append(item);
  }
  return constraints;
}

function createStepArrow() {
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  icon.classList.add("step-arrow-icon");
  icon.setAttribute("viewBox", "0 0 24 24");
  icon.setAttribute("aria-hidden", "true");
  icon.setAttribute("focusable", "false");

  const shaft = document.createElementNS("http://www.w3.org/2000/svg", "path");
  shaft.setAttribute("d", "M5 12h14");
  const head = document.createElementNS("http://www.w3.org/2000/svg", "path");
  head.setAttribute("d", "m13 6 6 6-6 6");
  icon.append(shaft, head);

  const arrow = document.createElement("div");
  arrow.className = "step-arrow";
  arrow.setAttribute("role", "img");
  arrow.setAttribute("aria-label", "becomes");
  arrow.append(icon);
  return arrow;
}

function createStepExplanation(step) {
  const explanation = document.createElement("p");
  explanation.className = "step-explanation";
  for (const part of step.explanation_parts) {
    if (part.latex !== null) {
      explanation.append(createInlineMath(part.latex, "step-explanation-math"));
    } else if (part.text !== null) {
      explanation.append(document.createTextNode(part.text));
    }
  }
  return explanation;
}

const stepsViewController = new StepsViewController();
const historyStore = createWebHistoryStore();
let lastSolvePayload = null;

function createStep(step, collapsed = false) {
  const article = document.createElement("article");
  article.className = collapsed ? "step is-collapsed" : "step";
  const number = document.createElement("div");
  number.className = "step-number";
  number.textContent = `${step.number}.`;
  const body = document.createElement("div");
  const headingRow = document.createElement("div");
  headingRow.className = "step-heading-row";
  const heading = document.createElement("h3");
  heading.textContent = resolveRuleCopy(step.rule).title;
  const collapseBtn = document.createElement("button");
  collapseBtn.type = "button";
  collapseBtn.className = "step-collapse-button";
  collapseBtn.setAttribute("aria-expanded", String(!collapsed));
  collapseBtn.textContent = collapsed ? "Expand" : "Collapse";
  collapseBtn.addEventListener("click", () => {
    const state = stepsViewController.toggleCollapsed(step.number);
    const nextCollapsed = state.collapsedStepNumbers.has(step.number);
    article.classList.toggle("is-collapsed", nextCollapsed);
    collapseBtn.setAttribute("aria-expanded", String(!nextCollapsed));
    collapseBtn.textContent = nextCollapsed ? "Expand" : "Collapse";
  });
  headingRow.append(heading, collapseBtn);

  const bodyContent = document.createElement("div");
  bodyContent.className = "step-body-content";
  const explanation = createStepExplanation(step);
  const notes = createNotes(step);
  const transformation = document.createElement("div");
  transformation.className = "step-transformation math-ltr";
  transformation.setAttribute("dir", "ltr");
  transformation.setAttribute("role", "group");
  const locale = typeof a11yPrefs !== "undefined" ? a11yPrefs.locale : "en";
  const beforeSpoken = latexToSpokenText(step.before_latex, locale);
  const afterSpoken = latexToSpokenText(step.after_latex, locale);
  transformation.setAttribute("aria-label", `From ${beforeSpoken} to ${afterSpoken}`);
  const before = createReadonlyMath(step.before_latex, "step-math");
  const beforeViewport = createMathViewport(before, "step-math-viewport");
  const arrow = createStepArrow();
  const after = createReadonlyMath(step.after_latex, "step-math step-math-after");
  const afterViewport = createMathViewport(after, "step-math-viewport");
  transformation.append(beforeViewport, arrow, afterViewport);
  const verification = document.createElement("details");
  verification.className = "step-verification";
  const verificationSummary = document.createElement("summary");
  verificationSummary.textContent = "Why this step is valid";
  const verificationDetail = document.createElement("p");
  verificationDetail.textContent = `${step.verification_method}: ${step.verification_detail}`;
  verification.append(verificationSummary, verificationDetail);
  bodyContent.append(explanation);
  if (step.introduced_constraints.length > 0) bodyContent.append(createConstraints(step));
  if (step.notes.length > 0) bodyContent.append(notes);
  bodyContent.append(transformation, verification);
  body.append(headingRow, bodyContent);
  article.append(number, body);
  return article;
}

function renderVisibleSteps() {
  if (!lastSolvePayload) return;
  const state = stepsViewController.getState();
  const visible = stepsViewController.getVisibleSteps(lastSolvePayload.steps);
  stepsContainer.replaceChildren();
  for (const step of visible) {
    stepsContainer.append(createStep(step, state.collapsedStepNumbers.has(step.number)));
  }
  const locale = typeof a11yPrefs !== "undefined" ? a11yPrefs.locale : "en";
  const copy = getLocaleCopy(locale);
  if (stepsModeToggle) {
    const isProgressive = state.mode === "progressive";
    stepsModeToggle.setAttribute("aria-pressed", String(isProgressive));
    stepsModeToggle.textContent = isProgressive ? copy.ui.showAllSteps : copy.ui.stepByStep;
  }
  if (stepsNextButton) {
    const hasMore = state.mode === "progressive" && state.visibleCount < state.totalSteps;
    stepsNextButton.classList.toggle("hidden", !hasMore);
  }
}

function renderSolvedOutput(payload) {
  lastSolvePayload = payload;
  const completed =
    payload.status === "exact" ||
    payload.status === "numeric" ||
    payload.status === "divergent" ||
    payload.status === "undefined" ||
    payload.status === "singular";
  if (payload.status === "divergent") statusText.textContent = "Diverges";
  else if (payload.status === "undefined") statusText.textContent = "Undefined";
  else if (payload.status === "singular") statusText.textContent = "Singular matrix";
  else if (payload.status === "numeric") statusText.textContent = "Numerical answer";
  else if (payload.status === "exact") {
    statusText.textContent = payload.result_latex?.includes("\\approx")
      ? "Numerical answer"
      : "Exact answer";
  }
  else statusText.textContent = "No exact answer";
  const locale = typeof a11yPrefs !== "undefined" ? a11yPrefs.locale : "en";
  asciiOutput.textContent = formatLocalizedNumberDisplay(payload.formatted_ascii, locale);
  asciiPanel.classList.remove("hidden");
  if (completed) {
    answerBlock.classList.remove("hidden");
    resultLatex.value = payload.result_latex;
    const spokenAnswer = getMathFieldSpokenText(resultLatex, payload.result_latex, locale);
    const resultViewport = resultLatex.closest(".result-viewport");
    if (resultViewport) {
      resultViewport.setAttribute(
        "aria-label",
        `${getLocaleCopy(locale).ui.answer}: ${spokenAnswer}`,
      );
    }
  } else {
    answerBlock.classList.add("hidden");
    statusText.classList.add("is-error");
    errorBox.textContent = payload.reason;
    errorBox.classList.remove("hidden");
  }

  const notice = formatCompletenessNotice(payload.explanation_completeness);
  if (stepsCompletenessNotice) {
    stepsCompletenessNotice.textContent = notice ?? "";
    stepsCompletenessNotice.classList.toggle("hidden", !notice);
  }

  stepsViewController.loadSteps(payload.steps, { mode: "all" });
  renderVisibleSteps();
  workingBlock.classList.toggle("hidden", payload.steps.length === 0 && !notice);
}

async function refreshHistoryList() {
  if (!historyList || !historyEmpty) return;
  try {
    const entries = await historyStore.list(historySearchInput?.value ?? "");
    historyList.replaceChildren();
    historyEmpty.classList.toggle("hidden", entries.length > 0);
    for (const entry of entries) {
      const item = document.createElement("li");
      item.className = "history-item";
      const meta = document.createElement("div");
      meta.className = "history-item-meta";
      const expr = document.createElement("code");
      expr.textContent = entry.latex || entry.formatted_ascii || "(expression)";
      const detail = document.createElement("span");
      detail.textContent = entry.result_latex ? `= ${entry.result_latex}` : entry.status;
      meta.append(expr, detail);

      const actions = document.createElement("div");
      actions.className = "history-item-actions";
      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "history-action-button";
      openBtn.textContent = "Open offline";
      openBtn.addEventListener("click", () => {
        multiRowEditor.setSingleExpression(entry.latex);
        resultSection.classList.remove("hidden");
        errorBox.classList.add("hidden");
        statusText.classList.remove("is-error");
        renderSolvedOutput({
          schema_version: entry.schema_version,
          status: entry.status,
          source: entry.latex,
          formatted_ascii: entry.formatted_ascii,
          result_latex: entry.result_latex,
          reason: null,
          reason_code: null,
          explanation_completeness: entry.explanation_completeness,
          steps: entry.steps,
          matrix_data: null,
          scenes: []
        });
      });

      const pinBtn = document.createElement("button");
      pinBtn.type = "button";
      pinBtn.className = "history-action-button";
      pinBtn.setAttribute("aria-pressed", String(entry.pinned));
      pinBtn.textContent = entry.pinned ? "Unpin" : "Pin";
      pinBtn.addEventListener("click", () => {
        void historyStore.togglePin(entry.id).then(() => refreshHistoryList());
      });

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "history-action-button";
      delBtn.textContent = "Delete";
      delBtn.addEventListener("click", () => {
        void historyStore.remove(entry.id).then(() => refreshHistoryList());
      });

      actions.append(openBtn, pinBtn, delBtn);
      item.append(meta, actions);
      historyList.append(item);
    }
  } catch (_) {
    // Graceful no-op when storage is unavailable cleanly.
  }
}

stepsModeToggle?.addEventListener("click", () => {
  const state = stepsViewController.getState();
  if (state.mode === "progressive") stepsViewController.showAll();
  else stepsViewController.setMode("progressive");
  renderVisibleSteps();
});

stepsNextButton?.addEventListener("click", () => {
  stepsViewController.nextStep();
  renderVisibleSteps();
});

copyStepsTextButton?.addEventListener("click", () => {
  if (!lastSolvePayload) return;
  const text = formatStepsAsText(lastSolvePayload.steps, lastSolvePayload.formatted_ascii);
  void navigator.clipboard?.writeText(text).catch(() => {});
});

copyStepsLatexButton?.addEventListener("click", () => {
  if (!lastSolvePayload) return;
  const tex = formatStepsAsLatex(lastSolvePayload.steps, lastSolvePayload.result_latex);
  void navigator.clipboard?.writeText(tex).catch(() => {});
});

historySearchInput?.addEventListener("input", () => {
  void refreshHistoryList();
});

void refreshHistoryList();

function buildPayload() {
  return multiRowEditor.buildSubmissionPayload();
}

const perfMonitor = new PerfMonitor();
const crashReporter = new CrashReporter();
window.__stepSolverCrashReporter = crashReporter;
window.addEventListener("error", (event) => {
  crashReporter.captureError(event.error ?? event.message);
});
window.addEventListener("unhandledrejection", (event) => {
  crashReporter.captureError(event.reason);
});
const offlineSolveQueue = new OfflineSolveQueue(20);
let activeLimits = null;

async function solve() {
  if (usesMobileKeyboard()) mobileKeyboardProxy.blur();
  hideMathVirtualKeyboard();
  const requestPayload = buildPayload();
  const rowLatexList = [requestPayload.latex];
  const rowMathJsonList = requestPayload.math_json !== null ? [requestPayload.math_json] : [];
  const limitCheck = checkSoftLimits(rowLatexList, rowMathJsonList, activeLimits ?? undefined);
  if (!limitCheck.ok) {
    resultSection.classList.remove("hidden");
    answerBlock.classList.add("hidden");
    workingBlock.classList.add("hidden");
    statusText.textContent = "Expression limit exceeded";
    statusText.classList.add("is-error");
    errorBox.textContent = limitCheck.reason;
    errorBox.classList.remove("hidden");
    return;
  }

  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    offlineSolveQueue.enqueue({
      latex: requestPayload.latex,
      rows: rowMathJsonList,
    });
    resultSection.classList.remove("hidden");
    answerBlock.classList.add("hidden");
    workingBlock.classList.add("hidden");
    statusText.textContent = "Offline";
    statusText.classList.add("is-error");
    errorBox.textContent = "Offline — queued to solve automatically when back online.";
    errorBox.classList.remove("hidden");
    return;
  }

  solveInProgress = true;
  solveButton.disabled = true;
  resultSection.classList.remove("hidden");
  errorBox.classList.add("hidden");
  statusText.classList.remove("is-error");
  statusText.textContent = "";
  answerBlock.classList.add("hidden");
  workingBlock.classList.add("hidden");
  asciiPanel.classList.add("hidden");
  stepsContainer.replaceChildren();
  if (latestRuntimeStatus?.state === "loading") renderRuntimeStatus(latestRuntimeStatus);
  else renderSolveActivity("Sending the problem to Python");
  resultSection.scrollIntoView({ block: "start" });
  try {
    const payload = await withRetryBackoff(
      () =>
        solverClient.solve(requestPayload, (message) => {
          renderSolveActivity(message);
        }),
      { maxRetries: 1, baseDelayMs: 250 },
    );
    hideSolverProgress();
    renderSolvedOutput(payload);
    const entry = buildHistoryEntryFromSolve({
      latex: requestPayload.latex,
      rows: rowMathJsonList,
      payload
    });
    await historyStore.save(entry).catch(() => {});
    await refreshHistoryList();
  } catch (error) {
    hideSolverProgress();
    answerBlock.classList.add("hidden");
    workingBlock.classList.add("hidden");
    statusText.textContent = "Input error";
    statusText.classList.add("is-error");
    errorBox.textContent = error instanceof Error ? error.message : "Unexpected browser error.";
    errorBox.classList.remove("hidden");
  } finally {
    solveInProgress = false;
    solveButton.disabled = false;
    hideSolverProgress();
  }
}

const showDevControls =
  new URLSearchParams(window.location.search).get("devCaps") === "1" ||
  window.location.hostname === "127.0.0.1" ||
  window.location.hostname === "localhost";

const capabilitiesStore = createCapabilitiesStore({
  fetcher: () => solverClient.capabilities(),
  isDev: showDevControls
});

function renderLivePreview(state) {
  if (!livePreviewCard || !livePreviewStatus || !livePreviewMath || !livePreviewBadges || !livePreviewAltToggle || !livePreviewMessage || !livePreviewRetry) {
    return;
  }
  const hidden = state.status === "idle" || (state.status === "typing" && !state.preview);
  livePreviewCard.classList.toggle("hidden", hidden);
  if (hidden) return;

  const statusLabels = {
    typing: "Updating preview…",
    loading: state.showSpinner ? "Calculating preview…" : "Preview",
    result: state.origin === "llm" ? "AI answer" : "Preview",
    unsolved: "No preview",
    unknown_status: "No preview",
    invalid_input: "Check expression",
    limit_exceeded: "Expression too large",
    timeout: "Preview timed out",
    offline: "Offline"
  };
  livePreviewStatus.textContent = statusLabels[state.status] ?? "Preview";

  livePreviewBadges.replaceChildren();
  if (state.origin === "llm") {
    const aiBadge = document.createElement("span");
    aiBadge.className = "live-preview-badge";
    aiBadge.textContent = "AI";
    livePreviewBadges.append(aiBadge);
    if (state.verified === true) {
      const verifiedBadge = document.createElement("span");
      verifiedBadge.className = "live-preview-badge";
      verifiedBadge.textContent = "Verified";
      livePreviewBadges.append(verifiedBadge);
    }
  }

  const preview = state.preview;
  const activeLatex =
    state.displayVariant === "alternative" && preview?.alternative_latex
      ? preview.alternative_latex
      : preview?.result_latex ?? "";
  livePreviewMath.value = activeLatex;
  livePreviewMath.parentElement?.parentElement?.classList.toggle("hidden", !activeLatex);
  const previewViewport = livePreviewMath.closest(".live-preview-viewport");
  if (previewViewport && activeLatex) {
    const spoken = getMathFieldSpokenText(livePreviewMath, activeLatex, a11yPrefs.locale);
    previewViewport.setAttribute(
      "aria-label",
      `${getLocaleCopy(a11yPrefs.locale).ui.preview}: ${spoken}`,
    );
  }

  const hasAlternative = Boolean(preview?.alternative_latex);
  livePreviewAltToggle.classList.toggle("hidden", !hasAlternative);
  if (hasAlternative) {
    livePreviewAltToggle.textContent =
      state.displayVariant === "alternative" ? "Exact" : "Decimal";
  }

  const msg = state.message ?? "";
  livePreviewMessage.textContent = msg;
  livePreviewMessage.classList.toggle("hidden", !msg);
  livePreviewRetry.classList.toggle("hidden", !state.canRetry);
}

const previewController = new PreviewController({
  debounceMs: 250,
  spinnerDelayMs: 150,
  perfMonitor,
  onStateChange: renderLivePreview,
  client: {
    async preview(request, signal) {
      const submission = multiRowEditor.buildSubmissionPayload();
      const raw = await solverClient.preview(
        {
          latex: submission.latex || "x",
          math_json: adaptRowsToMathJson(request.rows)
        },
        signal
      );
      return normalizePreviewResponse(raw);
    }
  }
});

livePreviewAltToggle?.addEventListener("click", () => {
  previewController.toggleDisplayVariant();
});

livePreviewRetry?.addEventListener("click", () => {
  previewController.retry();
});

window.addEventListener("offline", () => previewController.setOffline(true));
window.addEventListener("online", () => {
  previewController.setOffline(false);
  void offlineSolveQueue.flush(async (req) => {
    const solved = await solverClient.solve({ latex: "", math_json: adaptRowsToMathJson(req.rows) });
    renderSolvedOutput(solved);
    return { origin: "engine", verified: false, knownStatus: true, rawStatus: solved.status, payload: solved };
  });
});

document.addEventListener("visibilitychange", () => {
  previewController.setAppBackgrounded(document.hidden);
});

const multiRowEditor = createDomMultiRowEditor({
  rowsContainer: editorRowsContainer,
  primaryField: expressionField,
  addRowButton,
  statusElement: editorRowStatus,
  hideVirtualKeyboard: hideMathVirtualKeyboard,
  onContentChange: (snapshot) => {
    perfMonitor.markStart("preview_schedule");
    previewController.handleEditorSnapshot(snapshot);
    perfMonitor.measureEnd("preview_schedule", PERFORMANCE_BUDGETS.keypressToEditorMs);
  },
  parser: {
    parse(latex) {
      const parsed = computeEngine.parse(latex, { form: "raw" });
      return parsed.json;
    }
  }
});

let graphCapabilityEnabled = false;
let graphViewerInstance = null;
let graphModulePromise = null;

function latexToGraphExpression(latex) {
  let out = String(latex ?? "").trim();
  if (!out) return "";
  out = out.replace(/\\cdot|\\times/g, "*").replace(/\\left|\\right/g, "").replace(/\\,/g, "");
  let prev = "";
  while (out !== prev) {
    prev = out;
    out = out.replace(/\\frac\{([^{}]+)\}\{([^{}]+)\}/g, "($1)/($2)");
    out = out.replace(/\\sqrt\{([^{}]+)\}/g, "sqrt($1)");
  }
  out = out.replace(/\\(sin|cos|tan|sec|csc|cot|ln|log|exp|abs)\b/g, "$1");
  out = out.replace(/[{}]/g, (m) => (m === "{" ? "(" : ")"));
  const eqIdx = out.indexOf("=");
  if (eqIdx !== -1) {
    const lhs = out.slice(0, eqIdx).trim();
    const rhs = out.slice(eqIdx + 1).trim();
    if (lhs !== "y" && rhs !== "y" && rhs === "0") return lhs;
  }
  return out;
}

function collectGraphExpressions() {
  const snapshot = multiRowEditor.computeContentSnapshot();
  const exprs = [];
  for (const row of snapshot.rows) {
    const normalized = latexToGraphExpression(row.latex);
    if (normalized) exprs.push(normalized);
  }
  return exprs.length > 0 ? exprs : ["y=x^2-4"];
}

function closeGraphViewer() {
  if (graphPanel) graphPanel.classList.add("hidden");
  if (graphToggle) graphToggle.setAttribute("aria-expanded", "false");
}

async function openGraphViewer() {
  if (!graphCapabilityEnabled || !graphPanel || !graphViewerRoot) return;
  graphPanel.classList.remove("hidden");
  if (graphToggle) graphToggle.setAttribute("aria-expanded", "true");
  const expressions = collectGraphExpressions();
  if (!graphViewerInstance) {
    graphModulePromise ??= import("./graph.mjs");
    const mod = await graphModulePromise;
    graphViewerInstance = mod.mountWebGraphViewer({
      container: graphViewerRoot,
      doc: document,
      initialExpressions: expressions,
      fetchGraph: (exprs, viewport, signal) => solverClient.graph(exprs, viewport, signal),
      perfMonitor,
    });
    return;
  }
  graphViewerInstance.plotExpressions(expressions);
}

graphToggle?.addEventListener("click", () => {
  if (!graphPanel || graphPanel.classList.contains("hidden")) {
    void openGraphViewer();
  } else {
    closeGraphViewer();
  }
});

graphCloseButton?.addEventListener("click", () => {
  closeGraphViewer();
});

capabilitiesStore.subscribe((state) => {
  const limits = state.limits;
  activeLimits = limits;
  previewController.setLimits(limits);
  multiRowEditor.configure({
    maxRows: limits.max_rows,
    expressionMaxChars: limits.expression_characters
  });
  graphCapabilityEnabled = Boolean(state.features?.graph);
  if (graphToggle) {
    graphToggle.classList.toggle("hidden", !graphCapabilityEnabled);
  }
  if (!graphCapabilityEnabled) {
    closeGraphViewer();
  }
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (multiRowEditor.hasAnyNonEmptyRow()) solve();
});

function executeKeypadAction(action) {
  const useNativeMobileKeyboard = usesMobileKeyboard();
  const activeField = multiRowEditor.getActiveElement() ?? expressionField;
  if (!useNativeMobileKeyboard) activeField.focus({ preventScroll: true });

  if (action.kind === "insertTemplate") {
    if (multiRowEditor.getActiveRow() === 0) {
      expressionField.insert(action.latex, {
        format: "latex",
        mode: "math",
        selectionMode: "placeholder",
        insertionMode: "replaceSelection",
        scrollIntoView: false
      });
    } else {
      multiRowEditor.insertTemplate(action.latex);
    }
  } else if (action.kind === "command") {
    switch (action.name) {
      case "moveLeft":
        activeField.executeCommand("moveToPreviousChar");
        break;
      case "moveRight":
        activeField.executeCommand("moveToNextChar");
        break;
      case "deleteBackward":
        if (multiRowEditor.getActiveRow() > 0) {
          multiRowEditor.executeCommand("deleteBackward");
        } else if (!removeEmptySystemRow()) {
          expressionField.executeCommand("deleteBackward");
        }
        break;
      case "clear":
        multiRowEditor.executeCommand("clear");
        break;
      case "newRow":
        if (!addSystemRow() && !multiRowEditor.addRow()) {
          const current = expressionField.value.trim();
          const systemTemplate = current
            ? `\\begin{cases}${current}\\\\\\placeholder{}\\end{cases}`
            : "\\begin{cases}\\placeholder{}\\\\\\placeholder{}\\end{cases}";
          expressionField.setValue(systemTemplate, {
            format: "latex",
            mode: "math",
            selectionMode: "placeholder",
            insertionMode: "replaceAll"
          });
        }
        break;
      case "nextPlaceholder":
        activeField.executeCommand("moveToNextPlaceholder");
        break;
      case "prevPlaceholder":
        activeField.executeCommand("moveToPreviousPlaceholder");
        break;
      case "undo":
        activeField.executeCommand("undo");
        break;
      case "redo":
        activeField.executeCommand("redo");
        break;
      case "openGraph":
        void openGraphViewer();
        break;
      default:
        break;
    }
  } else if (action.kind === "composite") {
    for (const stepAction of action.steps) executeKeypadAction(stepAction);
  }

  multiRowEditor.notifyInput(multiRowEditor.getActiveRow());
  const nextActiveField = multiRowEditor.getActiveElement() ?? expressionField;
  if (useNativeMobileKeyboard) {
    mobileKeyboardProxy.blur();
    hideMathVirtualKeyboard();
    if (nextActiveField === expressionField) showNativeCaret(true);
  } else {
    nextActiveField.focus({ preventScroll: true });
    if (nextActiveField === expressionField) showNativeCaret(true);
  }
}

const keypadController = mountWebKeypad({
  container: mathKeypad,
  store: capabilitiesStore,
  showDevControls,
  locale: a11yPrefs.locale,
  handedness: a11yPrefs.handedness,
  reducedMotion: a11yPrefs.reducedMotion,
  hapticsEnabled: a11yPrefs.hapticsEnabled,
  onExecuteAction: executeKeypadAction,
  onHaptic: (kind) => {
    if (typeof navigator !== "undefined" && typeof navigator.vibrate === "function") {
      navigator.vibrate(kind === "longPress" ? 18 : kind === "stub" ? 6 : 10);
    }
  },
});

const LOCALE_CYCLE = ["en", "es", "fr", "de", "ar"];
const HANDEDNESS_CYCLE = ["default", "left", "right"];

function applyA11yPreferences(nextPrefs) {
  a11yPrefs = nextPrefs;
  saveA11yPreferences(nextPrefs);
  const copy = getLocaleCopy(nextPrefs.locale);
  document.documentElement.lang = nextPrefs.locale;
  document.documentElement.dir = copy.dir;
  document.documentElement.dataset.reducedMotion = String(nextPrefs.reducedMotion);

  keypadController.setLocale(nextPrefs.locale);
  keypadController.setHandedness(nextPrefs.handedness);
  keypadController.setReducedMotion(nextPrefs.reducedMotion);
  keypadController.setHapticsEnabled(nextPrefs.hapticsEnabled);

  if (localeSelect) {
    const upper = nextPrefs.locale.toUpperCase();
    localeSelect.dataset.locale = nextPrefs.locale;
    localeSelect.textContent = upper;
    localeSelect.setAttribute("aria-label", `${copy.ui.localeLabel}: ${upper}`);
  }
  if (handednessSelect) {
    const labelText =
      nextPrefs.handedness === "left"
        ? copy.ui.handednessLeft
        : nextPrefs.handedness === "right"
          ? copy.ui.handednessRight
          : copy.ui.handednessDefault;
    handednessSelect.dataset.handedness = nextPrefs.handedness;
    handednessSelect.textContent = labelText;
    handednessSelect.setAttribute("aria-label", `${copy.ui.handednessLabel}: ${labelText}`);
  }
  if (reducedMotionToggle) reducedMotionToggle.setAttribute("aria-pressed", String(nextPrefs.reducedMotion));
  if (hapticsToggle) hapticsToggle.setAttribute("aria-pressed", String(nextPrefs.hapticsEnabled));
  if (solveButton) solveButton.textContent = copy.ui.solve;
  if (historySearchInput) historySearchInput.placeholder = copy.ui.searchHistory;
  const keypadLabel = keypadToggle?.querySelector("span");
  if (keypadLabel) keypadLabel.textContent = copy.ui.keypadToggle;
  if (livePreviewRetry) livePreviewRetry.textContent = copy.ui.retry;
  if (stepsNextButton) stepsNextButton.textContent = copy.ui.nextStep;
  if (lastSolvePayload) renderSolvedOutput(lastSolvePayload);
}

localeSelect?.addEventListener("click", () => {
  const idx = LOCALE_CYCLE.indexOf(a11yPrefs.locale);
  const next = LOCALE_CYCLE[(idx + 1) % LOCALE_CYCLE.length] ?? "en";
  applyA11yPreferences({
    ...a11yPrefs,
    locale: normalizeLocale(next),
  });
});

handednessSelect?.addEventListener("click", () => {
  const idx = HANDEDNESS_CYCLE.indexOf(a11yPrefs.handedness);
  const next = HANDEDNESS_CYCLE[(idx + 1) % HANDEDNESS_CYCLE.length] ?? "default";
  applyA11yPreferences({
    ...a11yPrefs,
    handedness: normalizeHandedness(next),
  });
});

reducedMotionToggle?.addEventListener("click", () => {
  applyA11yPreferences({
    ...a11yPrefs,
    reducedMotion: !a11yPrefs.reducedMotion,
  });
});

hapticsToggle?.addEventListener("click", () => {
  applyA11yPreferences({
    ...a11yPrefs,
    hapticsEnabled: !a11yPrefs.hapticsEnabled,
  });
});

applyA11yPreferences(a11yPrefs);
syncMobileKeyboardSuppression();
void capabilitiesStore.refresh();

keypadToggle?.addEventListener("click", () => {
  const nextVisible = !keypadController.isVisible();
  keypadController.setVisible(nextVisible);
  keypadToggle.setAttribute("aria-expanded", String(nextVisible));
  syncMobileKeyboardSuppression();
});

function showExample(expression) {
  multiRowEditor.setSingleExpression(expression);
  if (usesMobileKeyboard()) focusMobileKeyboard();
  else expressionField.focus();
}

for (const example of document.querySelectorAll(".example")) {
  example.addEventListener("click", () => showExample(example.dataset.expression));
}

randomProblemButton.addEventListener("click", () => {
  showExample(chooseRandomProblem(expressionField.value));
});
