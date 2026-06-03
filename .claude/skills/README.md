# Mungr skills

One lightweight, repo-grounded command per judgment step. Each is callable with
just a ticker (e.g. `/mungr-dd ROLL`) instead of a long prompt, and each is
**repo-grounded**: it pulls the truth from the repo first (the deterministic
screen row + flags), then judges with *cite-or-DATA-GAP*.

| Skill | Loop | Munger idea |
|---|---|---|
| `mungr-screen` | 1 · funnel | worldly wisdom starts with the numbers |
| `mungr-ready` | spine · gate | know where you stand before you act |
| `mungr-circle` | 2 · gate | circle of competence |
| `mungr-dd` | 2 · judgment | latticework of mental models |
| `mungr-invert` | 2 · gate | invert, always invert |
| `mungr-deeper` | 2 · frontier | the work past the desk valuation |
| `mungr-lesson` | 4 · learning | "tell me where I'm going to die, so I never go there" |

The phases are **gated**: `mungr-ready` shows what is open, and the harness
refuses a phase entered before its prerequisites are done. Order:
`screen → route → peers → events → key_facts → pre_assessment → deep_dd →
quality_gate → deeper_dd → publish`.

## The self-hardening loop

Every skill has a **`## Lessons (repo-learned)`** section: concrete, reusable
checks distilled from earlier DDs, each tagged with its source. The agent applies
them on the next call. After a DD, `mungr-lesson` captures a new lesson and folds
it into the owning skill — so a one-off mistake becomes a permanent check and
does not recur. This is online learning of the *harness*, not the model.

## Cross-agent portability — "finds" ≠ "loads"

- **Claude Code** loads these as `/slash` commands automatically and applies their
  `## Lessons` checks.
- **Codex / Gemini / other agents** do not implement the slash-command spec. They
  must **read the relevant `SKILL.md` and follow it** — it is plain prose plus
  `python3 …` calls, nothing Claude-specific. Open the SKILL.md before the step.

> These shipped skills are a teaching template. The `## Lessons` entries reference
> the synthetic demo tickers (ROLL, GWHV, …) and are illustrative — replace them
> with your own as you do real DDs.
