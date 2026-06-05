# Mungr — Full Conceptual Architecture

*Distilled from the original conceptual swimlane diagram and a production implementation.*

---

## The central law

> **Everything that can be decided by rules is done deterministically. The LLM layer is for narrative and interpretation — never for scoring or filtering.**

Three properties follow from this single rule:

- **Reproducible** — same universe + data → same ranking, every time. Drift is confined to the judgment layer, where it is expected and versioned.
- **Cheap** — LLM calls touch only the ~10–50 names that survive the funnel, not the ~3,000 in the universe. Cost scales with depth, not breadth.
- **Auditable** — every score traces to a Python rule or a config threshold; every LLM judgment cites a filing snippet or emits an explicit `DATA-GAP`.

---

## The model: three loops + a learning meta-loop

The funnel (selection → DD → rating → monitoring → re-rating) is not a pipeline; it is a control system.

```
 LOOP 1 · FUNNEL              LOOP 2 · JUDGMENT (gated)              LOOP 3 · MAINTENANCE
 universe                     ┌─ circle-of-competence gate ──┐        monitor (drift, stale)
   │ deterministic screen      │   (abstain → manual/pass)   │            │
   ▼                           ▼                             │            ▼
 ranked candidate ──────────►  pre-DD payload                │        new info → addendum
                               (route·peers·events·keyfacts) │            │  (re-rate, no re-DD)
                               ▼  → dd_ready  ⟂ gate          │            ▼
                               deep DD (4 lenses + valuation) │        sell / hold / add
                               ▼                              │            │
                               invert + quality gate  ⟂ gate  │            ▼
                               ▼ (pass)                        │        realized outcome
                               deeper dive (frontier evidence) │            │
                               ▼                              │            │
                               publish → short/pass/watch/long┘            │
                                                                           │
 LOOP 4 · LEARNING  ◄──── outcomes + lessons ◄─────────────────────────────┘
   (a) re-weight selection      (b) harden the DD skills
```

---

## The gated pipeline (Loop 2 in detail)

Phases form a build-system dependency graph. An out-of-order phase is refused, not skipped.

```
screen → route → peers → events → key_facts → pre_assessment   (pre-DD)
      → deep_dd → quality_gate → deeper_dd → publish            (DD + frontier)
                  ⟂ HARD GATE                ⟂ HARD GATE
```

`harness/pipeline.py` (and `pipeline/build_work_queue.py` in a full implementation) own this graph. `dd_ready` is the signal that all pre-DD phases completed; `quality_gate` (schema + rubric + invert) must pass before deeper_dd or publish are unblocked.

---

## Data sources — the pluggable edge

The harness reads from a `DataSource` protocol (`harness/sources.py`), not a hard-coded file.

```python
class DataSource(Protocol):
    def universe(self) -> list[dict]: ...
    def fundamentals(self, ticker: str) -> dict: ...
```

A real setup merges feeds with `MergedSource`: universe from one, fundamentals from another, quotes from a third. The ranking logic, quality flags, flag bridge, and gates are feed-agnostic. A full implementation wires in three concrete sources:

| Source | What it provides | Key files |
|---|---|---|
| **SEC EDGAR** (free, no key) | 10-K/10-Q filings text + XBRL facts + 8-K events | `fetch_filings.py`, `fetch_edgar_submissions.py`, `sec_client.py` |
| **yfinance / quotes vendor** | Current price, trailing/forward PE, consensus estimates, market cap | `fetch_quotes.py`, `fetch_quotes_cache.py` |
| **Damodaran industry tables** | Industry-median multiples, beta, WACC, governance, reinvestment rates | `pipeline/data/_external/damodaran/` |

---

## EDGAR data transformation → custom-type screener

This is the full journey from raw SEC filing to a ranked, archetype-classified screener row.

### Step 1 — Universe bootstrap
```
fetch_universe.py → _universes/r3k_live.json
```
~3,000 US names. Each row has: ticker, CIK, name, market cap, sector, SIC code.

