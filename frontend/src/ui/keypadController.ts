import { evaluateKeyState, handleKeyPress } from "../capabilities/gating";
import type { CapabilitiesSnapshot, CapabilitiesStore } from "../capabilities/store";
import { createHoldRepeatController } from "../keypad/holdRepeat";
import { KEYPAD_REGISTRY } from "../keypad/registry";
import { getLastKeypadPage, setLastKeypadPage } from "../keypad/sessionState";
import { KEYPAD_PAGES, type KeyAction, type KeyDef, type KeypadPageId } from "../keypad/types";
import { FEATURE_IDS, type FeatureId } from "../types/generated/contracts";
import { createKeyGlyphElement } from "./glyphs";

const PAGE_LABELS: Readonly<Record<KeypadPageId, { readonly short: string; readonly spoken: string }>> = {
  basic: { short: "123", spoken: "Basic keypad page" },
  functions: { short: "f(x)", spoken: "Functions keypad page" },
  trig: { short: "sin", spoken: "Trigonometry keypad page" },
  calculus: { short: "∫ dx", spoken: "Calculus keypad page" },
};

const LONG_PRESS_DELAY_MS = 420;
const TOAST_DURATION_MS = 2200;

export interface MountWebKeypadOptions {
  readonly container: HTMLElement;
  readonly store: CapabilitiesStore;
  readonly doc?: Document;
  readonly initialPage?: KeypadPageId;
  readonly showDevControls?: boolean;
  readonly onExecuteAction: (action: KeyAction, keyDef: KeyDef) => void;
  readonly onPageChange?: (page: KeypadPageId) => void;
  readonly onStubPress?: (keyDef: KeyDef, message: string) => void;
}

export interface WebKeypadController {
  getActivePage(): KeypadPageId;
  setActivePage(page: KeypadPageId): void;
  isVisible(): boolean;
  setVisible(visible: boolean): void;
  destroy(): void;
}

