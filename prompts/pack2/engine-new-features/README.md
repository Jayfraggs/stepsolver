# Engine new-features pack

Target: `github.com/Jayfraggs/stepsolver`, `main` branch. Closes the last seven `false` flags in `stepsolver.capabilities()`.

Read `00_SHARED_CONTEXT.md` first — every verified fact in it (the dead degree-mark code, the float-based toolkit trap, the total absence of multi-row acceptance) was confirmed by running the code on `main`, not assumed.

| File | Features | Depends on |
|---|---|---|
| `Prompt_A_numeric_literal_extensions.md` | `percent`, `mixed_number`, `degrees`, `dms` | Fix Prompts 1–3 (merged) |
| `Prompt_B_structural_extensions.md` | `function_def`, `list`, `sequence` | Fix Prompts 1–3 (merged); independent of Prompt A, but run A first to avoid rebasing `functions.py`/`domain_rules.py` conflicts |

Run `stepsolver.capabilities()` after each prompt to confirm the flags flip truthfully. Neither prompt touches the mobile client — see `../mobile-engine-seam/` for that side, in particular its Prompt 2, which is blocked on Prompt B's multi-row entry point.
