# Healthcare AI SaaS — Architecture and Business Workflow

## Purpose and status

This is a working design reference for serving multiple hospitals, using Om Vikramshila Nursing Home as an example tenant. It records proposed workflows, data ownership, permissions and AI boundaries. It is not an implemented system or a finalized hospital policy.

See the [MVP plan](healthcare_saas_mvp_plan.md) for the proposed delivery milestones and acceptance checks.

The supplied two-page outpatient form is the starting point for the workflow. It includes registration details, vitals, history, examination, diagnosis, investigations, prescriptions, signatures and follow-up notes.

## What exists today

Stage 03 contains a PDF ingestion script, Gemini embeddings, a Pinecone reference index, an MCP server for reference retrieval and clinical suggestions, and a demo client with sample complaints. Local tests cover chunking, startup checks and successful embedding with a mock.

Patient registration, encounter storage, staff permissions, review and approval, hospital onboarding and follow-up records remain to be designed and implemented. The clinical tools are prototypes and have not been clinically validated.

## Hospital workflow

```mermaid
flowchart TD
    A[Reception finds or registers patient] --> B[Open encounter]
    B --> C[Nurse records intake and vitals]
    C --> D[Doctor reviews encounter]
    D --> E[Optional AI reference and suggestion review]
    E --> F[Doctor records findings and treatment]
    D --> F
    F --> G[Doctor approves record]
    G --> H[Save finalized encounter and printable form]
    H --> I[Follow-up creates a new linked encounter]
```

| Form section | Proposed owner | Digital record |
|---|---|---|
| Patient details, date and visit type | Reception | Patient and encounter |
| Vitals, allergies, medications, history | Nurse or authorized intake staff | Measurements and intake notes |
| Examination and diagnosis | Doctor | Clinical notes |
| Investigations and prescription | Doctor | Orders and approved prescriptions |
| Review date and signature | Doctor | Approval and follow-up plan |
| Interval history and repeat vitals | Nurse and doctor | New encounter linked to the same patient |

Confirm ownership and required fields with each hospital. A patient can have many encounters. Preserve finalized visits and record later corrections as amendments with author and time.

## Tenant model

A tenant is a hospital organization. A tenant may operate multiple facilities if the organization confirms they share records and governance. Independent hospitals receive separate tenants. A staff identity can have memberships in multiple tenants, each with its own role.

### Solo practices

Broaden the tenant concept to a healthcare organization or practice. An independent doctor can create a practice tenant with one owner membership and, if useful, one facility. A hospital tenant can have many staff memberships and facilities. Both use the same patient and encounter tables and isolation rules.

A doctor working at several independent practices switches between authorized memberships. Each practice keeps its own records and local patient identifiers. Joining a practice does not transfer records from another practice. Any future sharing requires an explicit authorized workflow.

The proposed onboarding flow supports solo and hospital practices. Confirm ownership, staff invitations and billing arrangements with pilot users. These choices do not require separate patient schemas.

### Doctors working across hospitals

Keep a clinician identity independent of a tenant. The clinician may have a personal practice and memberships at several hospitals. Each membership can have its own role, facility access and effective dates. Display the active workspace clearly and authorize each request in that context.

For a hospital visit, use the hospital's authorized encounter context. A personal practice visit uses the practice's context. Access to a hospital record does not automatically grant permission to copy it into the doctor's personal workspace or access it after a contract ends.

If contracts permit continuity of care across organizations, design an explicit sharing or referral workflow with authorization, patient permissions where applicable, provenance and audit records. Confirm data stewardship and post-contract access with each organization. Avoid requiring clinicians to create separate login identities for each hospital.

```mermaid
flowchart TD
    A[Vikramshila staff] --> API[Authenticated SaaS API]
    B[Hospital B staff] --> API
    API --> AUTH[Verify membership and permissions]
    AUTH --> DB[PostgreSQL with tenant policies]
    DB --> V[Vikramshila records]
    DB --> H[Hospital B records]
    AUTH --> AI[Authorized encounter context for AI]
    AI --> REF[Shared licensed references]
```

The database boxes represent logical record boundaries in the proposed shared database. Each hospital may assign the same local patient number. Enforce uniqueness of that number within its tenant. Do not automatically merge patients across hospitals.

### Workspace analogy for the user experience

Think of switching between project workspaces in a coding tool. One account can open multiple workspaces, each with its own context. In this product, a clinician could switch between a private practice and hospital workspaces, then open an encounter within the selected workspace.

