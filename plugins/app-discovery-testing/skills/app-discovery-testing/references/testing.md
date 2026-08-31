# Phase 3 — Test Execution Protocol

Goal: execute every runnable workflow spec in the browser, compare before/after UI
state against expected results, and produce verdicts plus rich failure records the
fix loop can act on without re-investigating.

## Run setup

- Create `03-results/run-<n>/` (n increments per *full* run; per-attempt fix-loop
  retests do not create run dirs — only full passes, such as the final Phase 3
  pass at fix-loop exit, get new numbers, and report.md deltas compare full runs
  only).
- Order of execution: `safe` workflows first — parallel tabs allowed only when the
  workflow's entire lifecycle (preconditions, steps, cleanup) is `safe` AND the
  toolset supports isolated per-agent tabs; otherwise run them serially too. Then
  `mutating` serially. Then `destructive` serially, only with `env_confirmation`,
  and even then a destructive step may only target a fixture this run created
  (record carrying the run's synthetic marker, e.g. "Test Widget 001") — before
  clicking any destructive commit button, verify the targeted row/entity matches
  an owned fixture in the current tree; if none exists, verdict
  `blocked: no owned fixture`. Bulk actions ("Clear completed", "Mark all read")
  hit every matching row including pre-existing ones: first move pre-existing
  data out of the blast radius through the UI (e.g. toggle a pre-existing
  completed row back to active), execute against run-created fixtures only, then
  restore what you moved. `env_confirmation` confirms the environment is
  disposable for test fixtures — it is not consent to destroy pre-existing
  records. `external` and `blocked: requires human` specs are recorded as
  `skipped` with reason; specs gated by an open user-action blocker instead get
  verdict `blocked: user-action-required — see blockers.md#<id>` (see Verdicts)
  so they are re-run once the blocker is verified resolved — never silently
  dropped.
- Serial execution for anything that mutates state is non-negotiable: two agents
  mutating one backend invalidate each other's before/after comparisons.

## Per-workflow protocol

1. **Precondition** — hard-reload and navigate to the spec's starting route; run
   the `preconditions` entries: step entries execute exactly like `steps`; a
   `workflow:` entry runs that workflow's steps as setup (assertions skipped) —
   if that workflow already failed this run or its setup steps fail here, verdict
   is `blocked` naming it as the dependency. Blocked ≠ failed, and the distinction
   matters to the fix loop.
2. **Before snapshot** — accessibility tree; screenshot per `interaction_mode`
   (DOM mode: only when the workflow asserts on visual content; screenshot mode:
   always). Establish the console error baseline explicitly: console readers
   usually return a persistent per-tab buffer, so "new errors during the workflow"
   needs a defined starting point — on `agent-browser`, run `console --clear`,
   `errors --clear`, and `network requests --clear` here; on the browser pane,
   record the buffer count/position now, or (more reliable) inject page-level
   listeners via the JS tool (`window` `error` + `unhandledrejection` pushed into
   an array you read after the workflow).
3. **Execute steps** — resolve each target by role + accessible name against the
   live tree (fuzzy-match names case-insensitively; if a target can't be found,
   that's itself a failure: `target_not_found`). `chart-region` targets are
   clicked by coordinates relative to the chart's *current* bounding box —
   re-locate the chart first, never reuse stale absolute coordinates — and their
   assertions may compare before/after screenshots of that region. After each
   step, wait to settle: network idle, no spinners, animations done.
4. **After snapshot** — tree, screenshot per `interaction_mode` (same rule as
   step 2), console errors since baseline, and failed network requests during the
   window. In DOM mode, run the confirming retry of a failing workflow (see Flake
   policy) with screenshots ON so every confirmed failure record still carries
   full visual evidence for the fix agent. **New-view backfill:** if the after-state
   shows a view or overlay whose normalized identity (discovery.md's view-identity
   rules) is not in `app-map.json`, capture it with the Phase 1 per-view procedure
   (inventory only — do not probe its mutating/destructive elements mid-test),
   append it to `app-map.json` with `discovered_in: run-<n>`, and list it in
   report.md under "New views found during testing". This is how views behind form
   submissions enter the map.
5. **Assert** — evaluate each expectation (vocabulary in schemas.md) against the
   before/after snapshots. Normalize both sides first — see below.
6. **Cleanup** — if the spec declares cleanup steps (undo the mutation), run them
   even on failure, so one workflow's residue doesn't cascade into the next.

## Snapshot normalization

Raw trees differ between captures for reasons that aren't bugs. Before comparing,
strip or mask: timestamps and relative times ("2 min ago"), generated ids/uuids,
session tokens, animation-transient states, focus position, scrollbar artifacts,
ad/analytics noise. Use `scripts/snapshot_diff.py` — it normalizes two snapshot
files and emits a filtered diff plus a machine-readable summary; pass extra
app-specific volatile patterns with `--mask` as you learn them, and record any
masks you add in the run's results.json so they're auditable.

## Flake policy

UI tests flake. On first failure of any assertion, first run the spec's cleanup
steps — a fresh reload resets the page, not backend state, so for mutating
workflows the first attempt's mutation must be undone before retrying — then retry
the whole workflow once from step 1 with a fresh reload. On the retry, compare
against the original attempt's before snapshot: a mismatch means residual state —
treat it like an unmet precondition, not a flake. If cleanup cannot restore the
pre-workflow state, do not retry: record the failure as real and note in the
failure record that state was not restorable — in DOM mode, screenshot the
current page as `after.png` before recording (the failed attempt's end state is
still on screen; `before.png` cannot be captured on this path since the
pre-workflow state no longer exists — note its absence and why in `failure.md`).
Two consecutive failures = real failure. Record `flaky: true` on pass-after-retry — chronic flakes are themselves
a finding for the report.

## Verdicts

- `pass` — all expectations met.
- `fail` — one or more expectations unmet after retry.
- `blocked` — precondition unreachable (record which dependency), or the workflow
  is gated by a user-action blocker: `blocked: user-action-required — see
  blockers.md#<id>` (run SKILL.md's blocker protocol; re-run these after the user
  confirms and you verify).
- `skipped` — policy (external/destructive-without-confirmation) or user scope.

Write incremental results into `results.json` after each workflow, not at the end —
this is what makes the run resumable.

## Failure records (`03-results/run-<n>/failures/<workflow-id>/`)

The fix agent will work from this record alone, so make it self-contained:

- `failure.md` — workflow id + title; exact repro steps as executed; per-assertion
  expected vs actual (quote the relevant tree fragments); `confidence` of the
  failed expectation (observed/inferred — triage hinges on this); console errors
  (verbatim, with stacks); failed network requests (method, URL, status, response
  body snippet); suspected area if evident (the JS error's source file, the failing
  endpoint).
- `before.snapshot` / `after.snapshot`, the normalized diff, and
  `before.png` / `after.png` when captured — always in screenshot mode; in DOM
  mode they come from the screenshots-ON confirming retry, so if the failure was
  confirmed without a retry (Flake policy's state-not-restorable path, which
  yields `after.png` only) or the toolset can't persist images (SKILL.md), omit
  them and state in `failure.md` which images are missing and why.

## Report (`03-results/run-<n>/report.md`)

Human-readable: summary counts, table of verdicts per workflow, failures with
one-line diagnoses, flaky list, skipped list with reasons, new views found during
testing, deltas vs the previous run if one exists ("fixed since run-2: …",
"regressed: …" — regressions since the last run deserve the loudest placement).

If a run appended new views, run Phase 2 over just those views and execute the
resulting workflows in the next run; repeat until a run finds no new views
(bound: 3 iterations, recording any remainder in report.md).
