"""
The gated pipeline — the spine of the harness.

A due diligence is not one call. It is a sequence of phases, and each phase only
opens once the earlier ones are actually finished. You cannot start the deep DD
until the pre-DD work is done; you cannot publish or go deeper until the quality
gate has passed. The pipeline enforces this — a phase run out of order is refused,
not silently skipped.

This is the analyst's real workflow, made explicit:

  screen → route → peers → events → key_facts → pre_assessment   (pre-DD)
        → deep_dd → quality_gate → deeper_dd → publish            (DD + frontier)

`readiness(done)` reports what is finished, what is open now, and what is still
blocked. `require(phase, done)` raises if you try to enter a phase early. This is
the same idea as a build system's dependency graph, applied to research.
"""
from __future__ import annotations
from dataclasses import dataclass

# phase key -> (prerequisite phase keys, what it produces)
PHASES: dict[str, tuple[list[str], str]] = {
    "screen":         ([],                                                "rank universe + emit quality_flags (deterministic)"),
    "route":          (["screen"],                                        "archetype frame + valuation grammar"),
    "peers":          (["route"],                                         "custom peer group, by business model not SIC code"),
    "events":         (["screen"],                                        "8-K / subsequent-events sweep"),
    "key_facts":      (["screen"],                                        "thesis-driving figures from the primary filing"),
    "pre_assessment": (["route", "peers", "events", "key_facts"],         "DD-worthy decision → dd_ready"),
    "deep_dd":        (["pre_assessment"],                                "the lenses + valuation.json"),
    "quality_gate":   (["deep_dd"],                                       "schema + rubric + invert; must pass"),
    "deeper_dd":      (["quality_gate"],                                  "frontier external evidence (replacement value, base rates…)"),
    "publish":        (["quality_gate"],                                  "to research / watchlist with its valuation"),
}

# The two hard gates an analyst should never wave through.
HARD_GATES = {
    "deep_dd": "pre-DD must reach dd_ready before the deep DD starts",
    "deeper_dd": "the quality gate must pass before going deeper or publishing",
}


class GateError(RuntimeError):
    """Raised when a phase is entered before its prerequisites are met."""


def prerequisites(phase: str) -> list[str]:
    return PHASES[phase][0]


def status(phase: str, done: set[str]) -> str:
    if phase in done:
        return "done"
    if all(p in done for p in prerequisites(phase)):
        return "ready"
    return "blocked"


def can_enter(phase: str, done: set[str]) -> tuple[bool, list[str]]:
    missing = [p for p in prerequisites(phase) if p not in done]
    return (not missing, missing)


def require(phase: str, done: set[str]) -> None:
    ok, missing = can_enter(phase, done)
    if not ok:
        note = HARD_GATES.get(phase, "")
        suffix = f" — {note}" if note else ""
        raise GateError(f"cannot enter '{phase}': missing {missing}{suffix}")


def open_now(done: set[str]) -> list[str]:
    return [p for p in PHASES if status(p, done) == "ready"]


@dataclass
class Readiness:
    done: list[str]
    ready: list[str]
    blocked: list[str]

    def report(self) -> str:
        lines = []
        for phase, (prereq, produces) in PHASES.items():
            st = ("done" if phase in self.done
                  else "ready" if phase in self.ready else "blocked")
            mark = {"done": "✓", "ready": "→", "blocked": "·"}[st]
            gate = "  ⟂ HARD GATE" if phase in HARD_GATES and st != "done" else ""
            lines.append(f"  {mark} {phase:<15} {st:<8} {produces}{gate}")
        return "\n".join(lines)


def readiness(done: set[str]) -> Readiness:
    d, r, b = [], [], []
    for phase in PHASES:
        st = status(phase, done)
        (d if st == "done" else r if st == "ready" else b).append(phase)
    return Readiness(done=d, ready=r, blocked=b)


if __name__ == "__main__":
    state: set[str] = set()
    print("empty state — only the funnel is open:")
    print(readiness(state).report())
    try:
        require("deep_dd", state)
    except GateError as e:
        print(f"\nrefused: {e}")