The analogy describes the experience. Healthcare access must be enforced by server-side authorization and database policies. A workspace switch must not carry patient context, AI conversations or cached results into another workspace. Cross-workspace sharing requires an explicit authorized action.

## Proposed schema

```mermaid
erDiagram
    TENANTS ||--o{ FACILITIES : operates
    TENANTS ||--o{ TENANT_MEMBERSHIPS : has
    USERS ||--o{ TENANT_MEMBERSHIPS : holds
    TENANTS ||--o{ PATIENTS : owns
    PATIENTS ||--o{ ENCOUNTERS : has
    FACILITIES ||--o{ ENCOUNTERS : hosts
    ENCOUNTERS ||--o{ VITALS : records
    ENCOUNTERS ||--o{ CLINICAL_NOTES : contains
    ENCOUNTERS ||--o{ PRESCRIPTIONS : contains
    ENCOUNTERS ||--o{ INVESTIGATIONS : contains
    ENCOUNTERS ||--o{ AI_SUGGESTIONS : contains
```

| Table | Key fields and purpose |
|---|---|
| tenants | id, name, status |
| facilities | id, tenant_id, name |
| users | id, identity provider reference |
| tenant_memberships | tenant_id, user_id, role, status |
| patients | id, tenant_id, local_patient_number, demographics |
| encounters | id, tenant_id, patient_id, facility_id, visit time, type, status, approving clinician |
| vitals | id, tenant_id, encounter_id, measurement, value, unit, measured_at, recorded_by |
| clinical_notes | id, tenant_id, encounter_id, note type, content, author, timestamp, version |
| prescriptions | id, tenant_id, encounter_id, medication details, status, approving clinician |
| investigations | id, tenant_id, encounter_id, order details, status, result reference |
| ai_suggestions | id, tenant_id, encounter_id, output, source references, model version, review status, reviewer |
| audit_events | id, tenant_id, actor, action, target reference, timestamp, outcome |

Use composite foreign keys such as `(tenant_id, patient_id)` to reference a unique `(tenant_id, id)` on patients. Apply the same pattern to encounters, facilities and dependent records so cross-tenant links are rejected. Add a unique constraint on `(tenant_id, local_patient_number)`.

### Reading the ER diagram

- One tenant can operate many facilities and own many patients. Whether facilities share a tenant remains a business decision.
- One user can hold memberships in several tenants. Each membership grants a role in that tenant.
- One patient can have many encounters. Each encounter belongs to one patient and one facility within the same tenant.
- One encounter can have many vital measurements, notes, prescriptions, investigations and AI suggestions.

For example, a patient registered at Vikramshila has one patient record there. A first visit and a follow-up each get a separate encounter linked to that record. Measurements and notes remain attached to the visit where they were recorded. Another hospital can use the same local patient number without sharing the record.

The diagram describes relationships. The composite keys and access policies described below enforce tenant boundaries in the database and application.

### Follow-up convention

For this outpatient design, create a new encounter for each distinct follow-up visit and link it to the same patient. Preserve the earlier approved record. Corrections to an earlier record should use an auditable amendment. A planned appointment can be recorded separately from the actual visit.

HL7 FHIR provides an Encounter resource with a patient subject. Encounter boundaries can vary with local practice, especially during continuous inpatient stays. Confirm the hospital's conventions before modeling admissions or subdivisions of a stay. See [FHIR R4 Encounter](https://hl7.org/fhir/R4/encounter.html) and [FHIR R5 Encounter](https://hl7.org/fhir/R5/encounter.html).

## Access matrix

These are proposed defaults. Validate care team assignment, emergency access and local hospital policies before implementation.

| Role | Registration | Intake | Clinical notes | Prescriptions | AI suggestions |
|---|---|---|---|---|---|
| Receptionist | Edit | Limited view | No | No | No |
| Nurse | View | Edit for assigned visits | Intake notes | No prescribing | Review if authorized |
| Doctor | View | View | Edit and approve | Approve | Review |
| Hospital admin | Manage staff | No default access | No default access | No default access | No default access |

## Enforcing isolation

1. Authenticate the user and verify active membership for the selected tenant on every request. Check role and care team access for each operation.
2. Scope queries and writes to the verified tenant. Never trust a tenant ID from the browser without authorization.
3. Enable PostgreSQL row-level security on tenant-owned tables, with policies for reads and writes. Use a restricted application role without superuser or `BYPASSRLS` privileges. Table owners normally bypass policies unless forced.
4. Set verified tenant context for each database transaction. Fail closed when it is absent. Clear context across pooled connections and apply the same rules to jobs and exports.
5. Enforce tenant-aware foreign keys. Test attempted reads, writes and links across tenants, including background jobs and files.
6. Audit sensitive access and changes. Restrict audit access and avoid placing clinical text or credentials in logs. Plan encryption, backups, restoration, retention and incident response.