### Step 2 — XBRL fact extraction
```
SEC EDGAR /api/xbrl/companyfacts/CIK{n}.json
  → build_dataset.py
  → data/<TICKER>/dataset.json
```
`dataset.json` holds multi-quarter income / balance / cash-flow arrays extracted from XBRL tags: revenue, gross profit, operating income, net income, CFO, capex, goodwill, intangibles, total assets, total equity, debt, accounts receivable, inventory, accounts payable, SBC, diluted shares, EPS, etc. It is the *primary fact spine* — all deterministic checks derive from it.

### Step 3 — Filing text download
```
fetch_filings.py TICKER
  → data/<TICKER>/YYYY-QN_10-K_<accession>.md
  → data/<TICKER>/YYYY-QN_10-Q_<accession>.md
```
EDGAR HTML → BeautifulSoup → html2text → markdown. Risk Factors, MD&A, segment notes, related-party notes, and footnotes are all preserved in plain text for the LLM lenses.

### Step 4 — 8-K / event sweep
```
fetch_edgar_submissions.py → _sec/submissions/CIK{n}.json
detect_corporate_actions.py → data/<TICKER>/corporate_actions.json
```
All recent 8-Ks are parsed for form items (merger announcements, CFO changes, restatements, covenant waivers, going-concern notices) and severity-tagged.

### Step 5 — External non-financial datasets
```
pipeline/data/_external/
  usaspending/          USAspending.gov federal contract awards
  nhtsa/                NHTSA vehicle recall campaigns (POTAFF units)
  openfda/              openFDA 510(k) clearances, device recalls, drug adverse events
  clinicaltrials/       ClinicalTrials.gov trial pipeline (phase, status, whyStopped)
  damodaran/normalized/ Damodaran industry-average multiples (annual)
```
All sources use a fuzzy name-match (`match_name` field). Match quality is uncertain — the LLM is required to sanity-check `match_name` vs `company_name` before treating any signal as load-bearing. If implausible: "EXTERNAL MATCH IMPLAUSIBLE — ignored."

### Step 6 — Metric screener (universe-wide, pre-DD)
```
build_metric_screener.py → _metric_screener.json
```
Runs on the entire universe. For each name it:
1. Applies the **metric router** (8 archetypes — see below) to classify the business and pick the right valuation frame
2. Computes 40+ deterministic metrics from `dataset.json` + quotes
3. Emits `pre_dd_quality_flags` (cheap, early-warning subset: `CFO_NI_GAP`, `GW_HEAVY`)
4. Scores and ranks names within each archetype bucket
5. Builds an `opportunity_frame` with subscores: valuation · quality · balance_sheet · setup · trust · floor · growth

The output (`screener_row.json` per ticker, `_metric_screener.json` universe-wide) is the deterministic spine every subsequent stage reads.

### Step 7 — Metric router (8 archetypes)

The router classifies each name before any valuation work. Primary archetypes:

| Archetype | Valuation anchor | Forbidden lenses | Notes |
|---|---|---|---|
| `ASSET_LIGHT_GROWTH` | EV/Rev, Rule-of-40 | P/BV | SaaS, marketplaces |
| `MATURE_COMPOUNDER` | EV/EBITDA, P/E | EV/Rev | FCF-generative industrials |
| `ASSET_HEAVY` | EV/EBITDA, P/BV | EV/Rev | Capital-intensive; TBV floor meaningful |
| `FINANCIAL` | P/BV, P/E (ROE) | EV/EBITDA, EV/Rev | Banks, BDCs, insurance |
| `TURNAROUND` | EV/Sales, normalized EBITDA | P/E (loss-making) | Distressed, recovery path |
| `SPECULATIVE` | DCF (optionality), EV/Rev | P/E, EV/EBITDA | Pre-profit, clinical, exploration |
| `HOLDING_CONGLOMERATE` | SOTP (sum of parts) | Blended multiples | Multi-segment; per-segment peer medians |
| `GENERIC` | EV/EBITDA fallback | — | Low-confidence; LLM must justify anchor |

A `valuation_grammar` block is produced: primary lens, secondary lenses, forbidden lenses, required normalizations. This is injected into every LLM valuation prompt as a **binding** constraint.

