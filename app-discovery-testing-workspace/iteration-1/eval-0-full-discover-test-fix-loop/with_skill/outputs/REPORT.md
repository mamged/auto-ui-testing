# App Testing Report — http://127.0.0.1:4173 (TaskBoard) — 2026-08-31

TaskBoard is a two-page localStorage todo app: **Todos** (`/index.html`: add form,
All/Active/Completed filters, per-row done-checkbox and Delete-with-confirm-dialog,
items-left counter, Clear completed) and **Stats** (`/stats.html`: Total/Completed/Open
cards). Full UI documentation: `02-analysis/views/*.md`.

## Coverage
- **Views discovered: 3** — `todos`, `todos--delete-confirm-dialog`, `stats`
  (map: `01-discovery/app-map.json`; inventories in `01-discovery/views/`).
- **Workflows specced: 12** (3 safe, 8 mutating, 1 destructive; 0 external/blocked) —
  `02-analysis/workflows/`.
- **Elements: 14/14 covered** by workflows; 2 behaviors deliberately excluded with
  reasons (empty-state Clear completed; Escape/backdrop dialog dismissal) —
  ledger in `02-analysis/INDEX.md`.

## Results (authoritative: run-2, final full pass after fixes)
- **Pass 12 / Fail 0 / Blocked 0 / Skipped 0 / Flaky 0** — `03-results/run-2/`.
- run-1 (pre-fix): 10 pass / 2 fail — `03-results/run-1/`.

## Fixes (branch `app-testing/fixes-2026-08-31` in demo-app — DRAFT, needs human code review before merge)
1. **todo-delete-confirm** → dialog's Delete silently did nothing: `openConfirm`
   stored `pendingDeleteId = String(todo.id)` while the confirm handler removed with
   strict `t.id !== pendingDeleteId` against numeric ids (number !== string is always
   true) → **commit 59fb819** (app.js:80, keep native id type). Retest + regression
   subset pass.
2. **todo-clear-completed** → handler saved filtered todos then threw
   `ReferenceError: renderList is not defined` (app.js:125), leaving the UI stale →
   **commit 8255c4e** (call `render()`; only reference in codebase). Retest +
   regression subset pass.

Spec-amended: none. The repo has been restored to its original branch `main`
(which still contains the bugs); the fixes are on `app-testing/fixes-2026-08-31`
for review. The running static server therefore serves the un-fixed code again
until the branch is merged or checked out.

## Dead workflows
**0** — see `dead-workflows.md`.

## Findings for a human to adjudicate (not workflow failures)
- **Fresh-profile inconsistency:** with empty localStorage, Todos renders 3 in-memory
  seeded rows while Stats shows 0/0/0 ("Counts reflect the todos stored in this
  browser"). After any first mutation the seeds persist and the pages agree. Consider
  persisting seeds on first load or making stats.js fall back to the same seeds.
- Closed confirm dialog retains its last `#confirm-text` (hidden, rewritten on next
  open) — cosmetic only.

## Test-harness caveats (affect re-runs, not the app)
- Browser-pane clicks required calibration: coordinates map through a
  per-screenshot scale factor (measured ~5.03x this session via a JS click-position
  logger); uncalibrated ref-clicks silently missed targets and initially produced
  false "element is inert" observations (corrected in discovery artifacts).
- Synthetic Enter keypresses do not trigger implicit form submission, so the
  Enter-to-add path is untested; the Add-button path is fully covered.

## Recommended next steps
1. Review + merge `app-testing/fixes-2026-08-31` (2 one-line fixes).
2. Decide the intended fresh-profile behavior for seeds vs Stats and add a workflow
   asserting it.
3. Optional hardening: clear `#confirm-text` on dialog close; add Escape/backdrop
   dismissal to the confirm dialog and spec it.
