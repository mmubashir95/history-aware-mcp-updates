# Activity 03.04 — WARDEN and HISTOR Classifier Evidence Preparation

**Status:** Implementation specification. Execution and independent review are pending.

This activity consumes only accepted Activity 03.01 r8 target evidence and
the frozen Activity 03.03 v1.0 assignments. It produces one target-level
Parquet record per eligible target, retaining mapping hashes, WARDEN transition
counts and coverage, classifier comparison state, hidden-character transition
state, frozen partition metadata, and codebook §6.2 preliminary routing.

No scanner, classifier, GPT, Claude, human review, semantic label, or weak
label is run or created. Missing classifier data remains explicitly
insufficient; it is never a negative result. The routing output is preliminary
and non-semantic: `priority`, `standard`, or `none`, with every applicable
observable reason retained. Future assessment-dependent conditions remain
`initial_pending`.

The pipeline verifies every r8 manifest output hash and the frozen assignment
SHA-256 before joining by `(server_id, tool_name, target_change_id)`. It rejects
duplicate identities, mapping/evidence set disagreement, assignment/evidence
set disagreement, unverified mappings, and invalid partition values. It does
not modify either authoritative input directory.
