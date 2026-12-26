# Workspace acceptance tests

These checks start a local FastAPI process on a temporary loopback port and
exercise the public HTTP contract with fictional data. The process is stopped
after the tests. No external AI or vector database services are called.

From the repository root, with the backend requirements installed in your
active Python environment:

```sh
python -m unittest discover -s stage_05_web/acceptance_tests -v
```

The checks cover localized configuration and fallback, OpenAPI response
schemas, chat creation and continuation, separate histories, request validation,
and missing chat errors. Browser layout and interaction checks require the web
client and are tracked separately.
