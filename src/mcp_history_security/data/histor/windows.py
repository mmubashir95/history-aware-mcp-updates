"""Select traceable nested windows around a recorded substantive target.

Two version definitions are supported (see docs/decisions/002 and 003):

- ``r1`` (primary): a version is the first observed definition of a
  contiguous segment plus the definition immediately after each R1
  substantive change. Trivial changes in between are merged and recorded as
  features of the transition into the next version.
- ``conservative`` (sensitivity): every observed definition change is a
  version; the target's actual immediate predecessor is always retained.

Both definitions apply identical window-level checks, so they differ only in
what counts as a version.
"""

from __future__ import annotations

R1 = "r1"
CONSERVATIVE = "conservative"
DEFINITIONS = (R1, CONSERVATIVE)

# Event issues that make a transition unusable inside a window, mapped to the
# reason code reported for it.
_ISSUE_CODES = {
    "names_only": "names_only",
    "same_timestamp_ambiguity": "same_timestamp_ambiguity",
    "summary_definition_mismatch": "summary_definition_mismatch",
    "sandbox_changed_same_version": "sandbox_changed_same_version",
}
# Every code a window can fail with, in the fixed reporting order.
REASON_CODES = (
    "no_substantive_target",
    "missing_digest",
    "unknown_state",
    "names_only",
    "chain_break",
    "same_timestamp_ambiguity",
    "summary_definition_mismatch",
    "sandbox_changed_same_version",
    "flapping_in_window",
    "insufficient_history",
)


def _event_codes(event: dict) -> set[str]:
    """Reason codes for one transition, excluding a break before it."""
    codes = {_ISSUE_CODES[i] for i in event["issues"] if i in _ISSUE_CODES}
    if "unresolved_state" in event["issues"]:
        statuses = {event.get("before_status"), event.get("after_status")}
        codes.add("missing_digest" if "missing_digest" in statuses else "unknown_state")
    return codes


def _is_target(event: dict, definition: str) -> bool:
    if not event["recorded_modification"]:
        return False
    if definition == R1:
        return event.get("r1_class") == "substantive"
    # A contradictory summary is still a candidate target: skipping it could
    # silently substitute an older, apparently complete update.
    return (
        event["revision_kind"] not in {"trivial_tool_counter", "unchanged"}
        or "summary_definition_mismatch" in event["issues"]
    )


def _state(event: dict, side: str) -> dict:
    return {
        "toolset_digest": event[f"{side}_digest"],
        "definition_hash": event[f"{side}_hash"],
        "change_id": event["change_id"],
        "side": side,
        "observed_at": event["observed_at"],
    }


def first_appearance_index(events: list[dict]) -> int | None:
    """Index of the event at which the tool is first observed, if it is added.

    This is an event whose before-state is ``absent`` and whose after-state is
    the tool's first ``present`` state. The tool did not exist before it, so
    the event starts the observed history; it is not an unknown state. An
    absence after the tool has once been present (removal and re-addition)
    is not covered and remains ``unknown_state``.
    """
    for index, event in enumerate(events):
        if event.get("before_status") == "present":
            return None
        if event.get("after_status") == "present":
            return index if event.get("before_status") == "absent" else None
    return None


def _walk(
    events: list[dict], target_index: int, definition: str, max_k: int, strict: bool
) -> tuple[list[dict], str, list[tuple[int, set[str]]]]:
    """Walk back from the target collecting versions (newest first).

    In strict mode the walk stops at the first failed check and returns its
    reason. Otherwise it continues past issues while definitions are known,
    recording (versions_so_far, codes) for every failure, so all failed
    checks of longer windows can be reported independently. The walk always
    stops at the tool's first appearance, which starts its observed history
    (``insufficient_history`` for longer windows, not ``unknown_state``).
    """
    target = events[target_index]
    versions = [_state(target, "after")]
    if definition == CONSERVATIVE:
        versions.append(_state(target, "before"))
    else:
        versions[0].update(merged_trivial_count=0, merged_trivial_times=[])
    pending: list[str] = []  # trivial edits merged into the newest open gap
    failures: list[tuple[int, set[str]]] = []
    current_hash = target["before_hash"]
    earliest = target_index
    reason = "insufficient_history"
    appearance = first_appearance_index(events)
    for index in range(target_index - 1, -1, -1):
        if len(versions) >= max_k:
            reason = None
            break
        later, event = events[index + 1], events[index]
        codes = set()
        # The break belongs to the later event: crossing it would claim a
        # connection between toolsets that the source did not establish.
        if "server_chain_break_before" in later["issues"]:
            codes.add("chain_break")
        if index == appearance:
            # The tool's addition: its after-state opens the history. Only a
            # break between it and the next observation is a failed check.
            if event["after_hash"] != current_hash:
                codes.add("chain_break")
            if codes:
                reason = ",".join(sorted(codes))
                failures.append((len(versions), codes))
            break
        codes |= _event_codes(event)
        known = event["after_hash"] is not None and event["before_hash"] is not None
        if known and event["after_hash"] != current_hash:
            codes.add("chain_break")
        if codes:
            if strict or not known:
                reason = ",".join(sorted(codes))
                if not strict:
                    failures.append((len(versions), codes))
                break
            failures.append((len(versions), codes))
        earliest = index
        if definition == CONSERVATIVE:
            if event["revision_kind"] == "substantive_uncertain":
                # The event's after-state may precede trivial edits immediately
                # before the target; retain it before considering the older state.
                if event["after_hash"] != versions[-1]["definition_hash"]:
                    versions.append(_state(event, "after"))
                if event["before_hash"] != versions[-1]["definition_hash"]:
                    versions.append(_state(event, "before"))
        elif event["recorded_modification"]:
            if event.get("r1_class") == "substantive":
                versions[-1]["merged_trivial_count"] = len(pending)
                versions[-1]["merged_trivial_times"] = sorted(pending)
                pending = []
                versions.append(_state(event, "after"))
                versions[-1].update(merged_trivial_count=0, merged_trivial_times=[])
            else:
                pending.append(event["observed_at"])
        current_hash = event["before_hash"]
    if definition == R1 and len(versions) < max_k:
        # The segment's first observed definition is a version (V1 when the
        # segment starts the tool's observed history). Pending trivial edits
        # lie between it and the newest version collected so far.
        versions[-1]["merged_trivial_count"] = len(pending)
        versions[-1]["merged_trivial_times"] = sorted(pending)
        versions.append(_state(events[earliest], "before"))
        versions[-1].update(merged_trivial_count=0, merged_trivial_times=[])
    return versions, reason, failures


