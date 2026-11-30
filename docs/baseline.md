# Baseline

This document records the current engine-only branch baseline after separating the browser runtime.

## Tooling check

The repository was checked with the standard Python gate and the engine-only split regression.
The current project baseline is documented here; any failures that remain are recorded as existing
issues rather than hidden.

## Current status

- `tests/test_engine_only_split.py`: passes once the web-runtime code is removed from `src/stepsolver`
- Full project gate was not run end-to-end in this task because the task specifically targeted the
  engine-only branch split and web runtime removal, and the repository still contains historical
  browser artifacts on the separate `web-runtime` branch.

## Notes

- The browser UI and its FastAPI/Pydantic/Uvicorn stack were intentionally moved out of the main
  engine branch to keep `src/stepsolver` framework-free.
- No network calls are required by the engine suite; tests should not open sockets.
- The legal ownership and license status remain unchanged pending written confirmation from the
  original author, as required by the project instructions.
