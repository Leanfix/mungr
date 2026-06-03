---
name: mungr-circle
description: The circle-of-competence gate (LOOP 2 entry). Decide whether the harness can competently judge a name before spending a DD on it — otherwise abstain or route to manual. Triggers on "/mungr-circle", "can we judge X", "is X in our circle", "should we DD X".
---

# mungr-circle — circle of competence

**Loop 2, the gate.** "Knowing what you don't know is more useful than being
brilliant." Before any DD, decide honestly: **can this harness competently
evaluate this name?** A confident-but-shallow DD on a name outside the circle is
worse than no DD — it launders ignorance into a rating.

## What this does

Routes a candidate to one of three outcomes:

- **proceed** — the data spine covers this name and the archetype frame fits.
- **manual** — the harness can't parse it (e.g. a foreign issuer filing 20-F/6-K
  instead of 10-Q/10-K), so a human does it by hand.
- **abstain/pass** — too far outside competence to judge well; skip it.

## Steps

1. Pull the screen row + archetype:
   ```bash
   python3 -m harness.deterministic | grep <TICKER>
   ```
2. Check the **frame fit**. Does the assigned archetype (`compounder` / `value` /
   `acquirer`) actually describe the business? If the classifier fell back to a
   generic frame, refine it before DD.
3. Check **coverage**. Is the data spine able to value this name, or is it a
   special case (financials, pre-revenue, foreign issuer, holdco/SOTP)?
4. Decide: `proceed` → `/mungr-dd` · `manual` → hand to a human · `abstain` →
   record via `/mungr-lesson` with decision=pass.

## Rules

- Abstaining is a valid, *good* outcome. Record it; it is evidence (see the
  reject-inclusive ledger in `harness/memory.py`).
- "Unknown" is not "absent". If you never covered a namespace, say so — don't
  assume the risk isn't there.

## Lessons (repo-learned)

- **Foreign issuers fail silently.** [—] A name that files 20-F/6-K won't parse on a
  US-GAAP spine. Detect and route to `manual` rather than producing a broken
  dataset. This is the single most common false-confidence trap.
- **A generic frame is a yellow flag.** [GWHV] When the router can't decide between
  `acquirer` and `value`, the valuation grammar is ambiguous — pin the frame here,
  before the DD inherits the confusion.
- **Holdcos need SOTP, not a multiple.** [—] If the business is a holding company,
  the single-multiple frame is wrong by construction; abstain unless you can do a
  sum-of-the-parts.
