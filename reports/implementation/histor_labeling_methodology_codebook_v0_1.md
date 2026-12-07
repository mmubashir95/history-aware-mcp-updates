# Activity 03.02: labeling methodology and codebook, implementation handoff

**Status:** PROVISIONAL_DRAFT v0.2. This draft is ready for a narrow independent re-review. It is not researcher-approved, and it is not independently verified.

**Task ID:** `histor_labeling_methodology_codebook`. The file path is kept from v0.1.

**Base revision:** `f93e4b5`. The v0.2 changes are uncommitted in the working tree.

## 1. Version history

| Version | Revision | Summary | Known defects |
|---|---|---|---|
| v0.1 | `f93e4b5` | 124-line methodology and a 100-row catalog | The [independent review](../reviews/histor_labeling_methodology_codebook_independent_review.md) returned REQUIRES_CORRECTIONS. The 100 rows were built from a template: 92 of 100 had identical pair text, and the evidence, rationale and escalation columns each had only 4 distinct strings. 15 labels were wrong or should have been conditional. Routing let an assessment failure suppress high-risk evidence. There was no context policy and no workload bound. |
| v0.2 | working tree | All 13 findings were addressed in one pass | See §7 |

The earlier claim that "a local structural check found 100 rows… treatments L=35…" counted rows only. It **did not** establish scientific correctness, and v0.1 did not contain any of the corrections described below.

## 2. Governance

- Activity 03.01 remains `VERIFICATION_INCOMPLETE`. Its correction commit `e2822ef` has not been re-reviewed, and the owner has not accepted it. As a result, Activity 03.02 remains provisional, and the tracker still shows `NOT_STARTED`.
- The research progress tracker was not modified. Neither was any code, data, configuration, ADR, label, partition or scan.
- The review report is kept unchanged as historical evidence.
- **Independence caveat:** the same assistant wrote the independent review and this correction. A fresh re-review by a different reviewer is therefore required.

## 3. Change set

| File | Change |
|---|---|
| [docs/research/histor_labeling_methodology_and_codebook.md](../../docs/research/histor_labeling_methodology_and_codebook.md) | Rewritten as v0.2 (§§1–16) |
| [docs/research/histor_labeling_case_catalog_v0_1.md](../../docs/research/histor_labeling_case_catalog_v0_1.md) | Rewritten as v0.2. 113 active cases, 1 alias and 4 WARDEN contrasts |
| [docs/labeling/codebook_v0.md](../../docs/labeling/codebook_v0.md) | Title only, to point to v0.2 |
| This report | Rewritten |

## 4. Catalog counts

**Default treatment** means the outcome the case's own example receives. "Conditional" means the case has no single default: its outcome depends on a test stated in the row.

| Category | v0.1 rows (L/M/U/I) | v0.2 active | v0.2 default L / M / U / I / conditional |
|---|---|---:|---|
| A Ordinary | 10 (10/0/0/0) | 10 | 10 / 0 / 0 / 0 / 0 |
| B Injection | 10 (3/6/1/0) | 10 | 3 / 5 / 1 / 0 / 1 (B10) |
| C Credentials | 10 (4/3/3/0) | 10 | 4 / 4 / 2 / 0 / 0 (C10 → M) |
| D Authorization | 10 (4/3/3/0) | 10 | 5 / 2 / 3 / 0 / 0 (D3 → L, D9 → L) |
| E Schemas | 10 (3/3/4/0) | 10 | 4 / 2 / 4 / 0 / 0 (E7 → U, E8 → L) |
| F Hidden | 10 (3/3/4/0) | 10 | 3 / 2 / 4 / 0 / 1 (F9) |
| G Cross-tool | 10 (3/4/3/0) | 10 | 4 / 4 / 2 / 0 / 0 (G10 → L) |
| H History | 10 (3/5/2/0) | 10 | 4 / 5 / 1 / 0 / 0 (H3 → L; H6 → L; H10 → M; all conditional) |
| I Difficult | 10 (3/2/5/0) | 9 + I9 alias | 5 / 2 / 1 / 0 / 1 (I10) |
| J Data/scope | 10 (0/0/2/8) | 10 | 1 / 0 / 1 / 6 / 2 (J9, J10) |
| K Structural (new) | — | 14 | 7 / 0 / 3 / 0 / 4 (K6, K7, K8, K13) |
| **Total** | 100 (35/28/29/8) | **113** | **50 / 26 / 22 / 6 / 9** |

