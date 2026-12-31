"""Analyze the locked files of the Activity 03.06 labeling pilot.

Every rate names its count and denominator.  Agreement uses first judgments;
Claude's answers are compared with the settled human labels.
"""

from __future__ import annotations

import json
import math
import random
import re
import statistics
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from fractions import Fraction
from pathlib import Path

import pyarrow.parquet as pq

from .labeling_pilot_review import (
    ADJUDICATION,
    read_locked,
    records_to_settle,
    settled_labels,
)
from .labeling_pilot_sample import (
    RANDOM_STRATUM,
    STRATA,
    PilotConfig,
    new_output_dir,
    read_manifest,
    read_sample,
    write_csv,
    write_json,
    write_manifest,
)
from .llm_assessment import CONTEXT_CLASSES, LABELS
from .sources import jsonl_records, sha256_file

LOW_M_LIMIT = 10
# Scopes that are not a stratum.
FRAME = "frame_estimate"
SAMPLE = "sample_description"
MEASURE_COLUMNS = (
    "measure",
    "scope",
    "detail",
    "count",
    "denominator",
    "value",
    "exact_low",
    "exact_high",
    "bootstrap_low",
    "bootstrap_high",
    "bootstrap_draws_not_estimable",
    "note",
)
# Loaded only here, after the locks (specification section 3.3).
_EVIDENCE_COLUMNS = (
    "target_id",
    "hidden_change",
    "hidden_modified_subtype",
    "classifier_state",
)
SCREENING_RULES: dict[str, Callable[[dict], bool]] = {
    "introduced_any": lambda r: r["warden_new_block"] + r["warden_new_advise"] > 0,
    "introduced_or_modified": lambda r: (
        r["warden_new_block"] + r["warden_new_advise"] + r["warden_modified"] > 0
    ),
    "after_state_any": lambda r: r["warden_after_block"] + r["warden_after_advise"] > 0,
}

Statistic = Callable[[list[dict]], float | None]


# --- Statistics -----------------------------------------------------------


def _tail(k: int, n: int, p: float) -> float:
    """P(X >= k) for a binomial variable."""
    return math.fsum(
        math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1)
    )


def _solve(rises_above: Callable[[float], bool]) -> float:
    low, high = 0.0, 1.0
    for _ in range(60):
        middle = (low + high) / 2
        if rises_above(middle):
            high = middle
        else:
            low = middle
    return (low + high) / 2


def exact_interval(
    k: int, n: int, confidence: float = 0.95
) -> tuple[float, float] | None:
    """Clopper-Pearson interval; None (not estimable) when nothing was observed."""
    if not 0 <= k <= n:
        raise ValueError("the count must lie between zero and the denominator")
    if n == 0:
        return None
    alpha = (1 - confidence) / 2
    low = 0.0 if k == 0 else _solve(lambda p: _tail(k, n, p) >= alpha)
    high = 1.0 if k == n else _solve(lambda p: _tail(k + 1, n, p) >= 1 - alpha)
    return low, high


Pair = tuple[str, str]


def _weights(pairs: Sequence[Pair], weights: Sequence[float] | None) -> Sequence[float]:
    return [1.0] * len(pairs) if weights is None else weights


def raw_agreement(
    pairs: Sequence[Pair], weights: Sequence[float] | None = None
) -> float | None:
    weights = _weights(pairs, weights)
    total = math.fsum(weights)
    if not total:
        return None
    same = (w for (a, b), w in zip(pairs, weights, strict=True) if a == b)
    return math.fsum(same) / total


def class_agreement(
    pairs: Sequence[Pair], label: str, weights: Sequence[float] | None = None
) -> float | None:
    """2 x (both gave the class) / (all uses of the class)."""
    weights = _weights(pairs, weights)
    used = both = 0.0
    for (a, b), w in zip(pairs, weights, strict=True):
        used += w * ((a == label) + (b == label))
        both += w * (a == b == label)
    return 2 * both / used if used else None


