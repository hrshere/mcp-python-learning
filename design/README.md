# Clinical workspace design reference

The running [screen review log](review-log.md) records decisions and pending
Figma changes as each screen is reviewed.

## Native Figma design

The primary visual review reference is [Clinical Workspace — Design System & Prototype](https://www.figma.com/design/CFHr2oAXscFUkppF3OfdYD). It contains foundations, reusable components and desktop and mobile workspace frames. The frames use fictional content and remain drafts for review.

| Review | Figma frame |
| --- | --- |
| Desktop New Chat | [Open](https://www.figma.com/design/CFHr2oAXscFUkppF3OfdYD?node-id=9-3) |
| Desktop conversation | [Open](https://www.figma.com/design/CFHr2oAXscFUkppF3OfdYD?node-id=9-168) |
| Desktop source viewer | [Open](https://www.figma.com/design/CFHr2oAXscFUkppF3OfdYD?node-id=9-277) |
| Mobile New Chat | [Open](https://www.figma.com/design/CFHr2oAXscFUkppF3OfdYD?node-id=9-407) |
| Mobile conversation | [Open](https://www.figma.com/design/CFHr2oAXscFUkppF3OfdYD?node-id=9-481) |

The file contains native variables and text styles. Light and dark colors use
separate collections on the current Figma plan. Click-through interactions have
not yet been wired. Review individual frames in the design file for now.

## Local review pack

The current design is a review draft for an individual doctor's workspace.
Open the PNG previews directly without starting the web client. The matching
SVG files contain named vector groups for import into Figma.

| Artboard | Preview | Editable vector |
| --- | --- | --- |
| Desktop New Chat | [PNG](01-desktop-new-chat.png) | [SVG](01-desktop-new-chat.svg) |
| Conversation and document viewer | [PNG](02-desktop-conversation-source.png) | [SVG](02-desktop-conversation-source.svg) |
| Mobile New Chat | [PNG](03-mobile-new-chat.png) | [SVG](03-mobile-new-chat.svg) |
| Design system | [PNG](04-design-system.png) | [SVG](04-design-system.svg) |
| Desktop dark theme | [PNG](05-desktop-dark.png) | [SVG](05-desktop-dark.svg) |

[Design tokens](tokens.json) hold the shared color, type, spacing and radius
values. The local artboards are earlier visual drafts and remain useful for
offline review. The native Figma file above is the current visual reference.

## Screen behavior

- New Chat opens a general conversation immediately. Patient linking is an
  explicit action. Keep the active context visible and never carry another
  patient's messages or files into a new context.
- Recent chats and patients appear in the desktop sidebar. On mobile, put this
  navigation in a drawer. Keep the composer visible and usable with the keyboard.
- Attachment and dictation controls belong in the composer. Show a clear
  unavailable state until each feature is implemented and authorized.
- Opening a source shows a document viewer beside the chat on desktop and a
  full-width view with a return action on mobile. Closing it preserves the chat.
- Design loading, empty, error, insufficient-evidence and disabled-feature states
  as the corresponding flows are added. The current artboards show the primary
  screens, not every state.
- Use fictional names and content. AI drafts remain subject to clinician review.

## Figma handoff and change process

1. Review the native Figma foundations, components and workspace frames.
2. Add and verify prototype links for New Chat, patient selection and opening
   or closing the viewer when Figma tool access is available.
3. Record the approved Figma revision and review feedback here before client
   implementation. The current draft has not been approved.
4. For a visual change, review it in Figma, then export updated artboards and
   update tokens and behavior notes in the same change. Web and Flutter owners
   review the diff before implementing it. This handoff is manual until a
   synchronization integration is explicitly set up.

## Review questions

Does the New Chat screen feel calm and easy to use? Is the patient context clear?
On mobile, can the doctor navigate, type and inspect a source without losing
their place? Record feedback against the artboard name and revision.
