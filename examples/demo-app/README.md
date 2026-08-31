# TaskBoard — seeded-bug demo target

A tiny two-page todo app (vanilla JS + localStorage) for trying the
app-discovery-testing skill. It contains **two deliberately seeded bugs**:

1. **Silent delete failure** — `app.js` stores `pendingDeleteId = String(todo.id)`
   but the confirm handler filters with strict equality against numeric ids, so
   the Delete dialog's confirm button removes nothing (no error, no effect).
2. **"Clear completed" crash** — the click handler calls `renderList()`, which
   doesn't exist: a `ReferenceError` hits the console and the visible list goes
   stale (storage updates, UI doesn't).

## Run it

```bash
git init -q && git add -A && git commit -qm "baseline"
python3 -m http.server 4173
```

(The `git init` gives the skill's fix loop a repo to branch and commit on.)

Then ask your agent:

> Discover, document, and test the app at http://127.0.0.1:4173 — source code is
> in this directory, it's a disposable test environment. Fix whatever is broken.

Expected outcome: 3 views discovered (todos page, delete-confirm dialog, stats
page), ~12 workflow specs, both bugs caught in the first test run, both fixed on
an `app-testing/fixes-*` branch with one commit each, and a 12/12 final pass.