### Step 8 — Quality flags (post-DD, full set)
```
build_screener.py → screener_row.json, _screener.json
```
Runs after `dataset.json` and `valuation.json` exist. Computes the full 24-flag catalogue:

| Flag | Trigger | Owning lens |
|---|---|---|
| `MA_MASKING` | Goodwill +≥50% YoY AND rev +≥15% | valuation |
| `GW_HEAVY` | GW+intangibles ≥40% of assets | valuation |
| `EARNOUT_DEBT_LIKE` | Deferred/contingent consideration ≥$5M | valuation |
| `Q_REV_DECEL` | Latest-Q revenue YoY <0 | thesis+valuation |
| `Q_OP_COLLAPSE` | Latest-Q op-income YoY ≤-30% | thesis+valuation |
| `CFO_NI_GAP` | TTM CFO/NI <0.7 | risk+valuation |
| `AR_OUTPACING_REV` | AR YoY >1.5× rev YoY AND ≥15% | risk |
| `INVENTORY_BUILD` | Inventory YoY >1.5× rev YoY AND ≥15% | risk |
| `PAYABLES_STRETCH` | AP YoY > max(rev YoY×1.5, 25%) | risk |
| `SBC_HEAVY` | SBC >15% of revenue | valuation |
| `CAPEX_UNDERINVEST` | Capex/rev <1.5% AND TTM rev >$50M | thesis+valuation |
| `INTEREST_COVERAGE_THIN` | EBIT/interest <3× | risk+valuation |
| `SHARE_COUNT_CREEP` | Diluted shares +≥5% YoY, no M&A | valuation |
| `TTM_CASH_BURN` | TTM CFO <0 | risk+valuation |
| `NET_DEBT_PRESSURE` | Real net debt positive, debt/cash high | risk+valuation |
| `NEGATIVE_EQUITY` | Book equity <0 | risk+valuation |
| `BS_FINANCIAL_DISTORTION` | yfinance cash ≥2× filing cash, gap ≥$100M | risk+valuation |
| `CONSENSUS_OPTIMISTIC` | Trailing PE / forward PE ≥2.5× | thesis+valuation |
| `EARNINGS_NON_OPERATING` | Net income >0 AND op income ≤0 | valuation |
| `DILUTION_OVERHANG` | Anti-dilutive excluded shares ≥10% of SO | valuation |
| `WARRANT_LIABILITY` | Warrant/deriv liability >$0.1M | risk+valuation |
| `DSO_CREEP` | DSO ≥60 days AND ≥+25% YoY | risk |
| `MOS_UNVERIFIED` | Derived: MA_MASKING OR EARNOUT_DEBT_LIKE OR CFO_NI_GAP | valuation |

When `MOS_UNVERIFIED` fires, `composite_score` is haircut ×0.7 (`composite_score_unadjusted` preserved).

Single source of truth: `pipeline/quality_flags_catalog.json` (loaded via `quality_flags.py`).

---

## The flag bridge (the seam)

```
 DETERMINISTIC LAYER                  SEAM                    JUDGMENT LAYER
 ┌─────────────────────┐     ┌──────────────────────┐     ┌──────────────────────┐
 │ screener_row.json   │     │  🚩 FLAG BRIDGE       │     │ thesis lens          │
 │ quality_flags[]     │────►│  render_flag_         │────►│ segments_narrative   │
 │ MA_MASKING, SBC_…   │     │    briefing()         │must │ risk_delta           │
 │ triggering numbers  │     │  flags + numbers      │addr │ valuation_triangulate│
 └─────────────────────┘     │  → owning lens prompt │────►│ /dd-call (transcripts│
                             └──────────────────────┘     └──────────────────────┘
```

`render_flag_briefing()` in `llm_lenses.py` reads `screener_row.json`, takes every present flag + triggering numbers, and injects a **🚩 DETERMINISTIC FLAG BRIEFING** block at the top of every owning lens prompt. The LLM **must address every flag by name** in its output. `verify_lens_coverage()` checks that it did.

