"""
INVERT — the red-team bear lens.  "Invert, always invert." — Carl Jacobi, via Munger.

A valuation written by one agent and only schema-checked has a single point of
subjectivity: a plausible-but-wrong bull story that happens to respect every
deterministic flag will sail through. The gates in harness/gates.py catch
*structural* failure; they do not catch *narrative* failure.

So before a DD ships, a separate adversary must try to BREAK it. It does three
things a bull author won't do for themselves:

  1. State the strongest bear case in one sentence.
  2. Name the "kill price" / falsifier — the fact that, if true, ends the thesis.
  3. Check the bear scenario is actually punitive relative to the base case.

This is a structural node, not a vibe: red_team_gate() fails the DD if the bear
case is missing or toothless. In a real harness the bear case is written by the
LLM under an explicitly adversarial prompt; here it is synthesised from the
deterministic flags so the demo runs offline.
"""
from __future__ import annotations
from dataclasses import dataclass

from harness.deterministic import ScreenRow

# What each flag implies for the bear, if a human/LLM had to argue the short side.
_BEAR_IMPLICATION = {
    "MA_MASKING": "organic growth may be ~0 once acquired revenue is stripped",
    "GW_HEAVY": "a single impairment wipes out most of stated book value",
    "EARNOUT_DEBT_LIKE": "real leverage is understated; earnouts come due in cash",
    "Q_REV_DECEL": "the latest quarter annualises into a falling-revenue base case",
    "CFO_NI_GAP": "reported earnings are not turning into cash — quality is suspect",
    "SBC_HEAVY": "‘adjusted’ profit overstates true owner earnings",
}


@dataclass
class BearCase:
    one_liner: str
    kill_fact: str
    bear_value_per_share_usd: float
    base_value_per_share_usd: float

    @property
    def downside_pct(self) -> float:
        if not self.base_value_per_share_usd:
            return 0.0
        return round((self.bear_value_per_share_usd /
                      self.base_value_per_share_usd - 1) * 100, 1)


def invert(row: ScreenRow, valuation: dict) -> BearCase:
    scen = {s["name"]: s["value_per_share_usd"] for s in valuation["scenarios"]}
    implications = [_BEAR_IMPLICATION[c] for c in row.flag_codes
                    if c in _BEAR_IMPLICATION]
    if implications:
        one = "Bear: " + "; and ".join(implications) + "."
        kill = f"Kill fact: if {implications[0]}, the base case is wrong."
    else:
        one = ("Bear: no deterministic flags, so the short case rests on multiple "
               "compression and a soft macro tape.")
        kill = "Kill fact: a single guide-down resets the multiple."
    return BearCase(one_liner=one, kill_fact=kill,
                    bear_value_per_share_usd=scen.get("Bear", 0.0),
                    base_value_per_share_usd=scen.get("Base", 0.0))


def red_team_gate(bear: BearCase, *, min_downside_pct: float = -10.0) -> tuple[bool, str]:
    """The bear case must exist AND be punitive. A 'bear' that is barely below
    base is not a real inversion — it fails."""
    if not bear.one_liner or not bear.kill_fact:
        return False, "no bear case / kill fact stated"
    if bear.downside_pct > min_downside_pct:
        return (False,
                f"bear scenario only {bear.downside_pct}% below base "
                f"(needs ≤ {min_downside_pct}%): inversion is toothless")
    return True, f"bear case is punitive ({bear.downside_pct}% vs base)"
