---
name: mungr-deeper
description: Run the frontier deeper dive after the deep DD passes its gate — the external evidence the filings can't provide. Triggers on "/mungr-deeper", "deeper dive on X", "what's the real story on X".
---

# mungr-deeper — the frontier dive

The deep DD values a business from its filings. The deeper dive answers what the
filings can't, and it runs only after the quality gate has passed — there's no
point chasing channel checks on a thesis that hasn't survived its own bear case.

## What this does

Works a checklist of external questions, each resolved by a real outside source or
left as an explicit `DATA-GAP`. This is the work that separates a desk valuation
from a position you'd actually size.

## Steps

1. Confirm the gate is open (the quality rubric passed) — `/mungr-ready`.
2. Pull the checklist:
   ```bash
   python3 -c "from harness.deeper import frontier_checklist, open_gaps; c=frontier_checklist('<TICKER>'); [print(x['item'],'—',x['question']) for x in c]; print('gaps:', open_gaps(c))"
   ```
3. Resolve each item against an external source (cite it) or mark `DATA-GAP`:
   - **replacement_value** — rebuild cost of the asset base
   - **owner_base_rates** — how comparable owners/operators actually did
   - **insider_decode** — insider transactions, net of 10b5-1 plans
   - **regulatory_docket** — open legal/regulatory matters the filings underweight
   - **channel_check** — customers, suppliers, competitors
   - **related_party** — arrangements that re-rate earnings quality
4. If the deeper dive changes the valuation, update `valuation.json` and re-clear
   the quality gate before re-publishing.

## Rules

- A `DATA-GAP` is an honest answer; a confident guess is not. Leave it open.
- The deeper dive can downgrade a name. That is a feature — it's cheaper to kill a
  thesis here than in the portfolio.

## Lessons (repo-learned)

- **Replacement value caps the bull.** [—] For asset-heavy names, what it costs to
  rebuild bounds a credible upside; anchor there before trusting a peer multiple.
- **Decode insider buys before crediting them.** [—] A scheduled 10b5-1 sale isn't a
  signal; an unscheduled open-market buy at a cycle low is. Separate the two.
