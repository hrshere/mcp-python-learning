# Stage 05 — Screen 03 Source Viewer

## Goal

Add the fictional source preview to the existing React workspace. Keep Stage 03
paused and leave the native Figma file unchanged. Use the reviewed design and
`design/review-log.md` for layout corrections.

## Shared contract

- `GET /api/v1/sources/{source_id}?locale=en|hi` returns `id`, `title`, and `pages`.
- The fictional sample source is `workspace-guide`.
- Each page contains `page_number` and `text`. Use fictional local content.
- Assistant messages expose `sources`, a list of `source_id`, `page_number`, and
  `label`. Doctor messages have an empty list. Preserve existing chat contracts.
- Unknown sources use the existing structured 404 error. Localize visible labels
  through the UI catalog and preserve the feature flag.

## Assignments and handoffs

| Owner | Scope | Handoff |
| --- | --- | --- |
| Backend | Typed source endpoint, message references, catalog and unit tests | Verified API contract and files |
| Design | Screen 03 handoff from Figma and review notes | Responsive behavior and accessibility guidance |
| Web | Consume the contract and design handoff | Source preview, resizing, mobile return and error handling |
| Testing | Independent HTTP acceptance cases | Results and gaps for coordinator |
| Coordinator | Integrate, verify, record results and make scoped commits | Final status and remaining work |

Backend and Design establish the contract and handoff first. Testing can prepare
independently. Web can implement against the agreed contract and verify against
the backend. Each executor reports owned files, checks and blockers. The
coordinator commits each role's changes separately after verification.

## Acceptance

- A source link opens the requested fictional page alongside chat on desktop.
- The divider is resizable, with readable wrapping and keyboard access.
- On mobile, the viewer fills the available width and returns to the same chat.
- Loading, missing-source and service-error states are distinct and recoverable.
- English and Hindi labels, themes and source feature settings remain supported.
- Run backend, web and independent HTTP tests plus the web production build.

## Boundaries

This is a local mock preview. No live AI, uploads, patient data, voice, persistent
storage, native PDF rendering, Figma edits or remote push are included. Record
any remaining design differences for later Figma reconciliation.

## Progress

- [x] Backend contract and unit checks
- [x] Design handoff
- [x] Web integration and checks
- [x] Independent acceptance checks
- [x] Coordinator code review and automated verification
- [x] User manual preview review
- [ ] Focused commits and push after user approval
