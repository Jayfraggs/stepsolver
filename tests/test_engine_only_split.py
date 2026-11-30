"""The main branch should remain engine-only and avoid web-framework imports."""

from __future__ import annotations

from pathlib import Path


def test_no_web_framework_imports_in_src() -> None:
    """The engine package must not import web frameworks or the browser shell."""
    root = Path(__file__).resolve().parents[1]
    src = root / "src" / "stepsolver"
    forbidden = (
        "fastapi",
        "uvicorn",
        "pydantic",
        "stepsolver.web",
        "stepsolver.web_entry",
        "stepsolver.browser",
    )

    offenders: list[str] = []
    for file_path in sorted(src.rglob("*.py")):
        text = file_path.read_text(encoding="utf-8")
        if any(token in text for token in forbidden):
            offenders.append(str(file_path.relative_to(root)))

    assert not offenders, f"web framework imports remain in: {offenders}"
