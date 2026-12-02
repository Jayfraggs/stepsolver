import { KEYPAD_PAGES, type KeypadPageId } from "./types";

const SESSION_KEY = "stepsolver:keypad-page";
let memoryFallbackPage: KeypadPageId = "basic";

export function isKeypadPageId(value: string): value is KeypadPageId {
  return (KEYPAD_PAGES as readonly string[]).includes(value);
}

export function getLastKeypadPage(): KeypadPageId {
  if (typeof window !== "undefined") {
    try {
      const saved = window.sessionStorage.getItem(SESSION_KEY);
      if (saved && isKeypadPageId(saved)) {
        return saved;
      }
    } catch {
      // Storage may be unavailable in privacy-restricted contexts.
    }
  }
  return memoryFallbackPage;
}

export function setLastKeypadPage(page: KeypadPageId): void {
  memoryFallbackPage = page;
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage.setItem(SESSION_KEY, page);
    } catch {
      // Ignore storage failures.
    }
  }
}

export function resetKeypadSessionPage(): void {
  memoryFallbackPage = "basic";
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {
      // Ignore storage failures.
    }
  }
}
