# Failure — todo-clear-completed — Clear completed removes every completed todo

Run: run-1, 2026-08-31. Attempts: 2 (initial + clean retry). Verdict: **fail** (identical both attempts — not flaky).

## Repro as executed (both attempts)
1. Reset: `localStorage.clear()` + hard navigate to `/index.html` (3 seeds).
2. Create fixtures via add form: `QA Clear Open Fixture`, `QA Clear Done Fixture`.
3. Check `QA Clear Done Fixture`'s checkbox (marks done).
4. Uncheck seeded `Update deployment docs` (ownership rule: only this-run fixtures may
   be destroyed — after this the ONLY completed row is the owned fixture; verified in DOM).
5. Click button "Clear completed" (`#clear-completed`).

## Expected vs actual
| assertion | confidence | expected | actual |
|---|---|---|---|
| text_absent "QA Clear Done Fixture" | inferred | completed row removed from list | **FAIL — row still rendered (5 rows, stale DOM)** |
| text_present "QA Clear Open Fixture" | inferred | open row remains | PASS |
| no_console_errors | — | none | **FAIL — `Uncaught ReferenceError: renderList is not defined` at `app.js:125:3`** |

## Evidence
- Console (verbatim, both attempts):
  `Uncaught ReferenceError: renderList is not defined at http://127.0.0.1:4173/app.js:125:3`
- Data vs UI split: after the click, localStorage `taskboard.todos` NO LONGER contains
  "QA Clear Done Fixture" (data-layer removal succeeded) but the DOM list still shows
  it and "items left" did not change — the handler crashes after saving, before/while
  re-rendering.
- After a manual reload, the UI would show the post-clear data (list re-renders from
  storage on load) — the breakage is the in-place refresh, not the data operation.

## Suspected area
`/Users/mohamedamgad/app-testing-discovery/demo-app/app.js` line ~125, the
`#clear-completed` click handler: it filters/saves todos, then calls `renderList()`
which does not exist (every other handler evidently calls a differently-named render
function). Likely a typo/rename leftover — the fix is to call the module's actual
render function (and check for other references to the stale name).
