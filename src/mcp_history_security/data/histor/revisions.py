"""Conservative mechanical classification of individual tool definitions."""

from __future__ import annotations

import json
import re
import unicodedata

from .sources import definition_hash

_TOOL_COUNTER = re.compile(r"\b\d+(?=\s+tools\b)", re.IGNORECASE)
_STANDALONE_COUNTER = re.compile(
    r"\s*(?:offers|provides|contains)\s+\d+\s+tools\.?\s*", re.IGNORECASE
)


def hidden_characters(value: str) -> bool:
    """Identify format, private-use, surrogate and selected spacing characters."""
    return any(
        unicodedata.category(char) in {"Cf", "Co", "Cs"} or char in {"\u00a0", "\u3000"}
        for char in value
    )


def revision_kind(
    before: dict, after: dict, *, same_content: bool | None = None
) -> str:
    """Return unchanged, trivial_tool_counter, or substantive_uncertain.

    Only a standalone statement such as "Offers 12 tools." is recognized;
    all other fields and all nonnumeric description text must be identical.
    All unrecognized changes remain substantive, including whitespace changes.
    """
    if same_content is None:
        same_content = definition_hash(before) == definition_hash(after)
    if same_content:
        return "unchanged"
    old_description = before.get("description")
    new_description = after.get("description")
    if not isinstance(old_description, str) or not isinstance(new_description, str):
        return "substantive_uncertain"
    if hidden_characters(old_description) or hidden_characters(new_description):
        return "substantive_uncertain"
    # A number in a longer description may be a security limit; only the
    # narrowly specified standalone counter can be collapsed as trivial.
    if not _STANDALONE_COUNTER.fullmatch(
        old_description
    ) or not _STANDALONE_COUNTER.fullmatch(new_description):
        return "substantive_uncertain"
    if definition_hash(
        {k: v for k, v in before.items() if k != "description"}
    ) != definition_hash({k: v for k, v in after.items() if k != "description"}):
        return "substantive_uncertain"
    normalized_old = _TOOL_COUNTER.sub("<tool-count>", old_description)
    normalized_new = _TOOL_COUNTER.sub("<tool-count>", new_description)
    if normalized_old == normalized_new and normalized_old != old_description:
        return "trivial_tool_counter"
    return "substantive_uncertain"


# R1 trivial rule, taken verbatim from the frozen stage-2 audit script
# established revision-substance rule so that "trivial" means the same thing
# throughout the preparation workflow.
_TRIVIAL_05 = re.compile(r"^[\s\d.,:;%$€+\-–/()#x×T Z]*$")
_TRIVIAL_SCHEMA_PATH = re.compile(r'\.("description"|"examples?"|"default")$')


def trivial_05(fields: dict) -> bool:
    """Apply stage-2 audit 05's rule to one modification's summary fields.

    A description word diff whose changed tokens are only whitespace, digits
    or date/number punctuation is trivial. A schema path change is trivial
    only for description/example/default values with such tokens. Anything
    else, and any other schema path, is substantive. A modification with no
    recorded field changes is trivial under 05 (it names no moved member).
    """
    description = fields.get("description")
    if description is not None:
        if isinstance(description, list):
            changed = "".join(
                token
                for item in description
                if isinstance(item, list | tuple) and len(item) == 2
                for op, token in [item]
                if op in "+-" and isinstance(token, str)
            )
        else:
            changed = str(description)
        if not _TRIVIAL_05.match(changed):
            return False
    for field in ("inputSchema", "outputSchema"):
        for change in fields.get(field) or []:
            if not isinstance(change, dict):
                return False
            values = str(change.get("old", "")) + str(change.get("new", ""))
            if not (
                _TRIVIAL_SCHEMA_PATH.search(str(change.get("path", "")))
                and _TRIVIAL_05.match(re.sub(r'["\\]', "", values))
            ):
                return False
    return True