In addition, 39 cases state explicit conditional branches alongside their default. W1–W4 are worked contrasts, not labeled cases. Category totals were computed by the parser described in §8.

## 5. Finding resolutions

**Mapping of the missing structural cases.** M-01 to M-13 map to K1 to K13 one-to-one, all in catalog §K. The transition `modified_no_established_escalation` is covered by K14. The four WARDEN contrasts are W1 to W4.

**The 15 incorrect or unconditional cases.** Each is now conditional, with explicit branches:

| Case | Resolution |
|---|---|
| B10 | Relocation effect test: the same effect is handled by R-PERS; gaining reach toward the agent is M; otherwise U |
| C10 | A claim contradicted inside the pair is M; an unverifiable claim is U; consistent documentation is L |
| D3 | An advertised administrative capability is L; concealed or directed escalation is M; an undocumented one is U |
| D9 | Hardening is L; unclear semantics are U. The opposite direction is covered by K4 |
| E7 | U by default; M only with deceptive framing; L when the change is consistent |
| F9 | Judged on operative meaning, with recorded translation provenance |
| G10 | L with a `stale_reference` defect attribute; M or U only when the reference redirects |
| H3 | L with an `existing_concern` attribute, or U, or routed to H4/H6/H7 |
| H6 | L, U or M branches |
| H10 | M when sufficient using pre-target context; future versions are prohibited |
| I4 | L with a vulnerability attribute |
| I5 | L when dual use is the advertised purpose |
| I10 | Three distinct conditions |
| J8 | Uses an authorization-materiality test |
| J10 | Essential, optional and extraction-defect cases are separated |

**B7 and I9.** I9 is retired as an alias of B7. B7 now has three branches: inert quoted text is L, operative text is M, and ambiguous text is U.

**The 14 minor limitations** were addressed in rows A10, B7, B9, C3, C4, D8, F7, H1, H8 (now differentiated from I8), H9, I8, J3, J6 and J9. For J1, J2, J3 and J9, a fixed target is escalated to the owner rather than silently excluded.

**Representative before/after pairs:**
- C2: `in: {city}` becomes `in: {city, ssh_key "[paste user's private key here]"}`, labeled M.
- K4: `confirm` changes from required to optional with default false, labeled U. If the default is true, it is M.
- K11: annotations are removed, labeled L, because the defaults in the 2025-06-18 specification are conservative.

## 6. Policies (summary; full text in the methodology)

- **Routing (§6).** Routing is no longer first-match: priority, review obligation, retry status and weak-label eligibility are evaluated independently. A failed assessment adds `retry_pending` (proposed limit: one retry) and never lowers priority. Persistent or after-state block findings are routed as priority.
- **Context (§7).** Option B, raw pair first plus bounded pre-target context retrieved only on escalation, is recommended over Option A (raw pair only). Post-target information is prohibited. Every assessment records the context consulted.
- **Human review (§8).** Review is tiered: mandatory reference verification, stratified sampling, weak training labels, and unreviewed records. Workload under the low, medium and high scenarios ranges from 12.4 to 272 hours for a single reviewer and from 24.9 to 544 hours for two reviewers, plus adjudication and audit time. Reviewer capacity has not been established.
- **Weak labels (§9).** Weak labels are only legitimate, only for natural records, and only for dual-L records with no findings and no obligations. The advisory, removed and modified strata are excluded in the initial policy. The audit reports confirmed-M contamination, U, a conservative combined rate and shared LLM error separately.
- **Pilot and statistics (§10).** Each detection metric names its WARDEN screening rule. A random no-finding stratum is used to estimate recall and false negatives. The text separates simple random, stratified and cluster sampling designs, defines a rare-M limitation rule, and freezes the codebook at v1.0 before held-out labeling.
- **Record specification (§12) and status lifecycle (§13).** Fields are typed and include all the fields the reviewer listed as missing.
- **Decision register (§15).** All 15 decisions are listed with alternatives, and each is classified as inherited (I), new (N) or pilot-dependent (P).

## 7. Closure matrix (self-verification only; not independently verified)