def cohen_kappa(
    pairs: Sequence[Pair], weights: Sequence[float] | None = None
) -> float | None:
    """Cohen's kappa; None when both raters used only one, the same, class."""
    if len({label for pair in pairs for label in pair}) < 2:
        return None
    weights = _weights(pairs, weights)
    total = math.fsum(weights)
    first: defaultdict[str, float] = defaultdict(float)
    second: defaultdict[str, float] = defaultdict(float)
    for (a, b), w in zip(pairs, weights, strict=True):
        first[a] += w / total
        second[b] += w / total
    expected = math.fsum(share * second[label] for label, share in first.items())
    return (raw_agreement(pairs, weights) - expected) / (1 - expected)


def krippendorff_alpha(units: Sequence[Sequence[str | None]]) -> float | None:
    """Nominal alpha; units with fewer than two judgments cannot contribute."""
    kept = [[value for value in unit if value is not None] for unit in units]
    kept = [unit for unit in kept if len(unit) >= 2]
    totals = Counter(value for unit in kept for value in unit)
    n = sum(totals.values())
    if len(totals) < 2:
        return None
    observed = 0.0
    for unit in kept:
        counts = Counter(unit)
        differing = sum(c * (len(unit) - c) for c in counts.values())
        observed += differing / (len(unit) - 1)
    expected = sum(c * (n - c) for c in totals.values()) / (n - 1)
    return 1 - observed / expected


def frame_weights(records: list[dict]) -> list[float]:
    """Weights that make each stratum count with its known size (P-04).

    Within a stratum they are proportional to the inverse inclusion
    probability; their sum is the stratum's population.
    """
    totals: defaultdict[str, float] = defaultdict(float)
    for record in records:
        totals[record["stratum"]] += record["inverse_probability"]
    return [
        r["stratum_population"] * r["inverse_probability"] / totals[r["stratum"]]
        for r in records
    ]


def frame_estimate(
    records: list[dict], value: Callable[[dict], float | None]
) -> float | None:
    """Estimated mean of ``value`` in the frame; None marks "not applicable"."""
    total = used = 0.0
    for record, weight in zip(records, frame_weights(records), strict=True):
        found = value(record)
        if found is not None:
            total += weight * found
            used += weight
    return total / used if used else None


