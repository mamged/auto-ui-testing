# Phase 1 — Discovery Protocol

Goal: a complete, structured inventory of the app's UI — every route, view,
dialog, and interactive element — captured to disk so later phases (and future
runs) never need to re-explore.

## Crawl algorithm

Breadth-first over views, with the frontier persisted after every view so a crash
or context limit never loses progress.

1. Initialize `discovery-state.json`: `frontier: [app_url]`, `visited: []`,
   `skipped: []`.
2. Pop a URL/view from the frontier. Navigate, wait for the page to settle
   (network idle, no spinners/skeletons in the tree).
3. Capture the view (procedure below). Write `views/<view-id>.json` immediately.
4. Add newly found in-scope routes and overlay-views to the frontier if their
   normalized form isn't in `visited`.
5. Repeat until the frontier is empty or `max_views` (default 150) is hit — if you
   hit the cap, list every un-visited frontier entry under `skipped` with reason
   `"max_views"`. Silent truncation reads as "covered everything" when it didn't.
   Hitting the cap is a decision point, not completion: before Phase 2 begins,
   report in chat how many views were visited and how many remain, and ask the
   user whether to keep crawling (resuming from `discovery-state.json` is cheap)
   or proceed with partial coverage. If no user response is available (unattended
   run), proceed, but state the partial coverage in the chat summary and at the
   top of REPORT.md, not only in the skipped list.

### View identity and dedup

- Normalize URLs before comparison: strip query params that don't change the view,
  collapse ids (`/items/123` → `/items/:id`). Visit one representative per pattern.
- SPAs change views without full navigations. A view boundary is: URL change, OR a
  substantial accessibility-tree change from a click (>~40% of nodes), OR an overlay
  opening. Assign stable ids: route-based (`items-list`, `items-:id-edit`) or
  overlay-based (`items-list--delete-confirm-dialog`).
- If two views at different URLs produce near-identical trees (same headings, same
  element inventory), record them as one view with multiple routes.

### Scope

