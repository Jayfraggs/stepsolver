# Part 05 — Units and conversions

**Goal:** deterministic unit conversion with dimensional-analysis steps (no external units library).
**Depends on:** 04.

## Build
- Unit registry (table-driven, versioned): dimensions as exponent vectors over length, mass, time, temperature,
  amount, current, luminous intensity; base/derived SI units and prefixes; US customary and common non-SI
  (inch, foot, yard, mile, ounce, pound, gallon, litre, minute, hour, day, knot, acre, hectare, etc.).
  Conversion factors stored as exact rationals with a documented source note.
- Categories at minimum: length, area, volume, mass, time, speed, temperature, pressure, energy, power,
  angle (links to Part 12), data size (decimal vs binary prefixes stated explicitly).
- **Affine temperature** (C/F/K/R) handled separately from multiplicative conversions.
- Syntax: `convert(5 km/h, m/s)`; compound and squared units (`m^2`, `kg*m/s^2`); unit arithmetic
  (add compatible units, multiply/divide producing derived units); unit simplification.
- Steps: multiply by conversion factors written as fractions equal to 1, show unit cancellation, then the
  arithmetic; compound conversions chain factors in a sensible order.
- Incompatible dimensions -> `error`/`undefined` with an explanation naming both dimensions.
- Significant-figure option: when requested, round and state the rule.
- `explain` shows exact rational result and decimal.

## Tests
- Round-trip conversions within and across systems; dimension-mismatch cases; temperature edge cases (absolute
  zero, negative values, differences vs absolute readings); prefix handling (`mm`, `Mm`, `µm`, `ms` vs `m*s`
  ambiguity decided and documented).
- Property: converting A->B->A returns the original exactly (rationals).

## Acceptance
Unit conversion usable from the CLI and `convert()` API, documented, and listed in the capability matrix.
