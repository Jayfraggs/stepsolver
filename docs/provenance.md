# Provenance

This project is the StepSolver engine codebase. The original code and test corpus were built under
human direction and largely generated or iterated with language-model assistance. The repository
retains the working Git history as the authoritative provenance record.

## Ownership and licensing status

The repository currently keeps the MIT license text in place. The copyright line remains unchanged
unless the repository owner supplies a written confirmation from the original author naming the owner
for the copyright assignment or change. This project must not rewrite the license without that
written confirmation and reference.

## Original and V2 additions

The original author retained the core algorithmic and test work in the project history. The V2 work
in this repository adds the stricter typed AST, richer derivation model, verification pipeline,
packaging cleanup, and engine-focused documentation. Those additions are reflected in the current
source tree and the migration reports archived under `docs/history/`.

## Benchmark suites (`Benchmarking tests/` and extracted JSONL)

The notebooks under `Benchmarking tests/` are excluded from linting in `pyproject.toml` (`[tool.ruff]`) as third-party / Colab benchmark fixtures comparing `SymPy`, `SmartSolver` (`github.com/mngadilinda/SmartSolver`), and `StepSolver` (`github.com/DavideGalilei/stepsolver`, `github.com/Jayfraggs/stepsolver`). Scanning all five notebooks confirms they carry no separate restrictive license or proprietary copyright claim; license strings inside them belong to their automated license probe (`MIT`/`BSD`/`Apache`/`GPL` checks). Extracted problem inputs and reference specifications from the V2 Stress Suite (141 cases) and Hard & Adversarial Suite (89 cases) under `benchmarks/` are pure mathematical inputs/expectations derived from `docs/benchmarks/final_stabilisation/` and contain no third-party notebook execution glue.

## Record date

This provenance note was updated on 2026-11-30.
