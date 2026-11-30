# ADR 005: Evaluation targets for the history-length curve

Status: decided by the owner on 2026-11-27. This is for the later modelling
stage; Step 08 does not implement it. Counts are from
`data/interim/histor/eligibility/r1-review-fixes-20261127/` (R1 primary
definition).

## 1. Main curve

- **Question.** Which targets and history lengths form the main comparison?
- **Decision.**
  - Evaluate k = 1…5 on the same held-out targets: tools with at least 5
    versions (eligible_k5), remote and package together.
  - k=1 is the latest version only, k=2 the predecessor pair, and so on, all
    ending at the same target.
- **Why.**
  - Every approach is compared on identical target updates, as the
    specification requires.
  - k=5 is within the primary Max-K for both source groups: package Max-K is
    5 and remote Max-K is 10 (ADR 004).
- **Alternatives considered.**
  - Each k on its own eligible population. Rejected, because the targets would
    differ between k values.
  - k = 1…4 on ≥4-version targets. More data, but a shorter curve.
- **Effect on counts.** **10,418** targets (remote 8,946, package 1,472), in
  1,805 server-level groups (remote 1,497, package 319; 11 groups span both
  sources, ADR 004 §6).

## 2. Extended curve

- **Question.** Should longer histories be studied?
- **Decision.** As a **secondary** analysis, evaluate k = 1…10 on remote tools
  with at least 10 versions.
- **Why.** Remote is the only group whose primary Max-K reaches 10.
- **Limitation.** Ten or more versions in a 53-day window marks an unusually
  active tool. The median gap between versions is 2.1 days and the median
  observed duration is 48.0 days, compared with 0.0 and 0.5 days for k=2–4
  tools. The extended curve therefore describes highly active remote tools,
  not MCP tools in general.
- **Alternatives considered.** Including packages. There are 33 package tools
  in 15 groups at k≥10, far below N = 300.
- **Effect on counts.** **1,643** remote targets in **316** server-level
  groups at k≥10, just above N = 300.
