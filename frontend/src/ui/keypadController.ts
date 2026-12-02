import {
  formatKeyAccessibilityLabel,
  getLocaleCopy,
  getLocalizedKeyDisplayText,
  type SupportedLocale,
} from "../a11y/locale";
import type { HandednessMode } from "../a11y/preferences";
import { evaluateKeyState, handleKeyPress } from "../capabilities/gating";
import type { CapabilitiesSnapshot, CapabilitiesStore } from "../capabilities/store";
import { createHoldRepeatController } from "../keypad/holdRepeat";
import { KEYPAD_REGISTRY } from "../keypad/registry";
import { getLastKeypadPage, setLastKeypadPage } from "../keypad/sessionState";
import { KEYPAD_PAGES, type KeyAction, type KeyDef, type KeypadPageId } from "../keypad/types";
import { FEATURE_IDS, type FeatureId } from "../types/generated/contracts";
import { createKeyGlyphElement } from "./glyphs";

const LONG_PRESS_DELAY_MS = 420;
const TOAST_DURATION_MS = 2200;

export type KeypadHapticKind = "tap" | "longPress" | "stub";

export interface MountWebKeypadOptions {
  readonly container: HTMLElement;
  readonly store: CapabilitiesStore;
  readonly doc?: Document;
  readonly initialPage?: KeypadPageId;
  readonly showDevControls?: boolean;
  readonly locale?: SupportedLocale;
  readonly handedness?: HandednessMode;
  readonly reducedMotion?: boolean;
  readonly hapticsEnabled?: boolean;
  readonly onExecuteAction: (action: KeyAction, keyDef: KeyDef) => void;
  readonly onPageChange?: (page: KeypadPageId) => void;
  readonly onStubPress?: (keyDef: KeyDef, message: string) => void;
  readonly onHaptic?: (kind: KeypadHapticKind) => void;
}

export interface WebKeypadController {
  getActivePage(): KeypadPageId;
  setActivePage(page: KeypadPageId): void;
  isVisible(): boolean;
  setVisible(visible: boolean): void;
  setLocale(locale: SupportedLocale): void;
  setHandedness(handedness: HandednessMode): void;
  setReducedMotion(reduced: boolean): void;
  setHapticsEnabled(enabled: boolean): void;
  destroy(): void;
}

