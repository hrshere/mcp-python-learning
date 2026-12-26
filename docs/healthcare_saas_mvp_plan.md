# Healthcare AI SaaS — MVP Plan

> The current web-stack decision is React with FastAPI. See the
> [Stage 05 web architecture](stage_05_web_architecture.md) for updated UI and
> backend requirements. Earlier Django proposals below are historical.

The [Stage 05 delivery log](stage_05_delivery_log.md) records the working
fictional-data preview and its tests. Patient records, workspace authorization,
durable storage and live AI remain pending.

## Goal

Support one clinician working in a personal practice and an authorized hospital workspace under one account. Each workspace keeps its patient records and AI sessions separate. Use synthetic data for the pilot.

The product focus is the clinician's consultation workflow. Prioritize reviewing patient history, drafting encounter notes and retrieving reference material for the doctor to review.

This plan builds on the [architecture reference](healthcare_saas_architecture.md). The existing Stage 03 RAG tools are prototypes. The workspace, record and approval features below are proposed work.

## First user journey

1. A doctor signs up and gets a personal practice workspace.
2. The doctor registers a patient, creates a visit, records intake and opens an optional AI assistance session.
3. The doctor reviews suggestions, records findings and finalizes the visit.
4. After accepting a hospital invitation, the doctor switches to the hospital workspace and opens an authorized hospital visit.
5. The doctor returns to the personal practice. Its records remain available and hospital context stays separate.
6. A follow-up creates a new encounter linked to the patient in the same workspace.

## Delivery milestones

| Milestone | Deliverable | Acceptance check |
|---|---|---|
| 1. Identity and workspaces | Sign-in, personal practice creation, hospital invitation and workspace switcher | One account can access two authorized workspaces. Revoked membership removes hospital access. |
| 2. Patient registry | Patient list, registration and search within the active workspace | The same local patient number can exist in different workspaces. Cross-workspace reads and writes are denied. |
| 3. Encounters | Visit list, intake, vitals and clinical notes | Each visit belongs to a patient in the same workspace. Follow-up creates a separate visit. |
| 4. Review and approval | Draft and finalized states, clinician approval, amendments and audit events | Only authorized clinicians finalize. Changes to finalized records retain history. |
| 5. AI assistance | Encounter-scoped session using the existing reference tools, with separate suggestion review | Suggestions stay attached to the authorized encounter. Retrieval errors are visible and never treated as evidence. |
| 6. Pilot walkthrough | Two synthetic workspaces and automated isolation tests | Switching, concurrent sessions and membership revocation do not expose another workspace's records or AI context. |

## Initial screens

| Screen | Main actions |
|---|---|
| Workspace selector | Create a personal practice, accept an invitation, select an authorized workspace |
| Patient list | Search and register patients in the active workspace |
| Encounter | Enter intake and vitals, review history, record findings and treatment |
| AI session | Request assistance for the current encounter and review suggested output |
| Visit history | View approved encounters and start a follow-up |

Show the active workspace and encounter clearly. Bind every AI session to its authorized workspace and encounter, including when several sessions are open at once.

## Data and permission checks

- Model clinician identity separately from workspace membership. Set roles and facility access per membership.
- Scope patients, encounters, notes, suggestions and audit events to the workspace. Enforce same-tenant relationships and database policies.
- Treat a hospital invitation as permission for that workspace only. Cross-organization sharing requires a separately authorized workflow.
- Keep AI output separate from clinician-approved notes. Use synthetic data until privacy, provider processing and hospital requirements are approved.
- Test missing membership, revoked access, cross-tenant IDs, concurrent sessions and unauthorized approval attempts.

## Decisions before a live pilot

Confirm the hospital's existing record system and source of truth, tenant boundaries for hospital groups, care team permissions, contracts, retention and recovery requirements, and AI provider approvals. Validate the clinical workflow with hospital staff. The synthetic prototype can proceed with the assumptions above.

## Working method

Review each milestone with a synthetic example, write tests for the agreed behavior, implement in small changes, and review results before moving on. Record decisions and changes to assumptions in the architecture reference.

## Development foundation

The earlier starting proposal used Django with PostgreSQL. The current stack
is FastAPI and React, with PostgreSQL still proposed for durable storage.
The Stage 03 scripts remain a separate AI prototype.

