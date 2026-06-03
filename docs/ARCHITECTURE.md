# Mungr — A Determinism-Bounded Agent Harness for Value-Investing Due Diligence

*Refining a five-stage research funnel into a three-loop control system — and asking
the honest question: is this architecture actually new, or just well-built?*

---

## Abstract

Retail and much institutional equity research collapses two very different
activities — *filtering thousands of names* and *judging a handful deeply* — into
one undifferentiated act, and increasingly hands both to a large language model.
This document describes an alternative: a local, CLI-first **agent harness** in
which every rule-computable step is deterministic code and the LLM is admitted
only where interpretation is irreducible. The classic funnel of
*selection → due diligence → rating → monitoring → re-rating* is not a pipeline
but a **three-loop control system** with a learning meta-loop, governed by one
architectural law and a hard seam between its deterministic and generative halves.
None of the individual components is new; the *composition* — a determinism
boundary enforced by a flag-bridge, self-hardening skills, a reject-inclusive
evidence ledger with tri-state coverage, and verifier-gated outputs, all
auditable and operable by one person — is, to our knowledge, distinctive.

## 1. The central law

> **Everything that can be decided by rules is done deterministically. The LLM
> layer is for narrative and interpretation — never for scoring or filtering.**

This is not a style preference; it is what buys three properties:

- **Reproducible** — same universe + data → same ranking. Drift is confined to the
  judgment layer, where it is expected and audited.
- **Cheap** — LLM calls touch only the ~10–50 survivors, not the ~3,000-name
  universe. Cost scales with *depth*, not breadth.
- **Auditable** — every score traces to a rule; every judgement to a cited snippet
  or an explicit `DATA-GAP`.

## 2. The seam is an object (the flag bridge)

What elevates this from a slogan to engineering is that the boundary is
*materialised*. Deterministic checks emit named `quality_flags` computed purely
from numbers. A bridge — `render_flag_briefing()` — injects every fired flag,
with the triggering numbers, at the top of each owning LLM lens prompt. Each flag
is assigned to one or more lenses (`FLAG_LENS_OWNER`), and the LLM **must address
every flag by name**. A verifier gate enforces it; silently dropping a flag is
*the* failure mode.

```
 DETERMINISTIC LAYER                 SEAM                 JUDGMENT LAYER
 ┌────────────────────┐      ┌──────────────────┐      ┌──────────────────┐
 │ universe ranking   │      │  🚩 FLAG BRIDGE  │      │ thesis lens      │
 │ metric router      │ ───► │ render_flag_     │ ───► │ risk lens        │
 │ quality_flags[]    │      │   briefing()     │ must │ valuation lens   │
 │ MA_MASKING, SBC_…  │      │ flags + numbers  │ addr │   → valuation.json│
 └────────────────────┘      │ → owning lens    │ ───► │   (schema-gated) │
                             └──────────────────┘      └──────────────────┘
```

**Why it exists.** A first DD once shipped with an **84% headline margin-of-safety
that collapsed to ~5%** once these checks were applied. It looked excellent and
was wrong. The bridge is the scar tissue: deterministic flags the *symptom*, the
LLM interprets the *cause*, and neither may overrule the other in silence.
(`demo.py --drop-flag MA_MASKING` reproduces the catch.)

## 2b. The pipeline is gated

A due diligence is a sequence of phases, and the order is enforced. Each phase
opens only when its prerequisites are done; a phase entered early is refused, not
skipped. Two gates are hard:

```
screen → route → peers → events → key_facts → pre_assessment   (pre-DD)
      → deep_dd → quality_gate → deeper_dd → publish            (DD + frontier)
                  ⟂ hard gate                ⟂ hard gate
```

- **deep_dd** does not start until pre-DD reaches `dd_ready` (route, peers, events
  and key_facts all complete). You don't value a business before the frame and the
  peer set exist.
- **deeper_dd / publish** do not start until the quality gate passes (schema +
  rubric + invert).

`harness/pipeline.py` holds this dependency graph; `readiness(done)` reports
done/ready/blocked and `require(phase, done)` raises on an out-of-order entry. It
is a build system's dependency graph applied to research, and it is most of what
stops a half-finished DD from being treated as finished.

## 2c. Data sources — the pluggable edge

The screener and the lenses read from a `DataSource` (`harness/sources.py`), not a
fixed file. A fork supplies its own feeds — SEC EDGAR, a quotes vendor, a
transcript service, an existing factor library — behind two methods, and the
ranking, flags, bridge and gates are unchanged. A real setup merges feeds (a
`MergedSource`): universe from one, fundamentals from another, quotes from a
third. This is the reason a skeleton is useful: it slots onto the data
integrations and screeners you already run.

## 3. The model: three loops, not one line

The only real flaw in the usual funnel diagram is that it's an arrow. The
implemented system is a cycle.

