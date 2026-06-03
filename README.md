<h1 align="center">Mungr</h1>
<p align="center"><b>A determinism-bounded agent harness for value-investing due diligence.</b><br>
A runnable reference skeleton you fork and build out — not a product, not a stock picker.</p>

<p align="center"><i>“It is remarkable how much long-term advantage people like us have gotten by trying<br>
to be consistently not stupid, instead of trying to be very intelligent.”</i> — the patron saint</p>

---

> **The architecture is the contribution. The picks are yours.**

Mungr borrows its temperament from Charlie Munger and its engineering from the
boring half of computer science. Four of Munger's ideas map cleanly onto the
machine:

| Munger | Mungr |
|---|---|
| *Circle of competence* | a **capability gate** — refuse names the harness can't competently judge |
| *Latticework of mental models* | a **multi-lens** due diligence, each lens a model |
| *Invert, always invert* | a **red-team lens** that must break the bull case before it ships |
| *“Tell me where I’m going to die so I never go there”* | a **lessons loop** that turns every past mistake into a permanent check |

## The one idea

Most LLM-driven research makes the same mistake: it hands the model *everything*
— filtering thousands of names **and** judging a few deeply — in one prompt.
That is expensive, unreproducible, and quietly wrong in ways you can't audit.

Mungr draws a hard line:

> **Everything rule-computable is deterministic code. The LLM is admitted only
> where interpretation is irreducible — never for scoring or filtering.**

| | |
|---|---|
| **Reproducible** | Same data in → same ranking out. No model-version drift in the filter. |
| **Cheap** | Zero LLM calls across the universe; the model touches only the survivors. |
| **Auditable** | Every score traces to a line of code; every judgement is cited or `DATA-GAP`. |

## The seam is an object, not a vibe

The two halves meet at a **flag bridge**. Deterministic checks emit named
`quality_flags` from numbers alone (`MA_MASKING`, `EARNOUT_DEBT_LIKE`, …). The
bridge injects each fired flag — *with the triggering numbers* — into the owning
LLM lens, and a gate then **requires the model to address every flag by name.**
Silently dropping a flag is a hard failure. (It exists because a real DD once
shipped an 84% margin-of-safety that collapsed to ~5% once the flags were read.)

## Run it (30 seconds, zero dependencies)

```bash
git clone https://github.com/<you>/mungr
cd mungr
python3 demo.py
```

Pure standard library. No API key. No network. The demo walks a tiny synthetic
universe end-to-end:

```
LOOP 1 · DETERMINISTIC FUNNEL   → rank universe, emit quality_flags   (0 LLM calls)
SEAM   · FLAG BRIDGE            → route flags into owning lenses
LOOP 2 · JUDGMENT               → LLM writes lenses + valuation.json   (stubbed)
         INVERT (red-team)      → break the bull case before it ships
         VERIFIER GATES         → schema · rubric · every-flag-addressed
LOOP 4 · LEARNING MEMORY        → reject-inclusive packet, tri-state coverage
```

Watch a gate catch a dropped flag (the failure mode the bridge prevents):

```bash
python3 demo.py --drop-flag MA_MASKING     # → rubric.passed = False, DD refused
```

## The model — three loops, not one line

The classic research funnel — *select → due-diligence → rate → monitor → re-rate* —
is not a line. It's a **three-loop control system with a learning meta-loop**:

```
 LOOP 1 ─ funnel ........ universe → deterministic screen → ranked candidate
 LOOP 2 ─ judgment ...... circle-of-competence gate → payload → latticework DD → invert → gates → rating
 LOOP 3 ─ maintenance ... monitor drift → addendum (re-rate, no full re-DD)
 LOOP 4 ─ learning ...... outcomes + lessons → re-weight selection & harden the skills
```

Full write-up, diagrams and the novelty assessment: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

## Skills — the terminal-driven judgment layer

Mungr ships **agent skills** under [`.claude/skills/`](.claude/skills/): one
lightweight, repo-grounded command per judgment step, callable with just a
ticker. They mirror the architecture's loops and each carries a self-hardening
**`## Lessons`** section — the loop that turns a one-off mistake into a standing
check.

| Skill | Loop | What it does |
|---|---|---|
| [`/mungr-screen`](.claude/skills/mungr-screen/SKILL.md) | 1 | run the deterministic funnel; surface the top flagged candidates |
| [`/mungr-circle`](.claude/skills/mungr-circle/SKILL.md) | 2 (gate) | *circle of competence* — can we judge this name, or abstain? |
| [`/mungr-dd`](.claude/skills/mungr-dd/SKILL.md) | 2 | the latticework DD — bridge → lenses → valuation → gates |
| [`/mungr-invert`](.claude/skills/mungr-invert/SKILL.md) | 2 (gate) | *invert, always invert* — the red-team bear lens |
| [`/mungr-lesson`](.claude/skills/mungr-lesson/SKILL.md) | 4 | capture a lesson and fold it into the owning skill |

**Cross-agent:** Claude Code loads these as `/slash` commands automatically. Any
other agent (Codex, Gemini, …) just *reads* the `SKILL.md` — it's plain prose +
`python3 …` calls, nothing Claude-specific. See [.claude/skills/README.md](.claude/skills/README.md).

## What's in here

```
demo.py                  end-to-end runnable walkthrough
harness/deterministic.py LOOP 1 — universe ranking + quality_flags (no LLM)
harness/bridge.py        THE SEAM — render_flag_briefing() + FLAG_LENS_OWNER
harness/judgment.py      LOOP 2 — lens prompts + LLM seam (stub + real hook)
harness/redteam.py       INVERT — the adversarial bear lens + its gate
harness/gates.py         schema contract + quality rubric (enforces the bridge)
harness/memory.py        LOOP 4 — reject-inclusive ledger, tri-state coverage
.claude/skills/          the judgment skills (self-hardening)
data/universe.json       8 synthetic names, one per flag
docs/ARCHITECTURE.md     the write-up + novelty assessment
docs/POST.md             Show HN / subreddit drafts + the long-form essay
```

## This is a skeleton — now build it out

It is deliberately minimal so the *pattern* is legible. To make it real, bring your own:

- **Universe + data** — replace `data/universe.json` with SEC EDGAR companyfacts, a quotes API, transcripts, 13F…
- **Strategy** — your archetype frames, thresholds and composite in `deterministic.py`.
- **Flags** — your own numeric symptom detectors.
- **Skills/prompts** — real cited-snippet lenses; wire a model via `HARNESS_LLM=real` in `judgment.py`.
- **The learning loop** — persist packets, join forward returns, fold lessons back into the skills.

Fork it to your own taste. If you build something interesting on top, I'd love to see it.

## What this is *not*

- Not investment advice. The bundled numbers are synthetic.
- Not a backtested strategy. It's an *architecture* for trustworthy LLM-in-the-loop analysis.
- Not reproducible in the judgment layer — and it says so. You get a reproducible *filter* and an *accountable* (gated, cited) judgement.

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, sell what you build with it.
