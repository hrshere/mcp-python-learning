# Clinical Workspace web client

The React client provides the first three workspace screens using the local
FastAPI contract. Conversations and assistant replies are fictional. The
backend stores chats in memory and loses them on restart.

## Run locally

Start the backend using its [setup guide](../backend/README.md). The default
API address is `http://127.0.0.1:8000/api/v1`.

From this directory, run:

```sh
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. Set `VITE_API_BASE_URL` in a local environment
file if the API runs at a different address. The backend must allow the
browser origin through its CORS configuration.

## Checks

```sh
npm test
npm run build
```

The web client reads visual tokens from [the shared design system](../../design/tokens.json).
It requests UI labels, language options, starting points and feature flags
from the API. The versioned catalog supplies a limited offline view while the
API is unavailable. Chat operations require the API.

Source links open a fictional text preview of the cited page. On desktop, the
source sits beside the conversation with a divider that supports pointer and
keyboard resizing. On narrow screens, the preview fills the available width
and the return control restores the conversation. Loading, missing source and
service error states are shown in the viewer. This preview does not render
PDF files.

Attachments, dictation, live voice and patient linking remain unavailable until
their respective services are implemented. The Figma reference and
[review log](../../design/review-log.md) describe the intended interaction and
responsive behavior.
