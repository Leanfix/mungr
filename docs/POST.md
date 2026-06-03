# Mungr — the long-form post

> This is the main write-up: post the essay below as your blog / Show HN text /
> long Reddit body. Short platform-specific variants and a comment one-liner are at
> the bottom. The diagrams are [Mermaid](https://mermaid.js.org/) — they render on
> GitHub and most blog platforms. For Reddit (no Mermaid), screenshot them or the
> figures in `Mungr.html`.

---

# I gave an LLM a *smaller* job, and my stock research got better

There's a failure mode I kept hitting with every "AI analyst" I tried, and
eventually built my way out of. I want to describe the architecture, because the
fix turned out to be general — it isn't really about stocks.

## The 84% that was actually 5%

Early on, one of my automated due diligences came back gorgeous. Clean writeup,
confident tone, an **84% margin of safety**. The kind of number that makes you
want to back up the truck.

It was wrong. Not a little wrong — the real margin of safety, once you accounted
for an earnout that was economically debt, revenue that had been *acquired*
rather than earned, and a goodwill base that one impairment would vaporise, was
about **5%**. The model hadn't lied. It had done exactly what we keep asking large
language models to do: read everything, weigh everything, and produce a confident
narrative — and in the weighing, it had quietly walked past three inconvenient
numbers.

That DD is why the harness I now use, **Mungr**, exists. (Yes, after Charlie
Munger. More on why in a moment.)

## The mistake everyone makes: one big prompt

Most LLM-driven research collapses two completely different jobs into one:

1. **Filtering** thousands of names down to a few.
2. **Judging** those few deeply.

And then it hands *both* to the model in one undifferentiated prompt. This is
expensive (you're paying a frontier model to "screen" 3,000 tickers), it's
**unreproducible** (run it twice, or after a model update, and the filter
shifts), and — the killer — it's **unauditable**. When the answer is wrong, you
can't point at the line that was wrong, because there is no line. There's just a
vibe that came out differently this time.

## The one rule

Mungr is built on a single law:

> **Everything that can be decided by rules is done deterministically. The LLM is
> admitted only where interpretation is irreducible — never for scoring or
> filtering.**

That boundary buys three things a pure-LLM pipeline structurally cannot have:

- **Reproducible** — the same data in gives the same ranking out. Model-version
  drift is *confined* to the judgment layer, where it belongs and is watched.
- **Cheap** — zero LLM calls across the universe. The model only ever sees the ~30
  names that survive. Cost scales with *depth*, not breadth.
- **Auditable** — every score traces to a line of Python; every judgement is either
  cited to a primary source or explicitly marked `DATA-GAP`.

Screening is a *sorting* problem — if you had perfect information there'd be one
query that ranks the universe best — and sorting is solved with code, not with a
language model reading 10-Ks one at a time. The LLM's job starts only where the
spreadsheet runs out: *is this moat real, is management honest, what kills this
thesis.*

## The part worth stealing: the seam is an object

Here's the bit I think is actually novel, and it's small.

Drawing a line between "deterministic" and "LLM" is easy to *say* and easy to
violate. The trick is to make the handoff a **thing in the code**, not a good
intention.

The deterministic layer emits named **flags** from numbers alone —
`MA_MASKING`, `EARNOUT_DEBT_LIKE`, `GW_HEAVY`, `CFO_NI_GAP`, … Each flag is a
*symptom detector*. It doesn't decide what the symptom means; that's the model's
job. But it does one non-negotiable thing: a bridge function injects every fired
flag, **with the triggering numbers**, into the prompt of the lens that owns it —
and a downstream **gate refuses to let the DD ship unless the model addresses
every flag by name.**

```mermaid
flowchart LR
    subgraph D["DETERMINISTIC LAYER · code, no LLM"]
        U[universe ranking] --> R[metric router<br/>8 archetype frames]
        R --> F["quality_flags[]<br/>MA_MASKING · GW_HEAVY · …"]
    end
    F -->|"flags + numbers"| B{{"🚩 FLAG BRIDGE<br/>render_flag_briefing()"}}
    subgraph J["JUDGMENT LAYER · LLM lenses"]
        T[thesis] --> V[("valuation.json<br/>bear/base/bull<br/>schema-gated")]
        K[risk] --> V
        L[valuation] --> V
    end
    B -->|"MUST address<br/>each by name"| J
```

Silently dropping a flag is defined as *the* failure mode. The deterministic side
flags the **symptom**; the LLM interprets the **cause** and quantifies the
fair-value hit; and neither is allowed to overrule the other in silence. That is
the whole fix for the 84%-that-was-5% problem, and it's about forty lines of code.

In the repo you can watch it work, offline, in thirty seconds:

```bash
python3 demo.py                        # funnel → bridge → invert → gates → memory
python3 demo.py --drop-flag MA_MASKING # the model "forgets" a flag → the gate refuses the DD
```

## Why Munger

Four of Munger's ideas turned out to be load-bearing architecture, not just
desk-ornament quotes:

| Munger | Mungr |
|---|---|
| *Circle of competence* | a **capability gate**: refuse names the harness can't competently judge (foreign filers, holdcos) instead of laundering ignorance into a rating |
| *Latticework of mental models* | a **multi-lens** DD — each lens is a model arrayed on the same facts |
| *Invert, always invert* | a **red-team lens** that must break the bull case, with a punitive bear scenario, before anything ships |
| *"Tell me where I'm going to die, so I never go there"* | a **lessons loop** that turns every past mistake into a permanent, auto-applied check |

That last one is the part that compounds, so let me draw the whole machine.

## It's not a funnel. It's three loops.

The standard research diagram — *select → due-diligence → rate → monitor → re-rate*
— is drawn as a straight arrow. That's the bug. The thing that actually works is a
**control system with feedback**:

```mermaid
flowchart TD
    subgraph L1["LOOP 1 · FUNNEL (deterministic, whole universe)"]
        UN[universe] --> SC[deterministic screen] --> CAND[ranked candidate]
    end
    subgraph L2["LOOP 2 · JUDGMENT (LLM, only survivors)"]
        CIR{circle of<br/>competence?} -->|in| PAY[pre-DD payload<br/>peers · flags · moat · gaps]
        CIR -->|out| AB[abstain / manual]
        PAY --> DD[latticework DD<br/>thesis · risk · valuation]
        DD --> INV[invert · red-team]
        INV --> G{verifier gates<br/>schema · rubric · flags}
        G --> RATE[short / pass / watch / long]
    end
    subgraph L3["LOOP 3 · MAINTENANCE"]
        MON[monitor drift / staleness] --> ADD[addendum<br/>re-rate, no full re-DD] --> ACT[sell / hold / add] --> OUT[realized outcome]
    end
    CAND --> CIR
    RATE --> MON
    OUT -.->|"LOOP 4 · LEARNING"| SC
    OUT -.->|"lessons harden the skills"| DD
```

- **Loop 1 — the funnel.** Pure code ranks the universe. Free, reproducible, runs
  on everything, every refresh.
- **Loop 2 — judgment.** A candidate passes the *circle-of-competence* gate, gathers
  a payload (a peer group built on **business model, not SIC code**, flags, moat,
  data-gaps), gets the latticework DD, survives *invert*, and clears the gates.
- **Loop 3 — maintenance.** Once a name has a DD, new information rides on the
  already-corrected lens as an **addendum** — Bayesian updating, not a fresh DD
  every quarter.
- **Loop 4 — learning.** This is the one the funnel-diagram never shows. Two signals
  close the loop: realized **outcomes** re-weight what the screener looks for, and
  every DD's **lessons** get folded back into the skill that should have caught the
  mistake. A one-off observation ("that negative ROIC was a one-time impairment
  artifact") becomes a standing check, and the harness stops repeating it. It's
  online learning of the *harness*, not the model — institutional memory in
  version-controlled files.

And it keeps what it **rejected**. Most retail and LLM systems only remember
winners, which is survivorship bias baked into your memory. Mungr logs rejects
with the same rigor as buys, and distinguishes *absent* ("we checked, it's not
there") from *unknown* ("we never checked") — because collapsing those two is how
you fool yourself into "none of my picks had governance problems."

## Is any of this actually new?

Honest answer, because I'd rather say it than have a commenter say it for me:
**no single piece is new.** Screen-then-DD is the standard buy-side process.
Deterministic factor screening is quant 101. LLMs writing research is a crowded
market (AlphaSense, Hebbia, Rogo, Brightwave, BloombergGPT). Verifier-gated agent
steps are all over the agent literature.

What I haven't seen packaged cleanly is the **composition**, and three specific
contracts inside it:

1. **The boundary as an enforced law plus a bridge object** — "deterministic flags
   the symptom, LLM interprets the cause, neither overrules the other in silence,"
   enforced in code rather than left to prompt discipline.
2. **Self-hardening skills** — the harness measurably improves from its own
   mistakes without retraining a model.
3. **Reject-inclusive memory with tri-state coverage** — survivorship- and
   false-absence guards built into the memory layer.

So I'm not claiming a new way to value stocks. I'm claiming a **reference
architecture for trustworthy LLM-in-the-loop analysis** — and it generalises to
any domain with a cheap-filter / expensive-judgment split: legal review, clinical
triage, credit underwriting.

## Where it's weak (so you don't have to find out the hard way)

- The judgment layer is **not reproducible** across model versions, and pretending
  otherwise would be dishonest. You get a reproducible *filter* and an
  *accountable* (gated, cited) judgement — not determinism end to end.
- "Selection is deterministic" overclaims: it's deterministic *given a strategy*,
  and the strategy itself drifts. The outcomes→weights loop is how you keep it
  honest.
- Gates catch **structural** failure (broken schema, dropped flag, stale DD). They
  do not catch a plausible-but-wrong story that respects every flag. That's what
  the *invert* lens is for — and it's the part most worth strengthening.
- It's one operator with a short outcome history. The architecture is sound; the
  *edge* is a hypothesis until the ledger matures.

## It's a skeleton. Go break it.

The repo is a **runnable reference skeleton**, MIT, pure standard library, no API
key, no network. It is deliberately minimal so the *pattern* is legible — `demo.py`
runs the whole thing on eight synthetic companies in half a minute. To make it
real you bring your own universe and data spine (SEC EDGAR, a quotes API,
transcripts, 13F), your strategy, your flags, your prompts, and a real model
behind one function.

I'd genuinely love to see what people build on top — especially in non-finance
domains where the same cheap-filter / expensive-judgment shape shows up.

**Repo:** `<link>` · **Architecture write-up:** `docs/ARCHITECTURE.md`
*Not investment advice; the bundled data is synthetic.*

---
---

# Short platform variants

## Reality check on where to post
Investing subreddits care about **calls and returns**, not architecture. The
people who care about *this* are builders. Aim the architecture post at
builder/AI venues; cross-post only the *concept* to investing subs as discussion,
never as promo. One venue at a time, reply to every comment, lead with the idea.

| Venue | Fit | Angle |
|---|---|---|
| **Hacker News** (Show HN) | ★★★ | the boundary + bridge pattern |
| **r/LocalLLaMA** | ★★★ | determinism-bounded agent harness |
| **r/ClaudeAI**, r/AI_Agents | ★★ | self-hardening skills |
| **r/algotrading** | ★★ | deterministic screen, LLM only on survivors |
| **r/SecurityAnalysis** | ★ concept only | the *method* as discussion |

## A. Hacker News — Show HN

**Title:** `Show HN: Mungr – a determinism-bounded agent harness for value-investing DD`

> I kept watching LLM "research assistants" do the same thing: hand the model
> *everything* — filter thousands of names AND judge a few deeply — in one prompt.
> Expensive, unreproducible, wrong in ways you can't audit.
>
> Mungr does the opposite. One rule: everything rule-computable is deterministic
> code; the LLM is only for interpretation, never for scoring or filtering. The
> interesting bit is the *seam* — deterministic checks emit named flags from
> numbers, a bridge injects each into the owning LLM lens, and a gate **requires
> the model to address every flag by name.** That exists because a real DD once
> shipped an 84% margin-of-safety that collapsed to ~5% once the flags were read.
>
> Runnable skeleton, pure stdlib, no API key: `python3 demo.py` walks a synthetic
> universe through funnel → bridge → invert → gates → memory in ~30s.
> `--drop-flag MA_MASKING` shows the gate catching the failure mode. Write-up with
> the three-loop model and an honest "is this even novel?" section in the repo.
> Generalises to any cheap-filter / expensive-judgment domain.
>
> Repo: `<link>`

## B. r/LocalLLaMA / r/algotrading

**Title:** `Mungr: a determinism-bounded agent harness — deterministic screen, LLM only on the survivors (runnable skeleton, MIT)`

> Sharing an architecture I think is worth copying. Principle: don't let the LLM
> score or filter — only interpret. Deterministic code ranks the whole universe
> and emits numeric "flags"; the model runs only on the few survivors, and a gate
> fails the DD if it ignores any flag. Reproducible filter, ~0 LLM cost across the
> universe, every call auditable.
>
> ```
> git clone … && cd mungr && python3 demo.py
> python3 demo.py --drop-flag MA_MASKING   # watch a gate refuse a sloppy DD
> ```
> Skeleton on purpose — bring your own universe, data, strategy, flags and model.
> Architecture write-up + honest novelty assessment in the repo. Forks and
> pushback welcome. Not investment advice; bundled data is synthetic.
>
> Repo: `<link>`

## C. Comment-ready one-liner ("what's actually new here?")

> Honestly, no single piece — screen-then-DD is standard, factor screening is quant
> 101, LLM research tools are everywhere. What I haven't seen packaged cleanly is
> the *boundary as an enforced contract*: a bridge object that forces the model to
> address every deterministic flag by name, plus skills that harden themselves from
> their own past mistakes, plus a memory that keeps what it rejected and admits what
> it never checked. The composition is the point, not any one part.
