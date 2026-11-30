# 05 — Research Methodology Assessment

## 1. Validity of the eligibility methodology

**Sound and correctly implemented:**
- Exact `(serverId, name)` identity.
- Full-object SHA-256 definitions.
- `(observedAt, id)` ordering.
- Chain breaks that are never bridged.
- Unknown states that stop context.
- A latest target that is never replaced by an older one.
- The actual immediate predecessor is always retained.
- Reversions preserved as states.
- Nested windows as suffixes of one window.

All of these were checked by independent reimplementation (exact agreement on
215,945 tools) and by adversarial sequences.

**Fairness of the comparison:** for every k, the window ends in the same
`(before, after)` pair from the same change. The latest-only model (V4),
pairwise (V3→V4), first-to-current (V1→V4) and history-aware (V1…V4)
approaches can therefore be evaluated on identical targets. Restricting all
four to the k≥4 population keeps the held-out targets comparable. If each
approach instead used its own maximal population (k≥2 for pairwise), the
target distributions would differ: 87% of k≥2 targets come from tools with
k<4. That comparison would be invalid.

**The main methodological caveat is not the code:** "version" means
*observed definition change*, not *release* and not *meaningful change*.
Remote servers are polled ("remote polling cadence depends on the observer
configuration", upstream README), and packages are read once per published
version. Remote histories therefore partly measure polling of dynamic
descriptions. The evidence:
- remote median history duration is 0.5 days;
- 150,813 same-day remote updates;
- 35% of k≥4 windows span ≤24 h.

## 2. Substantive versus uncertain changes

| Category | Count |
| --- | ---: |
| Observed changes | 544,244 |
| Confirmed substantive (by any rule) | 0 |
| Confirmed trivial | 0 |
| Uncertain | 544,244 |

All uncertain changes count toward k. **26,101 is therefore the number of
tools whose latest target has at least 3 earlier continuous observed
definition changes.** It is not the number of tools with four meaningful
versions.

Mechanical diagnostics, independent and not a triviality judgement:
- 42.4% of all modifications are digit-only description edits.
- 30.9% of k≥4 windows contain only mechanical transitions.
- The strict upper bound for "four distinct definitions with three
  non-mechanical transitions" is 15,680 tools.

A defensible count of *meaningful* histories needs a researcher-approved
semantic rubric. A manual sample would do: for example, 200 stratified k=4
windows, double-coded, with inter-rater agreement.

## 3. Risks to the proposed model comparison

1. **Shortcut learning.** If constructed malicious updates are injected into
   histories whose natural transitions are mostly counter churn, a history
   model can win by detecting "non-numeric change", not malice. Matched
   controls must include natural non-mechanical updates.
2. **Leakage.** Clusters are finer than servers (REV-002). Splitting by
   cluster can put same-server siblings, which change in the same events, on
   both sides. Group by server (or server ∪ cluster), and possibly by
   publisher prefix.
3. **Population dominance.** Without caps, pipeworx would supply 28.5% of k≥4
   and 97% of k≥20 training histories.
4. **Session oscillation.** Upstream documents that A↔B alternation can be
   per-session variance. Long k built on this inflates apparent history
   (REV-005).
5. **Source skew.** k≥4 is 93.8% remote. Package histories (1,608) are
   small, and the launch rule shrinks them further (REV-003).
6. **Left-censoring and short window.** The 7.5-week capture means "V1" is
   the first observed state, not the first release.

## 4. Representativeness

The k≥4 population spans 4,985 servers and 2,503 name prefixes, but only about
2,821 server∪cluster groups. The strict subset is less concentrated:
- the top prefix holds 4.4%;
- 2,834 servers and 2,267 prefixes.

Description language, functional category and publisher identity remain
unverified, and prefixes are proxies.

## 5. Four-version feasibility

The evidence points to a plausible, but smaller and less independent,
foundation than the headline suggests:
- 26,101 structural;
- about 18,000 with any non-mechanical change;
- ≤15,680 strict;
- about 2,500–2,800 server-level groups.

That is probably enough for a grouped held-out evaluation of natural
legitimate updates, if malicious examples come from approved construction.
It is not established until:
- (a) a semantic sample validates the strict subset;
- (b) the grouping unit is decided;
- (c) label availability is assessed.

Natural malicious updates are effectively unobserved: upstream scans cover
6% of targets, and scanner hits are not labels.

## 6. Limitations affecting conclusions

- Upstream authentication of the JSONL is not possible.
- Source type and publisher come from current metadata, as proxies.
- Annotation-only updates are invisible to the target definition (REV-009).
- Scanner evidence depends on an off-repository rescan (REV-004).
- The original Step 08 specification is not archived (REV-011).

## 7. Recommended next research steps

1. Commission the stratified manual semantic sample of k=4 windows, with a
   rubric, before labeling.
2. Decide the split grouping unit (D-06) and the caps (D-08).
3. Add the REV-001/002/003/005 diagnostics to the report and treat the strict
   subset as a sensitivity population.
4. Decide the launch policy (D-04) and whether to exclude oscillation (D-03).
5. Archive the specification and regenerate provenance at the reviewed commit.
