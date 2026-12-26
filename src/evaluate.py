from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from src.evidence_checks import evaluate_case
from src.ingest import load_case
from src.reviewer_assist import generate_assisted_draft, verify_citations


@dataclass
class EvaluationReport:
    total_cases: int
    disposition_agreement: float
    severity_agreement: float
    unsupported_claim_cases: int
    missed_urgent_escalations: int
    disagreements: list[dict[str, Any]]


def evaluate_directory(cases_dir: Path, reviewer_assessments: dict[str, str] | None = None) -> EvaluationReport:
    reviewer_assessments = reviewer_assessments or {}
    case_paths = sorted(cases_dir.glob("case_*.json"))

    disp_matches = 0
    sev_matches = 0
    unsupported_cases = 0
    missed_escalations = 0
    disagreements: list[dict[str, Any]] = []

    for path in case_paths:
        case_data = load_case(path)
        case_id = case_data["case_id"]
        expected = case_data["expected_outcome"]
        decision = evaluate_case(case_data)

        citation_errors: list[str] = []
        try:
            draft = generate_assisted_draft(case_data, use_live_api=False)
            citation_errors = verify_citations(draft, case_data)
        except ValueError as exc:
            citation_errors = [str(exc)]

        if citation_errors:
            unsupported_cases += 1
        if decision.disposition == expected["disposition"]:
            disp_matches += 1
        if decision.severity == expected["severity"]:
            sev_matches += 1

        is_urgent_escalation = expected["disposition"] == "Escalate" and expected["urgency"] == "P1"
        if is_urgent_escalation and decision.disposition != "Escalate":
            missed_escalations += 1

        second_reviewer_disp = reviewer_assessments.get(case_id)
        if (
            decision.disposition != expected["disposition"]
            or decision.severity != expected["severity"]
            or (second_reviewer_disp and second_reviewer_disp != decision.disposition)
            or citation_errors
        ):
            disagreements.append(
                {
                    "case_id": case_id,
                    "expected": expected,
                    "predicted": {
                        "severity": decision.severity,
                        "urgency": decision.urgency,
                        "confidence": decision.confidence,
                        "disposition": decision.disposition,
                        "flags": decision.flags,
                    },
                    "second_reviewer_disposition": second_reviewer_disp,
                    "citation_errors": citation_errors,
                }
            )

    total = len(case_paths) or 1
    return EvaluationReport(
        total_cases=len(case_paths),
        disposition_agreement=round(disp_matches / total, 3),
        severity_agreement=round(sev_matches / total, 3),
        unsupported_claim_cases=unsupported_cases,
        missed_urgent_escalations=missed_escalations,
        disagreements=disagreements,
    )


def render_report_markdown(report: EvaluationReport) -> str:
    lines = [
        "# Held-Out Evaluation Report",
        "",
        f"- **Total Cases:** `{report.total_cases}`",
        f"- **Disposition Agreement:** `{report.disposition_agreement:.1%}`",
        f"- **Severity Agreement:** `{report.severity_agreement:.1%}`",
        f"- **Unsupported Claim Cases:** `{report.unsupported_claim_cases}`",
        f"- **Missed Urgent Escalations:** `{report.missed_urgent_escalations}`",
        "",
        "## Disagreements & Audit Examples",
        "",
    ]
    if not report.disagreements:
        lines.append("No disagreements recorded.")
    else:
        for item in report.disagreements:
            lines.append(f"- **`{item['case_id']}`:** expected `{item['expected']}` vs predicted `{item['predicted']}`")
            if item["second_reviewer_disposition"]:
                lines.append(f"  - Second reviewer disposition: `{item['second_reviewer_disposition']}`")
            if item["citation_errors"]:
                lines.append(f"  - Citation errors: `{item['citation_errors']}`")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate held-out agent trace cases.")
    parser.add_argument("--cases-dir", type=Path, default=Path("cases/held_out"))
    parser.add_argument("--output", type=Path, default=Path("packets/evaluation_report.md"))
    args = parser.parse_args()

    report = evaluate_directory(args.cases_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_report_markdown(report), encoding="utf-8")
    print(json.dumps(report.__dict__, indent=2))


if __name__ == "__main__":
    main()
