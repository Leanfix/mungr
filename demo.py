#!/usr/bin/env python3
"""
Mungr — a full run on a synthetic universe, through every gate.

    python demo.py                 # walk the whole gated pipeline
    python demo.py --drop-flag MA_MASKING
                                   # the model omits a flag; the quality gate fails
                                   # and the later phases stay locked

Pure standard library. No API key. No network. Reproducible. The data comes
through a DataSource (here the bundled local file); swap that for SEC EDGAR, a
quotes vendor, or your own screener and nothing else changes.
"""
from __future__ import annotations
import argparse

from harness.sources import default_source
from harness.deterministic import run_screener
from harness.bridge import required_flag_codes
from harness.judgment import write_lenses, assemble_valuation
from harness.gates import quality_rubric
from harness.redteam import invert, red_team_gate
from harness.deeper import frontier_checklist, open_gaps
from harness.memory import packet_from_dd, NAMESPACES
from harness import pipeline

RULE = "─" * 74


def h(title: str) -> None:
    print(f"\n{RULE}\n{title}\n{RULE}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--drop-flag", help="omit a flag in the lens output")
    ap.add_argument("--ticker", help="force the DD target (default: most-flagged)")
    args = ap.parse_args()

    done: set[str] = set()
    source = default_source()
    print(f"data source: {source.name}  (swap in sources.py to use your own feed)")

    # ---- LOOP 1 -----------------------------------------------------------
    h("LOOP 1 · DETERMINISTIC FUNNEL  (whole universe, no LLM)")
    rows = run_screener(source)
    print(f"{'#':>2}  {'TICK':<5} {'SCORE':>6}  {'ARCHETYPE':<11} FLAGS")
    for i, r in enumerate(rows, 1):
        print(f"{i:>2}. {r.ticker:<5} {r.composite_score:>6.2f}  "
              f"{r.archetype:<11} {', '.join(r.flag_codes) or '—'}")
    done.add("screen")
    by_ticker = {r.ticker: r for r in rows}
    top = (by_ticker[args.ticker.upper()] if args.ticker else
           max(rows, key=lambda r: (len(r.flag_codes), r.composite_score)))
    print(f"\nDD target: {top.ticker} ({top.name}) — {len(top.flag_codes)} flag(s)")

    # ---- THE GATE ---------------------------------------------------------
    h("PIPELINE STATE  (a phase opens only when its inputs are done)")
    print(pipeline.readiness(done).report())
    try:
        pipeline.require("deep_dd", done)
    except pipeline.GateError as e:
        print(f"\nAttempting the deep DD now is refused:\n  {e}")

    # ---- PRE-DD (each step unlocks the next) ------------------------------
    h("PRE-DD  (route → peers → events → key_facts → pre_assessment)")
    for phase in ("route", "peers", "events", "key_facts", "pre_assessment"):
        pipeline.require(phase, done)            # raises if entered early
        done.add(phase)
        print(f"  ✓ {phase:<15} {pipeline.PHASES[phase][1]}")
    print("\n  → pre-DD reached dd_ready; the deep DD gate is now open.")

    # ---- LOOP 2: deep DD --------------------------------------------------
    h("LOOP 2 · DEEP DD  (only survivors; the LLM half)")
    pipeline.require("deep_dd", done)
    required = required_flag_codes(top)
    print(f"  flag briefing: {', '.join(required) or '—'}  "
          f"(each must be answered by name)")
    lenses = write_lenses(top, drop_flag=args.drop_flag)
    valuation = assemble_valuation(top, lenses)
    fv = valuation["fair_value"]
    print(f"  lenses written; valuation FV ${fv['value_per_share_usd']} "
          f"MoS {fv['margin_of_safety_pct']}% reco {valuation['recommendation']}")
    done.add("deep_dd")

    # ---- QUALITY GATE (invert + rubric) -----------------------------------
    h("QUALITY GATE  (invert + schema + rubric — must pass to continue)")
    bear = invert(top, valuation)
    rt_ok, rt_msg = red_team_gate(bear)
    print(f"  invert: {bear.one_liner}")
    print(f"  [{'PASS' if rt_ok else 'FAIL'}] red_team_gate — {rt_msg}")
    rubric = quality_rubric(top, valuation, lenses)
    print(rubric.report())
    if not (rubric.passed and rt_ok):
        print("\n  ✗ quality gate failed. The deeper dive and publish stay locked:")
        print(pipeline.readiness(done).report())
        if args.drop_flag:
            print(f"\n  (you dropped {args.drop_flag}; remove it to pass)")
        return 1
    done.add("quality_gate")
    print("\n  ✓ quality gate passed")

    # ---- DEEPER DIVE (frontier, gated on the rubric) ----------------------
    h("DEEPER DIVE  (frontier evidence — outside the filings)")
    pipeline.require("deeper_dd", done)
    checklist = frontier_checklist(top.ticker)
    for c in checklist:
        print(f"  · {c['item']:<17} {c['question']}")
    print(f"\n  open gaps to close with external sources: {', '.join(open_gaps(checklist))}")
    done.add("deeper_dd")

    # ---- PUBLISH ----------------------------------------------------------
    h("PUBLISH  (gated on the quality gate)")
    pipeline.require("publish", done)
    done.add("publish")
    print(f"  {top.ticker} published to research/watchlist at "
          f"FV ${fv['value_per_share_usd']} ({valuation['recommendation']}).")

    # ---- LOOP 4: memory ---------------------------------------------------
    h("LOOP 4 · LEARNING MEMORY  (records rejects too; tri-state coverage)")
    packet = packet_from_dd(top, valuation, decision="watch")
    print(f"  packet {packet.ticker} · {packet.as_of} · {packet.decision} · "
          f"flags {', '.join(packet.flags_present) or '—'}")
    for ns in NAMESPACES:
        present = ns in ("accounting", "capital_structure")
        print(f"    {ns:<18} {packet.coverage(ns, present)}")

    h("PIPELINE COMPLETE")
    print(pipeline.readiness(done).report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
