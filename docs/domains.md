# Domain semantics

## Number domains

- `REAL` restricts primary solve results to real values.
- `COMPLEX` permits complex roots and keeps them primary results.
- Omitting `domain` preserves each operation's documented default. Isolated polynomial solving currently defaults to complex solutions.

## Complex roots

`solve(x^2 + 4 = 0, x)` has no real solutions in `REAL` domain. In `COMPLEX` domain it returns `-2*i` and `2*i`.

The principal square root and principal argument are used for complex operations:

- Principal square root: argument in `(-pi/2, pi/2]`.
- Principal argument: angle in `(-pi, pi]`.

## API

Use `Solver.complex_number`, `complex_conjugate`, `complex_modulus`, `complex_argument`, `complex_polar`, and `complex_nth_roots` for exact typed complex-toolkit operations.
