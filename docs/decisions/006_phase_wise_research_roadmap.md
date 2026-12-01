# ADR 006: Adopt Phase-Wise Research Roadmap and Naming Convention

## Status

Accepted — researcher approved 2026-12-01.

## Context

HISTOR work was historically organized using processing identifiers such as
Steps 08, 09.0, and 09.1. Those names were useful workflow labels, but were
not a formal thesis-wide research roadmap. Extending them into future work
would risk inconsistent phase numbering, unclear authority, and accidental
claims that pending scientific choices were approved.

## Decision

Adopt [the master research roadmap](../research/research_roadmap.md), version
1.0, as the locked authoritative organization for this thesis. It has ten
phases and Phase 03 activities 03.01–03.09. Adopt
[the naming conventions](../research/research_naming_conventions.md) for new
research documentation and artifacts. Maintain
[the progress tracker](../research/research_progress.md) as the evidence-based,
updateable record of actual progress.

The hierarchy is `Phase XX` and `Activity XX.YY`; internal implementation work
is subordinate and does not create a research phase or activity. Future work
must identify its applicable phase and activity before implementation.

## Reasons

- Gives researchers and AI-assisted sessions one authoritative roadmap.
- Separates locked organization from evidence-dependent scientific decisions.
- Makes statuses, dependencies, and handoffs auditable.
- Preserves the reviewed HISTOR record without repository restructuring.

## Legacy compatibility

Existing Step 08, Step 09, and related filenames, reports, scripts, manifests,
ADRs, and data remain valid. They are mapped for traceability in the roadmap:
Step 08 belongs to Phase 02; Step 09.0 maps to Activity 03.01; Step 09.1 maps
to Activity 03.02. No historical artifact is renamed solely by this decision.

## Change governance

The phase names, numbering, and roadmap are locked. A change requires an
explicit proposal, supporting rationale, and researcher approval before the
authoritative roadmap is altered. Routine decisions inside an approved
activity remain allowed. The roadmap does not approve pending labeling rules,
thresholds, dataset construction, model architectures, or experiments.

## Consequences

New documentation uses descriptive snake_case filenames and the approved
phase/activity titles. AI instruction files and the README link to the
authoritative documents instead of duplicating them. Progress may change only
when supported by execution and verification evidence; it does not change the
locked roadmap.
