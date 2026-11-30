# Part 06 — Parser upgrades and scientific-calculator context

**Goal:** Photomath-like input tolerance and a proper evaluation context.
**Depends on:** 02.

## Parser upgrades (typed text only; no OCR)
- **Implicit multiplication** with explicit, documented rules: `2x`, `3(x+1)`, `(a)(b)`, `2sin(x)`, `xy` handling
  (decide: multi-letter identifiers are functions/constants only if known; otherwise split into single-letter
  products — document and test the ambiguity `ab` vs `a*b`).
- Unicode and typographic input: `x²`, `x³`, `√`, `∛`, `π`, `×`, `÷`, `−`, `°`, `′ ″` (DMS), `≤ ≥ ≠`, `∞`, fraction
  glyphs (`½`, `⅓`), superscript exponents, `%` as postfix percent.
- Mixed numbers via an unambiguous form (`mixed(2,1,3)` and the glyph form `2⅓`); `2 1/3` only in an explicit
  number-mode.
- Absolute value `|x|`, factorial `n!`, permutation/combination shorthands, interval notation input.
- Degree literal: `sin(180°)` converts correctly independent of the angle mode (test G-08).
- Helpful `ParseError` with column positions and "did you mean" suggestions chosen from a fixed list.
- Input limits (length, nesting depth) with `limit_exceeded` errors.

## Calculator context
- `EvalContext`: `angle_mode`, `precision`, `number_format` (exact, decimal, scientific), variables, `ans`
  memory (previous result).
- **Exact-first:** rational/radical/pi/e symbolic; numeric fallback via mpmath at requested precision.
- Functions: trig/inverse/hyperbolic, `exp`, `ln`, `log` and `log_b`, `sqrt`, `root(n,x)`, `abs`, `floor`,
  `ceil`, `round`, `mod`, `factorial`, `gamma`, `nPr`, `nCr`, `min`, `max`, constants `pi`, `e`, `i`, `phi`.
- Real vs complex semantics: `sqrt(-1)` is `undefined` in real mode with an explanation, `i` in complex mode.
- Overflow/underflow and huge-exponent guards (`limit_exceeded`, not a hang).
- Scientific-notation output and significant-figure control.

## Tests
- Parser round-trip/idempotence fuzz (format -> parse -> format), implicit-multiplication matrix of cases,
  malformed-input negatives, no `eval` usage (static test greps for `eval`/`exec`).
- Calculator cases: degree/radian/gradian grids, `sin(180°)=0` exactly, factorial/gamma, nCr/nPr identities,
  precision settings 5/15/50 digits.

## Acceptance
Capability matrix "scientific calculator" row demonstrated; parser grammar documented in `docs/syntax.md`.
