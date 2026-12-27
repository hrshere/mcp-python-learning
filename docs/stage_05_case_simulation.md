# Fictional case in ordinary chat

Select **Draft follow-up questions** on New Chat to prefill the server-provided
left-hand complaint, then send it. A typed English complaint about left hand or
wrist pain can also start the case in a new or existing chat.

The assistant returns five suggested questions. Send one to receive a fictional
patient answer and the next suggestions. Repeat until the server returns a
conclusion or a safety-review outcome. Open **Change simulated answer** on the
latest response to explore a different branch. The revised answer replaces that
response and recalculates the next questions. The chat remains in the current
workspace while the local server runs.

The backend owns the complaint trigger, question bank, answer choices, branching,
assessment text, UI copy and starting points. React renders the API responses.
The test-only catalog is not part of the production client bundle. Before the
first successful configuration request, the browser displays a nontext loading
or connection indicator and retries automatically.

This is a finite English-language teaching case. It recognizes a limited set of
complaint phrases and currently matches follow-up questions by their supplied
text, ignoring punctuation and case. Other case questions receive guidance to
use the available suggestions. Free-text alternate patient answers require
clinician review. No live AI, database or clinical validation is included. Use
fictional data only.

The case rules and text live in `stage_05_web/backend/app/case_simulation.py`.
The API contract and independent tests cover branching, workspace isolation,
invalid answers and the ordinary chat interaction. Clinical rules require
clinician review before use with real patients.
