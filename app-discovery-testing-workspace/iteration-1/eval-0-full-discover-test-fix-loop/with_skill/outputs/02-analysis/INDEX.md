# Coverage ledger — TaskBoard (http://127.0.0.1:4173)

## Summary
- Views discovered: **3** (todos, todos--delete-confirm-dialog, stats)
- Interactive elements inventoried: **14** distinct (row controls counted once per kind)
- Covered by workflows: **14**
- Deliberately excluded: **0** elements (2 behaviors excluded, listed below)
- Workflows: **12** — by risk: 3 safe, 8 mutating, 1 destructive; 0 external; 0 blocked

## Element → workflow map

| View | Element | Workflow(s) | Status |
|---|---|---|---|
| todos | link "Todos" (nav, self) | nav-stats-to-todos | covered |
| todos | link "Stats" (nav) | nav-todos-to-stats, stats-reflects-todos | covered |
| todos | textbox "New todo" | todo-create, todo-create-empty-invalid | covered |
| todos | button "Add" (submit) | todo-create (valid), todo-create-empty-invalid (invalid) | covered |
| todos | button "All" (filter) | todo-filter-active steps_2, todo-filter-completed steps_2 | covered |
| todos | button "Active" (filter) | todo-filter-active | covered |
| todos | button "Completed" (filter) | todo-filter-completed | covered |
| todos | checkbox "Mark …" (per row) | todo-toggle-complete (both directions); also exercised as precondition in filters/clear/stats workflows | covered |
| todos | button "Delete …" (per row) | todo-delete-cancel, todo-delete-confirm | covered |
| todos | button "Clear completed" | todo-clear-completed | covered |
| todos | footer counter "N items left" (content) | asserted in todo-toggle-complete | covered |
| dialog | button "Cancel" | todo-delete-cancel | covered |
| dialog | button "Delete" (confirm) | todo-delete-confirm (deletes own fixture → mutating) | covered |
| stats | link "Todos" (nav) | nav-stats-to-todos | covered |
| stats | link "Stats" (nav, self) | duplicate of todos nav link behavior — exercised implicitly by stats-reflects-todos landing on stats | covered (duplicate) |
| stats | stat cards (content) | stats-reflects-todos | covered |

## Deliberate exclusions (behaviors, not elements)
| Behavior | Reason |
|---|---|
| "Clear completed" with zero completed todos | empty-state no-op; low value, behavior unobserved, no user-visible contract to assert |
| Dialog dismissal via Escape/backdrop click | dialog is a plain `div[role=dialog]`; no evidence of key/backdrop wiring in discovery — only the explicit Cancel button is contracted |

## Notes for Phase 3
- CORRECTION (pre-run-1): discovery's "inert controls" observations (filters, row
  Delete) were browser-harness coordinate artifacts. Re-probed with calibrated
  clicks: Active filter, delete opener, and dialog Cancel all work. Workflow
  expectation confidences updated accordingly.
- `todo-delete-confirm` is the shared cleanup for every fixture-creating workflow.
  While the delete path is broken, cleanup falls back to: reset app data by
  clearing localStorage for the origin and reloading (user-sanctioned reset for
  this disposable env) — record the fallback in results when used.
- Destructive workflow `todo-clear-completed` is runnable: env_confirmation=yes.
- No `external` elements exist in this app.
- App has no chronic console noise — `no_console_errors` is asserted everywhere.
