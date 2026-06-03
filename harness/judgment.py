"""
LOOP 2 — the judgment layer (where an LLM earns its place).

This half is the EXPENSIVE, NON-reproducible, interpretive one. It runs only on
the handful of names that survive the funnel. It reads context, weighs it, and
writes narrative + a structured valuation.

Reproducibility note: be honest — this layer is NOT bit-reproducible across
model versions. You do not get determinism here; you get ACCOUNTABILITY: every
claim is cited or marked DATA-GAP, every flag is addressed by name, and the
output is gated (harness/gates.py) before it can ship.

The LLM is abstracted behind `llm(prompt)`. The default is a deterministic STUB
so the whole demo runs with zero dependencies and no API key. To wire a real
model, set HARNESS_LLM=real and implement `_real_llm` (one HTTP call).
"""
from __future__ import annotations
import os
import re

from harness.deterministic import ScreenRow
from harness.bridge import render_flag_briefing, LENSES, flags_for_lens


# --------------------------------------------------------------------------- #
# Prompt construction — deterministic context + the flag briefing + the ask.
# In a real harness the "filing context" would be cited primary-source snippets.
# --------------------------------------------------------------------------- #
def build_lens_prompt(row: ScreenRow, lens: str) -> str:
    ctx = (f"COMPANY: {row.name} ({row.ticker})\n"
           f"Archetype: {row.archetype}  |  primary multiple: {row.primary_multiple}\n"
           f"Market cap: ${row.market_cap:.0f}M  |  FCF yield {row.fcf_yield_pct}%  "
           f"|  op margin {row.op_margin_pct}%\n")
    briefing = render_flag_briefing(row, lens)
    ask = {
        "thesis": "Write the dominant thesis + the single thing that would kill it.",
        "risk": "Write the key risks and the 12-month event path.",
        "valuation": "Triangulate fair value (bear/base/bull) and an entry price.",
    }[lens]
    return f"{briefing}\n{ctx}\nTASK ({lens}): {ask}\n"


# --------------------------------------------------------------------------- #
# The LLM seam.
# --------------------------------------------------------------------------- #
def llm(prompt: str, *, drop_flag: str | None = None) -> str:
    if os.environ.get("HARNESS_LLM") == "real":
        return _real_llm(prompt)
    return _stub_llm(prompt, drop_flag=drop_flag)


def _stub_llm(prompt: str, *, drop_flag: str | None = None) -> str:
    """A deterministic stand-in. It models the CORRECT behaviour: it addresses
    every flag in the briefing by name. Pass drop_flag=CODE to simulate the
    failure mode (a dropped flag) and watch the gate catch it."""
    flag_codes = re.findall(r"•\s+([A-Z_]+):", prompt)
    out = ["[stub lens output]"]
    for code in flag_codes:
        if code == drop_flag:
            continue  # simulate the LLM silently ignoring a flag
        out.append(f"Addressing {code}: acknowledged; applied a fair-value "
                   f"haircut and noted the driver. (stubbed reasoning)")
    out.append("Conclusion: thesis is plausible; see valuation for the bridge.")
    return "\n".join(out)


def _real_llm(prompt: str) -> str:  # pragma: no cover - wiring left to the forker
    """Plug your provider here. Example shape (pseudo):

        import urllib.request, json
        body = json.dumps({"model": "...", "messages": [
            {"role": "system", "content": "You are a buy-side analyst. "
             "Address every flag in the briefing by name or fail."},
            {"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(URL, body, HEADERS)
        return json.load(urllib.request.urlopen(req))["choices"][0]["message"]["content"]
    """
    raise NotImplementedError(
        "Set HARNESS_LLM=real only after implementing _real_llm().")


# --------------------------------------------------------------------------- #
# Write the lenses + assemble a structured valuation.json (the gated artifact).
# --------------------------------------------------------------------------- #
def write_lenses(row: ScreenRow, *, drop_flag: str | None = None) -> dict[str, str]:
    return {lens: llm(build_lens_prompt(row, lens), drop_flag=drop_flag)
            for lens in LENSES}


def assemble_valuation(row: ScreenRow, lenses: dict[str, str]) -> dict:
    """In a real harness the agent writes this; here we synthesise a schema-valid
    object so the gates have something concrete to check. Numbers are illustrative."""
    fv = round(row.market_cap / row.market_cap * 100 *
               (1 + row.fcf_yield_pct / 100), 2)  # toy fair value per "share"
    addressed = []
    for lens_text in lenses.values():
        addressed += re.findall(r"Addressing ([A-Z_]+):", lens_text)
    rationale = (f"{row.name} screens as a {row.archetype}; primary lens is "
                 f"{row.primary_multiple}. " +
                 " ".join(f"{c} handled." for c in dict.fromkeys(addressed)))
    return {
        "ticker": row.ticker,
        "methods": [
            {"name": "FCF yield", "weight_pct": 50,
             "value_per_share_usd": fv, "rationale": "primary frame"},
            {"name": "earnings yield", "weight_pct": 30,
             "value_per_share_usd": round(fv * 0.92, 2), "rationale": "cross-check"},
            {"name": "asset floor", "weight_pct": 20,
             "value_per_share_usd": round(fv * 0.75, 2), "rationale": "downside"},
        ],
        "scenarios": [
            {"name": "Bear", "value_per_share_usd": round(fv * 0.7, 2)},
            {"name": "Base", "value_per_share_usd": fv},
            {"name": "Bull", "value_per_share_usd": round(fv * 1.35, 2)},
        ],
        "fair_value": {"value_per_share_usd": fv, "margin_of_safety_pct": 18.0},
        "recommendation": "Watch",
        "flags_addressed": list(dict.fromkeys(addressed)),
        "rationale_long": rationale,
        "caveats": ["Synthetic demo numbers — not investment advice."],
    }
