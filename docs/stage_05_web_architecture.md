# Stage 05 web architecture

Visual review drafts are in [design](../design/README.md). Component ownership
and reporting are described in the [agent guidelines](agent_guidelines.md).

## Decisions

- React JS is the web client. FastAPI is the backend API framework.
- The first audience is individual doctors. New Chat opens immediately and can
  remain general or be explicitly linked to a patient.
- The interface is mobile-first and also adapts to desktop.
- UI content and optional features are configured outside React components.
  Prefer the local backend API. Use versioned JSON defaults for configuration
  and translations where the API is unavailable or not yet implemented.
- Support localization and light/dark themes from the first UI milestone.
- Stage 03 remains paused. Use fictional data and clearly labeled mock responses
  while designing the UI.

## Proposed boundaries

React calls FastAPI for chats, patients, documents and configuration. Keep AI
orchestration in a Python service layer behind authenticated API routes. Never
expose provider keys to the browser. PostgreSQL remains the proposed database.
SQLAlchemy and Alembic are candidates for ORM and migrations. Their selection
and authentication design still need review before implementation.

## Shared API contracts

The FastAPI backend serves both React and a future Flutter client. Define
Pydantic request and response models for every JSON endpoint and declare its
response model on the route. Validate inputs and serialize responses on the
server. Specify field types, required and nullable fields, allowed values,
identifier formats, timestamps and a consistent error response. Document
pagination and version breaking changes deliberately.

Treat the generated OpenAPI schema as the shared contract. Use it to generate
typed TypeScript client models for the web and Dart models for Flutter when
that client begins. React can consume JSON directly, but typed models and runtime
validation at the network boundary help catch unexpected responses. Add contract
tests and schema change checks in CI. For streaming endpoints, define and test
event payload schemas and the event sequence separately.

The schema is stable for a compatible API version. Values such as chat titles,
messages and AI drafts can vary within that schema. Validate AI-generated
structured output before returning it and handle invalid output explicitly.

### Keep client contracts independent of storage

Pydantic request and response models define the public API. Keep them separate
from SQLAlchemy models and database tables. Map repository results to response
models in the service layer so either an in-memory repository or PostgreSQL can
serve the same contract. Do not expose database row shapes or internal fields.

Define stable public IDs, field names, types, required and nullable fields,
timestamp formats, enums and error responses before handing mocks to clients.
Use representative fixtures validated against those same response models.
Run contract tests against both repository implementations and compare OpenAPI
changes in CI. Database migrations and internal refactors must preserve the
published contract. Review even additive changes for client compatibility.
Introduce a new API version or a coordinated migration for breaking changes.

## Configuration and fallback

Expose a versioned public UI configuration endpoint, such as
`GET /api/v1/ui-config`, for enabled features, available locales, default locale,
theme options and configurable labels. Validate its response against a schema.
Ship versioned JSON defaults and translation catalogs with the client for startup
or API outages. Do not put secrets, patient information or authorization rules in
those files. A missing configuration should leave optional features disabled
unless an explicitly safe default is defined. Show when the API is unavailable.

Keep labels, help text, feature flags and theme tokens in configuration or
translation catalogs. Component behavior, layout rules, validation and safe
error handling still live in code. Enforce permissions and feature availability
on the server too. A hidden button is not an access control.

## Responsive workspace

Use a collapsible navigation drawer on small screens, a flexible conversation
area, and an on-demand document viewer. On mobile, open documents in a full-width
view with a clear return to chat. Keep the composer and send action accessible
with the keyboard open. On desktop, the viewer can sit beside the conversation.
Use keyboard-accessible controls, visible focus, readable contrast and clear
labels for icons.

## Language and appearance

Use translation keys and locale catalogs for interface text, with an explicit
fallback language. Confirm the initial supported languages before release.
Support system, light and dark themes using shared design tokens. Store the
doctor's preference locally initially and allow it to be changed in settings.
Test contrast and document previews in both themes.

## First review

Build the empty New Chat, sidebar, composer and an on-demand mock PDF preview.
Use mock API responses to demonstrate loading, empty, error and unavailable
states. Verify mobile and desktop layouts, feature toggles, locale fallback and
theme switching. Attachments and microphone controls can be shown as unavailable
until their secure upload and consent flows are implemented. Live AI and voice
integration require separate review.

## Recommended implementation sequence

1. Sketch the empty New Chat screen and agree on API response shapes for UI
   configuration, chat lists and messages. Include loading and error states.
2. Build a small FastAPI slice with a health endpoint, UI configuration and
   fictional chat responses. Validate responses with schemas and test them.
3. Connect the React screen to those endpoints. Keep a versioned JSON fallback
   for UI configuration and translations only. Show API failures for chat data.
4. Review the flow on mobile and desktop, including language, theme and feature
   switches. Adjust the contract and screen together based on the review.
5. Add persistent chats, patient linking and access controls in subsequent slices.
   Keep live AI integration paused until Stage 03 validation resumes.

This is a proposed development order for review. The goal is to verify the
connection early without building the entire backend or frontend in advance.
