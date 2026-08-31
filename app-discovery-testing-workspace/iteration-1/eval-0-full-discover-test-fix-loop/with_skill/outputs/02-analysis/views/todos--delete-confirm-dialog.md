# Confirm delete (dialog on Todos)

## Purpose
Confirmation gate before a single todo is deleted. Appears to protect against
accidental row deletion.

## Layout & contents
Modal card (`div[role=dialog][aria-modal=true]`, labelled by heading) inside a
backdrop `#confirm-dialog.dialog-backdrop[hidden]`:
- Heading: **Confirm delete**
- Body text: "Delete this task?" (`#confirm-text` — likely templated per task)
- Actions: **Cancel** and **Delete** (red/`danger`)

## Actions
| Element | Effect | Risk | Confidence |
|---|---|---|---|
| button "Cancel" | closes the dialog; list unchanged | safe | observed |
| button "Delete" | appears to permanently delete the selected todo | destructive (mutating when the row is a this-run fixture) | unprobed |

## Reached from / leads to
- Reached from: row **Delete** button on the Todos view (observed working after
  click recalibration; dialog body templates the target todo's text).
- Leads to: back to Todos (dialog close) on either action.

## Overlays
None.

## Notable observations
- Open (via row Delete) and close (via Cancel) observed working. Only the
  destructive Confirm button remains unprobed until Phase 3.
