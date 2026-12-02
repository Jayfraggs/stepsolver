import assert from "node:assert/strict";
import test from "node:test";

import {
  DEFAULT_SOFT_LIMITS,
  HOLD_INITIAL_DELAY_MS,
  HOLD_SLOW_INTERVAL_MS,
  KEYPAD_PAGES,
  KEYPAD_REGISTRY,
  MemoryCapabilitiesStorage,
  createCapabilitiesStore,
  mountWebKeypad,
  resetKeypadSessionPage,
} from "../src/stepsolver/web_assets/keypad.mjs";

class FakeClassList {
  #set = new Set();
  add(...names) {
    for (const n of names) this.#set.add(n);
  }
  remove(...names) {
    for (const n of names) this.#set.delete(n);
  }
  toggle(name, force) {
    if (force === undefined) {
      if (this.#set.has(name)) {
        this.#set.delete(name);
        return false;
      }
      this.#set.add(name);
      return true;
    }
    if (force) this.#set.add(name);
    else this.#set.delete(name);
    return Boolean(force);
  }
  contains(name) {
    return this.#set.has(name);
  }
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
  parentNode = null;
  type = "";
  title = "";
  tabIndex = 0;
  #textContent = "";

  constructor(tagName, ownerDocument) {
    this.tagName = tagName.toUpperCase();
    this.ownerDocument = ownerDocument;
  }

  get className() {
    return this.attributes.get("class") ?? "";
  }
  set className(value) {
    this.attributes.set("class", value);
    this.classList = new FakeClassList();
    for (const cls of String(value).split(/\s+/).filter(Boolean)) {
      this.classList.add(cls);
    }
  }

  get textContent() {
    return this.#textContent;
  }
  set textContent(value) {
    this.#textContent = String(value);
  }

  setAttribute(name, value) {
    this.attributes.set(name, String(value));
  }
  getAttribute(name) {
    return this.attributes.get(name) ?? null;
  }

  append(...nodes) {
    for (const node of nodes) {
      node.parentNode = this;
      this.children.push(node);
    }
  }

  replaceChildren(...nodes) {
    this.children = [];
    this.append(...nodes);
  }

  contains(target) {
    if (target === this) return true;
    return this.children.some((child) => child instanceof FakeElement && child.contains(target));
  }

  addEventListener(type, fn) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(fn);
  }

  dispatch(type, event = {}) {
    const evt = {
      type,
      target: this,
      pointerType: "mouse",
      button: 0,
      altKey: false,
      preventDefault() {},
      stopPropagation() {},
      ...event,
    };
    for (const fn of this.listeners.get(type) ?? []) {
      fn(evt);
    }
  }

  focus() {}

  querySelectorAll(predicate) {
    const out = [];
    for (const child of this.children) {
      if (child instanceof FakeElement) {
        if (predicate(child)) out.push(child);
        out.push(...child.querySelectorAll(predicate));
      }
    }
    return out;
  }

  querySelector(selector) {
    if (selector.startsWith('[data-page="')) {
      const page = selector.slice('[data-page="'.length, -2);
      return this.querySelectorAll((el) => el.dataset.page === page)[0] ?? null;
    }
    return null;
  }
}

class FakeDocument {
  listeners = new Map();
  createElement(tag) {
    return new FakeElement(tag, this);
  }
  createElementNS(_ns, tag) {
    return new FakeElement(tag, this);
  }
  addEventListener(type, fn) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(fn);
  }
  removeEventListener(type, fn) {
    const arr = this.listeners.get(type);
    if (!arr) return;
    this.listeners.set(type, arr.filter((item) => item !== fn));
  }
  dispatch(type, event = {}) {
    for (const fn of this.listeners.get(type) ?? []) {
      fn(event);
    }
  }
}

globalThis.Node ??= FakeElement;

