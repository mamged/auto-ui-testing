# Test run 1 — TaskBoard (http://127.0.0.1:4173) — 2026-08-31

## Summary
- Workflows executed: **12** (all runnable; none skipped/blocked)
- **Pass: 10  Fail: 2  Blocked: 0  Skipped: 0**  Flaky: 0

## Verdicts
| Workflow | Risk | Verdict | Note |
|---|---|---|---|
| nav-todos-to-stats | safe | pass | |
| nav-stats-to-todos | safe | pass | |
| todo-create-empty-invalid | safe | pass | validation message shown, no mutation |
| todo-create | mutating | pass | cleanup failed (delete bug) -> LS-reset fallback |
| todo-toggle-complete | mutating | pass | both directions; counter deltas correct |
| todo-filter-active | mutating | pass | |
| todo-filter-completed | mutating | pass | |
| todo-delete-cancel | mutating | pass | dialog opens templated; Cancel safe |
| todo-delete-confirm | mutating | **fail** | confirm closes dialog, row survives (DOM + localStorage); silent |
| todo-persistence-reload | mutating | pass | |
| stats-reflects-todos | mutating | pass | cross-view counts match after mutations |
| todo-clear-completed | destructive | **fail** | ReferenceError: renderList is not defined (app.js:125); storage updates, UI stale |

## Failures (one-line diagnoses)
1. **todo-delete-confirm** — dialog's Delete button behaves exactly like Cancel: closes
   the dialog, never removes the todo (no data-layer change, no console error).
   -> failures/todo-delete-confirm/
2. **todo-clear-completed** — handler removes completed todos from storage, then crashes
   calling nonexistent renderList() (app.js:125), leaving the visible list stale.
   -> failures/todo-clear-completed/

## Flaky
None.

## Skipped
None (no external workflows; destructive workflow ran under env_confirmation with the
ownership rule: seeded completed row was toggled active first so only this-run fixtures
were destroyed, then baseline restored by reset).

## New views found during testing
None — form submissions land on the same view; app map unchanged.

## Findings that are not workflow failures
- Fresh-profile inconsistency: before any user action, localStorage is empty; Todos
  renders 3 in-memory seeded rows while Stats shows 0/0/0. After the first mutation the
  seeds are persisted and the pages agree. Design question for the human: should seeds
  be persisted on first load (or Stats fall back to the same seeds)?
- Enter-key form submission could not be exercised: the browser harness's synthetic
  Enter does not trigger implicit form submission (app not at fault; the keydown reaches
  the input unprevented). Add-button path fully covered.

## Deltas vs previous run
First run — no deltas.

## Executor notes
Browser-pane click coordinates needed per-page calibration against a JS click-position
logger (see run-manifest note). All verdicts above were produced with verified-landing
clicks; earlier uncalibrated attempts were discarded as harness artifacts, and
discovery-phase artifacts were corrected accordingly before this run.
