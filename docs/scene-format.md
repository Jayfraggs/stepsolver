# Visual Learning Scene Format (`version: 1`)

StepSolver's visual learning module ([`scenes.py`](../src/stepsolver/scenes.py)) emits deterministic, data-only, versioned scene descriptors for interactive math visuals and reduced-motion step animations.

## Core Design Rules

- **Semantic roles & relative geometry only:** No hex/named colors or pixel dimensions appear in scene payloads. Elements carry semantic roles (`"positive"`, `"negative"`, `"highlight"`, `"neutral"`, `"removed"`) and relative normalized or unit-grid coordinates (`x`, `y`, `width`, `height`).
- **Opt-in generation (`include_scenes`):** `Solver.solve(...)` and `solve_payload(...)` never generate visual scenes by default (and never in `RESULT_ONLY` mode) unless `SolveOptions(include_scenes=True)` or `solve_payload(result, include_scenes=True)` is passed.
- **No fabricated animations:** `build_step_animation(result)` returns `None` for unsolved, unsupported, empty, or opaque backend fallback results.
- **Deterministic JSON & SVG snapshots:** `visual_scene_json(scene)` uses `sort_keys=True`, `separators=(",", ":")`, and `allow_nan=False`; `visual_scene_from_json` round-trips every scene cleanly; `visual_scene_svg` renders a monochrome semantic SVG snapshot per scene kind.

---

## Scene Types

### 1. `FractionBarScene` (`scene_kind: "fraction_bar"`)
Covers equivalent fractions, common denominators, `+`, `-`, `*`, `/`, and fraction-to-decimal conversion on a number line.

- `version: int` (`1`), `scene_kind: "fraction_bar"`, `operation: str`, `expression: str`, `result_fraction: str`
- `bars: tuple[FractionBar, ...]` — each bar (`label`, `numerator`, `denominator`, `row_index`, `unit_count`) contains `FractionSegment` items (`index`, `x`, `width`, `role`, `label`) whose active widths sum exactly to $|\text{numerator} / \text{denominator}|$.
- `area_cells: tuple[FractionAreaCell, ...]` — $1 \times 1$ unit grid cells (`row`, `col`, `x`, `y`, `width`, `height`, `role`) for `"multiply"`, whose shaded area equals the product magnitude.
- `decimal_value: float | None` — decimal value for `"decimal"` mode.
- `number_line: NumberLineScene | None` — exact value marker on a number line for `"add"`, `"subtract"`, `"divide"`, and `"decimal"`.

### 2. `AlgebraTilesScene` (`scene_kind: "algebra_tiles"`)
Covers integer polynomials up to degree 2 in `"represent"`, `"factor_rectangle"`, and `"complete_the_square"` modes.

- `version: int` (`1`), `scene_kind: "algebra_tiles"`, `mode: str`, `variable: str`, `expression: str`
- `x2_count: int`, `x_count: int`, `unit_count: int`
- `tiles: tuple[AlgebraTile, ...]` — each tile has `tile_type` (`"x2"`, `"x"`, `"1"`), `role`, `x`, `y`, `width`, `height`, and `orientation` (`"square"`, `"horizontal"`, `"vertical"`).
- `factor_width: str | None`, `factor_height: str | None` — factor labels for `"factor_rectangle"`.
- `completed_square: str | None`, `added_zero_pairs: int` — completed-square form and zero-pair count for `"complete_the_square"`.
- **Symbolic consistency invariant:** Checked at construction and via `verify_algebra_tiles_consistency(scene)` so signed tile counts always equal the polynomial coefficients symbolically.

### 3. `EquationBalanceScene` (`scene_kind: "equation_balance"`)
Step-by-step balance-scale states paired to linear equation derivations (`equation`, `variable`).

- `version: int` (`1`), `scene_kind: "equation_balance"`, `equation: str`, `variable: str`
- `states: tuple[BalanceScaleState, ...]` — each state carries `step_number`, `rule`, `operation_label`, `left_expression`, `right_expression`, `left_items: tuple[BalanceItem, ...]`, `right_items: tuple[BalanceItem, ...]`, and `tilt: float` (`0.0` when balanced). Each `BalanceItem` has `label`, `kind` (`"variable"`, `"constant"`, `"operation"`), `coefficient`, and semantic `role`.

### 4. `GraphTransformationScene` (`scene_kind: "graph_transformation"`)
Reuses Part 15 [`GraphKeyframe`](../src/stepsolver/graph_params.py) (`transformation_keyframes`) for shifts, stretches, and reflections.

- `version: int` (`1`), `scene_kind: "graph_transformation"`, `base_expression: str`, `transformation: str`
- `keyframes: tuple[GraphKeyframe, ...]`
- `static_end_frame: GraphScene` — final reduced-motion frame.

### 5. `GeometryConstructionScene` (`scene_kind: "geometry_construction"`)
Reuses Part 18 [`GeometryScene`](../src/stepsolver/graph_geometry.py) and `ConstructionStep` (`triangle_sss`, `rectangle`, `regular_polygon`, `circle`).

- `version: int` (`1`), `scene_kind: "geometry_construction"`, `shape: str`
- `graph_scene: GraphScene`, `geometry_scene: GeometryScene`, `construction: tuple[ConstructionStep, ...]`

### 6. `NumberLineScene` (`scene_kind: "number_line"`)
Reuses Part 15 [`NumberLineScene`](../src/stepsolver/graph_model.py) (`number_line_visual_scene`) for numeric comparisons (`"3/4 > 2/3"`), interval notation (`"[1, 5)"`, `"(-oo, 3]"`), and single-variable inequalities (`"2*x - 1 <= 5"`).

### 7. `StepAnimation` (`scene_kind: "step_animation"`)
Keyframe timeline derived strictly **1:1 from verified `SolutionStep` entries**.

- `version: int` (`1`), `scene_kind: "step_animation"`, `source: str`
- `keyframes: tuple[StepKeyframe, ...]` — each frame carries `step_number` (`1..N`), `rule`, normalized `t` (`0.0..1.0`), `explanation`, `before_ascii`, `after_ascii`, `static_end_state: StepFrameState` (`label`, `expression_ascii`, `role`), and optional `scene_ref`. Verified via `verify_step_animation_integrity(animation, result)`.
