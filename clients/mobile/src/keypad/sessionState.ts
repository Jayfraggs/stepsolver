import { KEYPAD_PAGES, type KeypadPageId } from "./types";

let lastSessionPage: KeypadPageId = "basic";

export function isKeypadPageId(value: string): value is KeypadPageId {
  return (KEYPAD_PAGES as readonly string[]).includes(value);
}

export function getLastKeypadPage(): KeypadPageId {
  return lastSessionPage;
}

export function setLastKeypadPage(page: KeypadPageId): void {
  lastSessionPage = page;
}

export function resetKeypadSessionPage(): void {
  lastSessionPage = "basic";
}
