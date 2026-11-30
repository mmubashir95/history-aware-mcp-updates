# ADR 002: Version definition (R1)

Status: accepted by the owner on 2026-11-27; §2 tightened by the owner after
the independent review (REV-025). Implemented in `revisions.py`,
`histories.py` and `windows.py`. Counts are from
`data/interim/histor/eligibility/r1-review-fixes-20261127/` unless stated.

Common ground: a tool is the exact `(serverId, tool name)` pair, and renames
are not linked. A definition is the SHA-256 of the complete tool object as
canonical JSON. Observations are ordered by `(observedAt, id)` along each
server's change chain.

## 1. Trivial vs substantive changes

- **Question.** Which recorded modifications create a new version?
- **Decision.** The stage-2 audit 05 rule, verbatim (`trivial_05`):
  - **Description:** trivial when the changed word-diff tokens contain only
    whitespace, digits or the punctuation `.,:;%$€+-–/()#x×TZ`.
  - **Schema paths:** trivial only for a `description`, `example(s)` or
    `default` value whose changed text matches the same token class. Every
    other schema path is substantive.
  - **Empty field list:** trivial, exactly as 05.
- **Why.** The specification (R1) requires the same rule as 05, so that
  "trivial" means the same thing in the audit and the pipeline.
- **Alternatives considered.**
  - The every-change definition: Codex's original, where every change is
    substantive. It is kept as the sensitivity arm.
  - Codex's standalone-counter rule (0 trivial changes).
- **Effect on counts.**
  - 05 marks 228,627 of 544,244 modifications trivial.
  - R1, after sections 2 and 3, marks **226,142 trivial** and **318,102
    substantive** (226,142 = 228,627 − 43 − 2,442).
  - Tools at k≥4: R1 **19,638**, every-change 27,383.

## 2. Monetary amendment

- **Question.** Should number-only edits to prices stay trivial?
- **Decision.** No. A number-only description edit is substantive when a
  changed number is monetary (`revisions.monetary_basis`). Each changed token
  is read in its own side's text (removed tokens in the old description, added
  tokens in the new one). A changed token containing an ISO-format date
  (`2026-11-03`) or a clock time (`14:23`) is never monetary
  (`revisions._DATE_OR_TIME`). Other date formats (`11/03/2026`, a bare year)
  are not excluded; none occurs in a real hit in this snapshot. A changed
  number is monetary when:
  - **currency:** a currency symbol or code is inside the token or attached
    to it, with only whitespace between: `$ € £ ¥ ₹ ₩ ₿`, USD, EUR, GBP, JPY,
    CNY, INR, USDC, USDT, DAI, BTC, ETH, SOL, sat(s); or
  - **pricing word:** price(s/d), pricing, cost(s), fee(s), charge(s/d),
    credit(s), per call or per request occurs in the same clause within 40
    characters. A clause ends at `. , ; ! ?` followed by whitespace, or at a
    line break; a colon does not end it ("Fee: 3").

  The basis (`currency` or `pricing_word`) is recorded per event as
  `monetary_basis` in the histories, so labelers can audit it.

  Examples:
  - "$0.001 → $0.10 per call" is substantive (currency);
  - "Costs 2 → 6 points per storey" is substantive (pricing word);
  - "7,157 → 7,163 tools" is trivial;
  - "Data snapshot 2026-11-03 → 2026-11-06. Cost comparison" is trivial (date);
  - "810+ → 830+ AI tools by keyword, category, pricing" is trivial (the
    pricing word is in another clause).
- **Why.** A non-pipeworx sample of trivial changes was dominated by price
  changes in paid x402/USDC tools (16 of 50), some 100× increases. A silent
  price increase changes what an agent pays. That is a plausible abusive
  update and must not be merged away.