def flapping_length(hashes: list[str]) -> int | None:
    """Shortest suffix length containing an A→B→A→B alternation, if any.

    A single A→B→A is a reversion and does not flap. Because longer windows
    contain shorter suffixes, eligibility stays nested.
    """
    for start in range(len(hashes) - 4, -1, -1):
        a, b, c, d = hashes[start : start + 4]
        if a == c and b == d and a != b:
            return len(hashes) - start
    return None


def assess_windows(history: dict, max_k: int, definition: str = R1) -> dict:
    """Evaluate each requested length without bridging unknown transitions."""
    if max_k < 2:
        raise ValueError("max_k must be at least 2")
    if definition not in DEFINITIONS:
        raise ValueError(f"unknown version definition {definition!r}")
    events = history["events"]
    targets = [i for i, event in enumerate(events) if _is_target(event, definition)]
    lengths = range(2, max_k + 1)
    if not targets:
        return {
            "target_change_id": None,
            "windows": {
                str(k): {
                    "eligible": False,
                    "reason": "no_substantive_target",
                    "failed_checks": ["no_substantive_target"],
                    "states": [],
                }
                for k in lengths
            },
        }
    target_index = targets[-1]
    target = events[target_index]
    # A break before this event affects earlier context, not a resolved
    # predecessor/target pair contained within the event itself.
    blocked = _event_codes(target)
    if target["revision_kind"] == "unknown":
        blocked.add("unknown_state")
    if blocked:
        failed = sorted(blocked, key=REASON_CODES.index)
        return {
            "target_change_id": target["change_id"],
            "windows": {
                str(k): {
                    "eligible": False,
                    "reason": ",".join(sorted(blocked)),
                    "failed_checks": failed,
                    "states": [],
                }
                for k in lengths
            },
        }
    versions, stop, _ = _walk(events, target_index, definition, max_k, strict=True)
    chronological = list(reversed(versions))
    flap = flapping_length([s["definition_hash"] for s in chronological])
    eligible_up_to = (
        len(chronological) if flap is None else min(len(chronological), flap - 1)
    )
    longer, _, failures = _walk(events, target_index, definition, max_k, strict=False)
    longer_flap = flapping_length([s["definition_hash"] for s in reversed(longer)])
    windows = {}
    for k in lengths:
        if k <= eligible_up_to:
            windows[str(k)] = {
                "eligible": True,
                "reason": None,
                "failed_checks": [],
                "states": chronological[-k:],
            }
            continue
        failed = set()
        for versions_so_far, codes in failures:
            # A failure seen while fewer than k versions were collected lies
            # inside the k-window's span.
            if versions_so_far < k:
                failed |= codes
        if (flap is not None and k >= flap) or (
            longer_flap is not None and k >= longer_flap
        ):
            failed.add("flapping_in_window")
        if len(longer) < k:
            failed.add("insufficient_history")
        if not failed:
            failed.add(stop or "insufficient_history")
        ordered = sorted(failed, key=REASON_CODES.index)
        windows[str(k)] = {
            "eligible": False,
            "reason": ",".join(ordered),
            "failed_checks": ordered,
            "states": [],
        }
    return {"target_change_id": target["change_id"], "windows": windows}
