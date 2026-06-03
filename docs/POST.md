# Posting kit — drafts for sharing

Reality check first: investing subreddits care about **calls and returns**, not
architecture. The people who care about *this* are builders. So aim the
architecture post at builder/AI venues, and only cross-post the *concept* to
investing subs framed as a discussion, never as promo.

| Venue | Fit | Framing |
|---|---|---|
| **Hacker News** (Show HN) | ★★★ best | "Show HN: A determinism-bounded agent harness for equity DD" |
| **r/LocalLLaMA** | ★★★ | the boundary + flag-bridge pattern is the hook |
| **r/ClaudeAI**, r/AI_Agents | ★★ | agent-harness / self-hardening-skills angle |
| **r/algotrading** | ★★ | "deterministic screen + LLM only on survivors" resonates |
| **r/SecurityAnalysis** | ★ concept only | post the *method* as discussion; no repo-spam |

Rules of the road: one venue at a time, respond to every comment, lead with the
idea (not the link), and be first to name the limitations. The "it's a skeleton,
fork it" framing is your friend — you're not selling anything.

---

## A. Hacker News — "Show HN"

**Title:**
`Show HN: A determinism-bounded agent harness for equity due diligence`

**Body:**

> I kept seeing LLM "research assistants" do the same thing: hand the model
> *everything* — filter thousands of names AND judge a few deeply — in one prompt.
> It's expensive, unreproducible, and wrong in ways you can't audit.
>
> So I built the opposite and wrote up the architecture. One rule:
> **everything rule-computable is deterministic code; the LLM is only for
> interpretation — never for scoring or filtering.**
>
> The interesting bit is the *seam* between the two halves. Deterministic checks
> emit named flags from numbers alone (e.g. "goodwill +60% YoY with revenue +20%").
> A bridge injects each flag into the owning LLM lens, and a gate then **requires
> the model to address every flag by name** — silently dropping one is a hard
> failure. That exists because a real DD once shipped an 84% margin-of-safety that
> collapsed to ~5% once the flags were actually read.
>
> The repo is a **runnable skeleton** (pure stdlib, no API key): `python3 demo.py`
> walks a synthetic universe through funnel → bridge → judgment → gates → memory in
> ~30s. `--drop-flag MA_MASKING` shows the gate catching the failure mode.
>
> It's deliberately minimal — a reference architecture, not a stock picker. Write-up
> with the three-loop model and a candid "is this even novel?" section is in the repo.
> Curious what people building agent systems think of the boundary + bridge pattern;
> it generalises to any cheap-filter / expensive-judgment domain (legal, clinical
> triage, credit).
>
> Repo: <link>

---

## B. r/LocalLLaMA / r/algotrading

**Title:**
`I built a determinism-bounded agent harness for equity DD — deterministic screen, LLM only on the survivors (skeleton, MIT, fork it)`

**Body:**

> Sharing an architecture I think is worth copying. The principle: **don't let the
> LLM score or filter — only interpret.** Deterministic code ranks the whole
> universe and emits numeric "flags"; the model runs only on the handful that
> survive, and every flag is force-fed into the relevant lens with a gate that
> fails if the model ignores one.
>
> Why bother: reproducible filter, ~0 LLM cost across the universe, and every call
> is auditable. The judgment layer isn't reproducible (no LLM is) — so instead of
> pretending, it's *gated*: schema contract + rubric + "address every flag by name."
>
> Runnable in 30s, no API key:
> ```
> git clone … && cd dd-agent-harness && python3 demo.py
> python3 demo.py --drop-flag MA_MASKING   # watch a gate refuse a sloppy DD
> ```
> It's a **skeleton on purpose** — bring your own universe, data, strategy, flags
> and model. Architecture write-up + an honest novelty assessment in the repo.
> Would love forks and pushback.
>
> Repo: <link>  ·  Not investment advice; bundled data is synthetic.

---

## C. Comment-ready one-liner (for when someone asks "what's actually new?")

> Honestly, no single piece is new — screen-then-DD is standard, factor screening
> is quant 101, LLM research tools are everywhere. What I haven't seen packaged
> cleanly is the *boundary as an enforced contract*: a bridge object that forces the
> model to address every deterministic flag by name, plus skills that harden
> themselves from their own past mistakes, plus a memory that keeps what it rejected
> and admits what it never checked. The composition is the point, not any one part.