export function mountWebKeypad(options: MountWebKeypadOptions): WebKeypadController {
  const doc = options.doc ?? options.container.ownerDocument;
  const root = options.container;

  let activePage: KeypadPageId = options.initialPage ?? getLastKeypadPage();
  let visible = true;
  let popoverKey: KeyDef | null = null;
  let toastText: string | null = null;
  let toastTimer: ReturnType<typeof setTimeout> | null = null;
  let devPanelOpen = false;
  let destroyed = false;

  let snapshot: CapabilitiesSnapshot = options.store.getSnapshot();
  const activeHoldController = createHoldRepeatController();
  let activeLongPressTimer: ReturnType<typeof setTimeout> | null = null;
  let lastPointerInsertion: { readonly keyId: string; readonly at: number } | null = null;

  const clearLongPressTimer = (): void => {
    if (activeLongPressTimer !== null) {
      clearTimeout(activeLongPressTimer);
      activeLongPressTimer = null;
    }
  };

  const clearToastTimer = (): void => {
    if (toastTimer !== null) {
      clearTimeout(toastTimer);
      toastTimer = null;
    }
  };

  const showToast = (message: string): void => {
    toastText = message;
    clearToastTimer();
    renderToast();
    toastTimer = setTimeout(() => {
      toastText = null;
      renderToast();
    }, TOAST_DURATION_MS);
  };

  const tabBar = doc.createElement("div");
  tabBar.className = "keypad-tabs";
  tabBar.setAttribute("role", "tablist");
  tabBar.setAttribute("aria-label", "Keypad pages");

  const statusLive = doc.createElement("div");
  statusLive.className = "keypad-toast hidden";
  statusLive.setAttribute("role", "status");
  statusLive.setAttribute("aria-live", "polite");

  const gridEl = doc.createElement("div");
  gridEl.className = "keypad-grid";

  const popoverEl = doc.createElement("div");
  popoverEl.className = "keypad-popover hidden";
  popoverEl.setAttribute("role", "menu");

  const devDrawerEl = doc.createElement("div");
  devDrawerEl.className = "keypad-dev-drawer hidden";

  const announceEl = doc.createElement("span");
  announceEl.className = "sr-only";
  announceEl.setAttribute("aria-live", "polite");

  root.replaceChildren(tabBar, statusLive, gridEl, popoverEl, devDrawerEl, announceEl);
  root.dataset["page"] = activePage;

  const triggerKey = (keyDef: KeyDef): void => {
    if (keyDef.action.kind === "navigatePage") {
      setActivePage(keyDef.action.page);
      return;
    }
    handleKeyPress(
      keyDef,
      snapshot.capabilities,
      {
        onExecute: options.onExecuteAction,
        onStubPress: (stubKey, hint) => {
          showToast(hint);
          options.onStubPress?.(stubKey, hint);
        },
      },
      snapshot.overrides,
    );
  };

  const closePopover = (): void => {
    if (!popoverKey) {
      return;
    }
    popoverKey = null;
    renderPopover();
  };

  const openPopover = (keyDef: KeyDef): void => {
    if (!keyDef.longPress?.length) {
      return;
    }
    popoverKey = keyDef;
    renderPopover();
  };

  const buildKeyButton = (keyDef: KeyDef, inPopover: boolean): HTMLButtonElement => {
    const evaluation = evaluateKeyState(keyDef, snapshot.capabilities, snapshot.overrides);
    const btn = doc.createElement("button");
    btn.type = "button";
    btn.className = "keypad-key symbol-key";
    btn.dataset["keyId"] = keyDef.id;
    btn.dataset["group"] = keyDef.group;
    if (keyDef.span && keyDef.span > 1 && !inPopover) {
      btn.classList.add("is-wide");
      btn.style.gridColumn = `span ${String(keyDef.span)}`;
    }
    if (keyDef.id === "enter_row") {
      btn.classList.add("is-accent");
    } else if (
      keyDef.group === "operators" ||
      keyDef.group === "editing" ||
      keyDef.group === "relations"
    ) {
      btn.classList.add("is-operator");
    }

    if (evaluation.isStub) {
      btn.classList.add("is-stub");
      btn.setAttribute("aria-disabled", "true");
    } else {
      btn.setAttribute("aria-disabled", "false");
    }

    btn.setAttribute("aria-label", keyDef.a11yLabel);
    btn.title = evaluation.a11yHint;
    if (inPopover) {
      btn.setAttribute("role", "menuitem");
    }

    btn.append(createKeyGlyphElement(doc, keyDef.label));

    const hasAlternates = !inPopover && (keyDef.longPress?.length ?? 0) > 0;
    if (hasAlternates) {
      const indicator = doc.createElement("span");
      indicator.className = "keypad-alt-indicator";
      indicator.setAttribute("aria-hidden", "true");
      btn.append(indicator);
    }

    let didLongPress = false;
    let didRepeat = false;

    btn.addEventListener("pointerdown", (event) => {
      if (event.pointerType === "mouse" && event.button !== 0) {
        return;
      }
      // Keep focus on the MathLive editor and prevent mobile virtual keyboard popups.
      event.preventDefault();
      event.stopPropagation();
      btn.classList.add("is-pressed");
      didLongPress = false;
      didRepeat = false;

      if (keyDef.repeatOnHold && evaluation.enabled) {
        activeHoldController.start(() => {
          didRepeat = true;
          triggerKey(keyDef);
        });
      }

      if (hasAlternates) {
        clearLongPressTimer();
        activeLongPressTimer = setTimeout(() => {
          didLongPress = true;
          activeHoldController.stop();
          openPopover(keyDef);
        }, LONG_PRESS_DELAY_MS);
      }

      if (event.pointerType === "mouse" && !keyDef.repeatOnHold && !hasAlternates) {
        lastPointerInsertion = { keyId: keyDef.id, at: Date.now() };
        triggerKey(keyDef);
      }
    });

    const release = (): void => {
      btn.classList.remove("is-pressed");
      activeHoldController.stop();
      clearLongPressTimer();
    };

    btn.addEventListener("pointerup", release);
    btn.addEventListener("pointercancel", release);
    btn.addEventListener("pointerleave", release);

    btn.addEventListener("contextmenu", (event) => {
      if (!hasAlternates) {
        return;
      }
      event.preventDefault();
      openPopover(keyDef);
    });

    btn.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      if (didLongPress || didRepeat) {
        didLongPress = false;
        didRepeat = false;
        return;
      }
      if (
        lastPointerInsertion &&
        lastPointerInsertion.keyId === keyDef.id &&
        Date.now() - lastPointerInsertion.at < 800
      ) {
        lastPointerInsertion = null;
        return;
      }
      lastPointerInsertion = null;
      if (event.altKey && hasAlternates) {
        openPopover(keyDef);
        return;
      }
      triggerKey(keyDef);
      if (inPopover) {
        closePopover();
      }
    });

    return btn;
  };

  function renderTabs(): void {
    const nodes: HTMLElement[] = [];
    for (const pageId of KEYPAD_PAGES) {
      const selected = pageId === activePage;
      const tab = doc.createElement("button");
      tab.type = "button";
      tab.className = selected ? "keypad-tab is-active" : "keypad-tab";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", String(selected));
      tab.setAttribute("aria-label", PAGE_LABELS[pageId].spoken);
      tab.dataset["page"] = pageId;
      tab.tabIndex = selected ? 0 : -1;
      tab.textContent = PAGE_LABELS[pageId].short;

      tab.addEventListener("pointerdown", (event) => {
        event.preventDefault();
      });
      tab.addEventListener("click", () => {
        setActivePage(pageId);
      });
      tab.addEventListener("keydown", (event) => {
        if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") {
          return;
        }
        event.preventDefault();
        const idx = KEYPAD_PAGES.indexOf(pageId);
        const delta = event.key === "ArrowRight" ? 1 : -1;
        const nextIdx = (idx + delta + KEYPAD_PAGES.length) % KEYPAD_PAGES.length;
        const nextPage = KEYPAD_PAGES[nextIdx];
        if (nextPage) {
          setActivePage(nextPage);
          const nextTab = tabBar.querySelector<HTMLButtonElement>(`[data-page="${nextPage}"]`);
          nextTab?.focus();
        }
      });

      nodes.push(tab);
    }

    if (options.showDevControls) {
      const devBtn = doc.createElement("button");
      devBtn.type = "button";
      devBtn.className = devPanelOpen ? "keypad-dev-toggle is-active" : "keypad-dev-toggle";
      devBtn.setAttribute("aria-expanded", String(devPanelOpen));
      devBtn.setAttribute("aria-label", "Toggle developer capability overrides");
      devBtn.textContent = "Flags";
      devBtn.addEventListener("click", () => {
        devPanelOpen = !devPanelOpen;
        renderTabs();
        renderDevDrawer();
      });
      nodes.push(devBtn);
    }

    tabBar.replaceChildren(...nodes);
  }

  function renderGrid(): void {
    const keys = KEYPAD_REGISTRY[activePage];
    gridEl.dataset["page"] = activePage;
    gridEl.setAttribute("role", "tabpanel");
    gridEl.setAttribute("aria-label", PAGE_LABELS[activePage].spoken);
    gridEl.replaceChildren(...keys.map((keyDef) => buildKeyButton(keyDef, false)));
  }

  function renderToast(): void {
    if (!toastText) {
      statusLive.textContent = "";
      statusLive.classList.add("hidden");
      return;
    }
    statusLive.textContent = toastText;
    statusLive.classList.remove("hidden");
  }

  function renderPopover(): void {
    if (!popoverKey?.longPress?.length) {
      popoverEl.replaceChildren();
      popoverEl.classList.add("hidden");
      return;
    }
    popoverEl.classList.remove("hidden");
    const caption = doc.createElement("span");
    caption.className = "keypad-popover-caption";
    caption.textContent = `${popoverKey.a11yLabel} alternates`;

    const row = doc.createElement("div");
    row.className = "keypad-popover-row";
    row.replaceChildren(...popoverKey.longPress.map((alt) => buildKeyButton(alt, true)));

    const closeBtn = doc.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "keypad-popover-close";
    closeBtn.setAttribute("aria-label", "Close alternate keys");
    closeBtn.textContent = "×";
    closeBtn.addEventListener("click", closePopover);

    popoverEl.replaceChildren(caption, row, closeBtn);
  }

  function renderDevDrawer(): void {
    if (!options.showDevControls || !devPanelOpen) {
      devDrawerEl.replaceChildren();
      devDrawerEl.classList.add("hidden");
      return;
    }
    devDrawerEl.classList.remove("hidden");

    const header = doc.createElement("div");
    header.className = "keypad-dev-header";
    const title = doc.createElement("strong");
    title.textContent = "Dev Capability Overrides";
    const resetBtn = doc.createElement("button");
    resetBtn.type = "button";
    resetBtn.textContent = "Reset";
    resetBtn.addEventListener("click", () => {
      options.store.devOverrides.reset();
    });
    header.append(title, resetBtn);

    const list = doc.createElement("div");
    list.className = "keypad-dev-list";
    for (const featureId of FEATURE_IDS) {
      const btn = doc.createElement("button");
      btn.type = "button";
      const hasOverride = Object.prototype.hasOwnProperty.call(snapshot.overrides, featureId);
      const enabled = snapshot.features[featureId] === true;
      btn.className = hasOverride ? "keypad-dev-chip is-overridden" : "keypad-dev-chip";
      btn.textContent = `${featureId}: ${enabled ? "ON" : "OFF"}`;
      btn.addEventListener("click", () => {
        cycleFeatureOverride(featureId);
      });
      list.append(btn);
    }

    devDrawerEl.replaceChildren(header, list);
  }

  const cycleFeatureOverride = (featureId: FeatureId): void => {
    const hasOverride = Object.prototype.hasOwnProperty.call(snapshot.overrides, featureId);
    const current = snapshot.overrides[featureId];
    if (!hasOverride) {
      options.store.devOverrides.setOverride(featureId, true);
    } else if (current) {
      options.store.devOverrides.setOverride(featureId, false);
    } else {
      options.store.devOverrides.setOverride(featureId, undefined);
    }
  };

  const handleDocKeydown = (event: KeyboardEvent): void => {
    if (event.key === "Escape" && popoverKey) {
      closePopover();
    }
  };

  const handleDocPointerdown = (event: Event): void => {
    if (!popoverKey) {
      return;
    }
    const target = event.target;
    if (target instanceof Node && !popoverEl.contains(target)) {
      closePopover();
    }
  };

  doc.addEventListener("keydown", handleDocKeydown);
  doc.addEventListener("pointerdown", handleDocPointerdown);

  const unsubscribeStore = options.store.subscribe((nextSnapshot) => {
    if (destroyed) {
      return;
    }
    snapshot = nextSnapshot;
    renderGrid();
    renderPopover();
    renderDevDrawer();
  });

  function setActivePage(page: KeypadPageId): void {
    activePage = page;
    setLastKeypadPage(page);
    root.dataset["page"] = page;
    closePopover();
    renderTabs();
    renderGrid();
    announceEl.textContent = PAGE_LABELS[page].spoken;
    options.onPageChange?.(page);
  }

  function setVisible(nextVisible: boolean): void {
    visible = nextVisible;
    root.classList.toggle("is-collapsed", !visible);
    root.setAttribute("aria-hidden", String(!visible));
    if (!visible) {
      closePopover();
      activeHoldController.stop();
      clearLongPressTimer();
    }
  }

  renderTabs();
  renderGrid();
  renderToast();
  renderPopover();
  renderDevDrawer();

  return {
    getActivePage(): KeypadPageId {
      return activePage;
    },
    setActivePage,
    isVisible(): boolean {
      return visible;
    },
    setVisible,
    destroy(): void {
      destroyed = true;
      activeHoldController.stop();
      clearLongPressTimer();
      clearToastTimer();
      unsubscribeStore();
      doc.removeEventListener("keydown", handleDocKeydown);
      doc.removeEventListener("pointerdown", handleDocPointerdown);
    },
  };
}
