from __future__ import annotations  # Defer annotation evaluation for clean typing.

from pathlib import Path  # Locate held-out JSON fixtures relative to repo root.
import pytest  # Pytest parametrization and assertions.

from src.evidence_checks import evaluate_case  # Deterministic triage rule engine.
from src.ingest import build_timeline, load_case  # Fixture loader and timeline builder.

HELD_OUT_DIR = Path(__file__).resolve().parent.parent / "cases" / "held_out"  # Reserved evaluation fixtures.
HELD_OUT_FILES = sorted(HELD_OUT_DIR.glob("case_*.json"))  # Discover held-out cases deterministically.


@pytest.mark.parametrize("case_path", HELD_OUT_FILES, ids=lambda p: p.stem)  # One test per held-out case.
def test_held_out_case_matches_expected(case_path: Path) -> None:
    case_data = load_case(case_path)  # Load held-out case JSON.
    timeline = build_timeline(case_data)  # Verify timeline ordering succeeds.
    decision = evaluate_case(case_data)  # Run deterministic triage rules.

    expected = case_data["expected_outcome"]  # Reference label embedded in fixture.
    assert timeline, f"{case_path.name} produced an empty timeline"
    assert decision.disposition == expected["disposition"]
    assert decision.severity == expected["severity"]
    assert decision.urgency == expected["urgency"]