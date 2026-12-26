# Stage 05 · Mock identity and workspace contracts

## Scope

Add a local fictional sign-in flow and workspace-scoped chat access. Keep the
existing chat and source response shapes stable. No database, real credentials,
patient records, live AI, deployment, commits or pushes in this slice.

## Shared API contract

- `GET /api/v1/demo/doctors` returns `{items: [{id, display_name}]}`.
- `POST /api/v1/auth/demo-session` accepts `{doctor_id}` and returns
  `{access_token, token_type: "bearer", doctor: {id, display_name},
  workspace: {id, name}}`.
- `GET /api/v1/session` returns `{doctor: {id, display_name}, workspace:
  {id, name}}`. `DELETE /api/v1/session` revokes the bearer token and returns 204.
- Chat list, detail, create and message routes require a bearer session. Scope
  all reads and writes to the workspace resolved on the server. Return the
  existing error envelope with 401 for invalid sessions and 404 for other
  workspaces' chats. No client-supplied workspace authority.
- Preserve existing chat and source schemas. UI catalog adds localized labels
  `demo_sign_in`, `demo_sign_out`, `choose_doctor`, `demo_identity_notice`,
  `workspace_label`, `sign_in_error`, `session_expired`.
- Tokens are opaque, local, in-memory and expire or are revoked on sign-out.
  The web client keeps them in memory only and clears chat state on sign-out.
  This demo identity selector is not production authentication.

## Ownership

Backend owns API schemas, in-memory sessions and scoped repositories and unit
tests. Design owns the sign-in/workspace handoff using existing tokens. Web
owns React integration, session reset and responsive states. Testing owns
independent acceptance checks for isolation, revocation and schemas.
The coordinator owns review, integration and user reporting. Agents report
actual files and checks. No commits or pushes before user review and approval.

## Acceptance

- Two fictional doctors can sign in and see only their own chats.
- Missing or revoked tokens fail, and cross-workspace chat reads and writes
  return 404. Signing out clears the client conversation state.
- Existing chat/source fields and locale/theme behavior remain compatible.
- OpenAPI describes the new models. React and future Flutter can use the same
  public contract. Mock and future database adapters must preserve its shape.
- Run backend, web and independent acceptance tests plus the web build.

## Review gate

Use local previews with fictional data. The user checks the UI and Swagger
before deciding whether to commit and push. PostgreSQL design remains a separate
hands-on step with the user.

## Progress

- [x] Backend and typed contracts
- [x] Design and mobile handoffs
- [x] React integration
- [x] Independent acceptance checks and coordinator verification
- [x] Local previews started
- [x] User review and approval to commit and push
