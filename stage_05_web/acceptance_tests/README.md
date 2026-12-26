# Workspace acceptance tests

These checks exercise the public HTTP contract through the local FastAPI
application using an in-process ASGI client and fictional data. No listening
port or external AI or vector database service is needed.

From the repository root, with the backend requirements installed in your
active Python environment:

```sh
python -m unittest discover -s stage_05_web/acceptance_tests -v
```

The checks cover localized configuration and fallback, OpenAPI response
schemas, chat creation and continuation, separate histories, request validation,
and missing chat errors. They also cover source references, demo sessions,
workspace isolation and session revocation. Browser layout and interaction
checks require the web client and are tracked separately.
