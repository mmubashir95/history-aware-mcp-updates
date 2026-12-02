# Master Research Roadmap

| Metadata | Value |
| --- | --- |
| Thesis | History-Aware Learning for Distinguishing Legitimate and Malicious MCP Tool Updates |
| Version | 1.0 |
| Approval status | Researcher approved |
| Governance status | Locked |
| Approval date | 2026-12-01 |

## Purpose and research objective

This is the authoritative thesis-wide research organization. It defines the
approved phases, their names, dependencies, and governance. It does not approve
pending methodology, thresholds, model architectures, or experimental choices.

The research objective is to develop and evaluate methods that distinguish
legitimate from malicious MCP tool updates while using prior tool versions as
context, and to determine whether that historical information improves
detection.

## Approved roadmap

### Phase 01 — Research and Literature Review

**Objective:** Establish the research problem, gap, objectives, scope, and
proposed methodology.

**Activities:** literature review; research-gap and problem definition;
objectives and scope; existing MCP-security research review; thesis proposal;
initial methodology.

**Expected outcome:** A justified research problem, gap, and documented thesis
methodology.

**Status:** Proposal-stage work is completed; literature review and refinement
are ongoing throughout the research.

**Dependencies:** None.

### Phase 02 — HISTOR Data Exploration and Preparation

**Objective:** Explore HISTOR and prepare reliable individual MCP tool
histories suitable for history-aware learning.

**Activities:** HISTOR collection and structure exploration; source-file and
change-record auditing; WARDEN and HISTOR-classifier exploration; individual
tool-history reconstruction; substantive/trivial-change identification;
cleaning; eligibility assessment; duplicate detection and grouping;
history-length feasibility analysis; independent verification.

**Expected outcome:** A verified population of eligible individual MCP tool
histories and fixed target updates.

**Status:** Completed and independently reviewed.

**Recorded results:** starting population: 215,945 modified tool identities;
544,244 individual modification events; 10,418 eligible histories with at
least five retained versions (8,946 remote, 1,345 npm, 127 PyPI); 9,806
duplicate-cluster representatives; 1,805 primary groups. The primary planned
experiment uses k=1–5; the secondary remote-only experiment uses k=1–10.
These results are recorded in the reviewed Step 08 documentation and ADRs
002–005. Step 08 is a legacy Phase 02 implementation identifier.

**Dependencies:** Phase 01.

### Phase 03 — HISTOR Data Labeling

**Objective:** Establish and execute a scientifically defensible labeling
methodology for real HISTOR target updates.

**Approved activities:**

| ID | Activity |
| --- | --- |
| 03.01 | Labeling Feasibility Analysis |
| 03.02 | Labeling Methodology and Codebook |
| 03.03 | Data Partitioning and Leakage Prevention |
| 03.04 | WARDEN and HISTOR Classifier Evidence Preparation |
| 03.05 | GPT and Claude Assessment Preparation |
| 03.06 | Labeling Pilot and Validation |
| 03.07 | Automated Data Screening |
| 03.08 | Human Verification and Contamination Audit |
| 03.09 | HISTOR Label Finalization |

The methodology will investigate WARDEN evidence, existing HISTOR classifier
evidence, GPT and Claude semantic assessment, weak negative training labels,
human verification, random contamination audits, and independently reviewed
evaluation labels. Screening and labeling rules remain pending feasibility and
pilot evidence; none are finalized by this roadmap.

**Expected outcome:** Validated HISTOR labels with explicit provenance and
uncertainty handling.

**Status:** In progress. The current activity is **Activity 03.01 — Labeling
Feasibility Analysis** (formerly Step 09.0). It must not be called complete
until its acceptance criteria are satisfied.

**Dependencies:** Phase 02. Leakage-safe partition assignment begins in
Activity 03.03 before pilot-based methodology tuning.

### Phase 04 — Attack Dataset Exploration

**Objective:** Explore existing MCP attack datasets and determine their
applicability to history-aware malicious-update detection.

**Activities:** MCPTox and MCP rug-pull exploration; attack-category,
original/poisoned-tool, and attack-mechanism analysis; dataset quality and
provenance assessment; compatibility with HISTOR histories.

**Expected outcome:** Applicable attack examples and an evidence-based decision
on their use in dataset construction.

**Status:** Pending. May proceed in parallel with Phase 03.

**Dependencies:** Phase 01; informs Phase 05.

### Phase 05 — Research Dataset Construction

**Objective:** Construct the dataset for legitimate-versus-malicious MCP tool
update classification.

**Activities:** select HISTOR histories; integrate applicable attacks;
construct controlled malicious and matched legitimate updates; validate
examples; preserve natural/constructed provenance; prevent source-history and
attack-template leakage; maintain fixed targets across history lengths.

