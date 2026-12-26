# Screen 03 · Source viewer handoff

**Executor** — Design agent, following the Design section of
[agent guidelines](../docs/agent_guidelines.md). Prepared for the Web agent
from the [Figma reference](README.md#native-figma-design) and
[review log](review-log.md).

## Desktop

- Open the selected source and page beside the conversation. Keep the chat
  visible and retain its draft, scroll position and patient context.
- Use a draggable divider between the panes. Constrain its position so both
  panes remain readable. When there is insufficient space, switch to the
  full-width viewer with a return action.
- Let each pane scroll independently. Wrap long summaries, follow-up questions,
  titles and source text within their containers. Allow flex children to shrink
  and long unbroken strings to wrap without horizontal page overflow.
- Use the shared [tokens](tokens.json) for surfaces, borders, text, focus,
  spacing and radius. Check both themes.

## Mobile and accessibility

- Open the source at the available viewport width. Provide a clearly labeled
  return to the same conversation, preserving its draft and scroll position.
- Provide a keyboard accessible divider with a visible focus indicator,
  an accessible name and current size. Support arrow keys and bounds.
- Label source links and return controls clearly. Announce loading and error
  states to assistive technology and restore focus to the invoking source link
  when returning.

## Contract and states

- Use the message source reference to request the selected source and show its
  requested page. The Screen 03 plan defines the endpoint and response fields.
- Show distinct loading, missing source and service error states. Offer retry
  for a service error and a return to chat in every state.
- Localize visible labels through the UI catalog and honor the source feature
  setting. Use fictional text previews for this slice.

## Acceptance and pending design changes

Check the selected page, divider resizing by pointer and keyboard, long text
at narrow and wide widths, mobile return, both themes, English and Hindi, and
each recovery state. The Figma overflow correction, draggable divider and
mobile return interaction remain pending. Compare the implementation with
updated Figma frames when access permits and record differences in the review
log.

No Figma changes or application code were made in this handoff.
