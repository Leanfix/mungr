---
name: mungr-invert
description: The red-team bear lens (LOOP 2 gate). Attack the bull case before a DD ships — state the strongest bear, the kill fact, and prove the bear scenario is punitive. Triggers on "/mungr-invert", "invert X", "red-team this thesis", "what's the bear case".
---

# mungr-invert — invert, always invert

**Loop 2, the gate.** "Invert, always invert." A valuation written by one author
and only schema-checked has a single point of failure: a plausible bull story
that respects every flag and is still wrong. So a separate adversary must try to
**break** it before it ships.

## What this does

Forces three things the bull author won't do for themselves, and gates on them.

## Steps

1. **State the bear in one sentence.** The strongest honest short case — not a
   strawman.
2. **Name the kill fact.** The single fact that, if true, ends the thesis. ("Tell
   me where I'm going to die, so I never go there.")
3. **Prove it bites.** The Bear scenario in `valuation.json` must be materially
   below Base. A "bear" a few percent under base is a toothless inversion.
   ```bash
   python3 -c "from harness.deterministic import run_screener; from harness.judgment import write_lenses, assemble_valuation; from harness.redteam import invert, red_team_gate; r=[x for x in run_screener() if x.ticker=='<TICKER>'][0]; v=assemble_valuation(r, write_lenses(r)); b=invert(r,v); print(b.one_liner); print(b.kill_fact); print(red_team_gate(b))"
   ```
4. If the gate fails, the DD does not ship until the bear case is real and priced.

## Rules

- Argue the short as if you were paid to. If you can't make the bear hurt, you
  don't understand the name well enough to be long.
- The bear must be *falsifiable*: a fact you could check, not a mood.

## Lessons (repo-learned)

- **A bear within 10% of base is fake.** [demo] `red_team_gate` rejects inversions
  that aren't punitive — a real downside case prices the kill fact, not a haircut.
- **Invert the flags.** [ROLL] Each deterministic flag is a ready-made bear seed:
  `MA_MASKING` → "organic growth is ~0"; `GW_HEAVY` → "one impairment erases book".
  Start the bear from the flags, then go beyond them.
- **The kill fact is usually a base rate.** [—] Most theses die to a known base rate
  (rollups that stop rolling, SaaS that can't cut SBC). Name the base rate, then
  ask why this name escapes it.
