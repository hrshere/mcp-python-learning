# Flutter handoff · Mock identity and workspace

**Executor** — Mobile client contract reviewer, following the Mobile client
and Design and shared contracts sections of [agent guidelines](../../docs/agent_guidelines.md).
This is a handoff for future Flutter work. No Flutter implementation is included.

## Shared models

Use the FastAPI OpenAPI schema as the source for Dart models. Match the public
JSON field names and types exactly. The current identity models are:

- `Doctor` with `id` and `display_name`, both strings.
- `Workspace` with `id` and `name`, both strings.
- `DoctorList` with `items`, a list of doctors.
- `DemoSessionRequest` with `doctor_id`.
- `SessionContext` with `doctor` and `workspace`.
- `DemoSessionResponse` with the session context fields, `access_token` and
  `token_type` fixed to `bearer`.

Chat IDs are UUID strings in JSON. Parse timestamps as ISO 8601 values and retain
the existing message, source and suggestion fields. Keep response models separate
from future database models. Validate fixtures and both repository implementations
against the same API contract.

## Session flow

1. Load `GET /api/v1/demo/doctors` and let the user choose a fictional doctor.
2. Send `POST /api/v1/auth/demo-session` with `doctor_id`.
3. Keep the returned token in memory for this local demo. Send it as a bearer
   authorization header for chat routes and `GET /api/v1/session`.
4. On sign-out, call `DELETE /api/v1/session` and clear local token, chat history,
   selected source and drafts. A successful delete returns 204 with no JSON body.
5. On 401, clear the session and return to sign-in. A 404 can mean the requested
   chat is missing or belongs to another workspace. Handle 422 validation errors
   using the structured error details. Show a retry for network or service errors.

The server determines the workspace from the token. Never use a client-provided
workspace ID as authorization. These demo identities are selectable without
credentials and are for local fictional data only.

## Compatibility and gaps

- Existing chat response shapes remain unchanged. Chat endpoints now require a
  bearer session, so clients using the earlier preview must add sign-in first.
- The demo session expires after eight hours or on revocation. The response does
  not expose an expiry time or refresh endpoint; handle 401 rather than assuming
  a refresh capability.
- Real sign-in, secure mobile token storage, refresh and revocation policy,
  durable workspace memberships and patient linking need separate design.
- Generate Dart models and add serialization and error tests when Flutter work
  starts. Review OpenAPI changes for compatibility with both clients.
