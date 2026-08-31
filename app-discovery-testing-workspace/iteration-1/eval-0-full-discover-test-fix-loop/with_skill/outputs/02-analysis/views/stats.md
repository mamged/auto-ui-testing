# TaskBoard — Stats (`/stats.html`)

## Purpose
Read-only dashboard summarizing the todo list: how many tasks exist, how many
are completed, how many remain open.

## Layout & contents
- **Top navigation**: same bar as Todos — links **Todos** and **Stats** (current).
- **Heading**: "Stats".
- **Three stat cards**: value + label — **Total tasks**, **Completed**, **Open**.
  All three read **0** at discovery.
- **Caption**: "Counts reflect the todos stored in this browser."

## Actions
| Element | Effect | Risk | Confidence |
|---|---|---|---|
| link "Todos" | navigates to index.html | safe | observed |
| link "Stats" | navigates to stats.html (self) | safe | observed |

No other interactive elements; no charts.

## Reached from / leads to
- Reached from: link "Stats" on Todos.
- Leads to: Todos via link "Todos".

## Overlays
None.

## Notable observations
- Cards read 0/0/0 while the Todos page displays 3 tasks. The caption implies the
  page counts todos in browser storage; storage was empty at rest, so the page is
  *literally* consistent with storage but *not* with what the Todos page shows.
  Whether stats update once todos are actually saved is a Phase 3 workflow
  (`stats-reflects-todos`).
