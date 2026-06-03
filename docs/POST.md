# Mungr — the long-form post

> Post the essay below as your blog / Show HN text / long Reddit body. Short
> platform variants and a comment reply are at the bottom. The diagrams are
> [Mermaid](https://mermaid.js.org/), which renders on GitHub and most blogs. For
> Reddit, screenshot them or the figures in `Mungr.html`.

---

# Give the language model the smaller job

I build research tools for my own equity investing, and I kept running into the
same problem with every "AI analyst" approach: it asks one model to do two jobs
that have nothing in common. One job is filtering — taking a few thousand listed
companies down to a handful worth real work. The other is judgement — reading
those few closely enough to value them. Handing both to a language model in one
prompt is expensive, it is not reproducible, and when the output is wrong you
can't see which step failed, because there are no steps. There is one call that
produced something different this time.

Mungr is the architecture I ended up with. The name is from Charlie Munger; I'll
explain why it fits below. This is a write-up of the design, not a pitch — the
repo is a skeleton, and the interesting part is the structure, which turns out to
generalise beyond stocks.

## One rule

> Anything that can be decided by a rule is computed in code. The model is used
> only where judgement is unavoidable, and it never scores or filters.

Drawing that line gives you three properties a single-prompt system can't have.
The screen is **reproducible**: the same data produces the same ranking, every
time, regardless of model version. It is **cheap**: there are no model calls
across the universe, only across the few names that survive. And it is
**auditable**: every score is a line of code you can read, and every judgement
either cites a source or is marked as a gap.

Screening is really a sorting problem. If you had complete information there would
be one ordering of the universe that put the best idea on top, and sorting is what
code is for. The model's work begins where the spreadsheet ends: is the moat real,
is management honest, what would make this thesis wrong.

## The handoff is a piece of code, not a convention

It is easy to say "deterministic here, model there" and easy to violate it in the
next prompt. The part of Mungr I think is worth copying is that the boundary is an
object.

The deterministic layer emits named flags from the numbers — things like
`MA_MASKING` (goodwill jumped while revenue jumped, so the growth may be bought),
`EARNOUT_DEBT_LIKE` (deferred consideration that behaves like debt), `CFO_NI_GAP`
(earnings that aren't turning into cash). Each flag is assigned to the lens that
should resolve it. A bridge function injects every flag that fired, along with the
figures behind it, into that lens's prompt. Then a gate checks the output and
refuses the DD unless each flag was answered by name.

```mermaid
flowchart LR
    subgraph D["deterministic · code"]
        U[universe ranking] --> R[archetype router]
        R --> F["quality_flags[]"]
    end
    F -->|flags + figures| B{{flag bridge}}
    subgraph J["judgement · model"]
        T[thesis] --> V[(valuation.json)]
        K[risk] --> V
        L[valuation] --> V
    end
    B -->|answer each by name| J
```

The reason this exists: an early DD here came back with an 84% margin of safety.
It was really about 5%. The model hadn't invented anything; it had written a clean
narrative that stepped around an earnout, some acquired revenue, and a book value
that one impairment would erase. The bridge makes that failure structurally
impossible — a flag that fires and isn't addressed stops the run. You can watch it
happen offline:

```bash
python3 demo.py --drop-flag MA_MASKING   # the model omits a flag; the gate refuses the DD
```

## The pipeline is gated

A due diligence is not one step, and the order matters. Mungr runs it as a
sequence of phases where each one opens only when the earlier ones are finished:

```
screen → route → peers → events → key_facts → pre_assessment   (pre-DD)
      → deep_dd → quality_gate → deeper_dd → publish            (DD + frontier)
```

Two of these are hard gates. The deep DD does not start until the pre-DD work
reaches `dd_ready` — you don't value a business before you've chosen the right
multiple and built a peer group for it. The deeper dive and the publish step do
not start until the quality gate passes — there's no point chasing channel checks
on a thesis that hasn't survived its own bear case. A phase entered out of order
is refused, not quietly skipped. This is a build system's dependency graph,
applied to research, and it is most of what keeps a half-finished DD from being
treated as a finished one.

## It's a skeleton because the data is the hard part

The repo is deliberately a skeleton, and that is the useful form. The screener and
the lenses read from a `DataSource` interface, not a fixed file. You connect your
own feeds — SEC EDGAR for filings, a quotes vendor, a transcript service, whatever
factor library you already maintain — behind two methods, and the ranking, flags,
bridge and gates don't change. A real setup usually merges several feeds: universe
from one, fundamentals from another, quotes from a third. The skeleton ships a
local-file source so it runs offline, plus stub adapters that show the field
shapes and where the credentials go. The whole value of a frame like this is that
it slots onto the connections and screeners you already have.

## Why Munger

Four of his ideas turned into actual components rather than decoration.

*Circle of competence* became a capability gate: before spending a DD, decide
whether the harness can judge this name at all. A foreign filer the parser can't
read, or a holding company that needs a sum-of-the-parts, gets routed to manual or
abstained. A shallow DD on a name outside the circle is worse than none, because
it turns ignorance into a rating.

*Latticework of mental models* became the multi-lens DD — each lens a model laid
over the same facts.

*Invert, always invert* became a red-team lens. Before a DD ships, a separate pass
has to state the strongest bear case, name the fact that would end the thesis, and
show the bear scenario is materially below the base case. A bear case a few percent
under base is rejected as toothless.

*"Tell me where I'm going to die, so I never go there"* became the lessons loop,
which is the part that compounds.

## The loops

The standard research diagram — select, research, rate, monitor, re-rate — is
drawn as a line. The working version has feedback:

```mermaid
flowchart TD
    subgraph L1["funnel · deterministic"]
        UN[universe] --> SC[screen] --> CAND[candidate]
    end
    subgraph L2["judgement · gated"]
        CIR{in circle?} -->|yes| PAY[pre-DD] --> DD[deep DD] --> INV[invert] --> QG{quality gate}
        CIR -->|no| AB[abstain / manual]
        QG -->|pass| DEEP[deeper dive] --> RATE[rating]
    end
    subgraph L3["maintenance"]
        MON[monitor drift] --> ADD[addendum] --> ACT[sell / hold / add] --> OUT[outcome]
    end
    CAND --> CIR
    RATE --> MON
    OUT -.->|learning| SC
    OUT -.->|lessons harden the skills| DD
```

Maintenance matters more than it looks. Once a name has a DD, new information is
processed as an addendum on top of the existing work, not a fresh DD every quarter.
The expensive judgement is made once; updates ride on it.

The learning loop is the one the line-diagram never shows. Two signals close it.
Realised outcomes feed back into what the screen looks for. And every DD ends with
a short retro whose lessons are folded into the skill that should have caught the
mistake, so the same error doesn't recur. That last part is online learning of the
harness — the prompts and checks — rather than the model. It is institutional
memory kept in version-controlled files.

The memory also keeps what it rejected. Most retail and LLM systems only remember
the names they bought, which is survivorship bias built into the record. Mungr logs
rejections with the same rigour as buys, and it separates "we checked and it isn't
there" from "we never checked" — because collapsing those two is how you end up
believing none of your picks ever had a governance problem.

## Is any of it new

Not on its own. Screen-then-research is the standard buy-side process. Factor
screening is decades old. Language models writing research is a crowded field —
AlphaSense, Hebbia, Rogo, Brightwave, and others. Verifier-gated steps are common
in the agent literature.

What I haven't seen put together cleanly is the composition, and three contracts
inside it. The boundary is enforced in code rather than left to prompt discipline —
deterministic flags the symptom, the model interprets the cause, and the gate won't
let either drop the other. The skills harden themselves from their own mistakes.
And the memory keeps rejections and distinguishes absent from unknown. So I'm not
claiming a new way to value companies. I'm claiming a reference architecture for
LLM-in-the-loop analysis, and the same shape — cheap deterministic filter,
expensive gated judgement, a learning loop — fits other domains: legal review,
clinical triage, credit.

## What it doesn't do

The judgement layer is not reproducible across model versions, and I'd rather say
that than imply otherwise. You get a reproducible filter and a judgement that is
accountable — gated and cited — not deterministic. "Selection is deterministic"
also overstates it: selection is deterministic given a strategy, and the strategy
drifts; the outcomes loop is what keeps it honest. The gates catch structural
failures — a broken schema, a dropped flag, a stale DD — but not a plausible,
internally-consistent story that happens to be wrong. The invert lens is the
defence against that, and it's the part most worth strengthening. And this is one
person with a short track record; the architecture is sound, the edge is a
hypothesis until the ledger is longer.

## It's a skeleton — take it apart

Pure standard library, MIT, no API key, no network. `python3 demo.py` runs the
whole gated pipeline on eight synthetic companies. To make it real you bring a data
source, your strategy, your flags, your prompts, and a model behind one function.
I'd be glad to see what people build on it, particularly outside finance.

**Repo:** `<link>` · **Architecture:** `docs/ARCHITECTURE.md`
*Not investment advice; the bundled data is synthetic.*

---
---

# Short platform variants

Investing subreddits want calls and returns, not architecture. Aim the
architecture post at builders; take only the concept to investing subs, as
discussion. One venue at a time, answer every comment, lead with the idea.

| Venue | Fit | Angle |
|---|---|---|
| Hacker News (Show HN) | best | the boundary + the gated pipeline |
| r/LocalLLaMA | strong | determinism-bounded agent harness |
| r/ClaudeAI, r/AI_Agents | good | self-hardening skills |
| r/algotrading | good | deterministic screen, model only on survivors |
| r/SecurityAnalysis | concept only | the method as discussion |

## A. Hacker News

**Title:** `Show HN: Mungr – a determinism-bounded agent harness for equity due diligence`

> Every LLM "analyst" I tried gave the model one job that's really two: filter
> thousands of names, and judge a few in depth. That's expensive, not reproducible,
> and unauditable. Mungr splits them: anything rule-decidable is code, the model is
> only used for judgement, and it never scores or filters.
>
> Two things make it work. Deterministic checks emit named flags from the numbers;
> a bridge feeds each into the owning lens, and a gate refuses the DD unless every
> flag is answered by name. And the pipeline is gated end to end — the deep DD won't
> start until pre-DD is done, and publish won't start until a quality gate passes.
> The flag rule exists because an early DD reported an 84% margin of safety that was
> really ~5% once an earnout and acquired revenue were counted.
>
> Runnable skeleton, standard library, no API key: `python3 demo.py` walks the whole
> gated pipeline on synthetic data; `--drop-flag MA_MASKING` shows the gate refusing
> a DD. You bring your own data source. Write-up and an honest prior-art section in
> the repo.
>
> `<link>`

## B. r/LocalLLaMA / r/algotrading

**Title:** `Mungr: a determinism-bounded agent harness — deterministic screen, model only on the survivors, gated DD pipeline (skeleton, MIT)`

> Sharing an architecture worth copying. The model never scores or filters — code
> ranks the universe and emits numeric flags, the model runs only on the few names
> that survive, and a gate fails the DD if it ignores a flag. The DD itself is a
> gated sequence of phases; you can't reach the deep DD or publish until the earlier
> work is actually done. Reproducible filter, near-zero LLM cost across the universe,
> every call auditable.
>
> ```
> git clone … && cd mungr && python3 demo.py
> python3 demo.py --drop-flag MA_MASKING   # the gate refuses a sloppy DD
> ```
> Skeleton on purpose — the screener and lenses read from a DataSource, so you wire
> in SEC EDGAR / quotes / your own factor library. Write-up and prior-art assessment
> in the repo. Not investment advice; bundled data is synthetic.
>
> `<link>`

## C. Comment reply ("what's actually new here?")

> On its own, nothing — screen-then-research is standard, factor screening is old,
> LLM research tools are everywhere. The composition is the point: the boundary is
> enforced in code (a bridge that makes the model address every deterministic flag),
> the pipeline is gated phase by phase, the skills harden themselves from past
> mistakes, and the memory keeps rejections and separates absent from unknown. I'm
> claiming an architecture, not a new valuation method.