Database policies provide an additional boundary. The application must still protect tenant context and credentials. See [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) and the [OWASP multi-tenant security checklist](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html).

## AI and retrieval boundaries

| Data | Proposed scope |
|---|---|
| Licensed reference material | Shared only with authorized tenants if licensing permits |
| Hospital protocols | Tenant scoped |
| Patient notes and vitals | Authorized hospital and care team, linked to encounter |
| AI suggestions | Tenant and encounter scoped, with separate review status |

The current prototype searches reference passages and generates suggestions. Connect it to an authorized encounter only after access checks. Send the minimum necessary data to approved providers under agreed processing arrangements. Keep suggestions separate from clinician-approved records. Handle missing or failed retrieval explicitly and do not present errors as medical evidence.

If patient notes are indexed later, enforce tenant and care team authorization on every retrieval. Use tenant namespaces or separate indexes as appropriate, with server-controlled selection and additional access checks. Include tenant boundaries in file storage, caches, queues and logs.

### Conversation context and retrieval

The proposed AI component includes a context and orchestration layer alongside retrieval and generation. The application owns identity, workspace membership, encounter access and persistence. It supplies only authorized context to the AI layer.

The current `_query_harrison_knowledge()` function is stateless. It embeds the query it receives and searches the reference index. It has no conversation history or patient session awareness.

```mermaid
flowchart TD
    Q[Doctor's question] --> A[Application checks workspace and encounter access]
    A --> C[AI context layer selects relevant session history]
    C --> R[Reference retrieval using standalone question]
    R --> G[Generate draft with authorized context and references]
    G --> D[Doctor reviews draft]
```

For a follow-up such as “What tests confirm it?”, the context layer can rewrite the question using the relevant authorized conversation. For a new topic, search independently. If the reference is ambiguous, ask the doctor to clarify. Use bounded history and keep sessions separate by workspace and encounter. Switching either starts a separate clinical context. Recheck access before loading history or calling tools.

This layer is proposed work. Test follow-up resolution, fresh questions, ambiguous references and workspace or encounter switches separately from stateless retrieval. Decide history limits and retention with the pilot team before processing real patient data.

## Future voice assistance

The current product focus is helping doctors during consultations. Optional voice dictation can turn a doctor's spoken observations into a draft encounter note. Sarvam AI is one candidate for speech recognition and speech synthesis, including Indian languages. Evaluate its language coverage and terms for the pilot before choosing a provider.

```mermaid
flowchart LR
    A[Authorized staff starts encounter session] --> B[Capture speech with permission]
    B --> C[Speech to text]
    C --> D[Review transcript and correct errors]
    D --> E[Authorized encounter context and AI tools]
    E --> F[Review suggested response]
    F --> G[Optional text to speech]
    D --> H[Clinician approves record changes]
```

The doctor selects the authorized patient encounter, dictates a note or asks a reference question, and reviews the transcript or suggestion. The doctor corrects and approves any record changes. The existing reference tools can assist with questions within the active encounter.

Keep the voice session bound to the active workspace and encounter. Recheck authorization on each action and stop or reset context when switching workspaces. Give staff a text input fallback. Treat transcripts and audio as sensitive patient information. Agree on permission, provider processing, retention and deletion before recording or transmitting real patient audio. Avoid retaining raw audio by default.

Evaluate transcription on synthetic examples covering local languages, mixed speech, medical terms, numbers, units and background noise. Require human review of clinical details before saving them. Voice output and AI suggestions must not independently finalize a diagnosis or prescription.

Provider references: [Sarvam speech to text](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/overview) and [Sarvam text to speech](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/overview).

### Phone calls for a later phase

Sarvam Voice Agents offers a managed calling platform. A phone number can be connected through a telephony provider or rented through Sarvam. Sarvam also exposes speech APIs for a custom pipeline with a provider such as Exotel or Twilio.

```mermaid
flowchart LR
    A[Caller] <--> B[Phone carrier or telephony provider]
    B <--> C[Voice runtime]
    C --> D[Speech to text]
    D --> E[Conversation logic]
    E <--> F[Authorized SaaS tools]
    E --> G[Text to speech]
    G --> C
    C --> B
```