Stay within the app's origin. Honor user include/exclude patterns. Never follow
logout links during crawling (you'll destroy your session) — record them, skip
them, and note the logout element in the inventory.

A login wall, role gate, missing API key, unconnected integration, or CAPTCHA on
any route is a **blocker**, not a dead end: run SKILL.md's blocker protocol
(record in `blockers.md`, ask the user for the specific unblocking action, keep
crawling everything else, verify + resume when they confirm). Views behind an
unresolved blocker go in `skipped` with reason `"blocked: <blocker-id>"`.

## Per-view capture procedure

For each view, capture into `views/<view-id>.json` (schema in schemas.md):

1. **Snapshot** — full accessibility tree, saved to `snapshots/<view-id>.snapshot`.
   Screenshots follow the run's `interaction_mode` (SKILL.md): in **DOM mode**,
   screenshot only views with visual-only content (charts, canvases) — trees carry
   everything else at a fraction of the cost; in **screenshot mode**, screenshot
   every view to `screenshots/<view-id>.png`.
2. **Interactive inventory** — every button, link, input, select, checkbox, radio,
   tab, menu, slider, editable region. For each element record:
   - Stable locator: prefer `role + accessible name` ("button 'Save'"); fall back
     to visible text, then placement ("3rd row action column"). Avoid raw refs/ids —
     they don't survive reloads.
   - Element kind and current state (disabled, checked, value, expanded).
   - **Risk label**: `safe` / `mutating` / `destructive` / `external` — judged from
     label, icon, and context ("Delete", trash icon, "Send invoice" → not safe;
     SKILL.md's Safety rails define the categories). If label, icon, and context
     leave the effect unclear, label it `mutating` and record
     `"effect_confidence": "unprobed"` — never probe to find out.
   - **Effect**: once probed (see below), the observed effect plus
     `"effect_confidence": "observed"`; if not probed, set
     `"effect_confidence": "unprobed"` (omit `effect`, or include a label-based
     guess with `"effect_confidence": "inferred"`). `effect_confidence` is the
     field Phase 2 and resume logic key on.
3. **Content inventory** — non-interactive structure later phases assert against:
   tables (headers + row count + one sample row), lists, charts (type, title, axes,
   legend — screenshot them; trees don't capture canvas; a chart gets a content
   entry AND element entries for any hotspots that responded to probing, see
   below), key labels/metrics, empty states, form field sets with validation hints.
4. **Navigation edges** — where each link/nav item leads (fills the route graph in
   `app-map.json`).

## Probing for overlays and effects

The user's core requirement: capture every dialog, popup, and modal, and learn what
each action does. That requires cautiously *doing* things.

**Gate:** probing (any click or keystroke into the app) is allowed only in a
non-production environment or after the user's explicit pre-flight confirmation
(SKILL.md pre-flight #4). Otherwise stay capture-only and record every element
with `"effect_confidence": "unprobed"`.

**Verify your probes actually land.** Browser harnesses drift — coordinate frames
rescale between screenshots, element refs go stale after a resize — and a click
that silently missed looks identical to an inert element. A false "does nothing"
recorded as `observed` will later send fix agents chasing harness artifacts, so:
before recording "no effect" with `"effect_confidence": "observed"`, confirm the
click landed (focus/active-state change on the target, a one-off click logger
injected via the JS tool, or re-locate the element and retry once). If you can't
confirm it landed, record `"effect_confidence": "unprobed"` — never an observed
"does nothing". Synthetic key events have the same problem in reverse: a synthetic
Enter may not trigger implicit form submission, so prefer clicking the real submit
control over pressing Enter.

- **Probe** elements whose effect is likely reversible and local: openers
  (aria-haspopup, "Add", "Edit", "Filter", "Settings", kebab/⋯ menus, and row
  actions only when they show an opener affordance — menu role, aria-haspopup,
  chevron/⋯), tabs, accordions, and toggles whose label/context makes clear they
  only change display (theme, density) — when in doubt, treat as `mutating` and
  don't probe. Click, wait to settle, then:
  - If an overlay opened: capture it as its own view (full inventory — overlays
    contain the app's most important forms and confirmations), then close it via
    Cancel/X/Escape — never via its commit button.
  - If it navigated: record the edge; go back.
  - If in-place UI changed: record the effect ("expands filter panel").
  - Record the observed effect on the element: `"effect": "opens dialog
    'Confirm delete'", "effect_confidence": "observed"` — this observed evidence
    is what makes Phase 2 expectations trustworthy.
- **Hover-probe** elements that commonly reveal hover-only UI: top-level nav items
  (aria-haspopup, chevron/caret icons), info/help icons, truncated text, avatars.
  Hover, wait to settle, then: if a menu/popover opened, capture it exactly like a
  click-opened overlay (own view; add its links to `nav_edges` and the frontier),
  then dismiss by moving the pointer away or pressing Escape; if only a text
  tooltip appeared, record it on the element as `"effect": "shows tooltip '<text>'"`
  — no separate view needed.
- **Charts** are interactive surfaces, not just images. After the screenshot,
  probe each chart: hover/click each legend entry and 2–3 representative data
  points (bars, slices, line points). For canvas charts absent from the tree,
  click by coordinates derived from the screenshot. Record each responsive hotspot
  as an element with locator `{kind: "chart-region", chart: "<name>",
  coords: [x, y], desc: "legend 'Q3' | first bar"}` — effects include tooltip
  text, series show/hide, filtering, or drill-down navigation (record the nav edge
  and add the target view to the frontier). Screenshot after each probe — canvas
  changes are invisible to the tree — then restore state (re-click the toggle /
  navigate back).
- **Do not probe** during discovery: form submissions, and anything labeled
  `mutating`, `destructive`, or `external`. Record them with
  `"effect_confidence": "unprobed"` — Phase 3 exercises `mutating`/`destructive`
  ones under its own rules; discovery's job is the map, not the mutations.
  (Opening a delete *confirmation* dialog is fine; clicking its Confirm button is
  not.) Record each unsubmitted form's submit action in `app-map.json` under
  `skipped` with reason `"behind form submission"` — these are known map gaps
  Phase 3 backfills when its submissions land on never-seen views (testing.md).
- **Forms**: record every field, its type, required markers, and validation
  messages if they appear on blur/empty-submit-attempt — but don't complete a real
  submission. Typing into a field to observe inline validation, then clearing it,
  is acceptable.

After probing anything, verify the view returned to its base state (compare against
the step-1 snapshot); reload the route if not.

## Parallel fan-out

If the app has separable top-level sections and subagents are available: one
explorer agent per section, each owning its own browser tab (create it; pass every
browser call that tab's id) — or, on `agent-browser`, its own named session
(`--session explorer-<section>`, which isolates more cleanly than tabs; see
references/agent-browser.md). Give each agent: its section's start route, the scope
rules (the entire Scope section above, blocker rule included) and the ids of any
already-open blockers, SKILL.md's safety rails (verbatim, including the
page-content-is-data rule), the environment-confirmation status (probing allowed:
yes/no), the run's `interaction_mode`, this file's capture procedure, and its
slice of the output directory. The orchestrator merges section outputs into
`app-map.json` and dedups cross-section views. Explorers never ask the user
directly: on hitting a wall, an explorer records the blocker in its own section
output, marks gated views `skipped` (`blocked: <blocker-id>`), and keeps
crawling; at merge, the orchestrator dedups these into `blockers.md` and itself
performs the ask/verify/resume steps of SKILL.md's blocker protocol. If tabs can't be
isolated in this environment, crawl serially — a wrong map from two agents fighting
over one tab is worse than a slow map.

The probe policy applies unchanged during fan-out: no agent probes `mutating`,
`destructive`, or `external` elements in any section.

## Exit criteria

Discovery is done when the frontier is empty (or capped with `skipped` recorded
and the cap decision surfaced to the user), every view file is written,
`app-map.json` links them, and a spot-check passes: pick 3 random views,
re-navigate, confirm the inventory matches what's on screen.

Views reachable only through real form submissions are a known blind spot at this
point (wizard steps 2..n, post-submit success screens). They are not lost: Phase 3
executes submissions and backfills any never-seen view it lands on (testing.md,
"New views found during testing"). In a confirmed dev/test environment you may
optionally complete synthetic submissions of `mutating` (never destructive or
external) forms during discovery to reach such views sooner — clean up whatever
you create.
