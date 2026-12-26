# Mock identity · Coordinator review

## Outcome

The user reviewed the local demo and approved committing and pushing it.
The two selectable doctors are fictional and have no credentials.
This is not production authentication. PostgreSQL and real patient data remain
out of scope.

## Handoffs and checks

| Executor | Result |
| --- | --- |
| Backend | Typed demo sessions, server-scoped chat access and expiry/revocation |
| Design | Responsive sign-in and workspace handoff using existing tokens |
| Web | React sign-in, workspace display, sign-out and expired-session handling |
| Mobile | Flutter contract handoff only, including the new sign-in requirement |
| Testing | Independent acceptance coverage for isolation, errors and schemas |
| Coordinator | Reviewed changes, verified tests, exported OpenAPI and started previews |

The coordinator ran 8 backend, 16 acceptance and 14 web tests. All passed.
The production web build and OpenAPI export check passed. A live local API smoke
check returned 201 for creation, 404 across workspaces, 204 on sign-out and 401
for a revoked token. The web preview returned 200. The user reviewed the
desktop workflow. Physical device checks remain open.

## Contract implications

Existing chat response shapes are preserved. Chat routes now require a bearer
session, so clients using the previous preview must sign in first. Tokens and
chats live in process memory and disappear on restart. The demo selector allows
anyone to choose either identity. Production identity, persistent memberships,
patient linking and durable storage remain separate work.

The shared [OpenAPI export](../stage_05_web/contracts/openapi.json) can guide
React and future Flutter models. Run `python -m stage_05_web.export_contract --check`
from the repository root with backend dependencies installed. Review
contract changes before regenerating the export.

## Manual preview

- [React workspace](http://127.0.0.1:5176/)
- [FastAPI Swagger](http://127.0.0.1:8016/docs)

Sign in as one fictional doctor and create a chat. Sign out and choose the other
doctor. Confirm the first doctor's chat is absent. Sign back in as the first
doctor and confirm it is still visible while the server is running. Also check
source viewing, language and theme controls. In Swagger, use the demo-session
endpoint and its bearer authorization to try the chat routes.

## Sign-out review feedback

The user confirmed workspace separation and chat preservation, and requested a
confirmation before sign-out. The updated preview adds a confirmation dialog
with Cancel and Sign out actions. Escape cancels and restores focus. The
dialog uses the localized UI catalog. The earlier preview remains running so
its in-memory chats are not reset.

The updated [React preview](http://127.0.0.1:5177/) uses the separate
[API preview](http://127.0.0.1:8017/docs). Sessions and chats do not transfer
between these preview servers. The web build, 17 web tests, 8 backend tests,
16 acceptance tests and the OpenAPI export check passed. The user confirmed
the popup worked and verified session creation, workspace access and revocation
in Swagger. Native dialog keyboard behavior on physical devices remains open.