The runtime receives streaming audio, detects speech and pauses, and passes transcripts to the conversation logic. The agent can call an authorized tool, such as an appointment availability API, then synthesize a reply. If the caller interrupts, the runtime should stop playback and listen again. Handle silence, network failures and human transfer.

For a hospital number, map the inbound line to a workspace on the server. Verify the caller before disclosing or changing patient records. A phone number alone does not establish identity. Keep call state and tool permissions scoped to the workspace and verified caller. Log only necessary events and apply agreed rules for recording, transcripts and retention.

Patient phone automation is outside the current focus. If considered later, begin evaluation with administrative tasks such as appointment scheduling and routing to staff. Clinical conversations require additional review, escalation paths and validation. A voice agent should not independently finalize clinical decisions.

Two integration options are available for evaluation. A managed Sarvam agent handles much of the voice runtime and calls our authorized APIs. A custom runtime connects telephony and speech APIs to our own orchestration, which gives us more control over context and tools. Confirm provider terms and data handling for either option.

References: [Sarvam Voice Agents](https://docs.sarvam.ai/voice-agents/overview), [telephony options](https://docs.sarvam.ai/voice-agents/deploy/telephony), and [custom Exotel integration](https://docs.sarvam.ai/api/integration/build-voice-agent-with-exotel).

## Vector store interface

Ingestion and MCP retrieval now use a vector store contract for upserting records and querying vectors with metadata. A separate setup command provisions the index and checks its dimensions.

The Pinecone adapter translates provider responses into application types containing record ID, score and metadata. Ingestion and retrieval receive the store through a factory. A future PostgreSQL with pgvector adapter or in-memory implementation can use the same contract.

The embedding provider remains independent of the vector store. Each index must match the embedding model and dimensions used for its documents and queries. Changing stores requires a data migration and retrieval evaluation. See [vector store configuration](vector_store_configuration.md) for setup.

## Deployment options

| Approach | Tradeoff |
|---|---|
| Shared tables with tenant IDs and row security | Lower operational overhead; requires consistent policies and isolation tests |
| Separate schema per tenant | More migration and operational work |
| Separate database per tenant | More infrastructure isolation and higher operational cost |

Start by evaluating shared PostgreSQL tables with row security. Confirm contractual, privacy and hosting requirements before choosing the production isolation model.

## Open decisions and next steps

- Confirm whether a hospital group or each facility is the tenant boundary.
- Confirm existing hospital software, identifiers and integration options.
- Validate the form fields, permissions, review flow and emergency access with hospital staff.
- Agree on retention, data residency, provider processing and reference licensing requirements.
- Review the schema and access matrix, then design tests for tenant isolation and encounter lifecycle before implementation.

Update this document as decisions are made. Keep proposed behavior separate from verified implementation.

### Next design exercise

Walk through a synthetic pilot with one clinician, a personal practice and one hospital membership:

1. Open the personal workspace and create a patient and an encounter.
2. Open an AI assistance session scoped to that encounter and review its output.
3. Switch to the hospital workspace and open a hospital encounter with the hospital role.
4. Verify that personal records and AI context are unavailable in the hospital workspace, and vice versa.
5. Return to the personal workspace and verify that the original record remains accessible.
6. Revoke the hospital membership and verify that hospital access ends while the personal practice remains usable.

Use this walkthrough to refine the first product scope, permission matrix and isolation tests. Resolve record ownership and integration with the pilot hospital before using real patient data.

### Decision timing

| Decision | Needed now | Can wait |
|---|---|---|
| Tenant boundary | Choose a provisional organization boundary; confirm before fixing production ownership and identifiers. | Multi-facility sharing details if the first pilot has one facility. |
| Existing hospital software | Ask whether the pilot replaces, complements or integrates with an existing system. This affects the source of truth and identifiers. | Specific integration adapters once interfaces and ownership are known. |
| Permissions | Define minimum roles, tenant checks and clinician approval for the prototype. | Detailed department rules and emergency access procedures until hospital validation; required before live use. |
| AI processing | Decide that the prototype uses synthetic data and keeps suggestions separate from approved records. | Provider selection and live patient processing until privacy, licensing and hospital approvals are in place. |
| Governance | Establish that tenant isolation and auditability are design requirements. | Final retention periods, hosting, recovery targets and operational procedures until deployment planning; resolve before live use. |

These are proposed sequencing decisions. Synthetic-data schema exploration can proceed with documented assumptions. Production use with patient data requires hospital validation and operational controls.
