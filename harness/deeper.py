"""
The deeper dive — the frontier phase, after the deep DD passes its gate.

The deep DD values the business from its filings. The deeper dive goes outside
them: the questions a real analyst chases once the desk work is done and the
position is worth the effort. None of this comes from a 10-K; all of it is
cite-or-DATA-GAP against external sources.

It is gated on a passed quality rubric for a reason: there is no point chasing
channel checks on a name whose desk valuation hasn't survived its own bear case.
"""
from __future__ import annotations

# The frontier checklist. Each item is an external question the filings cannot
# answer; a forker wires real sources behind each (dockets, expert calls, trade
# data, ownership filings). Here they return DATA-GAP so the structure is visible.
FRONTIER_ITEMS = [
    ("replacement_value", "What would it cost to rebuild this asset base today?"),
    ("owner_base_rates",  "How have comparable owners/operators actually fared?"),
    ("insider_decode",    "What do recent insider transactions imply, net of plans?"),
    ("regulatory_docket", "Any open regulatory/legal docket that filings underweight?"),
    ("channel_check",     "What do customers/suppliers/competitors say?"),
    ("related_party",     "Any related-party arrangement that re-rates the quality?"),
]


def frontier_checklist(ticker: str) -> list[dict]:
    """Return the deeper-dive checklist for a ticker. Each item is unresolved
    until a real external source is wired in (cite-or-DATA-GAP)."""
    return [
        {"item": key, "question": q, "finding": "DATA-GAP — wire an external source"}
        for key, q in FRONTIER_ITEMS
    ]


def open_gaps(checklist: list[dict]) -> list[str]:
    return [c["item"] for c in checklist if c["finding"].startswith("DATA-GAP")]
