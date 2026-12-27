# Case chat handoff

## Decision and scope

Use the existing chat composer and suggested-question controls for the fictional
hand-pain example. The existing starting point supplies the initial complaint
from the server. Sending a question produces a server-provided simulated answer
and the next suggestions. The client renders the returned contract. No database,
live AI, or clinical validation is included.

## Coordination correction

The earlier implementation was performed by the coordinator across component
roles. No separate agents were delegated that implementation. The coordinator
also missed the difference between a separate case screen and the requested
ordinary chat flow. The correction is delegated as recorded below. The root
agent guide and component guidelines now require actual assignments and
handoffs when orchestration is requested.

## Assignments

| Executor | Scope | Guideline |
| --- | --- | --- |
| Backend agent | Normal chat trigger, server-owned copy and branching, typed response and revised-answer endpoint | Backend and design/shared contracts |
| Web agent | Render ordinary chat and server suggestions, remove dedicated case UI and bundled backend content | Web client |
| Testing agent | Independent API, client and workspace-isolation acceptance checks | Testing |
| Coordinator | Integrate handoffs, inspect client/server boundary, verify results and present for manual review | Coordinator and assignment/reporting |

No mobile implementation or new visual design was assigned for this correction.
The shared API contract remains available to the future Flutter client.

## Returned handoffs

- Backend agent aligned all 30 question texts and IDs with the provided example.
  The six-turn sample path returns a typed clinical summary and provisional
  assessment. Alternate answers can lead to urgent or clinician review. The
  server owns the trigger, copy, answer options and branching. OpenAPI was updated.
- Web agent removed the separate simulator and the bundled server catalog.
  Ordinary chat renders server suggestions and supports changing the latest
  simulated answer. Startup retries until server configuration is available.
- Design agent reviewed the existing reference. Screen 02 notes now record the
  five-suggestion example and compact answer editor. Figma updates remain pending.
- Testing agent checked all 30 question texts against a test-only copy of the
  example, the six-turn path, alternate outcomes and workspace isolation.
  Coordinator independently ran 15 backend, 25 HTTP and 21 web tests, the
  production build, OpenAPI check and whitespace check successfully.
- Coordinator verified the local preview API reaches a conclusion through ordinary
  chat. The web and API previews use separate local ports for manual review.

The case remains a finite fictional teaching simulation. Unrecognized follow-up
questions receive guidance to select an available suggestion. No live AI or
database is connected. Clinical validation is outstanding. No commits or pushes
were made for this correction.

## Review gate

Record each returned handoff and verification here before requesting manual
review. No commit or push is authorized until the user reviews the preview and
approves those actions.