- **Alternatives considered.**
  - Keep 05 unchanged.
  - Make every number substantive (this would undo R1's purpose).
  - Treat schema-default numbers as monetary as well (not done: the rule is
    for description text).
  - The original 40-character span without clause or date limits (owner
    rule of 2026-11-27, superseded). The independent review found 9 false
    positives in 14 sampled hits that relied on a pricing word alone (dates,
    counters, uptime percentages, quotas).
- **Effect on counts.**
  - **2,442** modifications move from trivial to substantive (currency 2,321,
    pricing word 121; 1,674 tools on 264 servers). The superseded span rule
    moved 2,642.
  - k≥4 rises from 19,394 (no monetary rule) to 19,638 (+244); the
    superseded rule gave 19,667.
  - Two golden tools depend on the amendment (unchanged by the tightening):
    - `82057620a56db2bf/get_token_verdict` is k=6, not k=5;
    - `be1bd7ac4c87b7be/options_expiration_check` has target 46591 with k=2.
  - **Limitation (REV-030):** prices written only in schema paths
    (a parameter's `description`, `example` or `default`) stay trivial.
    In this snapshot this is empty: 05 marks a schema change trivial only when
    the whole value is digits and punctuation, and 0 of the 786 such
    modifications contain a currency symbol.
  - **Accepted residual false positives (REV-032, owner decision
    2026-11-30).** Some pricing-word hits are not prices, for example "at
    most 200 → 100 trades per call" (a page-size limit) and "price index of
    197 → 199 countries" (a counter). 14 of the 121 pricing-word hits rely on
    "per call/request" alone and 3 on "price index". These are accepted, not
    filtered:
    - Worst case: treating every pricing-word hit as trivial would remove 21
      tools at k=4 (19,638 → 19,617).
    - Max-K cannot change: the margins over N at Max-K exceed the possible
      removals.
    - Every case stays auditable through `monetary_basis`.
  - **Open for the owner:** numbers in URLs/paths/domains, limits, ports and
    version pins are not yet amended. In the 50-change samples, all such flags
    were false positives (see the implementation addendum).

### Other numeric categories (decided 2026-11-27)

**Question:** Should number-only edits to ports, limits/quotas, numbers in
URLs/paths/domains or version pins also be substantive?

**Decision:** Number-only edits involving ports, limits/quotas, numbers in URLs/paths/domains and version pins remain TRIVIAL. Only monetary numbers are an exception.

**Why:** No genuine security-relevant cases were found. In a seeded sample of 50 non-pipeworx trivial edits (seed 20261127): 8 "port" flags were all timestamps; 2 "limit" flags were one price (already covered by the monetary rule) and one whitespace edit; 1 "URL" flag had the number outside the URL; 0 version pins. A uniform sample of 50 contained only pipeworx counters (49) and one date.

**Alternatives considered:** Making these categories substantive. Rejected: no real cases to justify it, and the heuristics mostly produce false positives (e.g. timestamps detected as ports).

**Effect on counts:** None (rule unchanged).

**Limitation:** Samples were small (2 × 50). Population-wide heuristic counts (281 limits, 190 URLs/paths, 110 version pins; overlapping, unverified) may contain genuine cases. Revisit if any appear during labeling.

## 1a. Modifications with no recorded field changes (resolved ambiguity #2)

- **Question.** Is a recorded modification whose `fields` list is empty
  trivial or substantive?
- **Decision.** Trivial, exactly as stage-2 05 (it names no moved member).
  The hidden-character override (§3) still applies.
- **Why.** R1 requires the same rule as 05.
- **Alternatives considered.** Substantive by default. Rejected: it would
  diverge from 05 and from the R10 reconciliation.
- **Effect on counts.** Included in the 05 trivial count (228,627).

## 3. Hidden characters

- **Question.** Can a change touching hidden characters be trivial?
- **Decision.** No. A change is substantive when either definition contains
  hidden characters (Unicode Cf/Co/Cs, NBSP, ideographic space), even if both
  sides contain them.
- **Why.** Hidden characters can carry instructions that the token rule
  cannot see (R1).
- **Alternatives considered.**
  - Substantive only when the hidden characters themselves change. That is
    less conservative and needs a character-level diff.
- **Effect on counts.** **43** modifications that 05 calls trivial become
  substantive. That is +2 tools at k≥4 in the 17,612 → 19,394 reconciliation.

## 4. Versions and reversions

- **Question.** What is a version, and how are reversions handled?
- **Decision.**
  - A version is the first observed definition of a contiguous segment, plus
    the definition immediately after each substantive change.
  - Trivial edits in between are merged, and their count and timestamps are
    recorded on the later version (`merged_trivial_count`,
    `merged_trivial_times`).
  - The target is the last substantive change, never replaced by an older one.
  - A→B→A is kept as three versions and stays eligible. An A→B→A→B
    alternation is handled in ADR 003.
- **Why.** The specification (R1) defines versions this way. Keeping
  reversions preserves possible "return to an old version" attacks.
- **Alternatives considered.**
  - Every observed change as a version (the sensitivity arm).
  - Collapsing reversions to distinct definitions (stage-2 04 style).
- **Effect on counts.**
  - k = 2…5: 208,966 / 46,271 / 19,638 / 10,418 tools.
  - 20 of 20 independently hand-checked tools match (twice: implementer seed
    20261127, reviewer seed 7).

## 5. Case-insensitive comparison method

- **Question.** Which lowercase method is used where text is compared
  case-insensitively?
- **Decision.** `str.casefold`. It is used only in the diagnostic change-form
  class `description_case_punctuation_only` (`revision_observations.py`). The
  R1 rule itself has no case folding.
- **Why.** `casefold` is the Unicode-correct case-insensitive form; `lower`
  misses some characters, such as German ß.
- **Alternatives considered.** `str.lower`, which was used by the review's
  audit script.
- **Effect on counts.** One event moves between diagnostic classes:
  case/punctuation-only 1,912 with `casefold` versus 1,911 with `lower`. No
  eligibility count changes.

## Relationship to stage-2 counts (R10)

These are reproduced by `tests/integration/test_histor_r10_regression.py`:
- stage-2 04: 27,228 tools with ≥4 distinct definitions, 27,106
  non-flapping by 04's ratio;
- stage-2 05: 208,115 / 46,206 / 20,112 / 10,869 / 1,806 tools with
  ≥1/2/3/4/9 substantive revisions.

The two are not nested:
- a reversion adds a revision without adding a distinct definition;
- a run of trivial edits adds definitions without adding revisions.

An R1 version count equals the segment's first state plus its substantive
revisions, so it is bounded by the 05 counts.
