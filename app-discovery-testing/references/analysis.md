# Phase 2 — Analysis & Workflow Specification

Goal: turn discovery inventories into (a) human-readable UI documentation and
(b) executable workflow specs — each action with its precondition, steps, and
expected result. No browser needed; this is artifact-to-artifact work and
parallelizes freely per view.

## Part A — UI descriptions (`02-analysis/views/<view-id>.md`)

One markdown file per view, written for a teammate who has never seen the app:

```
# <View title> (<route>)
## Purpose            — what this view is for, in one or two sentences
## Layout & contents  — regions, tables/lists/charts and what they show
## Actions            — every interactive element: what it does (observed or inferred), risk label
## Reached from / leads to — navigation edges
## Overlays           — dialogs/popups owned by this view
```

Ground every statement in the discovery JSON; where you infer purpose from labels
alone, say "appears to". These docs are half the deliverable — the user wants the
app's behavior *written down*, not just tested.

## Part B — Workflow specs (`02-analysis/workflows/<id>.yaml`)

A workflow = precondition + action steps + expected results (schema in schemas.md).

### Deriving workflows

Work through each view's inventory and generate:

1. **Single-action workflows** — every probed element with an observed effect gets
   a workflow asserting that effect (click "Filters" → filter panel appears).
2. **Form workflows** — for each form: valid submission (fill required fields with
   plausible synthetic data → expect success signal: toast, redirect, new row);
   invalid submission (empty/malformed → expect validation messages, no mutation).
   **Exception — credential and account forms:** a form whose fields take a
   credential or secret (password, API key, token, MFA code) or that
   authenticates, creates an account, or connects an integration (login, signup,
   change-password, "Connect <service>") is never specced for synthetic valid
   submission — SKILL.md's blocker protocol reserves those actions for the user.
   Spec only the invalid-submission/inline-validation workflow; spec the valid
   submission fully but set `blocked: user-action-required — see blockers.md#<id>`
   and record the blocker per SKILL.md.
3. **CRUD lifecycles** — create → appears in list → edit → change visible →
   delete (confirm dialog → row gone). Chain them so create supplies the test data
   that edit/delete consume, and the workflow cleans up after itself. Parameterize
   the shared test data via `params:`/`with:` (schemas.md) rather than duplicating
   hardcoded values across specs.
4. **Navigation workflows** — each nav edge: click → expect target view's signature
   elements (its heading, its primary table/form).
5. **Cross-view effects** — action in view A visible in view B (create item →
   dashboard count increments). These catch the interconnected-feature regressions
   unit tests miss; look deliberately for them.

### Expected results: observed vs inferred

Every expectation carries a `confidence` field:

- `observed` — discovery actually saw this effect happen. Trust it.
- `inferred` — derived from convention (button says "Save" → expect persistence
  signal). Reasonable, but when an `inferred` expectation fails in Phase 3, the
  first suspect is the *expectation*, not the app — the fix loop triages these
  differently (see fix-loop.md).

Prefer specific, checkable assertions from the vocabulary in schemas.md
(`element_present`, `count_changed`, `url_matches`, `no_console_errors`, …) over
prose. Every workflow should include `no_console_errors` unless discovery showed
the app is chronically noisy (then note that in INDEX.md).

### Risk propagation

A workflow's `risk` is the max risk across its preconditions, steps, and cleanup —
a workflow whose steps are read-only but whose precondition creates data (or whose
cleanup deletes it) is `mutating`, not `safe`, because it still races other
workflows on shared backend state. Exception: delete steps that only remove data
created earlier in the same workflow or run are `mutating`, not `destructive`
(SKILL.md Safety rails) — this is what lets CRUD lifecycles and cleanup run in dev
without `env_confirmation`. `external` workflows get specced fully but marked
`blocked: requires human` — writing the spec is valuable even when the agent must
not run it.

**Destructive coverage rule:** spec every destructive element so its precondition
creates the record it will destroy (normally the chained CRUD lifecycle — delete
consumes create's fixture, never an existing row). Destructive elements with no
in-app create path ("Clear all", "Reset data", "Delete account") get specced fully
but marked `blocked: requires human`, same as `external`; note them in INDEX.md.

## Part C — Coverage ledger (`02-analysis/INDEX.md`)

The contract that makes this phase trustworthy: a table mapping **every
interactive element from every discovery inventory** to the workflow(s) exercising
it, or to an explicit exclusion with a reason (`external — never auto-run`,
`logout — would kill session`, `duplicate of <element> on <view>`,
`credential/account form — user-action blocker, see blockers.md#<id>`). Finish by
scanning for unmapped elements; an element that's neither covered nor excluded is
a bug in this phase. Include summary counts at the top (elements, covered,
excluded, workflows by risk level).
