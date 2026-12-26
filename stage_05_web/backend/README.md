# Stage 05 workspace API

This local preview serves the first workspace screens using fictional data.
Chats live in process memory and disappear on restart. The assistant response
and suggested questions are fixed examples. Live AI, patient linking, file
uploads and voice services are not connected. The source viewer serves
fictional, locally stored pages.

## Run locally

From the repository root, install the dependencies in a virtual environment
and start the API:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r stage_05_web/backend/requirements.txt
python -m uvicorn stage_05_web.backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API reference.
The default CORS origins are `http://localhost:5173` and
`http://127.0.0.1:5173`. Set `STAGE05_CORS_ORIGINS` to a comma separated list
when using another local web address.

## Contract

| Method | Route | Response |
| --- | --- | --- |
| GET | `/api/v1/health` | `{ "status": "ok" }` |
| GET | `/api/v1/ui-config?locale=hi` | Versioned UI configuration and localized labels |
| GET | `/api/v1/demo/doctors` | Available fictional doctors |
| POST | `/api/v1/auth/demo-session` | Bearer token, doctor and workspace from `doctor_id` |
| GET | `/api/v1/session` | Current doctor and workspace |
| DELETE | `/api/v1/session` | Revokes the current token and returns 204 |
| GET | `/api/v1/chats` | Chat summaries in `items` |
| POST | `/api/v1/chats` | Chat detail, from `first_message` and optional `locale` |
| GET | `/api/v1/chats/{chat_id}` | Chat detail |
| POST | `/api/v1/chats/{chat_id}/messages` | Updated detail, from `text` and optional `locale` |
| GET | `/api/v1/sources/{source_id}?locale=hi` | Source ID, title and numbered text pages |

Chat routes require an `Authorization: Bearer <token>` header. Workspace
ownership comes from the server session. Invalid, expired and revoked sessions
return 401. A chat in another workspace returns 404. Tokens expire after eight
hours and are lost on server restart. The demo selector provides no production
identity verification.

Each message has an ID, role, text, timestamp, mock flag and
`suggested_questions` list. Assistant suggestions contain up to three strings.
The doctor can send a suggestion through the messages endpoint. An unknown or
omitted locale falls back to English.

Messages also include a `sources` list. Assistant references contain
`source_id`, `page_number` and `label`. Doctor messages have an empty list.
The fictional `workspace-guide` contains two pages. Pass the active locale
when opening a source to display its translated text.

Errors use an `error` object with `code`, `message` and `details`. Validation
errors return HTTP 422 and missing chats or sources return HTTP 404.

The UI catalog at `app/data/ui_catalog.json` contains labels, feature flags,
themes, locales and starting points. Restart the API after editing it. Feature
flags describe preview availability and provide no authorization.

## Unit checks

```sh
python -m unittest discover -s stage_05_web/backend/tests
```

This preview has no production authentication or durable storage. Keep it on
the local machine and use fictional content only.
