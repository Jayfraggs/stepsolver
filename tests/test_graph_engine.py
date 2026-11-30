from pathlib import Path

import pytest

from stepsolver import GraphScene, Solver, Viewport


@pytest.fixture
def solver() -> Solver:
    return Solver()


def test_line_graph_scene(solver: Solver) -> None:
    scene = solver.graph("2*x+1", Viewport(x_min=-5, x_max=5, y_min=-10, y_max=12))
    assert isinstance(scene, GraphScene)
    assert scene.series
    assert all(segment for segment in scene.series[0].segments)


def test_rational_graph_breaks_at_pole(solver: Solver) -> None:
    scene = solver.graph("1/(x-2)", Viewport(x_min=-5, x_max=5, y_min=-10, y_max=10))
    assert len(scene.series[0].segments) >= 2


def test_hole_is_marked(solver: Solver) -> None:
    scene = solver.graph("(x^2-1)/(x-1)", Viewport(x_min=-5, x_max=5, y_min=-5, y_max=10))
    assert "hole" in {marker.kind for marker in scene.markers}


def test_svg_json_exports_and_round_trip(solver: Solver) -> None:
    scene = solver.graph("x^2", Viewport(x_min=-5, x_max=5, y_min=-5, y_max=25))
    svg = solver.graph_svg(scene)
    document = solver.graph_json(scene)
    assert svg.startswith("<svg")
    assert '"version":1' in document
    assert solver.graph_from_json(document) == scene


def test_cli_graph_svg(capsys) -> None:
    from stepsolver.cli import main

    output = Path("graph_test_output.svg")
    try:
        assert main(["graph", "--svg", str(output), "x^2"]) == 0
        assert output.read_text(encoding="utf-8").startswith("<svg")
        assert str(output) in capsys.readouterr().out
    finally:
        output.unlink(missing_ok=True)