export function mountWebKeypad(options: MountWebKeypadOptions): WebKeypadController {
  const doc = options.doc ?? options.container.ownerDocument;
  const root = options.container;

  let activePage: KeypadPageId = options.initialPage ?? getLastKeypadPage();
  let visible = true;
  let activeLocale: SupportedLocale = options.locale ?? "en";
  let activeHandedness: HandednessMode = options.handedness ?? "default";
  let activeReducedMotion = options.reducedMotion ?? false;
  let activeHapticsEnabled = options.hapticsEnabled ?? false;
  let popoverKey: KeyDef | null = null;
  let toastText: string | null = null;
  let toastTimer: ReturnType<typeof setTimeout> | null = null;
  let devPanelOpen = false;
  let destroyed = false;

  let snapshot: CapabilitiesSnapshot = options.store.getSnapshot();
  const activeHoldController = createHoldRepeatController();
  let activeLongPressTimer: ReturnType<typeof setTimeout> | null = null;
  let lastPointerInsertion: { readonly keyId: string; readonly at: number } | null = null;

  const fireHaptic = (kind: KeypadHapticKind): void => {
    if (activeHapticsEnabled) {
      options.onHaptic?.(kind);
    }
  };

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

  const localeCopy = () => getLocaleCopy(activeLocale);

  const tabBar = doc.createElement("div");
  tabBar.className = "keypad-tabs";
  tabBar.setAttribute("role", "tablist");
  tabBar.setAttribute("aria-label", localeCopy().ui.keypadPagesLabel);
  // Keep math keypad tab order & numeric layout left-to-right even in RTL UIs.
  tabBar.setAttribute("dir", "ltr");

  const statusLive = doc.createElement("div");
  statusLive.className = "keypad-toast hidden";
  statusLive.setAttribute("role", "status");
  statusLive.setAttribute("aria-live", "polite");

  const gridEl = doc.createElement("div");
  gridEl.className = "keypad-grid";
  gridEl.setAttribute("dir", "ltr");

  const popoverEl = doc.createElement("div");
  popoverEl.className = "keypad-popover hidden";
  popoverEl.setAttribute("role", "menu");
  popoverEl.setAttribute("dir", "ltr");

  const devDrawerEl = doc.createElement("div");
  devDrawerEl.className = "keypad-dev-drawer hidden";

  const announceEl = doc.createElement("span");
  announceEl.className = "sr-only";
  announceEl.setAttribute("aria-live", "polite");

  root.replaceChildren(tabBar, statusLive, gridEl, popoverEl, devDrawerEl, announceEl);
  root.dataset["page"] = activePage;
  root.dataset["handedness"] = activeHandedness;
  root.dataset["reducedMotion"] = String(activeReducedMotion);

  const triggerKey = (keyDef: KeyDef): void => {
    if (keyDef.action.kind === "navigatePage") {
      fireHaptic("tap");
      setActivePage(keyDef.action.page);
      return;
    }
    handleKeyPress(
      keyDef,
      snapshot.capabilities,
      {
        onExecute: (action, executedKey) => {
          fireHaptic("tap");
          options.onExecuteAction(action, executedKey);
        },
        onStubPress: (stubKey, hint) => {
          fireHaptic("stub");
          const localizedHint =
            activeLocale === "en"
              ? hint
              : formatKeyAccessibilityLabel(
                  stubKey,
                  { enabled: false, isStub: true, a11yHint: hint, a11yStateDisabled: true },
                  activeLocale,
                );
          showToast(localizedHint);
          options.onStubPress?.(stubKey, localizedHint);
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
    fireHaptic("longPress");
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

    const speechLabel = formatKeyAccessibilityLabel(keyDef, evaluation, activeLocale);
    btn.setAttribute("aria-label", speechLabel);
    btn.title = evaluation.isStub ? speechLabel : evaluation.a11yHint;
    if (inPopover) {
      btn.setAttribute("role", "menuitem");
    }

    const localizedLabel = {
      ...keyDef.label,
      text: getLocalizedKeyDisplayText(keyDef, activeLocale),
    };
    btn.append(createKeyGlyphElement(doc, localizedLabel));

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
    const copy = localeCopy();
    tabBar.setAttribute("aria-label", copy.ui.keypadPagesLabel);
    const nodes: HTMLElement[] = [];
    for (const pageId of KEYPAD_PAGES) {
      const selected = pageId === activePage;
      const tab = doc.createElement("button");
      tab.type = "button";
      tab.className = selected ? "keypad-tab is-active" : "keypad-tab";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", String(selected));
      tab.setAttribute("aria-label", copy.pages[pageId].spoken);
      tab.dataset["page"] = pageId;
      tab.tabIndex = selected ? 0 : -1;
      tab.textContent = copy.pages[pageId].short;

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
    const copy = localeCopy();
    const keys = KEYPAD_REGISTRY[activePage];
    gridEl.dataset["page"] = activePage;
    gridEl.setAttribute("role", "tabpanel");
    gridEl.setAttribute("aria-label", copy.pages[activePage].spoken);
    gridEl.setAttribute("dir", "ltr");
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
    const copy = localeCopy();
    announceEl.textContent = `${copy.pages[page].spoken} ${copy.pageSelectedAnnouncement}`;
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

  function setLocale(nextLocale: SupportedLocale): void {
    activeLocale = nextLocale;
    renderTabs();
    renderGrid();
    renderPopover();
  }

  function setHandedness(nextHandedness: HandednessMode): void {
    activeHandedness = nextHandedness;
    root.dataset["handedness"] = nextHandedness;
  }

  function setReducedMotion(nextReduced: boolean): void {
    activeReducedMotion = nextReduced;
    root.dataset["reducedMotion"] = String(nextReduced);
  }

  function setHapticsEnabled(nextEnabled: boolean): void {
    activeHapticsEnabled = nextEnabled;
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
    setLocale,
    setHandedness,
    setReducedMotion,
    setHapticsEnabled,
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