```
 LOOP 1 · FUNNEL            LOOP 2 · JUDGMENT (gated)         LOOP 3 · MAINTENANCE
 universe                   ┌─ circle-of-competence gate ──┐  monitor (drift, stale)
   │ deterministic screen   │     (abstain → manual/pass)  │     │
   ▼                        ▼                              │     ▼
 ranked candidate ───────►  pre-DD payload                 │  new info → addendum
                            (route·peers·events·key_facts)  │     │ (re-rate, no re-DD)
                            ▼  → dd_ready  ⟂ gate           │     ▼
                            deep DD (lenses + valuation)    │  sell / hold / add
                            ▼                               │     │
                            invert + quality gate  ⟂ gate   │     ▼
                            ▼ (pass)                        │  realized outcome
                            deeper dive (frontier evidence) │     │
                            ▼                               │     │
                            publish → short/pass/watch/long ┘     │
                                                                  │
 LOOP 4 · LEARNING  ◄──── outcomes + lessons ◄────────────────────┘
   (a) re-weight selection      (b) harden the DD skills
```

### 3.1 Funnel — selection as deterministic sorting
"If you had 100% of information there'd be one query to the best pick" → selection
is a *total-order ranking over the universe under a strategy*, not a magic screen.
Pure code, reproducible, free, runs on everything every refresh.

### 3.2 Judgment — where LLMs earn their place
A candidate passes a **capability gate** (can we competently judge this name?),
accumulates a *pre-DD payload* (custom peer group by business model, fraud/dilution
flags, management checks, moat, events, explicit data-gaps), then gets a four-lens
DD and a structured `valuation.json` — which only ships after three hard gates.

### 3.3 Maintenance — addenda over recomputation
Once a name has a DD, new information rides on the *already-corrected lens* as an
**addendum**, not a fresh DD. Drift and staleness (`price_drift_since_dd`,
`dd_stale`) are tracked. Bayesian updating, operationalised: expensive prior once,
cheap updates on top.

### 3.4 Learning — the part that compounds
Two feedback signals close the system:

- **Lessons → harness.** Each DD ends with a retro at maximum context; each lesson
  is *folded into the relevant skill/prompt* as a permanent, auto-applied check. A
  one-off observation becomes a standing rule and the mistake doesn't recur. This
  is online learning of the *harness*, not the model.
- **Outcomes → priors.** Every DD *and every rejection* is a point-in-time evidence
  packet with controlled tags; forward returns join back; cohorts are evaluated.
  Retaining **negative** evidence is where survivorship bias is usually lost.

## 4. Assessment — is this novel?

**No individual component is new. The composition, and a few contracts within it,
are.**

### Prior art (all established, none new on its own)
- screen → DD → monitor funnel — standard buy-side process
- deterministic factor screening — quant 101
- LLM writing narrative research — crowded 2023–26 market (AlphaSense, Hebbia, Rogo, Brightwave, BloombergGPT)
- verifier-gated agent steps — agentic-workflow literature
- point-in-time / alpha-decay hygiene — standard backtesting discipline

### What is genuinely distinctive
1. **The boundary as a law + a bridge object.** "Deterministic flags the symptom,
   LLM interprets the cause, neither may silently overrule the other," enforced in
   code, not prompt discipline. The forced "address every flag by name" contract is
   rarely stated this explicitly.
2. **Self-hardening skills.** Most agent systems are static prompts; here each DD
   folds a reusable check into a version-controlled skill, so the harness improves
   without retraining a model.
3. **Reject-inclusive memory with tri-state coverage.** Records *rejections* with
   the same rigor as buys, and distinguishes `absent` from `unknown` (a missing
   tag only counts if the namespace was covered). Survivorship- and false-absence
   guards built into the memory layer.
4. **Single-operator, local, fully auditable.** Institutional rigor with
   one-person operability is itself the unusual result.

**Pitch the novelty correctly:** not "a new way to value stocks," but *a reference
architecture for trustworthy LLM-in-the-loop analysis.*

### Where it is weak (and how to fix)
- The model is often drawn as a line; the three feedback arcs are the whole point —
  draw them.
- "Selection is deterministic" overclaims: it's deterministic *given a strategy*;
  the strategy drifts and must be fed by outcomes.
- Valuation is a single subjective writer, only schema-checked → add a structural
  **red-team / bear lens** as a gate.
- Judgment is not reproducible across model versions — say so. You get a
  *reproducible filter* + an *accountable* judgement, versioned via lessons.

## 5. Falsifiable claims

1. Confining the LLM to interpretation lowers cost per covered name by orders of
   magnitude vs LLM-over-universe with **no** loss of selection quality.
2. The forced flag-bridge measurably reduces "confident-but-wrong" DDs (rate of
   post-hoc MoS collapse).
3. Self-hardening skills produce monotonic improvement: a logged failure mode's
   recurrence rate trends to zero after it's folded into a skill.
4. Reject-inclusive, tri-state memory yields better-calibrated priors than
   buy-only memory.

## 6. Limitations

- N-of-one operator, short outcome history → claims are architectural, not yet
  empirical.
- Single data spine (SEC EDGAR + quotes); foreign issuers (20-F/6-K) need a manual
  path — a real coverage boundary.
- Gates catch *structural* failures, not a plausible-but-wrong narrative that
  respects every flag (→ red-team lens).
- Generalisation to other cheap-filter / expensive-judgment domains (legal, clinical
  triage, credit) is a hypothesis, not a result.

---

*This repository ships a minimal, runnable skeleton of the architecture described
here (`demo.py`). It is a teaching artifact, not the original production pipeline.*
