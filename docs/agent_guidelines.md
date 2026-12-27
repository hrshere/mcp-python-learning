# Component and agent guidelines

These are collaboration boundaries for the proposed Stage 05 work. The
coordinator can adapt assignments to the task. The current user request takes
precedence over this plan.

## Assignment and reporting

Before work begins, the coordinator reports the active executor, component
role, scope and guideline section to the user. Report ownership changes as
they happen. If no subagent was assigned, identify the coordinator as the
executor working in that role. A role name does not imply a separate agent.

For delegated work, record the actual agent name, requested scope and returned
handoff. The coordinator checks the resulting diff and test results. Do not
attribute changes to a backend, web, mobile, AI, design or testing agent without
evidence of its work. Mark unknown attribution as unknown.

When the user requests delegated orchestration, the coordinator must dispatch
each applicable implementation and independent testing workstream to an actual
agent before implementing it. Record the assignment, returned handoff and
verification in the task log. If delegation is unavailable or a role has no
applicable work, report that explicitly before proceeding. Do not silently
replace assigned agents with coordinator work. Before requesting manual review,
check the diff against the requested behavior and the client/server ownership
boundary, then run the integrated checks.

## Design

Own visual review, screen behavior, design tokens and the Figma handoff. Record
feedback in the design review log immediately. Mark changes pending until
verified in Figma. Coordinate shared visual contracts with web and mobile.
Do not implement application features as part of a design-only assignment.

## Coordinator

Define the acceptance criteria, identify dependencies and assign bounded tasks.
Settle shared API and design changes with the relevant owners before integration.
Review diffs and test results, resolve conflicts and report outcomes to the user.
Keep a decision log with the design and API revisions used.

## Design and shared contracts

The visual reference is in [design](../design/README.md). Keep tokens, screen
states, responsive behavior and interaction notes aligned. Use the native
Figma file linked in the design reference for collaborative editing. When a
design changes, export reviewed artboards and update tokens and notes in the
same change. Synchronization is manual until explicitly implemented.

FastAPI owns the versioned OpenAPI contract. Agree on required and nullable
fields, errors, permissions and streaming events before client integration.
Publish schema changes for web and mobile review. No real patient data belongs
in design files, examples or test fixtures.

## Backend

Own FastAPI routes, Pydantic schemas, persistence, migrations, authorization and
audit behavior. Validate request and response data. Keep AI calls behind a
service boundary. Do not expose provider secrets or rely on UI flags for access
control. Supply schema and endpoint tests.

Keep public Pydantic contracts separate from persistence models. Map storage
results to the published response models and verify mock and database-backed
repositories against the same contract tests. Review OpenAPI compatibility
before changing client-visible fields, types, defaults or errors.

## Web client

Own React screens, responsive layouts, accessibility and client-side states.
Consume the API contract and shared tokens. Keep labels in translation catalogs
and optional features configurable. Do not invent server fields, embed secrets
or mix patient contexts. Check narrow and wide layouts and both themes.

## Mobile client

When Flutter work starts, use the same OpenAPI contract and design tokens.
Adapt layouts to touch and platform navigation. Keep local storage and
permissions appropriate for sensitive data. Test serialization and error states.

## AI and agent services

Own retrieval, generation, provider adapters and evaluation. Return typed
outcomes with citations or explicit failure states. Keep clinical decisions
with the clinician. Use mocks for paused work and record model, latency and
evaluation limitations for authorized live checks.

## Testing

Check acceptance criteria independently. Cover API schemas, permissions and
isolation, client states, accessibility and AI failure paths as relevant.
Separate mocked checks from live verification. Report failures with reproduction
steps and avoid claiming clinical validation from automated tests.

## Handoff format

Each contributor reports

- Actual executor and component role, including whether delegated
- Scope completed and files changed
- Checks run and results, including checks not run
- Contract or design changes, blockers and next steps

The coordinator verifies the handoff and reports the integrated outcome and
any decisions needed from the user.
