# Artifact Schemas

All formats in one place. Field names matter — later phases and resume logic read
these files programmatically-ish; keep them consistent. Add fields freely; don't
rename these.

## run-manifest.json

```json
{
  "app_url": "http://localhost:3000",
  "source_dir": "/path/to/repo",
  "output_dir": "./app-testing/localhost",
  "env_confirmation": false,
  "max_fix_retries": 10,
  "browser_toolset": "claude-browser-pane | agent-browser | other",
  "interaction_mode": "dom",
  "phases": {
    "discovery": {"status": "done", "views": 23, "finished_at": "..."},
    "analysis":  {"status": "done", "workflows": 61},
    "testing":   {"status": "in_progress", "current_run": 2},
    "fix_loop":  {"status": "pending"}
  },
  "notes": ["auth: user logged in manually", "scope: /admin excluded per user"]
}
```

## 01-discovery/app-map.json

```json
{
  "views": [{"id": "items-list", "routes": ["/items"], "title": "Items",
             "kind": "page|dialog|popover|drawer", "parent": null,
             "file": "views/items-list.json"}],
  "edges": [{"from": "items-list", "via": "button 'New item'", "to": "items-new"}],
  "skipped": [{"route": "/reports", "reason": "max_views"}]
}
```

## 01-discovery/views/<view-id>.json

```json
{
  "id": "items-list",
  "routes": ["/items"],
  "title": "Items",
  "kind": "page",
  "captured_at": "...",
  "snapshot": "../snapshots/items-list.snapshot",
  "screenshot": "../screenshots/items-list.png",
  "elements": [
    {"locator": {"role": "button", "name": "Delete"},
     "context": "row actions, items table",
     "state": {"disabled": false},
     "risk": "destructive",
     "effect": "opens dialog 'Confirm delete'",
     "effect_confidence": "observed"}
  ],
  "content": [
    {"kind": "table", "name": "Items", "headers": ["Name", "Status"],
     "row_count": 12, "sample_row": ["Widget A", "Active"]},
    {"kind": "chart", "name": "Sales over time", "chart_type": "line",
     "screenshot": "../screenshots/items-list-chart.png"}
  ],
  "overlays": ["items-list--delete-confirm-dialog"],
  "nav_edges": [{"via": "link 'Settings'", "to": "settings"}]
}
```

`risk`: `safe` | `mutating` | `destructive` | `external`.
`effect_confidence`: `observed` | `inferred` | `unprobed`.

## 02-analysis/workflows/<id>.yaml

```yaml
id: items-create
title: Create an item via the New Item dialog
view: items-list
risk: mutating            # max risk across preconditions + steps + cleanup
blocked: false            # or a reason string when not runnable, e.g. "requires human" for external
params:                   # declared inputs; defaults used when run standalone
  item_name: "Test Widget 001"
preconditions:            # entries are step objects (same shape as steps) or workflow refs
  - action: navigate
    target: /items
  # - workflow: items-create        # data setup: runs that workflow's steps, asserts skipped;
  #   with: {item_name: "..."}      #   if it failed this run or fails here → verdict: blocked
steps:
  - action: click         # click|type|select|check|press|navigate|wait_for
    target: {role: button, name: "New item"}
  - action: type
    target: {role: textbox, name: "Name"}
    value: "{item_name}"
  - action: click
    target: {role: button, name: "Create"}
expected:
  - assert: element_absent          # dialog closed
    target: {role: dialog, name: "New item"}
    confidence: observed
  - assert: count_changed
    target: {kind: table, name: "Items"}
    delta: +1
    confidence: inferred
  - assert: text_present
    value: "{item_name}"
    confidence: inferred
  - assert: no_console_errors
cleanup:
  - workflow: items-delete          # or inline steps
    with: {item_name: "{item_name}"}
tags: [crud, items]
```

### Invoking another workflow (preconditions / cleanup)

