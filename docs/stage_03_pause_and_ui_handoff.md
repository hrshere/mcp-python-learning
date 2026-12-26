# Stage 03 pause and UI handoff

## Pause point

Stage 03 development is on hold while work moves to the UI. The last local
test run passed 129 tests. Existing changes and live experiment results are
committed locally. No further ingestion or live model calls are planned during
the pause.

The capped development index contains 50 vectors. In the first reviewed case,
the supporting passage ranked fifth. Gemini produced a correctly cited draft
when that passage was supplied directly. This does not prove the normal
retrieval-to-generation flow. See the [diagnostic record](grounded_draft_check.md).

## Pending when Stage 03 resumes

- [ ] Run a single live top-five retrieval-to-generation check with the
  test-only labeled evidence gate, then review the draft and citation.
- [ ] Run one unsupported case and verify the static fallback skips generation.
- [ ] Verify separate live failure handling where practical. Local simulated
  failure tests have already passed.
- [ ] Review ranking and chunking across a representative evaluation set.
  Validate evidence sufficiency with clinician-reviewed cases before clinical use.
- [ ] Resolve reference and provider permissions for the intended use.
- [ ] Only after the small checks succeed, ingest the first quarter resumably
  and repeat retrieval and fallback evaluation on the larger collection.
- [ ] Arrange clinician review and record feedback. Clinical validation remains
  pending, as does an approved deployment and privacy review.

## Proposed UI starting point

Begin with a synthetic-data doctor workspace. Show the active practice or
hospital, a patient encounter, a complaint input, and a panel for suggested
follow-up questions with source citations. Show an explicit insufficient-evidence
state and a separate service-unavailable state. Keep suggestions separate from
the clinician's approved notes. Use clearly labeled mock responses while the
AI pipeline is paused.

The first UI review should cover workspace switching, entering a complaint,
viewing a draft and its source, and the two failure states. Patient records,
authorization and production integration remain separate implementation work.
