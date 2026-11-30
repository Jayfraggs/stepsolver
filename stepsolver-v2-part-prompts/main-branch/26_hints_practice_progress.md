# Part 26 — Hints, practice generation, local progress

**Goal:** deterministic learning aids without any model.
**Depends on:** 08 and the topic parts that exist so far (extend as parts land).

## Contextual hints
Hint library keyed by (rule id, problem family, misconception) with three levels (nudge -> idea -> next step); the
final answer is never revealed before the last level. **Step checking:** `check_step(problem, previous, user_step)`
returns `valid_equivalent`, `not_equivalent` with a diagnosis, or `cannot_tell`. Diagnoses come from a catalogue of
error models (sign error, forgot to distribute, dropped restriction, squared both sides without checking,
cancelled a term instead of a factor) applied to the correct step to see which produces the user's expression.

## Practice generation
Parameterised templates per topic and difficulty with seeded RNG; the engine computes the answer key and an
**independent check** confirms it; reject degenerate or ugly problems (zero coefficients, non-unique forms);
deterministic difficulty score from documented features (coefficient size, step count, method needed).
Never emit an unverified question. Optional stretch: a constrained schema for structured word-problem
templates (speed/time/distance, ratios, ages, percentages, simple mixtures) — no free-form language.

## Local learning progress
Stdlib SQLite event store (attempt, topic tags, hints used, time, error tag); transparent mastery heuristic
(documented formula, minimum attempts); repeated-error report; JSON export and delete-all. Local only, no
telemetry, no network.

## Tests
Hint levels never leak the answer early; error-model detection on a labelled set of wrong steps; generator
property tests (every generated problem solvable, answer verified, difficulty monotonic with features); progress
store round-trips and deletion.

## Acceptance
`practice()`, `hint()`, `check_step()` and the progress API documented; capability matrix learning rows updated.
