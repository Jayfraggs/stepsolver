# Trigonometry and angles

## Angle modes

Degrees, radians, and gradians are supported for angle conversion. Degree literals such as `180°` remain exact and are converted to `pi` radians independently of the selected calculator angle mode.

Special angles use exact rational multiples of `pi`. Inverse trig functions use principal ranges:

- `asin`: `[-pi/2, pi/2]`
- `acos`: `[0, pi]`
- `atan`: `(-pi/2, pi/2)`

## Identity rules

The supported identity family includes reciprocal, quotient, Pythagorean, double-angle, half-angle, sum/difference, and product-to-sum transformations, together with exact constant normalization for rationalized reciprocal trig values (`sec`/`csc`), trig-of-inverse-trig reductions, arctangent linear combinations, hyperbolic functions of rational logarithms, and real logarithmic forms for inverse hyperbolic constants. Identity proving is deterministic and depth-bounded. A failed proof returns `unsupported` rather than inventing a derivation.

## Triangles

The triangle toolkit validates side lengths with the triangle inequality. It supports right-triangle area, included-angle area, Heron's formula, and SSA law-of-sines classification. SSA returns zero, one, or two valid branches when the geometry permits ambiguity.
