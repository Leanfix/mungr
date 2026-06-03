"""
LOOP 1 — the deterministic funnel.

This is the cheap, broad, reproducible half of the harness. It runs over the
ENTIRE universe on every refresh. It does two things and ONLY two things:

  1. Rank the universe under a chosen strategy (a total order, high to low).
  2. Emit named `quality_flags` from numbers + thresholds — never from an LLM.

Nothing here "reads" a filing or weighs context. If a check can be written as a
formula over the data, it lives here. The moment a check needs to read prose or
judge intent, it belongs in the judgment layer (see harness/judgment.py).

THE LAW:  everything rule-computable is deterministic code; the LLM is only for
          narrative and interpretation — never for scoring or filtering.

Properties this buys you:
  * Reproducible — same data in, same ranking out. No model-version drift here.
  * Cheap       — zero LLM calls across thousands of names.
  * Auditable   — every score traces to a line in this file.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "universe.json"


# --------------------------------------------------------------------------- #
# Archetype router — pick the right valuation frame per business type.
# A real harness would have ~8 frames; we ship 3 to show the pattern.
# The frame decides WHICH multiple is meaningful, so you never value a
# capital-light compounder the same way as a goodwill-heavy rollup.
# --------------------------------------------------------------------------- #
def classify_archetype(c: dict) -> str:
    intangible_load = (c["goodwill"] + c["intangibles"]) / c["total_assets"]
    op_margin = c["op_income"] / c["revenue"]
    growth = c["revenue"] / c["revenue_prior"] - 1.0

    if intangible_load >= 0.40 or c["goodwill"] > c["goodwill_prior"] * 1.4:
        return "acquirer"          # value on real (ex-earnout) EV / organic
    if op_margin >= 0.20 and growth >= 0.08:
        return "compounder"        # value on FCF yield / quality
    return "value"                 # value on earnings yield / asset floor


FRAME_PRIMARY_MULTIPLE = {
    "compounder": "FCF yield",
    "value": "earnings yield",
    "acquirer": "organic EV/EBIT (strip acquired growth)",
}


# --------------------------------------------------------------------------- #
# Quality flags — pure numeric rules. Each is a *symptom detector*.
# It does NOT decide the cause; that is the LLM's job downstream. The flag's
# contract is simply: "a human/LLM MUST look at this before trusting the print."
# --------------------------------------------------------------------------- #
def compute_quality_flags(c: dict) -> list[dict]:
    flags: list[dict] = []

    def add(code, why):
        flags.append({"code": code, "why": why})

    rev_growth = c["revenue"] / c["revenue_prior"] - 1.0
    gw_growth = c["goodwill"] / max(c["goodwill_prior"], 1e-9) - 1.0
    intangible_load = (c["goodwill"] + c["intangibles"]) / c["total_assets"]
    cfo_ni = c["cfo"] / c["net_income"] if c["net_income"] else 0.0
    sbc_rev = c["sbc"] / c["revenue"]

    if gw_growth >= 0.50 and rev_growth >= 0.15:
        add("MA_MASKING",
            f"goodwill +{gw_growth*100:.0f}% YoY with revenue +{rev_growth*100:.0f}% "
            "— reported growth may be acquired, not organic")
    if intangible_load >= 0.40:
        add("GW_HEAVY",
            f"goodwill+intangibles = {intangible_load*100:.0f}% of assets "
            "— tangible book floor is thin")
    if c["deferred_consideration"] >= 5.0:
        add("EARNOUT_DEBT_LIKE",
            f"${c['deferred_consideration']:.0f}M deferred/contingent consideration "
            "— debt-like, add to net debt")
    if c["latest_q_rev_yoy_pct"] < 0:
        add("Q_REV_DECEL",
            f"latest-quarter revenue {c['latest_q_rev_yoy_pct']:.1f}% YoY "
            "— annualise as a bear scenario")
    if cfo_ni < 0.80:
        add("CFO_NI_GAP",
            f"CFO/NI = {cfo_ni:.2f} (<0.80) — earnings not converting to cash")
    if sbc_rev >= 0.15:
        add("SBC_HEAVY",
            f"stock-based comp = {sbc_rev*100:.0f}% of revenue "
            "— 'adjusted' profit overstates owner earnings")

    return flags


# Flags that mean "the headline margin-of-safety is not trustworthy yet."
# When one fires we discount the composite score (mirrors the real failure mode
# where an 84% MoS collapsed to ~5% once these were applied).
MOS_UNVERIFYING = {"MA_MASKING", "EARNOUT_DEBT_LIKE", "CFO_NI_GAP"}


@dataclass
class ScreenRow:
    ticker: str
    name: str
    archetype: str
    primary_multiple: str
    market_cap: float
    fcf_yield_pct: float
    earnings_yield_pct: float
    op_margin_pct: float
    composite_score: float
    composite_score_unadjusted: float
    mos_unverified: bool
    quality_flags: list[dict] = field(default_factory=list)

    @property
    def flag_codes(self) -> list[str]:
        return [f["code"] for f in self.quality_flags]


def score_company(c: dict) -> ScreenRow:
    archetype = classify_archetype(c)
    market_cap = c["price"] * c["shares_out"]
    fcf_yield = c["cfo"] / market_cap
    earnings_yield = c["net_income"] / market_cap
    op_margin = c["op_income"] / c["revenue"]

    # A deliberately simple, interpretable composite. The point is not the exact
    # weighting — it is that it is a transparent formula you can audit and tune.
    base = 100 * (0.5 * fcf_yield + 0.2 * earnings_yield + 0.3 * op_margin)

    flags = compute_quality_flags(c)
    base -= 1.5 * len(flags)  # each unaddressed symptom is a small penalty

    mos_unverified = any(f["code"] in MOS_UNVERIFYING for f in flags)
    adjusted = base * 0.70 if mos_unverified else base

    return ScreenRow(
        ticker=c["ticker"], name=c["name"], archetype=archetype,
        primary_multiple=FRAME_PRIMARY_MULTIPLE[archetype],
        market_cap=round(market_cap, 1),
        fcf_yield_pct=round(fcf_yield * 100, 2),
        earnings_yield_pct=round(earnings_yield * 100, 2),
        op_margin_pct=round(op_margin * 100, 1),
        composite_score=round(adjusted, 2),
        composite_score_unadjusted=round(base, 2),
        mos_unverified=mos_unverified,
        quality_flags=flags,
    )


def run_screener(path: Path = DATA) -> list[ScreenRow]:
    universe = json.loads(path.read_text())["companies"]
    rows = [score_company(c) for c in universe]
    rows.sort(key=lambda r: r.composite_score, reverse=True)
    return rows


if __name__ == "__main__":
    for i, r in enumerate(run_screener(), 1):
        flags = ", ".join(r.flag_codes) or "—"
        print(f"{i:>2}. {r.ticker:<5} {r.composite_score:>6.2f}  "
              f"[{r.archetype:<10}] flags: {flags}")
