#!/usr/bin/env bash
set -euo pipefail

npm run premerge --prefix frontend
poetry check
poetry run ruff check src/stepsolver/web.py src/stepsolver/web_entry.py src/stepsolver/web_graph.py tests/test_web*.py tests/test_mathjson_conformance.py tests/test_editor_contract.py
poetry run mypy src/stepsolver/web*.py tests/test_web*.py tests/test_mathjson_conformance.py tests/test_editor_contract.py
poetry run pyright src/stepsolver/web*.py tests/test_web*.py tests/test_mathjson_conformance.py tests/test_editor_contract.py
poetry run ty check src/stepsolver/web.py src/stepsolver/web_entry.py src/stepsolver/web_graph.py tests/test_web*.py tests/test_mathjson_conformance.py tests/test_editor_contract.py
poetry run pytest -o addopts="" -q tests/test_web_capabilities.py tests/test_web_entry.py tests/test_editor_contract.py tests/test_mathjson_conformance.py tests/test_web_preview.py tests/test_web_steps_history.py tests/test_web_perf_offline.py tests/test_web_a11y_locale.py tests/test_web_e2e_qa.py tests/test_web_graph.py tests/test_web.py
git diff --check
