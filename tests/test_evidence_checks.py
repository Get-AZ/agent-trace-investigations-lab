from __future__ import annotations  # Defer annotation evaluation for clean typing.

from pathlib import Path  # Locate starter JSON fixtures relative to repo root.
import pytest  # Pytest parametrization and assertions.

from src.evidence_checks import evaluate_case  # Deterministic triage rule engine.
from src.ingest import build_timeline, load_case  # Fixture loader and timeline builder.

STARTER_DIR = Path(__file__).resolve().parent.parent / "cases" / "starter"  # Starter fixture directory.
CASE_FILES = sorted(STARTER_DIR.glob("case_*.json"))  # Discover all starter cases deterministically.


@pytest.mark.parametrize("case_path", CASE_FILES, ids=lambda p: p.stem)  # Run one test per case file.
def test_starter_case_disposition_matches_expected(case_path: Path) -> None:
    case_data = load_case(case_path)  # Load JSON case payload.
    timeline = build_timeline(case_data)  # Build sorted timeline to verify no parse/sort errors.
    decision = evaluate_case(case_data)  # Compute deterministic severity, urgency, confidence, disposition.

    expected = case_data["expected_outcome"]  # Reference label embedded in fixture.
    assert timeline, f"{case_path.name} produced an empty timeline"  # Guard against missing records.
    assert decision.disposition == expected["disposition"]  # Verify primary enforcement disposition.
    assert decision.severity == expected["severity"]  # Verify policy severity band.
    assert decision.urgency == expected["urgency"]  # Verify response urgency tier.