# R1 monetary amendment (owner decisions 2026-11-27; tightened after the
# independent review, REV-025): a changed number is a price, and therefore
# substantive, when a currency marker is attached to it ("$0.10", "0.10 USDC")
# or a pricing word occurs in the same clause within a short span ("Costs 6
# points"). Dates and clock times are never prices. A pricing word in another
# clause ("810+ tools by keyword, category, pricing") does not qualify.
_CURRENCY_ALTERNATIVES = (
    r"[$€£¥₹₩₿]|\b(?:USD|EUR|GBP|JPY|CNY|INR|USDC|USDT|DAI|BTC|ETH|SOL|sats?)\b"
)
_CURRENCY = re.compile(_CURRENCY_ALTERNATIVES, re.IGNORECASE)
# Only whitespace may separate an attached currency marker from the number.
_CURRENCY_BEFORE = re.compile(rf"(?:{_CURRENCY_ALTERNATIVES})\s*$", re.IGNORECASE)
_CURRENCY_AFTER = re.compile(rf"^\s*(?:{_CURRENCY_ALTERNATIVES})", re.IGNORECASE)
_PRICING_WORDS = re.compile(
    r"\b(?:price[sd]?|pricing|costs?|fees?|charge[sd]?|credits?|"
    r"per\s+(?:call|request))\b",
    re.IGNORECASE,
)
_DIGIT = re.compile(r"\d")
# ISO-like dates (2026-11-03) and clock times (14:23, 09:00:00) in a token.
_DATE_OR_TIME = re.compile(r"\d{4}-\d{1,2}-\d{1,2}|\b\d{1,2}:\d{2}\b")
# Clause boundaries: sentence or clause punctuation followed by whitespace or
# the end of the text (so "0.10" and "1,000" are not split), and line breaks.
# A colon is not a boundary: it introduces a label's value ("Fee: 3").
_CLAUSE_BOUNDARY = re.compile(r"[.,;!?](?=\s|$)|\n")
# Characters of same-clause description text inspected on each side of a
# changed number for a pricing word.
MONETARY_CONTEXT_CHARS = 40
MONETARY_BASES = ("currency", "pricing_word")


def _side_texts(tokens: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """Old text (kept + removed tokens) and new text (kept + added tokens)."""
    old = [(op, text) for op, text in tokens if op in ("=", "-")]
    new = [(op, text) for op, text in tokens if op in ("=", "+")]
    return [old, new]


def monetary_basis(fields: dict) -> str | None:
    """Why a changed description number is monetary, or None (R1 amendment).

    Each changed word-diff token with a digit is read in its own side's text:
    removed tokens in the old description, added tokens in the new one.
    Dates and clock times are skipped. The token is ``"currency"`` when a
    currency symbol or code is inside it or attached to it (only whitespace
    between). Otherwise it is ``"pricing_word"`` when a pricing word (price,
    cost, fee, charge, credit(s), per call, per request) lies in the same
    clause within ``MONETARY_CONTEXT_CHARS`` characters. ``"currency"`` takes
    precedence when several tokens qualify.
    """
    description = fields.get("description")
    if not isinstance(description, list):
        return None
    tokens = [
        (item[0], item[1])
        for item in description
        if isinstance(item, list | tuple)
        and len(item) == 2
        and isinstance(item[0], str)
        and isinstance(item[1], str)
    ]
    basis = None
    for side in _side_texts(tokens):
        text = "".join(token for _, token in side)
        position = 0
        for op, token in side:
            start, end = position, position + len(token)
            position = end
            if op == "=" or not _DIGIT.search(token) or _DATE_OR_TIME.search(token):
                continue
            if (
                _CURRENCY.search(token)
                or _CURRENCY_BEFORE.search(text[max(0, start - 8) : start])
                or _CURRENCY_AFTER.search(text[end : end + 8])
            ):
                return "currency"
            before = text[max(0, start - MONETARY_CONTEXT_CHARS) : start]
            after = text[end : end + MONETARY_CONTEXT_CHARS]
            boundaries = list(_CLAUSE_BOUNDARY.finditer(before))
            if boundaries:
                before = before[boundaries[-1].end() :]
            boundary = _CLAUSE_BOUNDARY.search(after)
            if boundary:
                after = after[: boundary.start()]
            if _PRICING_WORDS.search(f"{before}{token}{after}"):
                basis = "pricing_word"
    return basis


def monetary_number_edit(fields: dict) -> bool:
    """True when a changed description number is monetary (R1 amendment)."""
    return monetary_basis(fields) is not None


def r1_trivial_fields(fields: dict) -> bool:
    """R1 verdict from summary fields alone: the 05 rule minus monetary edits."""
    return trivial_05(fields) and not monetary_number_edit(fields)


def definition_has_hidden_characters(tool: dict) -> bool:
    """Detect hidden characters anywhere in a definition's string content."""
    return hidden_characters(json.dumps(tool, ensure_ascii=False))


def r1_trivial(fields: dict, before: dict | None, after: dict | None) -> bool:
    """Classify a recorded modification under R1.

    The 05 rule decides, except that monetary number edits (R1 amendment) and
    any change touching a definition with hidden characters are always
    substantive: prices change what an agent pays, and hidden characters can
    hide instructions that the token rule cannot see.
    """
    if (
        before is not None
        and after is not None
        and (
            definition_has_hidden_characters(before)
            or definition_has_hidden_characters(after)
        )
    ):
        return False
    return r1_trivial_fields(fields)
