"""
LOOP 4 — the learning meta-loop (the part that compounds).

Two feedback signals make the harness improve over time. This file models the
second one: a reject-INCLUSIVE evidence ledger.

Most retail/LLM systems only remember winners → survivorship bias. Here every
DD *and every rejection* becomes a point-in-time packet with controlled tags.

The subtle, important bit is TRI-STATE COVERAGE. When you ask "does this name
have red flag X?", the answer is not binary. It is:

    present  — we checked and it is there
    absent   — we checked and it is NOT there
    unknown  — we never checked that namespace

Collapsing `unknown` into `absent` is how you get false-absence bias ("none of
my picks had governance issues!" — because you never looked). Keeping them
separate is the cheap guard against fooling yourself.

The other feedback signal — lessons folding back into the skills/prompts so a
one-off mistake becomes a permanent check — lives in your skill files, not here.
See docs/ARCHITECTURE.md §3.4.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date


# Namespaces you *attempt* to cover in a DD. Coverage is tracked per namespace
# so a missing tag only counts against a name if its namespace was covered.
NAMESPACES = ["accounting", "governance", "capital_structure", "moat", "legal"]


@dataclass
class DDPacket:
    ticker: str
    as_of: str                       # point-in-time — no look-ahead
    decision: str                    # "long" | "watch" | "pass" | "reject"
    flags_present: list[str] = field(default_factory=list)
    covered_namespaces: list[str] = field(default_factory=list)
    observations: list[str] = field(default_factory=list)

    def coverage(self, namespace: str, present: bool | None) -> str:
        if namespace not in self.covered_namespaces:
            return "unknown"
        return "present" if present else "absent"


def packet_from_dd(row, valuation, decision: str) -> DDPacket:
    flag_to_ns = {
        "MA_MASKING": "accounting", "CFO_NI_GAP": "accounting",
        "EARNOUT_DEBT_LIKE": "capital_structure", "GW_HEAVY": "capital_structure",
        "SBC_HEAVY": "governance", "Q_REV_DECEL": "moat",
    }
    covered = sorted({flag_to_ns[c] for c in row.flag_codes if c in flag_to_ns}
                     | {"accounting", "capital_structure"})  # always attempted
    return DDPacket(
        ticker=row.ticker, as_of=date.today().isoformat(), decision=decision,
        flags_present=row.flag_codes, covered_namespaces=covered,
        observations=[f"archetype={row.archetype}",
                      f"composite={row.composite_score}",
                      f"reco={valuation.get('recommendation')}"],
    )


if __name__ == "__main__":
    from harness.deterministic import run_screener
    from harness.judgment import write_lenses, assemble_valuation
    top = run_screener()[0]
    val = assemble_valuation(top, write_lenses(top))
    p = packet_from_dd(top, val, "watch")
    print(p)
    for ns in NAMESPACES:
        present = ns in ("accounting", "capital_structure")
        print(f"  {ns:<18} -> {p.coverage(ns, present)}")
