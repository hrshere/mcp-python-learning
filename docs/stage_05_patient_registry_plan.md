# Stage 05 · Patient containers and chats

## Approved scope

Each fictional patient has a workspace container. Open a patient to see their
chats, start another chat in that context, and reopen earlier chats. General
chats remain separate. Search and registration help doctors find and add patients.

The local server stores patients and chats in memory. The preview uses demo
identity and mock responses. Restarting the server clears these records. No
database, real authentication, live AI or clinical record integration is included.

## API boundary

- Patient registration, search and detail use `/api/v1/patients`.
- Create a chat with `first_message` and an optional `patient_id`.
- `GET /api/v1/chats?patient_id=...` returns that patient's chats.
- `GET /api/v1/chats?scope=general` returns general chats.
- Chat details include the associated patient context. The server checks workspace
  ownership before creating or listing patient chats. Inaccessible patients return
  404. Clients cannot supply a workspace identity.

## Execution and review

The coordinator implemented the container behavior across backend and web and
updated tests directly. Earlier uncommitted directory work was reused. No new
agents were delegated for this scope. Review the local preview and tests before
any commit or push.
