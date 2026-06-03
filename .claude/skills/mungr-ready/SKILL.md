---
name: mungr-ready
description: Show pipeline readiness for a ticker — which DD phases are done, open now, or still gated — and what to run next. Triggers on "/mungr-ready", "what's next for X", "is X dd_ready", "readiness for X".
---

# mungr-ready — what phase is open

Readiness is the spine. A DD moves through phases, and each one opens only when
its inputs are finished. This skill reports where a name stands and what is next,
so you never start a phase whose prerequisites aren't met.

## What this does

Reports, per phase: `done` / `ready` / `blocked`, and names the two hard gates —
the deep DD won't start until pre-DD reaches `dd_ready`, and the deeper dive and
publish won't start until the quality gate passes.

## Steps

1. Show the phase map and the hard gates:
   ```bash
   python3 -m harness.pipeline
   ```
2. Read it top-down. Run the first `ready` phase via its skill (`/mungr-route`,
   `/mungr-peers`, … or the deterministic step directly).
3. Do not skip a gate. If a phase is `blocked`, finish its prerequisites first —
   `harness/pipeline.require()` will refuse an out-of-order entry anyway.

## The phase order

```
screen → route → peers → events → key_facts → pre_assessment   (pre-DD)
      → deep_dd → quality_gate → deeper_dd → publish            (DD + frontier)
```

## Rules

- `dd_ready` means *all* of route, peers, events and key_facts are done — not
  "enough of them". The gate is binary on purpose.
- A blocked phase is information, not an obstacle. It tells you exactly what work
  remains.

## Lessons (repo-learned)

- **Don't value before you've framed.** [GWHV] Entering `deep_dd` without `route`
  done means valuing on the wrong multiple. The gate exists to stop precisely this.
- **A stale DD re-opens phases.** [—] When new earnings land, `quality_gate` should
  drop back to `ready` so the addendum re-clears it; never publish on a DD whose
  gate hasn't been re-checked against the new filing.
