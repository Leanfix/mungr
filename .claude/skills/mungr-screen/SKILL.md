---
name: mungr-screen
description: Run the deterministic funnel (LOOP 1) and surface the top candidates with their archetype frame and quality flags. Triggers on "/mungr-screen", "screen the universe", "what's cheap right now", "rank the names".
---

# mungr-screen — the deterministic funnel

**Loop 1.** Worldly wisdom starts with the numbers. This step is pure code: it
ranks the whole universe under the strategy and emits numeric `quality_flags`.
No LLM is involved in scoring or filtering — that is the law.

## What this does

Produces a total order over the universe (high → low composite) plus, per name,
its archetype frame and any fired flags. Its only job is to decide **what is
worth a due diligence**, cheaply and reproducibly.

## Steps

1. Run the screener:
   ```bash
   python3 -m harness.deterministic
   ```
2. Read the output top-down. A name is a DD candidate if it ranks well **and** you
   can defend its archetype frame (see `/mungr-circle`).
3. Note the flags column. Flags are *symptoms*, not verdicts — they tell the DD
   what it MUST resolve, they do not reject the name by themselves.
4. Hand the chosen ticker to `/mungr-circle` (gate) then `/mungr-dd`.

## Rules

- Never "fix" a ranking by hand. If the order is wrong, the *rule* is wrong —
  change the composite in `harness/deterministic.py`, not the output.
- A clean name (no flags) is cheap to clear; spend judgment where flags fire.

## Lessons (repo-learned)

- **Flags are not a sell.** [GWHV] A single `GW_HEAVY` flag is a *lens instruction*
  ("don't lean on stated book"), not a reject. Carry it into the DD; don't drop the
  name at the screen.
- **Most-flagged ≠ worst.** [ROLL] The name carrying the most flags is often the
  most *interesting* DD, because each flag is a place the market may be mispricing
  the accounting. Rank by composite, but route the flag-rich names to DD first.
- **Watch the archetype, not just the score.** [ACCR] A high composite on a `value`
  frame with a `CFO_NI_GAP` flag is a classic value trap signature — let
  `/mungr-circle` confirm the frame before spending a DD.
