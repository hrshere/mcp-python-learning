# Project collaboration guide

Read the user's current request first. This repository contains a paused Stage 03
AI prototype and planned Stage 05 web work. Do not treat plans as implemented.
Follow the relevant component guide in [agent guidelines](docs/agent_guidelines.md).

## Coordination

- The coordinating agent owns scope, dependencies, integration and the user report.
- Assign each contributor a bounded component and identify shared contracts first.
- Use the design reference in [design](design/README.md) for visual work and the
  API contract for data. Record changes to either before dependent work proceeds.
- Keep user changes intact. Do not run live services, upload data or push commits
  unless the user has authorized that action. Make focused commits when requested.
- Report what changed, checks run, remaining risks and decisions needed. Label
  proposed work and unverified results clearly.
- Before each workstream, tell the user which executor is active, its component
  role, scope and applicable guideline section. Repeat this when ownership
  changes. Distinguish a real delegated agent from the coordinator working in
  a component role. Never claim a subagent is active without a delegation.
- Attribute completed changes to the actual executor in the handoff. Verify
  the diff and checks before reporting completion. If attribution is unknown,
  say so. Role labels alone do not establish who made a change.
- For every delegated task, include the applicable section of
  [agent guidelines](docs/agent_guidelines.md) in the assignment. Require the
  executor to read it and return the documented handoff. Record the actual
  assignment and result in the task's handoff log before requesting user review.
- When the user requests orchestration, do not replace applicable agents with
  coordinator implementation without reporting the limitation first. Check the
  requested user flow and server/client data boundary in the integrated diff.

## Current boundaries

- Stage 03 is paused. Use fictional data and mocked AI responses for UI work.
- React is the web client, FastAPI is the backend choice, and Flutter is a future
  mobile client. Share API contracts and design tokens across clients.
- Review visual changes in the design artifacts before updating client layouts.
  Enforce authorization on the server and keep provider credentials off clients.
