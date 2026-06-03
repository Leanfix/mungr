"""
THE SEAM — the flag bridge.

This is the single most important file in the harness, and the one idea most
worth copying. It is the contract between the deterministic layer and the LLM
layer, and it exists because of a real failure: a due diligence once shipped
with an 84% headline margin-of-safety that collapsed to ~5% once the
deterministic flags were actually read. The model wrote confident prose and
quietly ignored an inconvenient number.

The fix is to make the handoff an OBJECT, not a hope:

  * The deterministic layer flags the *symptom* (e.g. "goodwill +60% YoY").
  * Each flag is OWNED by one or more judgment lenses (FLAG_LENS_OWNER).
  * render_flag_briefing() injects every fired flag — WITH the triggering
    numbers — at the top of the owning lens's prompt.
  * The gate (harness/gates.py) then REQUIRES the lens to address every flag by
    name. Silently dropping a flag is defined as THE failure mode and fails the
    gate.

Neither side may overrule the other in silence. The deterministic side cannot
value a business; the LLM side cannot be trusted to notice every red flag
unprompted. The bridge forces each to do only what it is good at.
"""
from __future__ import annotations
from harness.deterministic import ScreenRow

# Which lens is responsible for resolving each flag. A flag with no owner is a
# bug — it would never be forced onto any prompt.
FLAG_LENS_OWNER = {
    "MA_MASKING": "valuation",       # strip acquired revenue from multiples
    "GW_HEAVY": "valuation",         # do not lean on stated book
    "EARNOUT_DEBT_LIKE": "valuation",  # add to net debt
    "Q_REV_DECEL": "risk",           # annualise as bear case
    "CFO_NI_GAP": "thesis",          # earnings quality / is the story real
    "SBC_HEAVY": "thesis",           # owner earnings vs adjusted
}

LENSES = ["thesis", "risk", "valuation"]


def flags_for_lens(row: ScreenRow, lens: str) -> list[dict]:
    return [f for f in row.quality_flags if FLAG_LENS_OWNER.get(f["code"]) == lens]


def render_flag_briefing(row: ScreenRow, lens: str) -> str:
    """The 🚩 block that gets prepended to a lens prompt."""
    owned = flags_for_lens(row, lens)
    if not owned:
        return ("🚩 DETERMINISTIC FLAG BRIEFING\n"
                "No flags routed to this lens. Proceed, but note any new "
                "qualitative risk you find.\n")
    lines = ["🚩 DETERMINISTIC FLAG BRIEFING",
             f"The deterministic screener fired {len(owned)} flag(s) routed to "
             f"the '{lens}' lens. You MUST address EACH one by name in your "
             "output, with a fair-value impact or an explicit DATA-GAP. "
             "Silently dropping a flag is a hard failure.\n"]
    for f in owned:
        lines.append(f"  • {f['code']}: {f['why']}")
    return "\n".join(lines) + "\n"


def required_flag_codes(row: ScreenRow) -> list[str]:
    """Every flag the judgment layer must account for, across all lenses."""
    return [f["code"] for f in row.quality_flags
            if f["code"] in FLAG_LENS_OWNER]
