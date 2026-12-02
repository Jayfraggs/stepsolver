import assert from "node:assert/strict";
import test from "node:test";
import { ComputeEngine } from "@cortex-js/compute-engine";

import {
  CrashReporter,
  DEFAULT_SOFT_LIMITS,
  MemoryCapabilitiesStorage,
  OfflineSolveQueue,
  PreviewController,
  StepsViewController,
  adaptRowsToMathJson,
  buildHistoryEntryFromSolve,
  createCapabilitiesStore,
  createWebHistoryStore,
  mountWebKeypad,
  normalizePreviewResponse,
  normalizeSolveResponse,
  resetKeypadSessionPage,
} from "../src/stepsolver/web_assets/keypad.mjs";

class FakeClassList {
  #set = new Set();
  add(...names) { for (const n of names) this.#set.add(n); }
  remove(...names) { for (const n of names) this.#set.delete(n); }
  toggle(name, force) {
    if (force) this.#set.add(name);
    else this.#set.delete(name);
    return Boolean(force);
  }
  contains(name) { return this.#set.has(name); }
}

class FakeElement {
  tagName;
  attributes = new Map();
  dataset = {};
  style = {};
  children = [];
  listeners = new Map();
  classList = new FakeClassList();
  ownerDocument;
  type = "";
  title = "";
  tabIndex = 0;
  #textContent = "";
  constructor(tagName, doc) { this.tagName = tagName.toUpperCase(); this.ownerDocument = doc; }
  get className() { return this.attributes.get("class") ?? ""; }
  set className(v) {
    this.attributes.set("class", v);
    this.classList = new FakeClassList();
    for (const c of String(v).split(/\s+/).filter(Boolean)) this.classList.add(c);
  }
  get textContent() { return this.#textContent; }
  set textContent(v) { this.#textContent = String(v); }
  setAttribute(k, v) { this.attributes.set(k, String(v)); }
  getAttribute(k) { return this.attributes.get(k) ?? null; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = [...nodes]; }
  contains(target) {
    return target === this || this.children.some((c) => c instanceof FakeElement && c.contains(target));
  }
  addEventListener(t, fn) {
    if (!this.listeners.has(t)) this.listeners.set(t, []);
    this.listeners.get(t).push(fn);
  }
  dispatch(t, evt = {}) {
    for (const fn of this.listeners.get(t) ?? []) {
      fn({ type: t, target: this, pointerType: "mouse", button: 0, altKey: false, preventDefault() {}, stopPropagation() {}, ...evt });
    }
  }
  focus() {}
  querySelectorAll(pred) {
    const out = [];
    for (const c of this.children) {
      if (c instanceof FakeElement) {
        if (pred(c)) out.push(c);
        out.push(...c.querySelectorAll(pred));
      }
    }
    return out;
  }
  querySelector(sel) {
    if (sel.startsWith('[data-page="')) {
      const p = sel.slice('[data-page="'.length, -2);
      return this.querySelectorAll((el) => el.dataset.page === p)[0] ?? null;
    }
    return null;
  }
}

class FakeDoc {
  listeners = new Map();
  createElement(tag) { return new FakeElement(tag, this); }
  createElementNS(_ns, tag) { return new FakeElement(tag, this); }
  addEventListener(t, fn) {
    if (!this.listeners.has(t)) this.listeners.set(t, []);
    this.listeners.get(t).push(fn);
  }
  removeEventListener(t, fn) {
    const arr = this.listeners.get(t);
    if (arr) this.listeners.set(t, arr.filter((x) => x !== fn));
  }
}

test("W10 Web E2E flows: 12+7\\cdot3 -> 33 preview/solve, two-row system, stub key, LLM origin, offline history, and CrashReporter", async () => {
  resetKeypadSessionPage();
  const ce = new ComputeEngine();
  const doc = new FakeDoc();
  const root = doc.createElement("div");
  const reporter = new CrashReporter();
  const store = createCapabilitiesStore({
    storage: new MemoryCapabilitiesStorage(),
    fetcher: async () => ({
      schema_version: 2,
      engine_version: "1.0.0",
      limits: DEFAULT_SOFT_LIMITS,
      features: { arith: true, equation: true, system: true, trig: true, trig_reciprocal: false },
    }),
  });
  await store.refresh();

  let buffer = "";
  let stubToast = "";
  const kp = mountWebKeypad({
    container: root,
    store,
    doc,
    onExecuteAction: (action) => {
      reporter.addBreadcrumb(`action:${action.kind}`);
      if (action.kind === "insertTemplate") buffer += action.latex;
      else if (action.kind === "command" && action.name === "clear") buffer = "";
    },
    onStubPress: (_k, msg) => { stubToast = msg; },
  });

  // 1. Tap 12+7*3
  for (const id of ["digit_1", "digit_2", "op_add", "digit_7", "op_mul", "digit_3"]) {
    const btn = root.querySelectorAll((el) => el.dataset.keyId === id)[0];
    assert.ok(btn);
    btn.dispatch("click");
  }
  assert.equal(buffer, "12+7\\cdot3");

  const mathjson = adaptRowsToMathJson([ce.parse(buffer, { form: "raw" }).json]);
  assert.deepEqual(mathjson, ["Add", 12, ["Multiply", 7, 3]]);

  // PreviewController -> mocked preview result "33"
  let previewState = null;
  const pc = new PreviewController({
    debounceMs: 10,
    spinnerDelayMs: 5,
    onStateChange: (s) => { previewState = s; },
    client: {
      async preview() {
        return normalizePreviewResponse({ schema_version: 1, status: "exact", result_latex: "33", alternative_latex: null, reason: null, reason_code: null });
      },
    },
  });
  pc.handleEditorSnapshot({
    rowCount: 1,
    activeRow: 0,
    canAddRow: true,
    rows: [{ latex: buffer, mathjson: ce.parse(buffer, { form: "raw" }).json, parseOk: true, isComplete: true, isEmpty: false, errorReason: null }],
    mathliveVersion: "0.110.0",
  });
  await new Promise((r) => setTimeout(r, 30));
  assert.equal(previewState?.status, "result");
  assert.equal(previewState?.preview?.result_latex, "33");

  // 2. Two-row system via adaptRowsToMathJson
  const systemJson = adaptRowsToMathJson([
    ce.parse("x+y=3", { form: "raw" }).json,
    ce.parse("x-y=1", { form: "raw" }).json,
  ]);
  assert.equal(systemJson[0], "List");

  // 3. LLM escalation strictness & offline queue + history reopen
  const llmSolved = normalizeSolveResponse({
    origin: "llm",
    verified: true,
    payload: {
      schema_version: 1, status: "exact", source: "x+1=5", formatted_ascii: "x = 4", result_latex: "x=4",
      reason: null, reason_code: null, explanation_completeness: "complete", steps: [], matrix_data: null, scenes: [],
    },
  });
  assert.equal(llmSolved.origin, "llm");
  assert.equal(llmSolved.verified, true);

  const offlineQueue = new OfflineSolveQueue(10);
  offlineQueue.enqueue({ latex: buffer, rows: [mathjson] });
  assert.equal(offlineQueue.size, 1);

  const history = createWebHistoryStore();
  await history.save(buildHistoryEntryFromSolve({ id: "w10-1", latex: buffer, rows: [mathjson], payload: llmSolved.payload }));
  const saved = await history.list("12+7");
  assert.equal(saved.length, 1);
  const stepsView = new StepsViewController();
  assert.equal(stepsView.loadSteps(saved[0].steps).totalSteps, 0);

  // 4. Stub key press remains inert
  kp.setActivePage("trig");
  root.querySelectorAll((el) => el.dataset.keyId === "csc")[0].dispatch("click");
  assert.match(stubToast, /not available yet/i);

  // 5. CrashReporter captures error with breadcrumbs
  const errReport = reporter.captureError(new Error("Synthetic W10 failure"));
  assert.equal(errReport.message, "Synthetic W10 failure");
  assert.ok(errReport.breadcrumbs.length >= 6);

  pc.setAppBackgrounded(true);
  kp.destroy();
});
