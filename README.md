# dd-agent-harness

**A determinism-bounded agent harness for equity due diligence.**
A reference skeleton you fork and build out — not a product, not a stock picker.

> The architecture is the contribution. The picks are yours.

---

## The one idea

Most LLM-driven research makes the same mistake: it hands the model *everything*
— filtering thousands of names **and** judging a few deeply — in one undifferentiated
prompt. That is expensive, unreproducible, and quietly wrong in ways you can't audit.

This harness draws a hard line instead:

> **Everything rule-computable is deterministic code. The LLM is admitted only
> where interpretation is irreducible — never for scoring or filtering.**

That single boundary buys you three things a pure-LLM pipeline can't have:

| | |
|---|---|
| **Reproducible** | Same data in → same ranking out. No model-version drift in the filter. |
| **Cheap** | Zero LLM calls across the whole universe; the model touches only the survivors. |
| **Auditable** | Every score traces to a line of code; every judgement is cited or marked `DATA-GAP`. |

## The seam is an object, not a vibe

The two halves meet at a **flag bridge**. Deterministic checks emit named
`quality_flags` from numbers alone (`MA_MASKING`, `EARNOUT_DEBT_LIKE`, …). The
bridge injects each fired flag — *with the triggering numbers* — into the owning
LLM lens, and a **gate then requires the lens to address every flag by name.**
Silently dropping a flag is a hard failure.

This is the antidote to the most common LLM-research failure: confident prose
that ignores an inconvenient number. (It exists because a real DD once shipped an
84% margin-of-safety that collapsed to ~5% once the flags were actually read.)

## Run it (30 seconds, zero dependencies)

```bash
git clone https://github.com/<you>/dd-agent-harness
cd dd-agent-harness
python3 demo.py
```

Pure standard library. No API key. No network. The demo walks a tiny synthetic
universe end-to-end:

```
LOOP 1 · DETERMINISTIC FUNNEL   → rank universe, emit quality_flags   (0 LLM calls)
SEAM   · FLAG BRIDGE            → route flags into owning lenses
LOOP 2 · JUDGMENT               → LLM writes lenses + valuation.json   (stubbed)
         VERIFIER GATES         → schema · rubric · every-flag-addressed
LOOP 4 · LEARNING MEMORY        → reject-inclusive packet, tri-state coverage
```

Watch a gate catch a dropped flag (the failure mode the bridge prevents):

```bash
python3 demo.py --drop-flag MA_MASKING     # → rubric.passed = False, DD refused
```

## The model

The classic research funnel — *select → due-diligence → rate → monitor → re-rate* —
is not a line. It's a **three-loop control system with a learning meta-loop**:

```
 LOOP 1 ─ funnel ........ universe → deterministic screen → ranked candidate
 LOOP 2 ─ judgment ...... capability gate → pre-DD payload → 4-lens DD → gates → rating
 LOOP 3 ─ maintenance ... monitor drift → addendum (re-rate, no full re-DD)
 LOOP 4 ─ learning ...... outcomes + lessons → re-weight selection & harden the skills
```

Full write-up, diagrams and the novelty assessment: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

## What's in here

```
demo.py                 end-to-end runnable walkthrough
harness/deterministic.py LOOP 1 — universe ranking + quality_flags (no LLM)
harness/bridge.py        THE SEAM — render_flag_briefing() + FLAG_LENS_OWNER
harness/judgment.py      LOOP 2 — lens prompts + LLM seam (stub + real hook)
harness/gates.py         schema contract + quality rubric (enforces the bridge)
harness/memory.py        LOOP 4 — reject-inclusive ledger, tri-state coverage
data/universe.json       8 synthetic names, one per flag
docs/ARCHITECTURE.md     the paper
```

## This is a skeleton — now build it out

It is deliberately minimal so the *pattern* is legible. To make it real, bring your own:

- **Universe + data** — replace `data/universe.json` with SEC EDGAR companyfacts, a quotes API, transcripts, 13F, patents…
- **Strategy** — your archetype frames, thresholds and composite in `deterministic.py`.
- **Flags** — your own symptom detectors (keep them numeric).
- **Skills/prompts** — real cited-snippet lenses; wire a model via `HARNESS_LLM=real` in `judgment.py`.
- **The learning loop** — persist packets, join forward returns, fold lessons back into your prompts.

Fork it to your own taste. If you build something interesting on top, I'd love to see it.

## What this is *not*

- Not investment advice. The bundled numbers are synthetic.
- Not a backtested strategy. It's an *architecture* for trustworthy LLM-in-the-loop analysis.
- Not reproducible in the judgment layer — and it says so. You get a reproducible *filter* and an *accountable* (gated, cited) judgement.

## Background

Distilled from a working single-operator research pipeline. The design philosophy,
the three-loop model and a candid "is this even novel?" assessment are in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, sell what you build with it.
