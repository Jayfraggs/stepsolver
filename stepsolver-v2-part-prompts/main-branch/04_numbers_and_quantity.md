# Part 04 — Numbers and quantity

**Goal:** an exact-first number toolkit with classroom-style steps.
**Depends on:** 02, 03.

## Operations to implement (each with result provider + explanation provider)
- **Order of operations:** evaluate expressions step by step in the correct order, one operation per step,
  parentheses/powers/roots/multiplication-division/addition-subtraction shown explicitly.
- **Integers and fractions:** add, subtract, multiply, divide; common denominators via LCM, simplification via GCD;
  mixed numbers <-> improper fractions; negative fractions; complex fractions.
- **Decimals:** arithmetic; decimal <-> fraction (terminating and repeating, with repetend notation and detection);
  rounding to places and significant figures (state the rule: half-up vs half-even — pick one and document it).
- **Percent and ratio:** x% of y, percent change, find the whole, convert fraction/decimal/percent.
- **Powers and roots:** integer, negative and rational exponents; simplify radicals (`sqrt(72) = 6*sqrt(2)`),
  nth roots, rationalising denominators (one-term and conjugate forms); keep exact form plus decimal.
- **Comparison:** order numbers (mixed forms) with exact comparison, showing common-denominator or decimal reasoning.
- **Divisibility and primes:** `is_prime`, prime factorisation (factor tree data), divisibility rules,
  **LCM/GCD** via both prime factorisation and Euclid's algorithm (two methods registered with Part 08 later).
- **Scientific notation:** convert, multiply/divide/add/subtract with exponent alignment, normalised output.
- Number-line data (`NumberLinePoints`) for comparisons and fraction positions (data only; Part 25 renders scenes).

## Rules
- Exact `Fraction`/rational arithmetic internally; never go through floats for exact tasks.
- Every result shows exact + (if irrational/repeating) decimal at `options.precision`.
- Division by zero -> `undefined` with a step-level explanation, not an error string.
- Long-division/column forms: expose as structured step data (digits, carries) when a result is requested with
  explanation; these are data rows, not drawings.

## Tests
- Seeded fuzz of fractions/mixed numbers/decimals vs Python `Fraction` as an independent oracle.
- Repeating decimals round-trip (`0.(142857)` <-> `1/7`).
- Radical simplification and rationalisation property tests (value preserved numerically at 50 digits).
- LCM/GCD both methods agree; scientific-notation ops agree with exact arithmetic.

## Acceptance
Capability matrix rows for "Arithmetic, fractions, number sense" move to `demonstrated` with test ids.
