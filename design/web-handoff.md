# React design handoff · Screens 01 and 02

**Executor** — Design agent, following the Design and Web client sections of
[agent guidelines](../docs/agent_guidelines.md). This is a design handoff for
the React agent, not an implementation or a new Figma revision.

## References

- [Native Figma frames and design system](README.md#native-figma-design) are the
  visual baseline.
- [Screen review log](review-log.md) records the reviewed behavior and pending
  Figma corrections. Apply those corrections in the web client even while the
  Figma file awaits updates.
- [Shared tokens](tokens.json) define colors, typography, spacing and radii.
  Use semantic tokens for both themes, with Inter and system font fallbacks.
  Use translation catalogs and API-driven configuration for labels and feature
  availability. Keep layout behavior in the client.

## Screen 01 · Desktop New Chat

- Keep the sidebar for New Chat, recent chats and patients. New Chat opens a
  general conversation immediately. Patient linking is explicit.
- Keep the main area simple, with the welcome heading, composer and starting
  points. General chat is a context badge, not a patient record. The appearance
  control offers light, dark and system themes.
- Starting points prepare editable drafts. Explore a clinical topic and Draft
  follow-up questions insert prompts with placeholders. Review a document opens
  file selection and prepares a review prompt. Do not send automatically.
- Dictation puts editable speech-to-text in the composer. Live Voice needs a
  separate control and an orb above the composer, live transcripts of both
  speakers, spoken replies, mute and end controls. Keep live voice and uploads
  visibly unavailable or mocked until their services are enabled.
- On narrow screens use a navigation drawer and a flexible composer. Collapse
  starting points when typing begins. Keep the draft and send action above the
  keyboard.

## Screen 02 · Desktop Conversation

- Correct the example badge to **Patient linked** when a patient is attached.
  Keep the doctor message, clearly labeled assistant draft, source link and
  composer in the conversation.
- Show up to three suggested next chat questions with a quick-send arrow.
  Selecting one submits it in the same conversation. The doctor can also type
  a custom question. Never invent patient answers.
- Anchor the composer at the bottom and scroll the history independently.
  Preserve the reading position when scrolling back and offer a way to jump
  to the latest message.
- Wrap long summaries and questions inside their containers. On desktop,
  a source viewer can sit beside chat with a draggable divider and sensible
  minimum widths. On mobile, open the source full-screen and return to the
  same chat. Keep the composer usable with the keyboard open.

## React acceptance checks

1. Compare both screens with the Figma baseline and the review log. Check
   narrow and wide layouts, long text and both themes.
2. Verify New Chat works without a patient, patient-linked chats are clearly
   labeled, and no context leaks between chats.
3. Verify starting points do not send automatically. Suggested next questions
   send only when selected, and custom input remains available.
4. Verify loading, empty, service-error and insufficient-evidence states with
   fictional API responses. Do not call live AI in this slice.
5. Verify keyboard navigation, visible focus, labeled icon controls, text
   wrapping, scrolling and source return. Check language and feature settings
   against the backend contract.

## Pending design work

The native Figma corrections remain pending, including the patient badge,
voice control, quick-send suggestions, pinned composer, responsive source
divider and mobile refinements. After Figma access returns, compare the updated
frames with this handoff and the web implementation. Record any differences
in the review log.

## Handoff

The Design agent prepared this document from the existing references. No Figma
changes, application code or live services were used. The Web agent can begin
after the Backend agent delivers the validated API contract. Visual and
interaction verification remains with the Web and Testing agents.
