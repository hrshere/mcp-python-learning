# Clinical workspace design review

This is the running record of the design discussion. Record feedback here as
soon as it is discussed, even when the native Figma file cannot be updated.
The Figma frames remain the visual reference. Items marked pending have not
been applied to them.

## Screen 01 · Desktop New Chat

**Review outcome** — The doctor found the overall layout and sidebar clear.
Keep the default screen uncluttered.

| Element | Review decision | Figma status |
| --- | --- | --- |
| Navigation | Keep New Chat, recent chats and patients. New Chat opens immediately without requiring a patient. Linking a patient is explicit. | Layout reviewed |
| General chat | Show this badge only when no patient is linked. | Intended behavior |
| Appearance | The sun button opens appearance settings for light, dark and system themes. | Behavior pending |
| Attach | Open file selection. Do not send the message automatically. | Behavior pending |
| Dictation | The microphone records speech into editable text in the composer. The doctor reviews and sends it. | Behavior pending |
| Live Voice | Add a separate control. An animated orb appears above the composer while the doctor and assistant converse in real time. Both sides appear as live transcripts, and assistant replies play as audio. Keep the conversation visible and provide mute and end controls. | Design update pending |
| Send | Submit only when the doctor chooses to send a typed or dictated message. | Behavior pending |

### Starting points

The proposed behavior is to prepare an editable message without calling the
assistant until the doctor sends it.

- **Explore a clinical topic** — Prefill “Help me explore [clinical topic].”
- **Review a document** — Open file selection and prepare “Review this document.”
- **Draft follow-up questions** — Prefill “Suggest follow-up questions for
  [patient complaint].” Do not implicitly carry patient context into a general
  chat.

## Screen 02 · Desktop Conversation

**Review outcome** — The conversation layout was accepted as a draft.

- Correct the **General chat** badge to **Patient linked** for this fictional
  consultation. The patient context and badge must agree.
- Keep the doctor's message, assistant's draft follow-up questions, source
  link and composer visible in the conversation.
- Suggested questions remain drafts for clinician review.

### Suggested next questions

Show up to three suggested next chat questions below the assistant's response.
Each has an enter or arrow control. Selecting one submits it as the doctor's
next message in the same conversation and triggers the assistant's next
response. Show a loading state and allow the doctor to continue after it
returns. Keep the composer available for a custom question when none of the
suggestions fit. Suggestions must not invent patient answers or change the
linked patient context. This interaction is pending in Figma.

### Conversation scrolling and composer

Keep the composer anchored at the bottom of the conversation view as messages
accumulate. Let the message history scroll independently, with enough space
to read the latest message and suggested next questions above the composer.
If the doctor scrolls back, preserve their reading position and offer a way
to jump to the latest message. On mobile, keep the composer usable above
the keyboard. This behavior is pending in Figma.

**Figma status** — Badge correction pending. The native file's tool limit
prevented applying the correction during review.

## Screen 03 · Desktop Source Viewer

### Responsive layout and overflow

- Keep the source viewer alongside the conversation when space allows.
- Add a draggable divider so the doctor can make the conversation or source
  viewer wider. Use sensible minimum widths.
- Wrap summary and follow-up text within the available space. No text should
  spill into the document pane or outside its own container. Check long
  content and narrow window sizes as well as the default layout.
- Let the document viewer resize with its pane. Provide a way to read the
  document at a useful size when the window is narrow, while preserving the
  conversation and a way back.

**Review feedback** — Text currently appears to overflow in the Figma view.
The precise affected layers and responsive behavior need verification.
**Figma status** — Layout correction and resize interaction pending.

## Screen 04 · Mobile New Chat

- Collapse the starting-point cards once the doctor begins typing. Keep the
  composer and draft visible so the keyboard and input have room.
- Keep navigation available through the mobile menu. The composer retains
  attachment and dictation controls, with a separate Live Voice control planned.

**Figma status** — Collapsing behavior and the Live Voice control remain pending.

## Screen 05 · Mobile Conversation

**Review outcome** — The proposed mobile behavior was accepted.

- Scroll the conversation history above the bottom-pinned composer.
- Open sources full-screen on mobile, with a clear return to the same chat.
- Keep text within the available width and the composer accessible when the
  keyboard is open.

**Figma status** — Interaction and responsive refinements remain pending.

## Review workflow

### Screen 02 · Fictional case chat review

- Keep the existing composer and scrolling conversation. Do not introduce a
  separate case-start button or simulator screen.
- The fictional case may show five server-supplied follow-up suggestions.
  Selecting one sends it as an ordinary chat message.
- Mark the case as fictional. Offer a compact, expandable control to change the
  latest simulated patient answer and explore a different branch. Ordinary
  chats must not invent patient responses.
- The current Figma frames do not show the five-suggestion and answer-editing
  states yet. These visual updates remain pending.

Continue with one screen at a time. Record accepted behavior, requested
changes and open questions here immediately. After a Figma update, verify
the affected frame and mark the corresponding entry as applied. Keep
application implementation paused until the design and API contracts are
reviewed.
