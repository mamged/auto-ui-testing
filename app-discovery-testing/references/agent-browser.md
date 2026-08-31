# agent-browser (browser CLI for agents)

Use this toolset when the Claude browser-pane MCP tools are not available (running
outside Claude, or in any harness that only has a shell). It's a native-Rust CLI
by Vercel built for exactly this job: compact text output, a persistent browser
daemon between commands, and deterministic element refs. Docs:
https://agent-browser.dev/ — but prefer the CLI's own built-in, version-matched
guidance:

```bash
agent-browser skills get core --full   # the CLI ships its own usage skills — read this
                                       # FIRST; it can never drift from the binary
agent-browser skills list              # specialized skills (electron, slack, …)
```

## Install

```bash
npm install -g agent-browser     # or: brew install agent-browser (macOS)
agent-browser install            # downloads Chrome on first run
```

## Core loop

```bash
agent-browser open <url>         # launch + navigate (https:// auto-prepended; --headed shows a window)
agent-browser snapshot -i        # accessibility tree, interactive elements only, with refs
agent-browser click @e2          # act on a ref from the LATEST snapshot
agent-browser snapshot -i       # re-snapshot after anything that changes the page
```

Refs are `@eN` and are **invalidated by any page change — always act on refs from
the latest snapshot**. Snapshot flags compose: `-i` interactive-only, `-c` compact,
`-d <n>` depth, `-s <css>` scope, `-u` include link URLs, `--json` structured.
Snapshots inline iframe content automatically. Besides refs, CSS selectors and
semantic finders work: `agent-browser find role button click --name "Submit"`
(also `find text|label|placeholder|alt|testid …`).

## Primitive mapping

| Skill primitive | browser pane | agent-browser |
|---|---|---|
| navigate | `navigate` | `open <url>` / `back` / `forward` / `reload` (`pushstate <url>` for SPA-only URL changes) |
| tree snapshot | `read_page` | `snapshot [-i -c -d N -s <css>]` — pipe to a file for the skill's `.snapshot` artifacts: `agent-browser snapshot > snapshots/<view-id>.snapshot` |
| screenshot | `computer screenshot` | `screenshot [path] [--full] [--annotate]` — writes straight to the path you give (use workspace paths); `--annotate` overlays numbered element labels |
| click / hover | `computer` | `click <sel|@ref>` (`--new-tab`), `dblclick`, `hover`, `focus`, `scrollintoview <sel>`, `scroll <dir> [px]` |
| type / fill | `computer type`, `form_input` | `fill <sel> <text>`, `type <sel> <text>`, `keyboard type <text>` (at focus), `select <sel> <val>`, `check`/`uncheck <sel>` |
| press key | `computer key` | `press <key>` (`Enter`, `Tab`, `Control+a`), `keydown`/`keyup` |
| wait / settle | `computer wait` | `wait <sel|ms>`, `wait --text "…"`, `wait --url "pattern"`, `wait --load networkidle`, `wait --fn "<js condition>"` — use `wait --load networkidle` then re-`snapshot` and confirm no spinners/skeletons for the per-step settle |
| read values (assertions) | parse `read_page` | `get text|html|value|attr|title|url|count|box|styles [sel]`; `is visible|enabled|checked <sel>` — e.g. `count_changed` → `get count`, `element_state` → `is checked`, `url_matches` → `get url` |
| console errors | `read_console_messages` | `console [--clear]` and `errors [--clear]` (page errors, separate buffer) — read error details with `errors --json`: plain `errors` may print only a ✗ marker, while `--json` carries message + stack + file:line (verified v0.35.2) |
| network | `read_network_requests` | `network requests [--filter <pattern>] [--clear]`; full capture: `network har start` / `har stop [path]` |
| run JS in page | `javascript_tool` | `eval <js>` |
| tabs | `tabs_*` | `tab` (list), `tab new [url] [--label name]`, `tab <tN|label>`, `tab close [tN|label]` |
| iframes | — | `frame <sel|@ref>` to enter, `frame main` to return (often unneeded — snapshots inline frames) |
| native dialogs | — | `dialog status`, `dialog accept [text]`, `dialog dismiss` — handle before the next command |
| drag / upload / download | `computer` | `drag <src> <dst>`, `upload <sel> <files>`, `download <sel> <path>`, `wait --download [path]` |
| close | `tabs_close` | `close` (current session), `close --all` |

## Modes

- **DOM mode** → `snapshot -i -c` is your capture (add `-u` when mapping nav
  edges); skip `screenshot` except charts, `screenshot_region_*` assertions, and
  failure evidence. The compact text output is the whole point — don't reach for
  `--json` unless you're parsing programmatically.
