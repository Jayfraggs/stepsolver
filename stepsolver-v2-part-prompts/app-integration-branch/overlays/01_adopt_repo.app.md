# Overlay for Part 01 — `app-integration` branch only

- Keep `mathjson.py` on `main`: it is the app's input adapter (Parts 30–31 extend it on this branch).
- The app installs the package by git tag from this branch, so a PyPI name check is only needed if you ever publish.
- Confirm the package installs from the git URL in a clean venv **without** web extras (finished in Part 29).
- Create the `app-integration` branch from `main` right after the Part 01 baseline, following `00_BRANCH_SETUP.md`.