A silent skip is *the* failure mode — institutionalised after a DD shipped with 84% headline MoS that collapsed to ~5% when these checks were applied.

---

## LLM lenses — all five

Each lens is a structured prompt built by `build_prompts()` in `llm_lenses.py`. Every prompt begins with a deterministic header stack:

```
COMPANY CONTEXT briefing       ← deterministic; LLM may not silently override
OPPORTUNITY FRAME briefing     ← bucket, subscores, DD questions
METRIC ROUTER briefing         ← archetype, scoring recipe, high-severity flags
DAMODARAN INDUSTRY CONTEXT     ← industry-median priors as a reference, not company facts
CURATED PEER GROUP             ← peer_multiples.json, per-segment medians for SOTP
🚩 FLAG BRIEFING               ← every quality_flag + triggering numbers
🌐 EXTERNAL DATASETS BRIEFING  ← USAspending / NHTSA / openFDA / ClinicalTrials (if fetched)
```
Only then comes the lens-specific task.

### Lens 1 — `thesis`
One paragraph: the dominant driver, variant perception vs market pricing, 12-month catalyst path, and the single fact that kills the thesis. Mandatory checks: is revenue growth organic or M&A-driven? Is the latest quarter materially worse than TTM?

### Lens 2 — `segments_narrative`
Structured narrative per reporting segment: mix shifts over 8 quarters, renames/splits, margin profiles, concentration risk (any customer/geography >15%), and which segment can move estimates over 12 months, tied to a specific catalyst.

### Lens 3 — `risk_delta`
Diff of the Risk Factors section between the two most recent filings. Output: new risks, removed risks, materially changed risks. Cross-checks external dataset signals against filing disclosures — a NHTSA recall wave absent from Risk Factors is itself flagged as an omission. Adds a 12-month event calendar and liquidity/crowding assessment.

### Lens 4 — `valuation_triangulation`
Fair-value triangulation using the binding **valuation grammar** from the metric router. Methods weighted per archetype (SOTP · EV/EBITDA · P/E · tangible-book floor). Must run 10 mandatory DD quality checks (organic vs reported revenue, earnouts as debt, single-quarter trajectory, structural disruption, M&A history, tangible book reality, liquidity red flags, external data crosscheck, DSO, dilution overhang). Outputs bear/base/bull scenarios, weighted fair value, and a 12-month expected-return bridge. Writes `valuation.json` (schema-gated).

### Lens 5 — `/dd-call` (earnings call sentiment analysis)
Built from `build_transcript_signals.py` + the `/dd-call` skill. Two-stage:
1. **Deterministic** (`build_transcript_signals.py`): downloads earnings call transcripts via `fetch_transcripts.py`, tokenises each call, applies the Loughran-McDonald financial sentiment lexicon (positive / negative / uncertainty / litigious / constraining / modal word lists). Emits `transcript_signals.json` per ticker with: net-sentiment ratio, hedge-density, temporal-density, prepared vs Q&A tonal shift, sequential sentiment trend across last 4 calls.
2. **LLM** (`/dd-call`): interprets the transcript signals alongside the filing text. Must not recompute the features — those are deterministic. Focuses on: management tone vs numbers, guidance language vs actual trajectory, specific hedging patterns around guidance, analyst pushback, notable Q&A omissions.

---

## Pre-DD payload (before the deep DD)

Before `deep_dd` can start, the `dd_ready` gate requires these phases complete:

| Phase | What it builds | Key artifact |
|---|---|---|
| `route` | Archetype + valuation grammar | `_dd_prime/<TICKER>.json` → `pipeline_route` |
| `peers` | Custom peer group by business model (not SIC) | `peer_multiples.json` |
| `events` | 8-K event sweep + corporate action detection | `corporate_actions.json` |
| `key_facts` | Thesis-driving figures extracted from primary filing | `key_facts.json` |
| `pre_assessment` | DD-worthy decision + explicit data-gap list | `pre_dd_assessment.json` → `dd_ready: true/false` |

The `key_facts` phase anchors the DD on the primary SEC filing, not on `dataset.json` (which can diverge from actuals via yfinance data-quality issues). The `pre_assessment` produces an explicit list of gaps the deep DD must close.