- **Screenshot mode** → `screenshot <workspace-path>` at every capture point
  (`--full` for whole-page); `--annotate` numbers the interactive elements, which
  substitutes for tree-reading when the tree is sparse. For canvas/maps/custom
  widgets with no refs: read coordinates off a screenshot, then
  `mouse move <x> <y>` → `mouse down` → `mouse up` (and `mouse wheel <dy>`).
  Refs remain more reliable than coordinates — use coordinates only where refs
  don't exist.

## Built-in diffs

`diff snapshot` compares the current page against the last snapshot — a quick
in-run "what changed" check after an action. `diff screenshot --baseline <img>`
compares against a baseline image (screenshot-mode regression evidence), and
`diff url <u1> <u2>` compares two pages. For the skill's *recorded* before/after
comparison keep using `scripts/snapshot_diff.py` on saved snapshot files — it
masks volatile tokens (timestamps, ids) that raw diffs would flag as changes.

## Auth, storage, and blockers

The blocker protocol's verification tools:

```bash
agent-browser open <url> --headed        # user logs in themselves in the visible window
agent-browser state save auth.json       # save cookies/localStorage/sessionStorage after their login
agent-browser state load auth.json       # restore in any later session — no secrets in chat
agent-browser state list|show <file>     # inspect saved states
agent-browser --profile <dir|name> open <url>   # or persist a whole Chrome profile across runs
agent-browser cookies [get|set|clear] / storage local [set <k> <v>] / storage session
```

`auth save <name>` / `auth login <name>` (stored login profiles) and
`set credentials <user> <pass>` (HTTP basic auth) exist, but they put secrets on
the command line — **the agent never runs them**. If the user wants stored
auto-login, they run `auth save` themselves in their own terminal; the agent only
ever consumes the resulting session via `auth login <name>`-free means:
`state load` or a `--profile` the user prepared.

`storage local`/`cookies clear` are also the clean way to reset run-created
client state between workflows.

## Sessions (parallel fan-out)

Each session is an isolated browser instance (own cookies, storage, state) — one
per explorer/tester agent:

```bash
agent-browser --session explorer-billing open <url>   # or AGENT_BROWSER_SESSION=<name>
agent-browser session list                             # active sessions
agent-browser --session explorer-billing close         # close one; close --all for everything
agent-browser session info                             # daemon diagnostics
```

The daemon idles out after ~1h (`AGENT_BROWSER_IDLE_TIMEOUT_MS` to change) — a
long paused run (waiting on a user blocker) may need state re-loaded on resume:
save state before long waits.

## Console & network baselines

For `no_console_errors` / `network_ok`: at the workflow's before-snapshot step run
`console --clear`, `errors --clear`, and `network requests --clear`; after the
workflow read `errors --json` (JS exceptions with message, stack, and file:line —
quote these verbatim in failure records), `console` (all logs), and
`network requests --filter <api-pattern>` — the buffers now contain only the
workflow's window.

## Mocking, evidence, extras

```bash
agent-browser network route "<url-pattern>" --body '<json>'   # mock a response
agent-browser network route "<url-pattern>" --abort           # block requests
agent-browser network unroute [url]                           # remove mocks
agent-browser set offline on|off                              # offline testing
agent-browser trace start … trace stop [path]                 # DevTools trace for a failure
agent-browser record start <path> … record stop               # WebM video of a flow
agent-browser pdf <path>                                      # page as PDF
agent-browser set viewport <w> <h> / set device <name> / set media dark|light
agent-browser a11y [--json]                                   # accessibility audit — cheap extra findings for REPORT.md
agent-browser read [url]                                      # rendered-text fetch, no snapshot needed
```

Mocks are useful for specing error-state workflows ("shows a retry banner when
the API fails") — always `unroute` before real assertions, and record any mock
used in the workflow spec.

## Gotchas

- Refs go stale on any page change; a missing-ref error after navigation means
  "re-snapshot first", not "element gone" — re-snapshot before recording a
  `target_not_found` failure.
- A pending native dialog blocks other commands: check `dialog status`, then
  `dialog accept`/`dialog dismiss`. Treat an unexpected dialog as an observed
  effect worth recording.
- `fill` clears the field first; `type` types into the element it targets;
  `keyboard type` types at the current focus. Synthetic Enter may not equal
  clicking the real submit button — prefer the button for form workflows.
- Headless is the default; `--headed` shows the window (needed whenever the user
  must act in the browser). Behavior can differ between the two — test in the
  mode you discovered in.
- If a command is rejected as unknown, trust `agent-browser --help` and
  `skills get core --full` over the website — the built-in skills are
  version-matched to the binary.
- `batch` runs several commands in one invocation, and `&&`-chaining works —
  use them to cut per-command overhead when you don't need intermediate output.