1. **Project foundation** — Create the Django project, environment configuration, PostgreSQL connection and a minimal custom user model before the first migration. Keep secrets outside source control.
2. **Workspaces and memberships** — Add organizations or practices, facilities and membership roles. Create a personal workspace during onboarding and authorize every workspace selection.
3. **Tenant isolation** — Add tenant aware relationships, request authorization and PostgreSQL row policies. Test with two workspaces, including forged IDs, missing context and revoked membership. Use the application database role for policy tests.
4. **First clinical workflow** — Register a synthetic patient, create an encounter, save a draft note and let an authorized doctor finalize it. Record access and changes.
5. **AI integration** — Connect the existing retrieval tools through an authorized backend service. Save suggestions separately for review. Add voice only after the text workflow is stable.

### First development checkpoint

The first deliverable is one clinician account with access to a personal practice and an invited hospital workspace. The user can switch workspaces, and an unauthorized workspace request is denied. Begin with identity and membership tests, then implement the smallest working path. Add patient data in the following checkpoint.

The Django-specific steps above are historical. Review the current
[web architecture](stage_05_web_architecture.md) before implementing identity,
workspace isolation or persistence.

### AI experiment 1: reference retrieval

The [local experiment](../experiments/clinical_reference_demo.py) calls the existing retrieval tool with synthetic Gemini and Pinecone responses. It demonstrates a match, no matches and a simulated connection failure. The sample passages, vectors and page citations are fictional.

The run confirmed that the tool passes the embedded query to the index and formats the returned passage. Retrieval now distinguishes failure and empty results internally. Review relevance and citations with appropriate clinical reviewers before clinical use.

Run from the project root with `python -m experiments.clinical_reference_demo` in the project environment. No live service calls are made by the experiment.

### AI experiment 2: suggestion context

The [suggestion experiment](../experiments/clinical_suggestion_demo.py) runs the existing doctor suggestion tool with a mock generation client. The initial run exposed an error message entering the generation prompt. Both clinical tools now stop before generation when retrieval fails or returns no passages. The successful path still passes the reference to the mock generator.

Run with `python -m experiments.clinical_suggestion_demo`. Regression tests cover failures, empty results and successful generation for both tools. The mock does not establish how a real model would respond.

### Provider abstraction

Embedding and generation now use separate provider contracts. Gemini is the initial adapter for both. Ingestion and MCP tools select providers through factories, and the local experiments use mocks of those contracts. See [AI provider configuration](ai_provider_configuration.md) for settings and the steps to add another provider.

### Next checkpoint: reference retrieval evaluation

For the AI MVP, evaluate the doctor reference assistant with a small set of synthetic questions and a reference corpus approved for this use. Include questions with known supporting passages, ambiguous wording and questions the corpus cannot answer.

First check the embedding model. The current scripts use `text-embedding-004`, which Google lists as shut down. Choose a supported model, create a compatible development index and re-embed the source passages. Keep query and document embeddings on the same model and dimensions. See [Google's deprecations](https://ai.google.dev/gemini-api/docs/deprecations#embedding-deprecated-models).

1. Record each question, expected source and page, and whether the corpus supports an answer.
2. Run retrieval against the actual embedding and vector services in an isolated development index. Confirm the embedding model and dimensions match ingestion.
3. Review the top results for relevance and source accuracy. Record missing or misleading matches and assess how unsupported questions are handled.
4. Evaluate generated summaries separately with clinician review. Track failures before deciding whether to change chunking, ranking or relevance handling.

Keep the evaluation free of patient data. Workspace authorization remains a separate deployment requirement. The current unit tests use mocks and do not measure retrieval quality.

### Earlier AI readiness review

Stage 03 provides a reference ingestion script, MCP retrieval and clinical suggestion tools, and a demo client. Local tests currently cover chunking, startup checks and a successful mocked embedding. Retrieval, generation and full ingestion still need automated coverage and live service verification.

This was the initial review. See the
[Stage 03 pause record](stage_03_pause_and_ui_handoff.md) for the later
verification results and outstanding clinical checks.

Before integrating with the clinical workflow, handle missing or failed retrieval explicitly so error messages cannot become medical reference context. Evaluate relevance, citations, clinical quality and failure behavior with appropriate reviewers. Add workspace authorization and encounter scoped access, and confirm provider processing and reference licensing before using real patient data. The prototype is available for development experiments with synthetic data.

## Future phase: voice assistance

After the text workflow and tenant isolation are reliable, evaluate a speech provider such as Sarvam AI. Begin with optional clinician dictation into a draft encounter note and require review before saving. Consider spoken reference replies and live clinician conversations in a later iteration. Patient phone automation is outside the current scope.

Use synthetic recordings to evaluate local languages, mixed speech, clinical terminology, numbers and noisy rooms. Test workspace switches, permission revocation, transcription corrections and provider failures. Confirm recording permission, data processing and retention with the pilot hospital before using patient audio. See the [architecture reference](healthcare_saas_architecture.md#future-voice-assistance) for the proposed flow.
