# Research phase naming migration specification

## Scope

This migration retires the active legacy implementation name for Activity 03.01
and adopts the descriptive canonical names below. It does not alter research
methods, labels, raw inputs, reviewed Phase 02 outputs, or immutable
historical evidence. New Activity 03.01 output metadata uses the approved
descriptive schema key.

## Rules

- Active source, tests, CLI entry points, and current Activity 03.01 documents
  use descriptive names; no compatibility wrapper or alias is retained.
- Historical reviewed evidence retains original paths and wording where those
  paths are necessary to interpret its recorded hashes, commands, or findings.
- Historical `step08_source` fields and `processing_version` values remain
  frozen schemas; new feasibility manifests use `eligibility_source`.
- Renames must preserve file content except for active-reference updates.

## Acceptance criteria

Canonical files import and expose the same calculations, legacy entry points
are absent, focused migration checks pass, and existing unit and integration
tests continue to pass. Full-data workflow reproduction is conditional on the
ignored local HISTOR and reviewed eligibility inputs being available.
