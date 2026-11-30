# Branch ownership

This repository keeps the solver engine on the `main` branch and moves the browser UI to the
`web-runtime` branch. The engine branch is intentionally limited to the core `stepsolver` package,
its parser, solver, derivation logic, and documentation for the engine contract. Browser-specific
runtime code, frontend assets, and UI-only tests live on `web-runtime` so they do not affect the
library-only import path.

- `main`: engine-only package and core tests
- `web-runtime`: browser runtime and generated frontend assets for the JSON contract
- `app-integration`: optional branch for app-specific contract work when a host app needs a custom
  adapter around the engine result schema
