# Stage 03 pause and UI handoff

## Current Stage 05 preview

Stage 03 remains paused. Stage 05 now has a local React and FastAPI preview
for general chats, fictional replies, suggested questions and UI settings.
See the [delivery log](stage_05_delivery_log.md) for test results and the
[design review log](../design/review-log.md) for pending visual refinements.
Patient linking, source viewing, voice, authentication and persistent storage
remain pending. The historical handoff below records the original direction.

## Pause point

Stage 03 development is on hold while work moves to the UI. The last local
test run passed 129 tests. Existing changes and live experiment results are
committed locally. No further ingestion or live model calls are planned during
the pause.

The capped development index contains 50 vectors. In the first reviewed case,
the supporting passage ranked fifth. Gemini produced a correctly cited draft
when that passage was supplied directly. This does not prove the normal
retrieval-to-generation flow. See the [diagnostic record](grounded_draft_check.md).

## Pending when Stage 03 resumes

- [ ] Run a single live top-five retrieval-to-generation check with the
  test-only labeled evidence gate, then review the draft and citation.
- [ ] Run one unsupported case and verify the static fallback skips generation.
- [ ] Verify separate live failure handling where practical. Local simulated
  failure tests have already passed.
- [ ] Review ranking and chunking across a representative evaluation set.
  Validate evidence sufficiency with clinician-reviewed cases before clinical use.
- [ ] Resolve reference and provider permissions for the intended use.
- [ ] Only after the small checks succeed, ingest the first quarter resumably
  and repeat retrieval and fallback evaluation on the larger collection.
- [ ] Arrange clinician review and record feedback. Clinical validation remains
  pending, as does an approved deployment and privacy review.

## Original UI starting point

**Decision:** Use React JS for the web client and FastAPI for the backend.
PostgreSQL is the proposed database. The local preview currently uses
in-memory chats. The browser must never receive provider API keys.

For the first implementation, consider Vite for the React development setup.
Styling and component libraries remain open decisions.

### Backend decision

The earlier Django REST Framework recommendation is superseded by the user's
choice of FastAPI. See the [Stage 05 web architecture](stage_05_web_architecture.md)
for UI configuration, responsiveness, localization and theme requirements.
Keep AI orchestration behind a Python service boundary and use a durable worker
for long-running jobs when needed.

## Original roadmap placement

The web client belongs to Stage 05, web and API integration. Begin its
React workspace with fictional data while Stage 03 remains paused. Stage 04
agent orchestration can be developed later if the workflow needs it. The initial
UI can use a mock API without depending on autonomous agent loops. Integrate
with Stage 03 after the pending retrieval and generation checks are reviewed.

Begin with a synthetic-data doctor workspace. Show the active practice or
hospital, a patient encounter, a complaint input, and a panel for suggested
follow-up questions with source citations. Show an explicit insufficient-evidence
state and a separate service-unavailable state. Keep suggestions separate from
the clinician's approved notes. Use clearly labeled mock responses while the
AI pipeline is paused.

The first UI review should cover workspace switching, entering a complaint,
viewing a draft and its source, and the two failure states. Patient records,
authorization and production integration remain separate implementation work.

## Original collaborative UX approach

Aim for one primary action per screen, short labels, generous spacing and a
clear visual hierarchy. Show the active workspace and encounter. Keep suggested
follow-ups in one compact section and reveal supporting sources on demand.
Keep clinician notes separate from unapproved AI suggestions. Show failures
where the result would appear. Include keyboard access and readable contrast.

The user can describe the real consultation sequence, identify the must-have
fields and review a small wireframe. The assistant can prepare the layout and
iterate on it with fictional cases. Review one screen at a time before adding
more navigation or components. The first open question is whether a doctor
starts by selecting an existing patient or by opening a quick case.

## Conversation-first workspace proposal

The user proposed a Codex-like web experience with a workspace/project list,
new conversations, a message composer with file attachments, voice dictation,
live voice conversation, and an optional document viewer beside the chat.
This was the design direction for review. The current local preview implements
general chats and mocked replies. Patient linking, documents and voice remain
planned.

**MVP decision:** Start with individual doctors. The sidebar can show recent
chats and a patient list. New Chat opens a general conversation immediately,
without requiring a patient. Doctors can use it for general questions or searches.
Selecting a patient opens their encounters and related conversations. A patient
context is attached only by an explicit action. Show whether a chat is general
or linked to a patient, and keep files and messages scoped to that context.
Hospital memberships can be introduced later using the workspace model.

### Readiness for the first screen

The conversation-first text workspace has enough direction to start a mock UI.
Use fictional chats and patients. A draft can be reviewed for spacing, navigation,
and whether linking a patient is easy to discover. Branding, exact sidebar
grouping, and the file and voice controls can be refined during that review.
Actual uploads, voice capture, clinical integration, and access controls need
separate design and verification before use with real patient information.

For the first screen, use a collapsible workspace/conversation sidebar, a
central conversation with a compact composer, and a document preview panel
that opens only when a file or citation is selected. Keep the active practice
and patient encounter visible. A practice workspace is an access boundary;
conversations and files must stay in their authorized workspace and encounter.

Start with fictional text conversations and a mock attachment preview. Add
actual uploads with access controls and file validation, then dictation with
editable transcripts. Treat live two-way voice as a later milestone requiring
consent, privacy and provider review. The user can review the first layout
before these capabilities are implemented.
