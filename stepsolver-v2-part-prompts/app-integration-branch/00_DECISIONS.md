# Decisions D1–D10 (from the app's engine work list) — recommended defaults

Apply the **recommended default** unless the owner overrides it. Record every decision in
`docs/decisions/NNNN-*.md`, then encode it in the golden file and `docs/mathjson-contract.md`.

| # | Decision | Recommended default | Where applied |
|---|---|---|---|
| D1 | Granularity of the `trig` flag | Add FeatureId `trig_reciprocal` (cot sec csc, arccot arcsec arccsc, coth sech csch). `trig` = sin cos tan only. Tell the app team (one-line FeatureId + key-mapping change) | 29, 35 |
| D2 | Status of infinite limits | One-sided infinite limit = `exact` result `oo`/`-oo`; a two-sided limit whose sides disagree, or that does not exist = `divergent`. Update golden `limit_02/03` to match | 20, 33 |
| D3 | `e` letter vs constant | `e` = Euler's constant (MathJSON `ExponentialE`); document it | 06, 30 |
| D4 | `2+2=4` (no variable) | Return a truth check (`True`/`False`) instead of an error; `result_kind = relation` | 10, 30 |
| D5 | Multi-unknown single equation (`x+y=5`) | Honour `options.variable`. Otherwise: one symbol -> it; several -> `x` if present, else the alphabetically first; the others are parameters. Document and add golden cases | 10, 30 |
| D6 | Angle mode | `options.angle_mode` accepts only `"rad"` in v1; `"deg"` -> `invalid_input`. Degrees only through the `°`/DMS markers converted at parse time | 06, 12, 30 |
| D7 | Verification semantics for `solve` | Substitution proves soundness only. Return `verified: null` + a note unless completeness is provable (e.g. polynomial degree count) | 32 |
| D8 | Home of `golden_cases.json` | The engine repo: `tests/golden/golden_cases.json` (the app copies it on every upgrade) | 33 |
| D9 | `request_bytes` (4096) vs MathJSON size | Measure real MathJSON sizes for the keypad templates; measure the limit after normalisation, or raise it with evidence. Expose via `capabilities().limits` | 31 |
| D10 | Undefined keys: `□V□`, `list`, `sequence`, `rad`, percent, mixed numbers | `□V□`, `list`, `sequence` = **permanent stubs** (flags stay false) unless the owner defines them; `rad` = no-op marker; percent and mixed numbers are defined (Parts 04, 30); subscripts = indexed symbols | 04, 30, 35 |