The `/dd-moat`, `/dd-mgmt`, `/dd-var` skills also run in this phase for moat classification, management background web-search, and variant/variant-perception analysis.

---

## Valuation output — schema contract

`valuation.json` must pass a hard schema before `quality_gate` can proceed:

```json
{
  "methods": [
    { "name": "EV/EBITDA", "weight": 0.35, "value": 18.40 },
    ...
  ],
  "scenarios": {
    "bear": { "fair_value": 9.20, "narrative": "..." },
    "base": { "fair_value": 14.50, "narrative": "..." },
    "bull": { "fair_value": 22.10, "narrative": "..." }
  },
  "fair_value": 14.50,
  "margin_of_safety_pct": 28.3,
  "catalysts": ["..."],
  "falsifiers": ["..."]
}
```

`validate_valuation.py` refuses to pass a schema fault. `dd_quality_rubric.py` applies a hard `passed == true` rubric (checks flag coverage, scenario completeness, falsifier presence). Only then does `publish` run.

---

## Signals engine — buy/add/watch zones

`signals_engine.py` translates the published DD into entry discipline. After `publish`, `build_signals.py` writes `signals.json` per ticker.

```
Status priority (first matching rule wins):
    STALE > DATA_GAP > NO_TOUCH > BUY_ZONE > ADD_ZONE > WATCH
```

- **BLOCKING_FLAGS** (`MA_MASKING`, `EARNOUT_DEBT_LIKE`, `CFO_NI_GAP`, `MOS_UNVERIFIED`, `EARNINGS_NON_OPERATING`, `DILUTION_OVERHANG`, `WARRANT_LIABILITY`, `BS_FINANCIAL_DISTORTION`, `CONSENSUS_OPTIMISTIC`) veto BUY/ADD — the FV itself is unreliable.
- **SPECULATIVE_FLAGS** force the SPECULATIVE risk band, raising the required MoS to 40%.
- MoS thresholds by band: LOW=15%, MEDIUM=25%, HIGH/SPECULATIVE=40%.
- `NO_TOUCH` when downside floor (bear scenario) < -35% from current price.
- `ADD_ZONE` when in BUY_ZONE but already positioned — uses a tighter buffer.

`mos_risk_band` and `mos_risk_skew` (bull/bear spread) are deterministic screener fields, not LLM outputs.

---

## Maintenance loop (Loop 3)

Once a name has a DD, new information is processed through the already-corrected lens:

- `price_drift_pct_since_dd` and `mos_drift_pct` are computed on every screener refresh
- `dd_stale` fires when DD is older than 90 days (or 45 days for high-velocity names)
- New information → `/dd-addendum` (re-rate without re-running the full pipeline)
- `dd_stale` or a material event → full re-DD triggered

Bayesian updating operationalised: expensive prior computed once, cheap updates on top.

---

## Learning meta-loop (Loop 4)

Two feedback signals close the system:

### (a) Lessons → harness
Every deep DD ends with a mandatory retro at maximum context. `dd_lessons.py` logs each lesson. Each lesson is folded into the relevant skill file (`/dd-route`, `/dd-eq`, etc.) as a permanent, auto-applied check. A one-off observation becomes a standing rule. This is online learning of the *harness*, not the model — the harness measurably improves without retraining.

### (b) Outcomes → priors
`dd_packet.py` writes every DD — including rejections — as a point-in-time evidence packet. Controlled tags distinguish `absent` (we checked, nothing there) from `unknown` (namespace never covered) — survivorship and false-absence guards built into the memory layer. `cohort_engine.py` joins forward returns back to the evidence packets (tri-state coverage). `cohort_registry.json` holds cohort definitions. Forward-return data feeds back into archetype weights (Loop 4 → Loop 1), turning the funnel from a fixed prior into a learning one.

---

## Red-team / invert layer

`harness/redteam.py` and the `mungr-invert` skill implement a structural adversary. After the deep DD, an invert pass must attack the base case before `quality_gate` can pass. The invert lens is not optional — it is a hard node in the quality gate. A DD that cannot survive its own falsifiers does not publish.

