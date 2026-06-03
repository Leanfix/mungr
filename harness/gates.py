"""
VERIFIER GATES — a DD cannot be "done" with a broken or unverified output.

Three hard gates sit between a written DD and a published rating. They are all
DETERMINISTIC (back on the cheap, reproducible side of the law): a schema
contract, a quality rubric, and — implicitly — the publication step that refuses
to run if either fails.

The most important rubric check is `every_flag_addressed`: it enforces the flag
bridge. If the deterministic layer fired a flag and the LLM never mentioned it
by name, the DD FAILS here. This is the structural antidote to confident-but-
wrong narratives.

Gates catch *structural* failures (broken schema, dropped flag, stale DD). They
do NOT catch a plausible-but-wrong story that respects every flag — that is what
an adversarial red-team lens is for (a good next thing to build).
"""
from __future__ import annotations
from dataclasses import dataclass

from harness.deterministic import ScreenRow
from harness.bridge import required_flag_codes


# --------------------------------------------------------------------------- #
# Gate 1 — schema contract. The dashboard/consumer reads these fields directly,
# so an off-schema valuation crashes the consumer. This IS the contract.
# --------------------------------------------------------------------------- #
def validate_valuation(v: dict) -> list[str]:
    errors: list[str] = []
    for key in ("ticker", "methods", "scenarios", "fair_value",
                "recommendation", "flags_addressed", "rationale_long"):
        if key not in v:
            errors.append(f"missing top-level key: {key}")

    for i, m in enumerate(v.get("methods", [])):
        for k in ("name", "weight_pct", "value_per_share_usd", "rationale"):
            if k not in m:
                errors.append(f"methods[{i}] missing '{k}'")

    scen = v.get("scenarios", [])
    if [s.get("name") for s in scen] != ["Bear", "Base", "Bull"]:
        errors.append("scenarios must be exactly Bear, Base, Bull in order")

    fv = v.get("fair_value", {})
    if "value_per_share_usd" not in fv or "margin_of_safety_pct" not in fv:
        errors.append("fair_value needs value_per_share_usd + margin_of_safety_pct")
    return errors


# --------------------------------------------------------------------------- #
# Gate 2 — quality rubric. Hard checks; `passed` must be True.
# --------------------------------------------------------------------------- #
@dataclass
class RubricResult:
    passed: bool
    checks: dict[str, bool]
    missing_flags: list[str]

    def report(self) -> str:
        lines = [f"  rubric.passed = {self.passed}"]
        for name, ok in self.checks.items():
            lines.append(f"    [{'PASS' if ok else 'FAIL'}] {name}")
        if self.missing_flags:
            lines.append(f"    dropped flags: {', '.join(self.missing_flags)}")
        return "\n".join(lines)


def quality_rubric(row: ScreenRow, valuation: dict,
                   lenses: dict[str, str]) -> RubricResult:
    schema_ok = not validate_valuation(valuation)

    required = required_flag_codes(row)
    lens_blob = "\n".join(lenses.values())
    missing = [c for c in required if c not in lens_blob]
    flags_ok = not missing

    has_falsifier = "kill" in lens_blob.lower() or "bear" in lens_blob.lower() \
        or any(s["name"] == "Bear" for s in valuation.get("scenarios", []))

    checks = {
        "valuation_schema_valid": schema_ok,      # hard, no escape
        "every_flag_addressed_by_name": flags_ok,  # enforces the bridge
        "has_falsifier_or_bear_case": has_falsifier,
        "recommendation_present": bool(valuation.get("recommendation")),
    }
    return RubricResult(passed=all(checks.values()), checks=checks,
                        missing_flags=missing)