A `workflow:` entry runs the referenced spec's `steps` only — not its
preconditions or cleanup, and its assertions are skipped (running them would make
create↔delete pairs circular: create's cleanup references delete, delete's
precondition references create). A
workflow that accepts data declares `params:` (name → default, used when it runs
standalone); inside its `steps`, `expected`, and `cleanup`, the token
`{param_name}` in any `value` or `target.name` is replaced by the bound value.
`with:` supplies bindings. A `with:` key matching no declared param, or a workflow
without `params:` invoked with `with:`, is a spec error — use inline steps
instead. Preconditions contain no free-text state descriptions: express "item X
must exist" as a `workflow:` reference to the workflow that creates it.

A step `target` may also be a chart hotspot:
`{kind: chart-region, chart: "<name>", coords: [x, y]}` — resolved relative to
the chart's current bounding box at execution time (see testing.md).

### Multi-checkpoint workflows

When a flow must assert mid-way (toggle on → assert → toggle off → assert; apply
filter → assert → clear filter → assert), replace the top-level `steps`/`expected`
pair with `checkpoints:` — an ordered list of `{steps: [...], expected: [...]}`
groups. Each checkpoint's assertions are evaluated against a snapshot taken after
its steps; the first failed checkpoint fails the workflow there (later checkpoints
are not executed, but cleanup still runs).

### Assertion visibility semantics

Presence assertions (`element_present`/`element_absent`, `text_present`/
`text_absent`, `dialog_*`) evaluate the *visible* UI: nodes hidden via `hidden`,
`aria-hidden`, `display:none`, or sitting inside a closed dialog count as absent
even when they remain in the DOM or accessibility tree. (A closed dialog often
retains its last text — that must not fail a `text_absent`.)

### Assertion vocabulary

| assert | checks |
|---|---|
| `element_present` / `element_absent` | target resolvable (or not) in after-tree |
| `text_present` / `text_absent` | text anywhere in after-tree |
| `element_state` | disabled/checked/value/expanded equals `state` |
| `count_changed` | table/list row-count delta between before and after |
| `url_matches` | pattern against post-action URL |
| `dialog_open` / `dialog_closed` | overlay presence by name |
| `no_console_errors` | zero new console errors during the workflow |
| `network_ok` | no failed (4xx/5xx) requests during the workflow |
| `screenshot_region_changed` / `screenshot_region_unchanged` | before/after screenshots of the named chart/region visibly differ (or not), judged from the images — for canvas effects the tree can't see |
| `snapshot_diff_contains` | fallback: normalized diff includes `value` — prefer specific asserts |

## 03-results/run-<n>/results.json

```json
{
  "run": 2, "started_at": "...", "masks_added": ["\\d+ items? remaining"],
  "workflows": [
    {"id": "items-create", "verdict": "pass", "flaky": false, "duration_s": 14},
    {"id": "items-delete", "verdict": "fail",
     "failed_assertions": ["count_changed"],
     "failure_record": "failures/items-delete/"},
    {"id": "send-invoice", "verdict": "skipped", "reason": "external"}
  ]
}
```

Verdicts: `pass` | `fail` | `blocked` | `skipped`.

## blockers.md

One entry per blocker, appended when hit, updated in place when resolved:

```
## B1 — Admin login required                    (open | resolved <date>)
**Gates:** views /admin/*; workflows admin-user-create, admin-settings-save
**What the user must do:** Log into the browser session as an admin user
(headed window: `agent-browser open <url> --headed`, log in, then
`agent-browser state save admin-auth.json`). Do not share the password with me.
**Verification:** reload /admin — expect heading "Admin console" instead of the
login form.
**Asked:** <date/phase>   **Resolution note:** <how it was verified, or why skipped>
```

The id (`B1`, `B2`, …) is what `blocked: user-action-required — see blockers.md#B1`
entries point at. Open blockers must appear at the top of REPORT.md.

## 04-fixes/<workflow-id>/attempt-<n>.md

```
# Attempt <n> — <workflow-id>            <date>
## Triage       app-bug | expectation-wrong | test-issue
## Diagnosis    root cause hypothesis, evidence
## Change       files touched + diff summary (or "spec amended: <what>")
## Retest       pass | fail — evidence; regression subset result if run
## Disposition  committed <sha> | reverted | spec-amended
```
