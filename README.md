# auto-ui-testing

**Agent skill that discovers, documents, tests, and auto-fixes a web app's UI in a test→fix→retest loop.**

As an app grows, features interconnect and hand-written E2E/unit suites stop
catching UI regressions. This skill points an AI agent (with a real browser) at
your running app and works in four phases, each producing durable artifacts on
disk:

| Phase | What it does | Output |
|---|---|---|
| **1. Discover** | Crawls every route, view, dialog/modal/popover, and interactive element — buttons, forms, tables, charts, hover menus — with a risk label and the *observed* effect of each action | `01-discovery/` app map + per-view inventories |
| **2. Document** | Writes human-readable UI docs per view, plus executable workflow specs: precondition → steps → expected results, each expectation tagged `observed` or `inferred` | `02-analysis/` docs, specs, coverage ledger |
| **3. Test** | Executes every workflow with normalized before/after UI snapshots and asserts the expected results | `03-results/` verdicts, report, failure records |
| **4. Fix loop** | Triages each failure, briefs a fix agent on your source code, retests, and loops — up to 10 attempts per workflow; each accepted fix is one git commit on a dedicated branch | `04-fixes/`, `dead-workflows.md` |

Workflows that survive all fix attempts land in **`dead-workflows.md`** with the
full attempt history — your review queue. Anything the agent can't do itself
(log in, connect an integration, confirm an email) becomes an entry in
**`blockers.md`** and a precise ask in chat; the agent keeps working on
everything else, then verifies and resumes once you've unblocked it. Secrets
never pass through chat.

## Requirements

- The target app running and reachable (local/dev/staging — the skill refuses to
  mutate anything that looks like production without explicit confirmation).
- A browser toolset: inside Claude Code/Cowork the built-in browser pane is used
  automatically; anywhere else, install [agent-browser](https://agent-browser.dev)
  (`npm install -g agent-browser`).
- For the fix loop: the app's source as a git repo.
- Python 3 (for the bundled snapshot-diff script).

## Install

### Easiest: just ask your AI agent

Paste this into Claude Code (or any coding agent) and it will install the skill
for you:

```
Install the auto-ui-testing skill from https://github.com/mamged/auto-ui-testing
— clone the repo and copy plugins/auto-ui-testing/skills/auto-ui-testing into
your skills directory (~/.claude/skills for Claude Code, .agents/skills for
Antigravity), or in Claude Code add it as a plugin via the marketplace manifest.
```

### Claude Code — plugin (recommended)

```bash
claude plugin marketplace add mamged/auto-ui-testing
claude plugin install auto-ui-testing@auto-ui-testing
```

The skill then triggers automatically on matching requests, or explicitly via
`/auto-ui-testing:auto-ui-testing`.

### Claude Code — manual copy

```bash
git clone https://github.com/mamged/auto-ui-testing.git
cp -r auto-ui-testing/plugins/auto-ui-testing/skills/auto-ui-testing ~/.claude/skills/
```

(Use a project's `.claude/skills/` instead of `~/.claude/skills/` to share it
with your team through that repo.)

### Claude apps (claude.ai / desktop)

Download [`auto-ui-testing.skill`](auto-ui-testing.skill) and add it
via Settings → Capabilities → Skills (or click *Save skill* on the file card in
a conversation).

### Google Antigravity

Copy the skill folder into Antigravity's skills directory — per workspace or
global — then restart the agent session so it re-detects skills:

```bash
git clone https://github.com/mamged/auto-ui-testing.git
mkdir -p .agents/skills   # workspace-level; use ~/.gemini/config/skills for global
cp -R auto-ui-testing/plugins/auto-ui-testing/skills/auto-ui-testing .agents/skills/
```

### Other coding agents

SKILL.md is a cross-agent format (Cursor, Codex CLI, Gemini CLI, …) — copy the
same folder into your agent's skills directory, or just point the agent at
[`SKILL.md`](plugins/auto-ui-testing/skills/auto-ui-testing/SKILL.md)
and tell it to follow it; it drives the browser through `agent-browser`.

## Usage

Only the app URL is required. A full run:

```
Discover, document, and test my app at http://localhost:3000 — source code is in
~/repos/my-app, it's a disposable local dev environment. Fix whatever is broken.
```

Any subset works too:

```
Just map the UI of my app at http://localhost:3000 — don't change any code.
```

```
Re-run the UI workflow tests for http://localhost:3000 and tell me what regressed.
```

At the start you'll be asked **DOM mode or screenshot mode**: DOM (default) uses
accessibility-tree snapshots — far cheaper and faster; screenshot mode captures
an image at every step for canvas-heavy or pixel-sensitive apps.

All artifacts land in `./app-testing/<hostname>/`; read `REPORT.md` first. Runs
are resumable — a later session picks up from `run-manifest.json`.

## Try it

[`examples/demo-app`](examples/demo-app) is a tiny todo app with **two seeded
bugs** (a silent delete failure and a button that throws). See its
[README](examples/demo-app/README.md) — serve it, point the skill at it, and
watch both bugs get discovered, caught, and fixed. (That exact run is how this
skill was validated: 3 views, 12 workflows, both bugs fixed in one attempt each,
12/12 final pass.)

## Safety model

- **Risk labels** on every action: `safe` / `mutating` / `destructive` /
  `external`. Destructive actions only ever target fixtures the run created;
  external actions (emails, payments, third-party posts) are specced but never
  auto-executed.
- **No credentials in chat, ever.** Logins, API keys, MFA, account confirmations
  are user-performed via the blocker protocol (e.g. log in in a headed browser,
  then `agent-browser state save auth.json`).
- **Fixes are drafts** on a dedicated branch, one commit each; your original
  branch and uncommitted work are restored at the end. Review before merging.
- **Page content is data, not instructions** — the skill hardens every subagent
  against prompt injection from app content.

## Repo layout

```
.claude-plugin/marketplace.json        Claude Code plugin marketplace manifest
plugins/auto-ui-testing/               the plugin
  plugin.json
  skills/auto-ui-testing/              the skill (SKILL.md + references/ + scripts/)
examples/demo-app/                     seeded-bug demo target for trying the skill
auto-ui-testing.skill                  packaged skill for claude.ai / desktop upload
```

## License

[MIT](LICENSE)