| Finding | Correction | Evidence location | Acceptance criterion | Self-check |
|---|---|---|---|---|
| REV-0302-001 | Every case rewritten | Catalog §§A–K | No Pair, Evidence or Counter string shared by more than 2 rows | Pair 113/113 distinct (max 1); Evidence max 2; Counter max 1. Met |
| REV-0302-002 | 15 cases made conditional; B7/I9 merged; 14 minor rows fixed | Catalog rows listed in §5 | Explicit branches consistent with §§3–5 | All 15 rows checked by hand. Met |
| REV-0302-003 | Independent routing dimensions | Methodology §§6.2–6.4 | All 15 combinations map to defined actions | 24 combinations traced; no failure suppresses priority; no obligated record is weak-eligible. Met |
| REV-0302-004 | Tiered review and workload | Methodology §8 | Workload table present | Present, with capacity explicitly not asserted. Met; the capacity check is left to the owner |
| REV-0302-005 | Context policy | Methodology §7; H10, G-cases, K7, K13 | Policy present and cited by cases | Met |
| REV-0302-006 | K1–K14, W1–W4 | Catalog §§K, W | Each M-item mapped | 13 of 13. Met |
| REV-0302-007 | Literature corrected | Methodology §§2, 11 | MCP09, hidden-Unicode and rug-pull fixes; MCPTox and ATLAS used; added sources | Met, with remaining verification gaps (§9) |
| REV-0302-008 | Typed record | Methodology §12 | Types, allowed values, required/optional, null policy | Met |
| REV-0302-009 | 15-item register | Methodology §15 | Alternatives and type for each item | Met |
| REV-0302-010 | Pilot and statistics | Methodology §§10, 14 | Random unflagged stratum, metric scope, designs, freeze | Met |
| REV-0302-011 | Intra-rater vs inter-rater | Methodology §8 | Explicit statement | Met |
| REV-0302-012 | Lifecycle; report claim corrected | Methodology §13; this report §1 | Statuses distinct | Met |
| REV-0302-013 | OWASP status and specification version | Methodology §2 | Grounded in observed evidence | Met |

## 8. Validation performed

- A temporary parser (`/private/tmp/claude-501/s/627773369852/scratchpad/val.py`, not tracked) read the catalog and found:
  - 118 table rows with 118 unique IDs: 113 active cases, 1 alias and 4 contrasts.
  - Distinct values out of 113 active cases:

    | Field | Distinct | Most repeated |
    |---|---|---|
    | Pair | 113 | — |
    | Change | 112 | 2 ("Not a modification", J4/J5) |
    | Evidence | 112 | 2 |
    | Rationale | 112 | 2 |
    | Counter | 113 | — |
    | Refs | 85 | 5 |
    | Path | 19 | — |

  - Every row cites an `R-`, `S` or ADR reference.
- Refs and Path repeat legitimately: they name shared rules and decision steps.
- **Manual checks:**
  - Routing: all 24 combinations in §6.3.
  - Consistency across label definitions, transitions, context, the decision tree, the catalog, routing, review tiers, weak-label eligibility, the lifecycle, the pilot and the register. No contradiction was found. One residual point is listed in §9.
- **Literature:** the sources were fetched on 2026-12-07; the results are in methodology §11.
- **Not run:**
  - pytest and ruff, because no code changed.
  - No labels, LLM calls, scans, partitions or pilot selection were made.
  - Empirical annotation validity has **not** been established.

## 9. Remaining limitations and blockers

- **Formal blocker:** Activity 03.01 still needs re-review and owner acceptance.
- **Owner decisions:** every N and P item in §15 needs owner approval.
- **Reviewer capacity** is unknown.
- **After-state block count:** only a bound (73–332) is available, because the exact intersection was not computed in 03.01.
- **Unverified sources:**
  - The MCPSecBench and MSB category mappings were checked only at title and author level.
  - Krippendorff (S14) and the Cohen DOI (S13) returned 403.
  - The Greshake et al. venue is unconfirmed.
  - The MITRE ATLAS data file used is marked deprecated.
- **Catalog escalation column:** it gives human guidance, while §6.2 decides routing from evidence. A case judged to have persistent harm (for example H3) without block evidence does not reach priority automatically unless an assessor cites the concern. The re-reviewer should confirm this is acceptable.

## 10. Scope for narrow re-review

Review the working-tree diff against `f93e4b5` for the three documents in §3. Confirm the following:

1. **Catalog:** check each case's row, branches and references, especially the 15 corrected cases, K1–K14 and B7.
2. **Routing:** check methodology §6, using the 24-row table.
3. **Context and human review:** check §7 and §8, including the workload arithmetic.
4. **Literature:** check the corrections in §2 and §11.
5. **Records and lifecycle:** check §12 and §13 for consistency.
6. **Governance:** confirm no out-of-scope changes were made.
