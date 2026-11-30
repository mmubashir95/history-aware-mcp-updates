# ADR 003: Window eligibility (R2–R3)

Status: accepted by the owner on 2026-11-27. Implemented in `windows.py` and
`metadata.annotate_launch_evidence`. Counts are from
`data/interim/histor/eligibility/r1-review-fixes-20261127/`, at k=4 unless
stated.

For each k, the window is the last k versions (ADR 002) ending at the primary
target. Every failed check is stored per window (`failed_checks`), using the
fixed reason codes in `windows.REASON_CODES`. Eligibility is nested
(`eligible_k(n+1) ⇒ eligible_k(n)`). This is checked by the tool-table
validator on all 215,945 tools and by a property test on random histories.

## 1. Checks only inside the window; a new segment after a gap

- **Question.** Does a gap earlier in a history exclude a clean recent window,
  and what is the first version after a gap?
- **Decision.**
  - Checks run only on transitions inside the window.
  - When a window cannot be extended past a break, the first definition
    observed after the break opens a new segment and is that segment's first
    version. It is not claimed to be V1 of the full history.
- **Why.** The specification (R3) puts checks on the window, not the history.
  It defines V1 only for an unbroken history, and the rule never bridges a gap.
- **Alternatives considered.**
  - Exclude any tool with a gap anywhere.
  - Stop without counting the post-gap state.
- **Effect on counts.** **0** at k=4: in the 17,612 → 19,394 reconciliation,
  the segment semantics changed no k≥4 decision. 8,009 windows fail
  `chain_break`, and they are not bridged.

## 2. Flapping inside the window

- **Question.** When does alternation make a window unusable?
- **Decision.** `flapping_in_window` applies when the window's versions contain
  an A→B→A→B alternation: the same pair of definitions swapping at least twice,
  consecutively. A single A→B→A is a reversion and stays eligible. The stage-2
  04 ratio rule is kept as the tool-level context field `ratio_flapping_04`.
- **Why.** The existence of an alternation is monotone in k, because a longer
  window contains the shorter one, so nesting holds. The 04 ratio rule is not
  monotone and would break nesting.
- **Alternatives considered.** The 04 ratio rule per window.
- **Effect on counts.**
  - **523** k=4 windows fail `flapping_in_window` (524 before the monetary
    tightening).
  - At k=4, the alternation rule and the 04 ratio rule select the same windows
    (0 change in the reconciliation), because with four versions the ratio
    rule's "at least half reversions" requires A→B→A→B.

## 3. Launch configuration: the sandbox (observer) rule

- **Question.** When does a launch difference make a package transition
  unusable?
- **Decision.** Exclude (`sandbox_changed_same_version`) only when all three
  hold:
  1. HISTOR's sandbox changed (`observer`, `image` or `imageTag`);
  2. the recorded package version stayed the same;
  3. the tool's definition changed.

  Otherwise keep the window and flag it: `observer_changed` for a sandbox
  difference, `configuration_changed` for supplied configuration. An
  unrecorded package version is unknown, so the window is kept and flagged.
- **Why.** In that case the observed change may come from the sandbox rather
  than from the package. Evidence, inspected before the rule was adopted:
  - 1,270 package transitions have a known launch difference.
  - In all **51** same-version cases (inspected; 16 listed in the
    implementation report), the package and server versions are unchanged, the
    image digest flips between a few values and a schema or description
    changes.
  - In the 1,206 different-version cases, the image change accompanies a real
    release.
- **Alternatives considered.**
  - Block every launch difference (Codex's original).
  - Ignore launch differences.
  - Also block configuration-only differences. Not done: the owner's rule is
    literal, and these are flagged for review before labeling.
- **Effect on counts.**
  - Excluded: **95** tools at k=2 and **111** at k=4, compared with 7,348 at
    k=2 under the old rule.
  - The rule change alone adds **+1,780** tools at k≥4 (reconciliation).

## 4. Names-only transitions, missing digests and chain breaks

- **Question.** How are transitions without reliable definitions handled?
- **Decision.** A window fails when it contains:
  - `names_only`: upstream compared names only;
  - `missing_digest`: a side has no toolset digest;
  - `unknown_state`: a state is unindexed (`missing_toolset`), name-ambiguous,
    or absent after the tool had already been observed (removal and
    re-addition). A tool's first appearance is not an unknown state (§5);
  - `chain_break`: adjacent observations do not link by digest or definition.

  None is bridged. `same_timestamp_ambiguity` and
  `summary_definition_mismatch` also fail a window.
- **Why.** These transitions cannot establish that two versions are
  consecutive (R3: both digests present, no chain break, no unknown state).
- **Alternatives considered.** Inferring missing intermediate states. This is
  rejected, because AGENTS.md forbids inferring unknown versions.
- **Effect on counts (k=4, independent and overlapping):**
  - `missing_digest` 9,883 and `names_only` 9,883. They always co-occur,
    because upstream records names-only exactly when one side could not be
    digested.
  - `unknown_state` **320** (16,624 before REV-023, when a tool's own addition
    was counted as an unknown state; §5).
  - `chain_break` 8,009.
  - Same-timestamp and summary mismatch: 0 in this snapshot, covered only by
    the unit fixture.

## 5. A tool's first appearance starts its history (review finding REV-023)

- **Question.** Is the event at which a tool is first observed (absent
  before, present after) an unknown state?
- **Decision.**
  - No. The tool did not exist before that event, so its after-state is the
    first observed definition and starts the observed history. The window
    walk stops there; longer windows fail with `insufficient_history`.
  - Only a break between the addition and the next observation is a failed
    check there (`chain_break`).
  - An absence after the tool has once been present (removal and
    re-addition) is still `unknown_state`: the tool's state in between is not
    a version, and the two lives are not bridged.
- **Why.** The specification's scope is modifications of existing tools;
  newly added tools are not versions. The earlier mapping of `absent` to
  `unknown_state` reported short histories as a data-quality loss: in
  `r1-final-20261127` all 16,624 k=4 `unknown_state` failures involved the
  tool's own addition.
- **Alternatives considered.**
  - A separate code (`tool_added_in_window`). Not needed: the condition is
    exactly "fewer versions than k since the history began".
  - Treating re-additions as history starts as well. Rejected: the identity
    existed before, so the gap is unknown, not a start.
- **Effect on counts.** No eligibility decision changes (the post-addition
  state was already the segment start; an independent re-implementation
  reproduces every window). At k=4, `unknown_state` falls from 16,624 to 320
  windows, and the fixed-order funnel's unknown-state step from 16,624 to 320
  tools; insufficient history rises from 162,370 to 178,626 tools.

## 6. Scanner context "new at target" (resolved ambiguity #5)

- **Question.** Against which earlier state is a scanner finding "new" at the
  target?
- **Decision.** The target change's own before-state and after-state. A
  finding introduced during trivial edits merged before the target counts as
  persisting at the target.
- **Why.** That pair is the observed target update. Scanner results are
  context only (R7) and never affect eligibility, exclusion or
  representatives.
- **Alternatives considered.** Comparing against the previous R1 version.
  Deferred to labeling, where the window's earlier versions are available.
- **Effect on counts.** None on eligibility. `target_new_block` and
  `target_new_advise` use this definition; treat it as a labeling limitation.
