#!/usr/bin/env python3
"""
Mungr — end-to-end walkthrough on a tiny synthetic universe.

    python demo.py                 # the happy path: funnel → bridge → invert → gates
    python demo.py --drop-flag MA_MASKING
                                   # simulate the LLM ignoring a flag and watch
                                   # the gate catch it (the 84%→5% failure mode)

Pure standard library. No API key. No network. Reproducible.
"""
from __future__ import annotations
import argparse

from harness.deterministic import run_screener
from harness.bridge import required_flag_codes
from harness.judgment import write_lenses, assemble_valuation
from harness.gates import quality_rubric
from harness.redteam import invert, red_team_gate
from harness.memory import packet_from_dd, NAMESPACES

RULE = "─" * 72


def h(title: str) -> None:
    print(f"\n{RULE}\n{title}\n{RULE}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--drop-flag", help="simulate a dropped flag in the lens output")
    ap.add_argument("--ticker", help="force the DD target (default: top flagged name)")
    args = ap.parse_args()

    # ------------------------------------------------------------------ LOOP 1
    h("LOOP 1 · DETERMINISTIC FUNNEL  (cheap · reproducible · whole universe)")
    rows = run_screener()
    print(f"{'#':>2}  {'TICK':<5} {'SCORE':>6}  {'ARCHETYPE':<11} FLAGS")
    for i, r in enumerate(rows, 1):
        flags = ", ".join(r.flag_codes) or "—"
        star = "  ← top candidate" if i == 1 else ""
        print(f"{i:>2}. {r.ticker:<5} {r.composite_score:>6.2f}  "
              f"{r.archetype:<11} {flags}{star}")
    print(f"\nLLM calls so far: 0  (the funnel never touches a model)")

    # Pick the DD target. Clean names (CMPD) pass cheaply straight to a rating;
    # the *judgment* loop earns its keep where flags fire, so by default we walk
    # the name carrying the MOST unresolved flags — that is where the harness
    # matters most (and where a dropped flag does real damage).
    by_ticker = {r.ticker: r for r in rows}
    if args.ticker:
        top = by_ticker[args.ticker.upper()]
    else:
        top = max(rows, key=lambda r: (len(r.flag_codes), r.composite_score))

    # ------------------------------------------------------------------ SEAM
    h(f"SEAM · FLAG BRIDGE  →  {top.ticker}  (most-flagged candidate)")
    required = required_flag_codes(top)
    print(f"{top.name} carries {len(required)} flag(s) the judgment layer MUST "
          f"resolve: {', '.join(required) or '—'}")
    print("Each is injected into its owning lens prompt as a 🚩 briefing and must "
          "be addressed by name.")

    # ------------------------------------------------------------------ LOOP 2
    h("LOOP 2 · JUDGMENT  (expensive · interpretive · only survivors)")
    lenses = write_lenses(top, drop_flag=args.drop_flag)
    for name, text in lenses.items():
        print(f"  · {name:<10} lens written ({len(text.splitlines())} lines)")
    valuation = assemble_valuation(top, lenses)
    fv = valuation["fair_value"]
    print(f"\n  valuation.json: FV ${fv['value_per_share_usd']}  "
          f"MoS {fv['margin_of_safety_pct']}%  reco {valuation['recommendation']}")

    # ------------------------------------------------------------- INVERT
    h("INVERT · RED-TEAM LENS  (\"invert, always invert\")")
    bear = invert(top, valuation)
    print(f"  {bear.one_liner}")
    print(f"  {bear.kill_fact}")
    rt_ok, rt_msg = red_team_gate(bear)
    print(f"  [{'PASS' if rt_ok else 'FAIL'}] red_team_gate — {rt_msg}")

    # ------------------------------------------------------------------ GATES
    h("VERIFIER GATES  (deterministic · a DD cannot ship broken)")
    result = quality_rubric(top, valuation, lenses)
    print(result.report())
    passed = result.passed and rt_ok
    if not passed:
        print("\n  ✗ GATE FAILED — DD refused. This is the harness catching a "
              "confident-but-incomplete analysis BEFORE it reaches a rating.")
        if args.drop_flag:
            print(f"    (you dropped {args.drop_flag}; remove --drop-flag to pass)")
        return 1
    print("\n  ✓ all gates passed — rating may be published")

    # ------------------------------------------------------------------ LOOP 4
    h("LOOP 4 · LEARNING MEMORY  (reject-inclusive · tri-state coverage)")
    packet = packet_from_dd(top, valuation, decision="watch")
    print(f"  packet: {packet.ticker} · {packet.as_of} · decision={packet.decision}")
    print(f"  flags_present: {', '.join(packet.flags_present) or '—'}")
    print("  coverage (present / absent / UNKNOWN — unknown ≠ absent):")
    for ns in NAMESPACES:
        present = ns in ("accounting", "capital_structure")
        print(f"    {ns:<18} {packet.coverage(ns, present)}")

    h("DONE")
    print("The funnel is identical every run. Only the judgment layer would vary\n"
          "with a real LLM — and the gates keep that variation accountable.\n"
          "Now fork it: bring your own universe, data, strategy, flags and model.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