test("web keypad renders all 4 pages, switches tabs, and executes fast taps + inert stubs", async () => {
  resetKeypadSessionPage();
  const doc = new FakeDocument();
  const root = doc.createElement("div");
  const storage = new MemoryCapabilitiesStorage();
  const store = createCapabilitiesStore({
    storage,
    subscribeReconnect: () => () => {},
    fetcher: async () => ({
      schema_version: 1,
      engine_version: "0.1.0",
      limits: DEFAULT_SOFT_LIMITS,
      features: { arith: true, fraction: false, power: true, trig: true },
    }),
  });
  await store.refresh();

  const executed = [];
  const stubs = [];
  const controller = mountWebKeypad({
    container: root,
    store,
    doc,
    onExecuteAction: (action) => executed.push(action),
    onStubPress: (key, msg) => stubs.push({ id: key.id, msg }),
  });

  // All 4 pages exist as tabs and render every key in KEYPAD_REGISTRY
  const tabs = root.querySelectorAll((el) => el.getAttribute("role") === "tab");
  assert.equal(tabs.length, 4);

  for (const page of KEYPAD_PAGES) {
    controller.setActivePage(page);
    const renderedKeys = root.querySelectorAll(
      (el) => el.classList.contains("keypad-key") && !el.parentNode?.classList.contains("keypad-popover-row"),
    );
    assert.equal(renderedKeys.length, KEYPAD_REGISTRY[page].length);
  }

  // Fast expression sequence on basic page: 12 + 7 * 3
  controller.setActivePage("basic");
  for (const id of ["digit_1", "digit_2", "op_add", "digit_7", "op_mul", "digit_3"]) {
    const btn = root.querySelectorAll((el) => el.dataset.keyId === id)[0];
    assert.ok(btn);
    btn.dispatch("pointerdown", { pointerType: "mouse", button: 0 });
    btn.dispatch("pointerup");
    btn.dispatch("click");
  }
  assert.deepEqual(executed, [
    { kind: "insertTemplate", latex: "1" },
    { kind: "insertTemplate", latex: "2" },
    { kind: "insertTemplate", latex: "+" },
    { kind: "insertTemplate", latex: "7" },
    { kind: "insertTemplate", latex: "\\cdot" },
    { kind: "insertTemplate", latex: "3" },
  ]);

  // Disabled stub key is inert and announces 'not available yet'
  const fractionBtn = root.querySelectorAll((el) => el.dataset.keyId === "fraction")[0];
  assert.equal(fractionBtn.getAttribute("aria-disabled"), "true");
  assert.equal(fractionBtn.classList.contains("is-stub"), true);
  fractionBtn.dispatch("click");
  assert.equal(executed.length, 6);
  assert.equal(stubs.length, 1);
  assert.ok(stubs[0].msg.includes("not available yet"));

  // Contextmenu / Alt+click opens alternates popover on square -> power
  const squareBtn = root.querySelectorAll((el) => el.dataset.keyId === "square")[0];
  squareBtn.dispatch("contextmenu");
  const powerAlt = root.querySelectorAll((el) => el.dataset.keyId === "power")[0];
  assert.ok(powerAlt);
  powerAlt.dispatch("click");
  assert.deepEqual(executed.at(-1), { kind: "insertTemplate", latex: "^{#?}" });

  // Visibility toggle
  controller.setVisible(false);
  assert.equal(controller.isVisible(), false);
  assert.equal(root.classList.contains("is-collapsed"), true);

  controller.destroy();
  store.destroy();
});

test("web keypad hold-repeat fires backspace repeatedly when held", async () => {
  resetKeypadSessionPage();
  const doc = new FakeDocument();
  const root = doc.createElement("div");
  const store = createCapabilitiesStore({
    storage: new MemoryCapabilitiesStorage(),
    subscribeReconnect: () => () => {},
    fetcher: async () => ({
      schema_version: 1,
      engine_version: "0.1.0",
      limits: DEFAULT_SOFT_LIMITS,
      features: {},
    }),
  });
  await store.refresh();

  const commands = [];
  const controller = mountWebKeypad({
    container: root,
    store,
    doc,
    onExecuteAction: (action) => commands.push(action),
  });

  const backspace = root.querySelectorAll((el) => el.dataset.keyId === "backspace")[0];
  backspace.dispatch("pointerdown", { pointerType: "touch" });
  await new Promise((r) => setTimeout(r, HOLD_INITIAL_DELAY_MS + HOLD_SLOW_INTERVAL_MS * 2 + 40));
  backspace.dispatch("pointerup");

  assert.ok(commands.length >= 2, `expected >= 2 repeats, got ${commands.length}`);
  assert.ok(commands.every((c) => c.kind === "command" && c.name === "deleteBackward"));

  controller.destroy();
  store.destroy();
});
