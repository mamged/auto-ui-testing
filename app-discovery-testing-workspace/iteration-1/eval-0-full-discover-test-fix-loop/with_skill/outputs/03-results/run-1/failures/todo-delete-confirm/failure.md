# Failure — todo-delete-confirm — Delete a todo through the confirmation dialog

Run: run-1, 2026-08-31. Attempts: 2 (initial + clean retry from reset baseline). Verdict: **fail** (identical both attempts — not flaky).

## Repro as executed (both attempts)
1. Reset: `localStorage.clear()` + hard navigate to `http://127.0.0.1:4173/index.html`
   (baseline: 3 seeded todos, "2 items left").
2. Create fixture: click textbox "New todo", type `QA Delete Fixture`, click button "Add"
   → row 4 appears, "3 items left".
3. Click row button `Delete "QA Delete Fixture"` → dialog "Confirm delete" opens,
   body text: `Delete "QA Delete Fixture"?` (correctly templated).
4. Click the dialog's **Delete** button (`#confirm-delete`, class `danger`).

## Expected vs actual
| assertion | confidence | expected | actual |
|---|---|---|---|
| dialog_open at step 3 | inferred | dialog visible | PASS — visible, correct text |
| dialog_closed after step 4 | inferred | backdrop hidden | PASS — `#confirm-dialog.hidden === true` |
| text_absent "QA Delete Fixture" | inferred | row removed | **FAIL — row still in list (4 rows)** |
| count_changed Todos -1 | inferred | 4 → 3 | **FAIL — 4 → 4; "3 items left" unchanged** |
| no_console_errors | — | none | PASS (failure is completely silent) |

## Evidence
- After-state DOM: `#todo-list` still has 4 `li`; body text contains "QA Delete Fixture".
- localStorage `taskboard.todos` still contains `{"text":"QA Delete Fixture","done":false}`
  after confirming — the deletion never reaches the data layer.
- Console: zero messages. Network: no requests (static app).
- Contrast: the same dialog's **Cancel** button behaves identically (closes dialog, row
  survives) — i.e. Confirm is behaving exactly like Cancel.
- Also hit during `todo-create`'s cleanup earlier in the run (same silent no-op),
  so reproduced 3x total.

## Suspected area
`/Users/mohamedamgad/app-testing-discovery/demo-app/app.js` — handler for
`#confirm-delete`. The dialog opens and closes correctly, so wiring exists; the
confirm handler evidently closes the dialog without removing the todo from the
array / saving / re-rendering (or it fails to resolve which todo id is pending
deletion). No console errors, so no thrown exception — likely a logic no-op
(e.g. stale/unset pending-id, or missing splice+save+render call).