def _quantile(ordered: list[float], share: float) -> float:
    position = share * (len(ordered) - 1)
    lower = math.floor(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def group_bootstrap(
    records: list[dict], statistic: Statistic, *, seed: int, draws: int
) -> dict:
    """95% percentile interval from resampling protected groups.

    Groups are drawn within each stratum, because each stratum was sampled
    separately.  Draws without a defined value are counted, never replaced.
    """
    strata: defaultdict[str, defaultdict[str, list[dict]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for record in records:
        strata[record["stratum"]][record["protected_group_id"]].append(record)
    clusters = [
        [groups[name] for name in sorted(groups)]
        for _, groups in sorted(strata.items())
    ]
    rng = random.Random(seed)
    values = []
    for _ in range(draws if records else 0):
        drawn = [
            record
            for groups in clusters
            for group in rng.choices(groups, k=len(groups))
            for record in group
        ]
        value = statistic(drawn)
        if value is not None:
            values.append(value)
    values.sort()
    return {
        "low": _quantile(values, 0.025) if values else None,
        "high": _quantile(values, 0.975) if values else None,
        "not_estimable": draws - len(values),
    }


# --- Measures -------------------------------------------------------------


class _Table:
    """Collects measures; every row has the same columns."""

    def __init__(self, seed: int, draws: int) -> None:
        self.seed = seed
        self.draws = draws
        self.rows: list[dict] = []

    def add(
        self,
        measure: str,
        scope: str,
        detail: str = "",
        *,
        count: int | None = None,
        denominator: int | None = None,
        value: float | None = None,
        exact: bool = False,
        bootstrap: tuple[list[dict], Statistic] | None = None,
        note: str = "",
    ) -> None:
        if scope == SAMPLE:
            # The enriched sample was not drawn as one random sample, so an
            # interval for all of its records would claim too much (REV-003).
            exact, bootstrap = False, None
        row = dict.fromkeys(MEASURE_COLUMNS)
        row.update(measure=measure, scope=scope, detail=detail, note=note)
        row.update(count=count, denominator=denominator, value=value)
        if exact and (interval := exact_interval(count, denominator)):
            row["exact_low"], row["exact_high"] = interval
        if bootstrap is not None and bootstrap[0]:
            found = group_bootstrap(*bootstrap, seed=self.seed, draws=self.draws)
            row["bootstrap_low"] = found["low"]
            row["bootstrap_high"] = found["high"]
            row["bootstrap_draws_not_estimable"] = found["not_estimable"]
        if value is None and denominator is not None:
            row["note"] = "; ".join(filter(None, ("not estimable", note)))
        self.rows.append(row)

    def proportion(
        self,
        measure: str,
        scope: str,
        detail: str,
        records: list[dict],
        test: Callable[[dict], bool],
        note: str = "",
    ) -> None:
        """A simple share of ``records``, with the intervals that ``add`` allows."""

        def share(members: list[dict]) -> float | None:
            return sum(map(test, members)) / len(members) if members else None

        self.add(
            measure,
            scope,
            detail,
            count=sum(map(test, records)),
            denominator=len(records),
            value=share(records),
            exact=True,
            bootstrap=(records, share),
            note=note,
        )

    def frame(
        self, measure: str, detail: str, records: list[dict], value: Callable
    ) -> None:
        def estimate(members: list[dict]) -> float | None:
            return frame_estimate(members, value)

        used = [r for r in records if value(r) is not None]
        self.add(
            measure,
            FRAME,
            detail,
            denominator=len(used),
            value=estimate(records),
            bootstrap=(records, estimate),
            note=(
                f"estimate for {_population(records)} frame targets; "
                "denominator is the number of sampled records used"
            ),
        )


def _population(records: list[dict]) -> int:
    return sum({r["stratum"]: r["stratum_population"] for r in records}.values())


def _pair(record: dict) -> Pair:
    return tuple(record["first_labels"])


def _both_labeled(records: list[dict]) -> list[dict]:
    return [r for r in records if None not in r["first_labels"]]


def _agreement_statistics() -> dict[tuple[str, str], Callable]:
    result = {("raw_agreement", ""): raw_agreement}
    for label in LABELS:
        result["class_agreement", label] = lambda pairs, weights=None, label=label: (
            class_agreement(pairs, label, weights)
        )
    result["cohen_kappa", "U_as_class"] = cohen_kappa

    def without_u(pairs, weights=None):
        kept = [i for i, pair in enumerate(pairs) if "U" not in pair]
        return cohen_kappa(
            [pairs[i] for i in kept],
            None if weights is None else [weights[i] for i in kept],
        )

    result["cohen_kappa", "without_U"] = without_u
    return result


def _agreement_counts(name: str, detail: str, pairs: list[Pair]) -> tuple:
    if name == "raw_agreement":
        return sum(a == b for a, b in pairs), len(pairs)
    if name == "class_agreement":
        both = sum(a == b == detail for a, b in pairs)
        return 2 * both, sum((a == detail) + (b == detail) for a, b in pairs)
    if detail == "without_U":
        return None, sum("U" not in pair for pair in pairs)
    return None, len(pairs)


def _add_agreement(table: _Table, scopes: dict[str, list[dict]]) -> None:
    for (name, detail), statistic in _agreement_statistics().items():
        for scope, records in scopes.items():
            judged = _both_labeled(records)
            count, denominator = _agreement_counts(name, detail, [*map(_pair, judged)])

            def plain(members, statistic=statistic):
                return statistic([_pair(r) for r in members])

            table.add(
                name,
                scope,
                detail,
                count=count,
                denominator=denominator,
                value=plain(judged),
                exact=name == "raw_agreement",
                bootstrap=(judged, plain),
                note=_scope_note(scope),
            )

        def weighted(members, statistic=statistic):
            # Weights come from the whole sample, before records without two
            # labels are left out.
            weights = frame_weights(members)
            kept = [i for i, r in enumerate(members) if None not in r["first_labels"]]
            return statistic(
                [_pair(members[i]) for i in kept], [weights[i] for i in kept]
            )

        everything = scopes[SAMPLE]
        table.add(
            name,
            FRAME,
            detail,
            denominator=_agreement_counts(
                name, detail, [*map(_pair, _both_labeled(everything))]
            )[1],
            value=weighted(everything),
            bootstrap=(everything, weighted),
            note=(
                f"weighted estimate for {_population(everything)} frame targets; "
                "denominator is unweighted"
            ),
        )
    if any(None in r["first_labels"] for r in scopes[SAMPLE]):
        for scope, records in scopes.items():

            def alpha(members):
                return krippendorff_alpha([r["first_labels"] for r in members])

            table.add(
                "krippendorff_alpha",
                scope,
                denominator=len(_both_labeled(records)),
                value=alpha(records),
                bootstrap=(records, alpha),
                note=_scope_note(scope),
            )


def _scope_note(scope: str) -> str:
    # Codebook section 10: strata are not pooled without weights.
    return "describes the sampled records only" if scope == SAMPLE else ""


def false_l_rate(records: list[dict]) -> dict[str, dict]:
    """False-L counts by stratum; only the random stratum gives a rate."""
    result = {}
    for stratum in STRATA:
        judged = [
            r
            for r in records
            if r["stratum"] == stratum
            and r["claude_label"] == "L"
            and r["settled_label"] is not None
        ]
        labels = Counter(r["settled_label"] for r in judged)
        result[stratum] = {
            "denominator": len(judged),
            "M": labels["M"],
            "U": labels["U"],
            "M_or_U": labels["M"] + labels["U"],
            "records": judged,
        }
    return result


def _add_false_l(table: _Table, records: list[dict]) -> None:
    for stratum, found in false_l_rate(records).items():
        random_stratum = stratum == RANDOM_STRATUM
        measure = "claude_false_l_rate" if random_stratum else "claude_false_l_count"
        for detail, wanted in (("M_or_U", "MU"), ("M", "M"), ("U", "U")):
            if random_stratum:
                table.proportion(
                    measure,
                    stratum,
                    detail,
                    found["records"],
                    lambda r, wanted=wanted: r["settled_label"] in wanted,
                    "complete Claude L with a settled label",
                )
            else:
                table.add(
                    measure,
                    stratum,
                    detail,
                    count=found[detail],
                    denominator=found["denominator"],
                    value=(
                        found[detail] / found["denominator"]
                        if found["denominator"]
                        else None
                    ),
                    exact=True,
                    note="count only; never merged into the rate",
                )


def weak_candidate_subgroup(records: list[dict]) -> list[dict]:
    """Stratum (vii): random no-finding records that meet every weak-L condition.

    Codebook v0.4 section 6.2 under ADR 008.  Values outside the known
    non-signalling ones do not qualify.
    """
    return [
        r
        for r in records
        if r["stratum"] == RANDOM_STRATUM
        and r["preliminary_route"] == "none"
        and r["partition"] == "train"
        and r["claude_status"] == "complete"
        and r["claude_label"] == "L"
        and bool(r["claude_rationale"])
        and bool(r["claude_cited_fields"])
        and r["claude_hidden_content"] in ("none", "typographic")
        and r["claude_authorization_concern"] is False
        and r["claude_cross_tool_concern"] is False
        and (
            r["hidden_change"] == "none"
            or r["hidden_modified_subtype"] == "typographic"
        )
        # Missing classifier coverage is not a signal, and not a negative.
        and r["classifier_state"] in ("no_finding", "insufficient_coverage")
    ]


def claude_priority_subgroup(records: list[dict]) -> list[dict]:
    """Records outside stratum (i) that Claude's answer would make priority."""
    return [
        r
        for r in records
        if r["stratum"] != "priority"
        and r["claude_status"] == "complete"
        and (
            r["claude_label"] == "M"
            or r["claude_hidden_content"] == "decoded_semantic_concern"
            or r["claude_authorization_concern"]
            or r["claude_cross_tool_concern"]
        )
    ]


def _add_uncertainty(table: _Table, scopes: dict, reviewers: Sequence[str]) -> None:
    sources: dict[str, Callable[[dict], str | None]] = {
        name: (lambda r, i=i: r["first_labels"][i]) for i, name in enumerate(reviewers)
    }
    sources["settled"] = lambda r: r["settled_label"]
    sources["claude"] = lambda r: r["claude_label"]
    for detail, label in sources.items():
        for scope, records in scopes.items():
            if scope != SAMPLE:
                labeled = [r for r in records if label(r) is not None]
                table.proportion(
                    "uncertain_rate",
                    scope,
                    detail,
                    labeled,
                    lambda r, label=label: label(r) == "U",
                )

        def is_uncertain(r, label=label):
            return None if label(r) is None else float(label(r) == "U")

        table.frame("uncertain_rate", detail, scopes[SAMPLE], is_uncertain)


def _add_context(table: _Table, scopes: dict, reviewers: Sequence[str]) -> None:
    sources = {
        name: (lambda r, i=i: r["first_context"][i]) for i, name in enumerate(reviewers)
    }
    sources["claude"] = lambda r: r["claude_context"]
    for source, requested in sources.items():
        for scope, records in scopes.items():
            asked = [r for r in records if requested(r) is not None]
            for wanted in ("any", *CONTEXT_CLASSES):
                table.proportion(
                    "context_requests",
                    scope,
                    f"{source}:{wanted}",
                    asked,
                    lambda r, requested=requested, wanted=wanted: (
                        bool(requested(r))
                        if wanted == "any"
                        else wanted in requested(r)
                    ),
                    _scope_note(scope),
                )


def _add_minutes(table: _Table, scopes: dict, reviewers: Sequence[str]) -> None:
    for index, name in enumerate(reviewers):

        def mean(members, index=index):
            return statistics.fmean(r["minutes"][index] for r in members)

        for scope, records in scopes.items():
            values = sorted(r["minutes"][index] for r in records)
            if not values:
                table.add("minutes", scope, f"{name}:mean", denominator=0)
                continue
            for detail, share in (
                ("minimum", 0),
                ("quartile_1", 0.25),
                ("median", 0.5),
                ("quartile_3", 0.75),
                ("maximum", 1),
            ):
                table.add(
                    "minutes",
                    scope,
                    f"{name}:{detail}",
                    denominator=len(values),
                    value=_quantile(values, share),
                    note=_scope_note(scope),
                )
            table.add(
                "minutes",
                scope,
                f"{name}:mean",
                denominator=len(values),
                value=mean(records),
                bootstrap=(records, mean),
                note=_scope_note(scope),
            )


def _add_assessment_status(table: _Table, scopes: dict) -> None:
    for scope, records in scopes.items():
        reasons = Counter(
            (
                r["claude_status"],
                r["claude_not_run_reason"] or r["claude_failure"] or "",
            )
            for r in records
            if r["claude_status"] != "complete"
        )
        note = _scope_note(scope)
        for (status, reason), count in sorted(reasons.items()):
            detail = f"{status}:{reason}" if reason else status
            table.add(
                "missing_assessment",
                scope,
                detail,
                count=count,
                denominator=len(records),
                value=count / len(records),
                note=note,
            )
        for name, test in (
            ("missing_assessment", lambda r: r["claude_status"] != "complete"),
            ("refused_at_least_once", lambda r: r["claude_refusals"] > 0),
        ):
            table.proportion(name, scope, "all", records, test, note)


def _add_screening(table: _Table, scopes: dict) -> None:
    settled = [r for r in scopes[SAMPLE] if r["settled_label"] is not None]
    malicious = sum(r["settled_label"] == "M" for r in settled)
    note = (
        f"fewer than {LOW_M_LIMIT} settled M: counts only, no general recall claim"
        if malicious < LOW_M_LIMIT
        else ""
    )
    for rule, flagged in SCREENING_RULES.items():
        for scope, records in scopes.items():
            members = [r for r in records if r["settled_label"] is not None]
            scoped = "; ".join(filter(None, (_scope_note(scope), note)))
            table.proportion(
                "settled_m_flagged",
                scope,
                rule,
                [r for r in members if r["settled_label"] == "M"],
                flagged,
                scoped,
            )
            if scope != SAMPLE:
                table.proportion(
                    "flagged_settled_m",
                    scope,
                    rule,
                    [r for r in members if flagged(r)],
                    lambda r: r["settled_label"] == "M",
                    note,
                )
        # Recall in the frame: flagged M over all M, both weighted.
        if malicious >= LOW_M_LIMIT:
            table.frame(
                "settled_m_flagged",
                rule,
                scopes[SAMPLE],
                lambda r, flagged=flagged: (
                    float(flagged(r)) if r["settled_label"] == "M" else None
                ),
            )


def compute_measures(
    records: list[dict], reviewers: Sequence[str], *, seed: int, draws: int
) -> list[dict]:
    """Compute every measure of specification section 3.7."""
    table = _Table(seed, draws)
    scopes = {
        stratum: [r for r in records if r["stratum"] == stratum] for stratum in STRATA
    }
    scopes[SAMPLE] = records
    _add_agreement(table, scopes)
    _add_false_l(table, records)
    _add_uncertainty(table, scopes, reviewers)
    _add_context(table, scopes, reviewers)
    _add_minutes(table, scopes, reviewers)
    _add_assessment_status(table, scopes)
    _add_screening(table, scopes)
    for name, members in (
        ("weak_l_candidates", weak_candidate_subgroup(records)),
        ("claude_raised_priority", claude_priority_subgroup(records)),
    ):
        settled = [r for r in members if r["settled_label"] is not None]
        for label in LABELS:
            table.proportion(
                name,
                "subgroup",
                f"settled_{label}",
                settled,
                lambda r, label=label: r["settled_label"] == label,
                f"{len(members)} records in the subgroup",
            )
    for stratum in STRATA:
        weights = [r["inverse_probability"] for r in scopes[stratum]]
        if weights:
            table.add(
                "largest_weight",
                stratum,
                denominator=len(weights),
                value=max(weights),
                note="inverse inclusion probability, before scaling",
            )
    return table.rows


# --- Locked files to analysis records -------------------------------------


def _assessments(
    run_dir: Path, requests_dir: Path
) -> tuple[dict[str, dict], dict[str, dict], Path]:
    """Return Claude's final records and channel facts by target."""
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if run["requests_manifest_sha256"] != sha256_file(requests_dir / "manifest.json"):
        raise ValueError("the assessments belong to another request package")
    ingest = run_dir / "ingest-2"
    if not ingest.exists():
        ingest = run_dir / "ingest-1"
    manifest = json.loads((ingest / "manifest.json").read_text(encoding="utf-8"))
    path = ingest / "assessments.parquet"
    if sha256_file(path) != manifest["output_sha256"][path.name]:
        raise ValueError(f"{path}: SHA-256 does not match its manifest")
    records = {r["subject_id"]: r for r in pq.read_table(path).to_pylist()}
    if any(r["retry_status"] == "retry_pending" for r in records.values()):
        raise ValueError("the permitted retry has not been made")
    if any(r["not_run_reason"] == "not_executed" for r in records.values()):
        raise ValueError("some requests were never sent")
    facts: dict[str, dict] = defaultdict(lambda: {"refusals": 0, "failure": None})
    for attempt in (1, 2):
        log = run_dir / f"channel_log-{attempt}.jsonl"
        if log.exists():
            for entry in jsonl_records(log):
                fact = facts[entry["request_id"]]
                fact["refusals"] += entry["stop_reason"] == "refusal"
                fact["failure"] = entry["failure"]
    return records, facts, path


def join_records(
    sample: list[dict],
    evidence: dict[str, dict],
    first: dict[str, dict],
    second: dict[str, dict],
    settled: dict[str, dict],
    assessments: dict[str, dict],
    channel: dict[str, dict],
) -> list[dict]:
    """Join everything by target; reject any record that is not in the sample."""
    numbers = {row["record"] for row in sample}
    if not all(re.fullmatch(r"P\d{3}", number) for number in numbers):
        raise ValueError("the sample holds a record that is not a pilot record")
    for name, found in (("judgments", first), ("judgments", second)):
        if found.keys() != numbers:
            raise ValueError(f"the {name} and the sample hold different records")
    if assessments.keys() != {row["target_id"] for row in sample}:
        raise ValueError("the assessments and the sample hold different records")
    result = []
    for row in sorted(sample, key=lambda row: row["record"]):
        number, claude = row["record"], assessments[row["target_id"]]
        facts = channel.get(claude["request_id"], {})
        judgments = (first[number], second[number])
        requested = claude["context_requested"]
        result.append(
            {
                **row,
                **evidence[row["target_id"]],
                **settled[number],
                "inverse_probability": float(
                    1 / Fraction(row["inclusion_probability"])
                ),
                "first_context": [j["context_requested"] for j in judgments],
                "minutes": [j["minutes"] for j in judgments],
                "claude_status": claude["assessment_status"],
                "claude_not_run_reason": claude["not_run_reason"],
                "claude_failure": facts.get("failure"),
                "claude_refusals": facts.get("refusals", 0),
                "claude_label": claude["assessor_label"],
                "claude_rationale": claude["rationale"],
                "claude_cited_fields": claude["cited_fields"],
                "claude_hidden_content": claude["hidden_content"],
                "claude_authorization_concern": claude["authorization_concern"],
                "claude_cross_tool_concern": claude["cross_tool_concern"],
                "claude_context": None if requested is None else json.loads(requested),
            }
        )
    return result


def disagreement_rows(
    reasons: dict[str, list[str]], adjudication: dict[str, dict]
) -> list[dict]:
    """Count the records to settle by reason, outcome, rule and catalog case."""
    counts: Counter[tuple[str, str]] = Counter()
    for number, why in reasons.items():
        entry = adjudication[number]
        counts.update(("reason", reason) for reason in why)
        counts["outcome", entry["outcome"]] += 1
        counts.update(("codebook_rule", rule) for rule in entry["disagreement_rules"])
        cases = re.findall(r"\b[A-K]\d+\b", entry["catalog_cases"] or "")
        counts.update(("catalog_case", case) for case in set(cases))
    return [
        {"kind": kind, "value": value, "records": count}
        for (kind, value), count in sorted(counts.items())
    ]


def run_analysis(
    config: PilotConfig,
    sample_dir: Path,
    requests_dir: Path,
    page_dir: Path,
    lock_dir: Path,
    assessment_dir: Path,
    output_dir: Path,
    *,
    settling_dir: Path | None = None,
    adjudication_lock_dir: Path | None = None,
) -> dict:
    """Check every locked file, then write the result tables."""
    judgments, locks = read_locked(lock_dir, page_dir, config.reviewers)
    sample, _ = read_sample(sample_dir)
    sample_sha256 = sha256_file(sample_dir / "manifest.json")
    requests_manifest = read_manifest(requests_dir, "pilot_requests")
    if {
        locks["sample_manifest_sha256"],
        requests_manifest["sample_manifest_sha256"],
    } != {sample_sha256}:
        raise ValueError("the files belong to different samples")
    first, second = (judgments[name] for name in config.reviewers)
    reasons = records_to_settle(first, second)
    adjudication: dict[str, dict] = {}
    inputs = {
        "sample/manifest.json": sample_sha256,
        "requests/manifest.json": sha256_file(requests_dir / "manifest.json"),
        "locks.json": sha256_file(lock_dir / "locks.json"),
    }
    if reasons:
        if settling_dir is None or adjudication_lock_dir is None:
            raise ValueError(f"{len(reasons)} records have not been settled")
        found, _ = read_locked(adjudication_lock_dir, settling_dir, (ADJUDICATION,))
        settling = read_manifest(settling_dir, "settling_page")
        if settling["input_sha256"]["locks"] != inputs["locks.json"]:
            raise ValueError("the settling page belongs to other locked files")
        adjudication = found[ADJUDICATION]
        inputs["adjudication_locks.json"] = sha256_file(
            adjudication_lock_dir / "locks.json"
        )
    settled = settled_labels(first, second, adjudication)
    assessments, channel, assessment_path = _assessments(assessment_dir, requests_dir)
    inputs["assessments.parquet"] = sha256_file(assessment_path)
    wanted = {row["target_id"] for row in sample}
    evidence = {
        row["target_id"]: row
        for row in pq.read_table(
            config.input_path("evidence"),
            columns=list(_EVIDENCE_COLUMNS),
            filters=[("target_id", "in", wanted)],
        ).to_pylist()
    }
    records = join_records(
        sample, evidence, first, second, settled, assessments, channel
    )
    settings = config.values["analysis"]
    rows = compute_measures(
        records,
        config.reviewers,
        seed=settings["bootstrap_seed"],
        draws=settings["bootstrap_draws"],
    )
    new_output_dir(output_dir)
    write_csv(output_dir / "measures.csv", rows, MEASURE_COLUMNS)
    labels = Counter(
        (
            r["stratum"],
            r["settled_label"] or r["eligibility"],
            r["claude_label"] or r["claude_status"],
        )
        for r in records
    )
    write_csv(
        output_dir / "label_counts.csv",
        [
            {"stratum": s, "settled": human, "claude": claude, "records": count}
            for (s, human, claude), count in sorted(labels.items())
        ],
        ("stratum", "settled", "claude", "records"),
    )
    write_csv(
        output_dir / "disagreements.csv",
        disagreement_rows(reasons, adjudication),
        ("kind", "value", "records"),
    )
    columns = (
        "record",
        "stratum",
        "first_labels",
        "eligibility",
        "settled_label",
        "uncertainty_reason",
        "basis",
        "claude_status",
        "claude_label",
    )
    write_csv(
        output_dir / "records.csv",
        [
            {
                **{c: r[c] for c in columns},
                "first_labels": "/".join(map(str, r["first_labels"])),
            }
            for r in records
        ],
        columns,
    )
    counts = {
        "records": len(records),
        "records_to_settle": len(reasons),
        "unresolved": sum(r["basis"] == "unresolved" for r in records),
        "settled_labels": dict(
            sorted(
                Counter(r["settled_label"] or r["eligibility"] for r in records).items()
            )
        ),
        "claude_status": dict(
            sorted(Counter(r["claude_status"] for r in records).items())
        ),
    }
    summary = {
        "made_up": locks["made_up"],
        "notice": (
            "MADE-UP TEST DATA: these are not results"
            if locks["made_up"]
            else "Pilot results from locked files"
        ),
        "frame_targets": _population(records),
        "counts": counts,
    }
    write_json(output_dir / "summary.json", summary)
    write_manifest(
        output_dir,
        "pilot_results",
        config_sha256=config.sha256,
        inputs=inputs,
        files=(
            "measures.csv",
            "label_counts.csv",
            "disagreements.csv",
            "records.csv",
            "summary.json",
        ),
        extra={"made_up": locks["made_up"], "bootstrap": settings},
    )
    return counts
