---
name: mungr-dd
description: Run the latticework due diligence (LOOP 2) on a ticker — flag bridge → multi-lens analysis → valuation.json → verifier gates. The umbrella DD command. Triggers on "/mungr-dd", "do a DD on X", "value X", "run the latticework on X".
---

# mungr-dd — the latticework DD

**Loop 2.** "You've got to have models in your head, and you've got to array your
experience onto this latticework of models." Each lens is a mental model; the DD
is the latticework. This is the expensive, interpretive half — and it runs only
on names that cleared `/mungr-circle`.

## What this does

For one ticker: builds the flag briefing, writes the lenses, assembles a
schema-valid `valuation.json`, then refuses to "ship" unless it passes invert +
the gates.

## Steps

1. **Bridge.** See which flags the judgment layer must resolve:
   ```bash
   python3 -c "from harness.deterministic import run_screener; from harness.bridge import required_flag_codes; r=[x for x in run_screener() if x.ticker=='<TICKER>'][0]; print(required_flag_codes(r))"
   ```
   Every flag here MUST be addressed **by name** in a lens, with a fair-value
   impact or an explicit `DATA-GAP`. Silently dropping one is a hard failure.
2. **Lenses.** Write `thesis`, `risk`, `valuation` (a real harness adds segments,
   moat, management, …). Ground every claim in a cited primary-source snippet or
   mark it `DATA-GAP`. Address each briefed flag.
3. **Valuation.** Produce `valuation.json` with `methods[]`, `scenarios`
   (Bear/Base/Bull, in order), `fair_value`, `recommendation`, `flags_addressed`,
   `rationale_long`, `caveats`.
4. **Invert.** Run `/mungr-invert` — the bear case must break the bull story.
5. **Gate.** Validate:
   ```bash
   python3 -c "from harness.deterministic import run_screener; from harness.judgment import write_lenses, assemble_valuation; from harness.gates import quality_rubric; r=[x for x in run_screener() if x.ticker=='<TICKER>'][0]; l=write_lenses(r); print(quality_rubric(r, assemble_valuation(r,l), l).report())"
   ```
   `passed == true` is required. (The whole flow is shown in `demo.py`.)
6. **Record.** Write the packet via `/mungr-lesson` (works for `reject` too).

## Rules

- Think like a buy-side analyst: variant perception, catalyst path, entry
  discipline, explicit pass/continue criteria. Not buy/sell tips.
- Owner earnings, not adjusted EPS. Treat SBC as a real cost.

## Lessons (repo-learned)

- **Strip the acquisition before the multiple.** [ROLL] On `MA_MASKING`, report an
  `organic_rev_growth_estimate` and value EV/Rev on organic — reported growth was
  bought, not earned.
- **Earnouts are debt.** [ROLL] On `EARNOUT_DEBT_LIKE`, add deferred/contingent
  consideration to net debt: `real_net_debt = borrowings + deferred − cash`. It
  routinely understates leverage by a turn.
- **Cash, not earnings, when they diverge.** [ACCR] On `CFO_NI_GAP`, anchor the
  valuation on cash conversion and name the accrual driver; do not value reported
  NI you can't trace to cash.
- **Don't lean on book when it's goodwill.** [GWHV] On `GW_HEAVY`, the tangible-book
  floor is thin; a downside case must assume an impairment, not stated equity.
