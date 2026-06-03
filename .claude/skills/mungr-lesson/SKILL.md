---
name: mungr-lesson
description: The learning loop (LOOP 4). Write a reject-inclusive packet for a DD/rejection and fold a reusable lesson into the owning skill so a mistake becomes a permanent check. Triggers on "/mungr-lesson", "record this DD", "capture a lesson", "what did we learn from X".
---

# mungr-lesson — the self-hardening loop

**Loop 4.** "Tell me where I'm going to die, so I never go there." Every DD — and
**every rejection** — becomes a point-in-time packet, and every mistake becomes a
standing check in the skill that should have caught it. This is how the harness
gets less stupid over time.

## What this does

Two moves at the moment of maximum context (right after a DD):

1. Persist a **reject-inclusive packet** with tri-state coverage.
2. Fold a **reusable check** into the owning skill's `## Lessons` section.

## Steps

1. **Packet.** Capture the DD/reject (works for `decision="reject"` too):
   ```bash
   python3 -m harness.memory          # shows the packet + tri-state coverage
   ```
   Record `present` / `absent` / **`unknown`** honestly — a missing tag only counts
   against the name if you actually covered that namespace.
2. **Distill** one reusable, actionable check (not a story). Tag it with the source
   ticker.
3. **Fold it in.** Add the check to the `## Lessons (repo-learned)` section of the
   skill that owns it (`mungr-screen` / `mungr-circle` / `mungr-dd` / `mungr-invert`).
4. The check now runs automatically on the next call to that skill.

## Rules

- Record rejects with the same rigor as buys. Buy-only memory is survivorship bias.
- `unknown` ≠ `absent`. Collapsing them is how you fool yourself into "none of my
  picks had governance issues".
- A lesson that isn't folded into a skill is a lesson you'll relearn the hard way.

## Lessons (repo-learned)

- **Capture at max context.** [—] Write the lesson immediately after the DD, while
  the reasoning is loaded — not in a weekly review when the detail is gone.
- **One check, one home.** [—] Each lesson belongs to exactly one skill (the one
  that should have caught it). Don't scatter the same check across skills.
- **Negative evidence is the asset.** [SBCX] The reject of an over-dilutive name is
  worth as much as a buy — it calibrates the `SBC_HEAVY` threshold for next time.