---

## Full artifact map

| Conceptual node | Layer | Artifact |
|---|---|---|
| Universe → ranked candidate | DET | `_universes/r3k_live.json` · `_metric_screener.json` |
| Metric router (8 archetypes) | DET | `build_metric_screener.py` · `information_route.py` · `screener_row.json` → `metric_router` |
| Quality flags — pre-DD | DET | `pre_dd_quality_flags` in `_metric_screener.json` |
| Quality flags — post-DD (full 24) | DET | `screener_row.json` → `quality_flags[]` · `quality_flags_catalog.json` |
| Flag bridge | DET→LLM | `render_flag_briefing()` in `llm_lenses.py` |
| EDGAR filings text | DET | `data/<TICKER>/*.md` (HTML→markdown) |
| External non-financial signals | DET | `_external/{usaspending,nhtsa,openfda,clinicaltrials}/` |
| Transcript signals (earnings calls) | DET | `transcript_signals.json` (Loughran-McDonald) |
| Damodaran industry priors | DET | `_external/damodaran/normalized/industry_dataset_panel.json` |
| Archetype valuation grammar | DET | `pipeline_route.valuation_grammar` in `_dd_prime/<TICKER>.json` |
| Custom peer group | DET+LLM | `peer_multiples.json` · `/dd-peers` skill |
| 8-K / event sweep | DET+LLM | `corporate_actions.json` · `/dd-events` skill |
| Key-facts extraction | LLM | `key_facts.json` · `/dd-keyfacts` skill |
| Pre-DD assessment | LLM | `pre_dd_assessment.json` · `/dd-assess` skill |
| Thesis lens | LLM | `lenses/thesis.md` |
| Segments narrative lens | LLM | `lenses/segments_narrative.md` |
| Risk-delta lens | LLM | `lenses/risk_delta.md` |
| Valuation triangulation lens | LLM | `lenses/valuation_triangulation.md` · `valuation.json` |
| Earnings call sentiment lens | DET+LLM | `transcript_signals.json` → `/dd-call` → `lenses/call.md` |
| Invert / red-team lens | LLM | `mungr-invert` skill · quality gate input |
| Schema gate | DET | `validate_valuation.py` |
| Quality rubric gate | DET | `dd_quality_rubric.py` (hard `passed == true`) |
| Publish gate | DET | `finalize_dd.py` (refuses on schema fault) |
| Deeper dive / frontier evidence | LLM | `evidence_external.json` · `/dd-deeper` · `/dd-evidence` |
| Signals / entry discipline | DET | `signals_engine.py` → `signals.json` |
| Drift & staleness tracking | DET | `price_drift_pct_since_dd`, `dd_stale` in screener |
| Addendum (re-rate) | LLM | `/dd-addendum` |
| Lessons → harness | LLM | `dd_lessons.py` → skill `## Lessen` sections |
| Reject-inclusive evidence ledger | DET+LLM | `dd_packet.py` · `cohort_engine.py` (tri-state coverage) |
| Outcomes → priors | DET | `cohort_registry.json` · `signal_correlation.py` |

---

## What is distinctive (vs prior art)

All individual components exist. The composition is unusual:

1. **The boundary as a law + a bridge object.** Not prompt discipline — `render_flag_briefing()` is the enforcement. "Address every flag by name" is a contract verified in code by `verify_lens_coverage()`.
2. **Self-hardening skills.** Each DD folds a reusable check into a version-controlled skill. The harness improves without retraining a model.
3. **Reject-inclusive memory with tri-state coverage.** Rejections are written with the same rigor as buys. `absent` ≠ `unknown`. Survivorship bias and false-absence guards are in the memory layer.
4. **Single-operator, local, fully auditable.** No database, no cloud, no auth. CLI artifacts are the contract. Institutional rigor at one-person operability.

---

*Every artifact named above exists in a production implementation at the time of writing. The mungr repo ships a minimal runnable skeleton (`demo.py`) that demonstrates the boundary, the pipeline gating, and the pluggable data-source interface.*
