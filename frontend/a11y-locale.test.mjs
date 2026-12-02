import assert from "node:assert/strict";
import test from "node:test";

import {
  DEFAULT_SOFT_LIMITS,
  KEYPAD_REGISTRY,
  MemoryCapabilitiesStorage,
  SUPPORTED_LOCALES,
  contrastRatio,
  createCapabilitiesStore,
  formatKeyAccessibilityLabel,
  formatLocalizedNumberDisplay,
  getLocaleCopy,
  getMathFieldSpokenText,
  isRtlLocale,
  latexToSpokenText,
  meetsWcagAA,
  mountWebKeypad,
  resetKeypadSessionPage,
} from "../src/stepsolver/web_assets/keypad.mjs";

const WEB_THEME_CONTRAST_PAIRS = [
  { name: "light ink on bg", foreground: "#18191c", background: "#ffffff" },
  { name: "light muted on bg", foreground: "#555963", background: "#ffffff" },
  { name: "light accent text on bg", foreground: "#c91f32", background: "#ffffff" },
  { name: "light white on accent", foreground: "#ffffff", background: "#c91f32" },
  { name: "light ink on operator", foreground: "#18191c", background: "#e9edf4" },
  { name: "light stub on stub bg", foreground: "#555963", background: "#ecedf0" },
  { name: "light error on error wash", foreground: "#bf2435", background: "#fff1f2" },
  { name: "dark ink on bg", foreground: "#f3f4f6", background: "#141518" },
  { name: "dark muted on bg", foreground: "#a4a8b3", background: "#141518" },
  { name: "dark accent text on bg", foreground: "#ff6b78", background: "#141518" },
  { name: "dark accent on toolbar", foreground: "#ff6b78", background: "#1d1e22" },
  { name: "dark white on accent", foreground: "#ffffff", background: "#c91f32" },
  { name: "dark key ink on key bg", foreground: "#f3f4f6", background: "#272930" },
  { name: "dark key ink on operator", foreground: "#f3f4f6", background: "#31343f" },
  { name: "dark stub on stub bg", foreground: "#9499a6", background: "#202228" },
  { name: "dark error on error wash", foreground: "#ff7b88", background: "#351f23" },
];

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
}

test("all Web theme contrast pairs meet WCAG AA >= 4.5:1", () => {
  for (const pair of WEB_THEME_CONTRAST_PAIRS) {
    const ratio = contrastRatio(pair.foreground, pair.background);
    assert.equal(
      meetsWcagAA(pair.foreground, pair.background, Boolean(pair.largeText)),
      true,
      `${pair.name} (${pair.foreground} on ${pair.background}) ratio=${ratio.toFixed(2)}`,
    );
  }
});

test("latexToSpokenText produces readable spoken math and uses MathLive speech when available", () => {
  assert.match(latexToSpokenText("\\frac{x^2-4}{2}=0"), /fraction.*x squared minus 4 over 2 equals 0/i);
  assert.match(latexToSpokenText("\\sqrt{9}"), /square root of 9/i);
  assert.match(latexToSpokenText("\\int_0^\\pi \\sin(x) \\, dx"), /integral.*sine.*x/i);
  assert.equal(
    getMathFieldSpokenText({ spoken: "x equals 2 or x equals negative 2" }, "x=\\pm 2", "en"),
    "x equals 2 or x equals negative 2",
  );
  assert.match(latexToSpokenText("3.14", "fr"), /3,14/);
});

test("every key exposes speech-friendly labels and disabled stubs announce 'not available yet'", () => {
  for (const page of Object.values(KEYPAD_REGISTRY)) {
    for (const keyDef of page) {
      const enabledLabel = formatKeyAccessibilityLabel(
        keyDef,
        { enabled: true, isStub: false, a11yHint: keyDef.a11yHint, a11yStateDisabled: false },
        "en",
      );
      assert.ok(enabledLabel.length > 0, `${keyDef.id} should have non-empty spoken label`);

      const stubLabel = formatKeyAccessibilityLabel(
        keyDef,
        { enabled: false, isStub: true, a11yHint: `${keyDef.a11yLabel}: not available yet`, a11yStateDisabled: true },
        "en",
      );
      assert.match(stubLabel, /not available yet/);
    }
  }
});

test("locale decimal displays ',' in fr/de/es while keypad ALWAYS inserts '.'", async () => {
  resetKeypadSessionPage();
  const doc = new FakeDocument();
  const root = doc.createElement("div");
  const executed = [];
  const store = createCapabilitiesStore({
    storage: new MemoryCapabilitiesStorage(),
    fetcher: async () => ({
      schema_version: 2,
      engine_version: "1.0.0",
      limits: DEFAULT_SOFT_LIMITS,
      features: { arith: true },
    }),
  });
  await store.refresh();

  const controller = mountWebKeypad({
    container: root,
    store,
    doc,
    locale: "fr",
    onExecuteAction: (action) => executed.push(action),
  });

  const decimalBtn = root.querySelectorAll((el) => el.dataset.keyId === "decimal")[0];
  assert.ok(decimalBtn);
  assert.equal(decimalBtn.children[0].textContent, ",");
  decimalBtn.dispatch("click");
  assert.deepEqual(executed[0], { kind: "insertTemplate", latex: "." });

  assert.equal(formatLocalizedNumberDisplay("Answer: 12.75", "de"), "Answer: 12,75");
  assert.equal(formatLocalizedNumberDisplay("Answer: 12.75", "en"), "Answer: 12.75");
  controller.destroy();
});

test("keypad keeps dir='ltr' in RTL locale 'ar' and announces page switches", async () => {
  resetKeypadSessionPage();
  const doc = new FakeDocument();
  const root = doc.createElement("div");
  const hapticsFired = [];
  const store = createCapabilitiesStore({
    storage: new MemoryCapabilitiesStorage(),
    fetcher: async () => ({
      schema_version: 2,
      engine_version: "1.0.0",
      limits: DEFAULT_SOFT_LIMITS,
      features: { arith: true, frac_sqrt_pow: false },
    }),
  });
  await store.refresh();

  for (const locale of SUPPORTED_LOCALES) {
    const copy = getLocaleCopy(locale);
    assert.equal(isRtlLocale(locale), copy.dir === "rtl");
  }

  const controller = mountWebKeypad({
    container: root,
    store,
    doc,
    locale: "ar",
    handedness: "left",
    reducedMotion: true,
    hapticsEnabled: true,
    onExecuteAction: () => {},
    onHaptic: (kind) => hapticsFired.push(kind),
  });

  assert.equal(root.dataset.handedness, "left");
  assert.equal(root.dataset.reducedMotion, "true");
  const grid = root.querySelectorAll((el) => el.classList.contains("keypad-grid"))[0];
  assert.equal(grid.getAttribute("dir"), "ltr");

  controller.setActivePage("calculus");
  const liveRegion = root.querySelectorAll((el) => el.classList.contains("sr-only"))[0];
  assert.match(liveRegion.textContent, /التفاضل والتكامل/);

  controller.setHandedness("right");
  assert.equal(root.dataset.handedness, "right");

  const intBtn = root.querySelectorAll((el) => el.dataset.keyId === "int_dx")[0];
  assert.ok(intBtn);
  intBtn.dispatch("click");
  assert.equal(hapticsFired.length, 1);

  controller.destroy();
});
