# Demo sign-in and workspace handoff

**Executor** — Design agent, following the Design section of
[agent guidelines](../docs/agent_guidelines.md). This handoff uses the
[Figma reference](README.md#native-figma-design), [review log](review-log.md)
and [shared tokens](tokens.json). Identity screens are new proposals for this
local demo. They are not yet in Figma.

## Sign-in

- On desktop, center a compact surface with a title, explicit demo notice,
  labeled doctor selector and one primary sign-in button. Use the existing
  typography, spacing, radius, border and primary colors.
- On mobile, use the available width with comfortable side padding. Stack the
  selector and button. Keep controls visible with the keyboard open.
- Populate the selector from the demo doctors endpoint. Require a selection
  before submitting. Do not ask for a password or real credentials.
- Show a persistent notice in both layouts: **Demo only. This selector is not
  production authentication. Use fictional data only.**
- Display loading while doctors are fetched and while signing in. Disable
  duplicate submissions. Show an empty state if no doctors are available,
  and a localized error with retry if loading or sign-in fails.

## Workspace

- After sign-in, show the doctor name and workspace name in the account area
  of the desktop sidebar. On mobile, show them in the navigation drawer.
  Use names from the session response.
- Keep New Chat and the conversation list inside the active workspace.
  Workspace selection is controlled by the demo sign-in identity. Do not
  offer a client-side workspace switch or treat a displayed name as authority.
- Put a labeled Sign out action in the account area. On sign-out, revoke
  the session, clear the in-memory token and all chat and source state, then
  return to sign-in. If revocation fails, still clear local state and explain
  that server revocation could not be confirmed.
- For an expired or invalid session, clear local workspace state and return
  to sign-in with a localized session expired message. Do not show another
  workspace's data in an error message.

## Accessibility and acceptance

- Use visible labels and focus indicators, keyboard accessible controls and
  announced loading and error messages. Move focus to the sign-in heading
  after sign-out or expiry.
- Check light and dark themes, English and Hindi labels, narrow layouts and
  long doctor or workspace names. Wrap text without horizontal overflow.
- Verify two fictional doctors see their own workspace and chats. Signing
  out clears the view before another doctor signs in. Check loading, empty,
  error and expired-session states.
- Keep the existing chat and source layout contracts. Session tokens stay
  in memory. The backend enforces workspace access.

## Handoff

Web owns the React implementation and localized labels from the UI catalog.
Backend owns session and workspace enforcement. Testing owns independent
acceptance checks. Figma updates remain pending for later review.
