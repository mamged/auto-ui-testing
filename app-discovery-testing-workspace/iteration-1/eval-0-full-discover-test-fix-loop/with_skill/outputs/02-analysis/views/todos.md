# TaskBoard — Todos (`/`, `/index.html`)

## Purpose
The app's main screen: a single-user todo list. Users add tasks, mark them
done/undone, filter the list, delete individual tasks, and bulk-remove completed
ones. The page footer tracks how many tasks remain open.

## Layout & contents
- **Top navigation** (dark bar): brand "TaskBoard", links **Todos** (current) and **Stats**.
- **Heading**: "My Todos".
- **Add-todo form**: one text input (placeholder "What needs doing?") + blue **Add**
  submit button. A red error live-region below the form ("Please enter a task
  description.") is hidden at rest and shown after an empty submit.
- **Filter group** ("Filter todos"): three toggle buttons — **All** (default,
  highlighted dark), **Active**, **Completed**.
- **Todos list**: one row per task — checkbox, task text (strikethrough when
  completed), red **Delete** button. At discovery the list held 3 seeded tasks:
  "Review pull requests" (open), "Update deployment docs" (completed),
  "Plan sprint retro" (open).
- **Footer**: "N items left" counter (read "2 items left", consistent with 1 of 3
  completed) + **Clear completed** button.
- **Hidden overlay**: a "Confirm delete" dialog lives in the DOM
  (`#confirm-dialog[hidden]`) — see the dialog view doc.

## Actions
| Element | Effect | Risk | Confidence |
|---|---|---|---|
| link "Todos" | navigates to index.html (self) | safe | observed |
| link "Stats" | navigates to stats.html; no hover menu | safe | observed |
| textbox "New todo" | accepts text; typing does **not** clear a shown validation error | safe | observed |
| button "Add" (submit) | empty input: shows "Please enter a task description.", adds nothing (observed). With text: appears to create a todo (form submission — not probed) | mutating | observed (empty) / inferred (valid) |
| button "All" | default-selected filter; appears to show all todos | safe | inferred |
| button "Active" | filters the list to open todos and takes the pressed/`active` styling; "All" restores (re-probed with calibrated clicks — works) | safe | observed |
| button "Completed" | appears to filter the list to completed todos (sibling Active observed working; Completed verified in Phase 3) | safe | inferred |
| checkbox "Mark \"…\" done/active" (per row) | appears to toggle the task's completed state; accessible name flips with state | mutating | unprobed |
| button "Delete \"…\"" (per row) | opens the "Confirm delete" dialog with templated text `Delete "<todo>"?`; Cancel closes without deleting (observed) | destructive (via dialog) | observed |
| button "Clear completed" | appears to remove all completed tasks | mutating/destructive (destroys pre-existing completed rows) | unprobed |

## Reached from / leads to
- Reached from: app entry URL; link "Todos" on Stats.
- Leads to: **Stats** via nav link; **Confirm delete** dialog via row Delete.

## Overlays
- `todos--delete-confirm-dialog` ("Confirm delete") — opened by each row's Delete button.

## Notable observations
- `localStorage` is **empty at rest** while 3 seeded todos render — seed data is
  not persisted until something writes storage. The Stats page (which says it
  reads stored todos) shows 0/0/0 at the same time.
- Only script is `app.js`. NOTE: an earlier draft of this doc reported the filter
  and Delete buttons as inert; that was a test-harness coordinate artifact, since
  corrected — filters, delete opener, and dialog Cancel are observed working.
