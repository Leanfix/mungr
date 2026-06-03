<h1 align="center">Mungr</h1>
<p align="center"><b>A determinism-bounded agent harness for value-investing due diligence.</b><br>
A runnable reference skeleton you fork and wire up to your own data. Not a product, not a stock picker.</p>

---

Most LLM research tools do one thing wrong: they give the model the whole job at
once — screen thousands of names and judge a few in depth, in a single prompt.
That is costly, it is not reproducible, and when the answer is wrong you cannot
point to the step that failed.

Mungr splits the work along one line:

> **Anything that can be decided by a rule is computed in code. The model is used
> only where judgement is unavoidable. It never scores or filters.**

The result:

| | |
|---|---|
| **Reproducible** | The same data produces the same ranking. Model drift is confined to the judgement step. |
| **Cheap** | No LLM calls across the universe. The model only sees the names that survive the screen. |
| **Auditable** | Every score is a line of code. Every judgement cites a source or is marked `DATA-GAP`. |

## How the two halves meet

Deterministic checks produce named flags from the numbers (`MA_MASKING`,
`EARNOUT_DEBT_LIKE`, `GW_HEAVY`, …). Each flag is routed to the lens that owns it
and injected into that lens's prompt with the figures that triggered it. A gate
then refuses the DD unless every flag is answered by name. A flag that fires but
goes unaddressed fails the run.

This is the part that earns its keep. One early DD here reported an 84% margin of
safety that was really about 5% once an earnout (economically debt), acquired
revenue, and a thin goodwill-backed book were accounted for. The model had not
lied; it had written around three numbers. The bridge stops that.

## The pipeline is gated

A due diligence is a sequence of phases, and each one opens only when the earlier
ones are done. You cannot start the deep DD until the pre-DD work reaches
`dd_ready`. You cannot publish or go deeper until the quality gate passes. A phase
entered out of order is refused.

```
screen → route → peers → events → key_facts → pre_assessment   (pre-DD)
      → deep_dd → quality_gate → deeper_dd → publish            (DD + frontier)
                  ⟂ hard gate                ⟂ hard gate
```

`harness/pipeline.py` holds this dependency graph; `python3 -m harness.pipeline`
prints the state.

## Run it

```bash
git clone https://github.com/<you>/mungr
cd mungr
python3 demo.py
```

Standard library only. No API key, no network. The demo runs eight synthetic
companies through every phase and gate, and prints what is done, open, and locked
at each step.

```bash
python3 demo.py --drop-flag MA_MASKING   # model omits a flag → quality gate fails
                                         # → deeper dive and publish stay locked
```

## Bring your own data

The screener and lenses read from a `DataSource`, not a fixed file. That is the
point of a skeleton: you connect your own feeds — SEC EDGAR, a quotes vendor, a
transcript service, an existing factor library — behind one small interface, and
the rest of the harness is unchanged. `harness/sources.py` ships a local-file
source plus stub adapters for SEC companyfacts and a screener API, with the field
shapes and where credentials go. A `MergedSource` shows how to take the universe
from one feed and fundamentals from another.

## The model — three loops and a learning loop

The usual research diagram is a straight line. The working version is a control
system:

```
 LOOP 1  funnel ........ universe → deterministic screen → ranked candidate
 LOOP 2  judgment ...... circle gate → pre-DD → deep DD → invert → quality gate → deeper dive → rating
 LOOP 3  maintenance ... monitor drift → addendum (re-rate, no full re-DD)
 LOOP 4  learning ...... outcomes and lessons re-weight the screen and harden the skills
```

The write-up, diagrams and a candid prior-art assessment are in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Why "Mungr"

The temperament is Charlie Munger's, and four of his ideas are load-bearing:

| Munger | Mungr |
|---|---|
| Circle of competence | a capability gate that refuses names the harness can't judge well |
| Latticework of mental models | a multi-lens DD, each lens a model on the same facts |
| Invert, always invert | a red-team lens that must break the bull case before it ships |
| "Tell me where I'm going to die, so I never go there" | a lessons loop that turns each past mistake into a standing check |

## Skills

Mungr ships agent skills under [`.claude/skills/`](.claude/skills/): one
repo-grounded command per step, callable with a ticker. Each carries a
`## Lessons` section that the next run applies, so a one-off mistake becomes a
permanent check.

| Skill | Step |
|---|---|
| [`/mungr-screen`](.claude/skills/mungr-screen/SKILL.md) | run the deterministic funnel |
| [`/mungr-ready`](.claude/skills/mungr-ready/SKILL.md) | show which phase is open or gated |
| [`/mungr-circle`](.claude/skills/mungr-circle/SKILL.md) | circle of competence — judge or abstain |
| [`/mungr-dd`](.claude/skills/mungr-dd/SKILL.md) | the deep DD: bridge → lenses → valuation → gate |
| [`/mungr-invert`](.claude/skills/mungr-invert/SKILL.md) | the red-team bear lens |
| [`/mungr-deeper`](.claude/skills/mungr-deeper/SKILL.md) | the frontier dive past the filings |
| [`/mungr-lesson`](.claude/skills/mungr-lesson/SKILL.md) | record the outcome, fold in the lesson |

Claude Code loads these as `/` commands. Any other agent reads the `SKILL.md` —
it is plain prose plus `python3 …` calls. See [.claude/skills/README.md](.claude/skills/README.md).

## Layout

```
demo.py                  full gated run on the synthetic universe
harness/sources.py       DataSource interface + local + stub adapters (plug your feeds here)
harness/deterministic.py LOOP 1 — ranking + quality_flags (no LLM)
harness/bridge.py        flag bridge — render_flag_briefing() + FLAG_LENS_OWNER
harness/judgment.py      LOOP 2 — lens prompts + LLM seam (stub + real hook)
harness/redteam.py       invert — the bear lens and its gate
harness/gates.py         schema contract + quality rubric
harness/pipeline.py      the gated phase graph (readiness, require)
harness/deeper.py        the frontier deeper-dive checklist
harness/memory.py        LOOP 4 — reject-inclusive ledger, tri-state coverage
.claude/skills/          the per-step skills
data/universe.json       8 synthetic names, one per flag
docs/                    ARCHITECTURE.md, POST.md
```

## Building it out

The skeleton is minimal so the structure is clear. To make it real, supply:

- **Data** — a `DataSource` over SEC EDGAR, quotes, transcripts, 13F, or your screener.
- **Strategy** — your archetype frames, thresholds and composite in `deterministic.py`.
- **Flags** — your own numeric checks.
- **Lenses** — cited-snippet prompts; connect a model via `HARNESS_LLM=real` in `judgment.py`.
- **The learning loop** — persist packets, join forward returns, fold lessons into the skills.

## What it isn't

- Not investment advice. The bundled data is synthetic.
- Not a backtested strategy. It is an architecture for LLM-in-the-loop analysis.
- Not reproducible in the judgement layer. You get a reproducible filter and an
  accountable, gated judgement.

## License

MIT — see [LICENSE](LICENSE).