**Expected outcome:** A provenance-preserving dataset of legitimate and
malicious updates with historical context.

**Status:** Pending. Construction methodology depends on Phases 03 and 04.

**Dependencies:** Phases 03 and 04.

### Phase 06 — Dataset Validation and Finalization

**Objective:** Establish constructed-dataset quality, reliability,
reproducibility, and experimental suitability.

**Activities:** quality and label-reliability assessment; class-distribution
and duplicate analysis; leakage verification; final partition verification;
fixed-target preparation; dataset versioning; reproducibility verification;
dataset freeze.

**Expected outcome:** A validated, versioned, reproducible dataset ready for
training and evaluation.

**Status:** Pending. This phase verifies and finalizes partitions assigned
leakage-safely in Phase 03; it must not introduce late reassignment.

**Dependencies:** Phase 05 and Phase 03 partitioning.

### Phase 07 — Baseline Model Development

**Objective:** Establish reference performance for the proposed approach.

**Candidate activities:** WARDEN and rule-based baselines; latest-only,
previous-to-current, and first-to-current models; traditional ML baselines;
baseline training and evaluation.

**Expected outcome:** Documented, reproducible baseline results.

**Status:** Pending. Final baseline selection remains a research decision.

**Dependencies:** Phase 06.

### Phase 08 — History-Aware Model Development

**Objective:** Develop the proposed AI model using historical information.

**Activities:** description and schema representations; semantic-change and
historical-sequence representations; architecture selection; implementation;
training; hyperparameter optimization.

**Expected outcome:** A trained, reproducible history-aware detector.

**Status:** Pending. Architecture remains to be justified experimentally.

**Dependencies:** Phase 06.

### Phase 09 — Experimental Evaluation

**Objective:** Determine whether historical information improves detection.

**Activities:** fixed-target history-length experiments; baseline comparisons;
ablations; false-positive/negative analysis; label-noise sensitivity;
generalization; significance and uncertainty analysis; natural-versus-
constructed attack evaluation; limitation analysis.

**Expected outcome:** Evidence addressing the thesis objectives and quantifying
the contribution of history.

**Status:** Pending.

**Dependencies:** Phases 07 and 08.

### Phase 10 — Thesis Documentation and Defense

**Objective:** Document, communicate, and defend the research findings.

**Activities:** methodology and literature refinement; dataset, model, and
results documentation; discussion, contributions, limitations; thesis and
publication preparation; defense preparation.

**Expected outcome:** Completed MS AI thesis and supporting documentation.

**Status:** Documentation is ongoing; final submission and defense are
pending.

**Dependencies:** Ongoing across all phases; final completion depends on
Phases 01–09.

## Legacy identifier mapping

| Previous identifier | Approved research location |
| --- | --- |
| HISTOR Steps 01–07 | Phase 02 — HISTOR Data Exploration and Preparation |
| Step 08 — Eligibility Assessment | Phase 02 — HISTOR Data Exploration and Preparation |
| Step 09 | Phase 03 — HISTOR Data Labeling |
| Step 09.0 | Activity 03.01 — Labeling Feasibility Analysis |
| Step 09.1 | Activity 03.02 — Labeling Methodology and Codebook |
| Previously proposed Step 10 | Phase 04 — Attack Dataset Exploration |
| Previously proposed Step 11 | Phase 05 — Research Dataset Construction |
| Previously proposed Step 12 | Phase 06 — Dataset Validation and Finalization |
| Previously proposed Step 13 | Phases 07–09 — Model Development and Experimental Evaluation |

Earlier Step 09 subdivisions are interpreted through the approved Phase 03
activity names. Historical facts remain valid. Under ADR 007, active legacy
names are replaced completely while historical content and manifests retain
their original evidence and are reconciled through the migration mapping.

## Governance

1. The ten phases and their numbering and names are locked. Do not create,
   renumber, or rename major phases without explicit researcher approval.
2. Identify the applicable phase and activity before research implementation.
   Do not extend legacy Step 08/09 numbering for new work.
3. Internal implementation tasks remain subordinate to an approved activity;
   they neither become research phases nor require separate approval when
   routine.
4. Implementation progress is not research completion. Completion requires
   supporting execution and verification evidence.
5. Preserve decisions, provenance, reproducibility, and legacy traceability.
6. Propose any roadmap change explicitly with reasons and obtain researcher
   approval before changing this document.
7. The roadmap does not approve unresolved labeling methods, thresholds,
   dataset construction, model architecture, or experimental parameters.
8. ADR 007 supersedes ADR 006 only on the treatment of active legacy names;
   all locked phase and activity identifiers remain unchanged.

See [research naming conventions](research_naming_conventions.md) and the
evolving [research progress tracker](research_progress.md).
