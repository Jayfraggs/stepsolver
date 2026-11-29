# M04 — Editor bridge (MathLive in a WebView)

**Goal:** a robust, versioned bridge between the native keypad and the MathLive editor. **Depends on:** M01.

## Setup
- One WebView instance, preloaded and reused; MathLive and compute-engine assets bundled locally; no remote navigation
  (`originWhitelist` locked, no file access beyond bundled assets).
- Disable the system keyboard and MathLive's virtual keyboard (`mathVirtualKeyboardPolicy: "manual"`, input mode none).
- Multi-row editor: Enter adds a row, rows can be deleted, max rows from `capabilities().limits` (default 8).

## Protocol v1 (JSON messages with `v`, `id`, `type`, `payload`; acknowledgements by `id`)
- RN -> WebView: `insert{latex}` (selection and placeholders), `command{name}` (move left/right, delete backward, next/previous
  placeholder, undo, redo, clear), `newRow`, `deleteRow`, `focusRow{index}`, `setContent{rows}`, `getContent`.
- WebView -> RN: `ready{mathliveVersion, bridgeVersion}`, `content{rows:[{latex, mathjson, hasError, incomplete}], activeRow}`,
  `focus`, `error`, `log`.
- Debounce `content` events (about 50–100 ms idle) and compute MathJSON only on idle to keep typing smooth. Reject or log messages
  with an unknown protocol version.

## Robustness
WebView crash or reload restores the last content; messages queued until `ready`; large expressions do not freeze the UI;
pasting plain text/LaTeX is optional and sanitised; no `eval` on message payloads.

## Tests
Protocol unit tests with a fake WebView harness; reconnect/restore tests; ordering and ack tests; a device test that types
through the keypad and reads `content` back.

## Acceptance
Keypad commands reliably edit the multi-row editor; MathJSON and LaTeX come back per row; no system keyboard ever appears.
