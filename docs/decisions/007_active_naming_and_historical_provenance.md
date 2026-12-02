# ADR 007: Complete Replacement of Active Legacy Research Naming with Historical Provenance Preservation

## Status

Accepted — researcher approved 2026-12-02.

## Context

ADR 006 adopted the locked ten-phase roadmap and initially directed that
existing legacy filenames be preserved. The researcher subsequently approved a
complete replacement of *active* legacy naming. The independent migration
review found that treating active and historical names identically both left
obsolete active names in place and rewrote truthful historical evidence.

## Decision

This ADR supersedes the legacy-compatibility filename provision of ADR 006.
It does not supersede ADR 006's roadmap, phase numbering, Phase 03 activity
identifiers, or governance of scientific decisions.

Active scripts, modules, identifiers, generated-output metadata, directories,
configuration, commands, and current methodology use descriptive names.
Compatibility wrappers, deprecated import aliases, forwarding entry points,
duplicate implementations, and parallel compatibility directories are
prohibited.

Historical reports, manifests, timestamps, commands, paths, code revisions,
accepted output templates, schemas, and external source identifiers retain the
facts they recorded. A migrated descriptive filename may contain historical
content, provided a clearly separated migration annotation records its
canonical equivalent without claiming that it existed at execution time.

Relocated historical artifacts are byte-preserved, have pre/post SHA-256
integrity evidence, and are reconciled by an original-to-canonical path mapping.
Historical manifests remain unchanged even where they use legacy paths or
keys. Frozen accepted scientific templates are historical reproducibility
exceptions. New unaccepted Activity 03.01 outputs use current schema names,
including `eligibility_source`; comparison tooling may normalize only these
documented naming-only differences.

## Consequences

The roadmap remains ten phases and Activity 03.01 remains unchanged. The
migration mapping and historical-exception inventory are required evidence for
future naming work. This decision neither approves labeling methodology nor
changes Phase 02 calculations or accepted scientific results.
