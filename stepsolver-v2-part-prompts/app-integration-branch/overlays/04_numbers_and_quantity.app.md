# Overlay for Part 04 — `app-integration` branch only

Apply this **in addition to** `main-branch/04_numbers_and_quantity.md`. Math capability described here is generic: implement it on a
branch cut from `main`, merge to `main`, then merge `main` into `app-integration`. The contract pieces (MathJSON heads,
golden cases, capability flags) are committed on `app-integration` only. See `00_BRANCH_SETUP.md`.

## App-integration requirements (F10, F11)
- **Percent:** `x%` = `x/100`; `50% of 80` = 40; document additive-context behaviour for `100 - 10%` (default:
  the literal reading, `100 - 1/10`; make any "percent of the base" reading an explicit documented option).
  Golden `percent_01` (`100-(10%*100) = 90`). Flag `percent`.
- **Mixed numbers:** `2 1/3` means `2 + 1/3`, never `2 * 1/3`; canonical MathJSON defined in Part 30; steps show
  mixed -> improper conversion; golden `mixed_01` (`2 1/3 + 1 1/2 = 23/6`). Flag `mixed_number`.
