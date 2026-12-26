from __future__ import annotations  # Defer annotation evaluation.

import argparse  # Parse CLI arguments for case input and output path.
from pathlib import Path  # Handle file paths cleanly.

from src.evidence_checks import evaluate_case  # Compute triage decision and flags.
from src.ingest import build_timeline, load_case  # Load and order source records.


def render_markdown_packet(case_path: Path) -> str:
    case_data = load_case(case_path)  # Read synthetic case JSON.
    timeline = build_timeline(case_data)  # Sort events by UTC timestamp and record ID.
    decision = evaluate_case(case_data)  # Evaluate deterministic policy rules.

    lines = [
        f"# Investigation Case Packet: {case_data['case_id']}",  # Packet title.
        "",
        f"- **Policy Version:** `{case_data['policy_version']}`",  # Policy baseline used.
        f"- **Category:** `{case_data.get('category', 'unspecified')}`",  # Case classification.
        f"- **Severity:** `{decision.severity}`",  # Computed severity.
        f"- **Urgency:** `{decision.urgency}`",  # Computed urgency.
        f"- **Confidence:** `{decision.confidence}`",  # Computed confidence.
        f"- **Disposition:** `{decision.disposition}`",  # Recommended action.
        f"- **Flags:** `{', '.join(decision.flags) or 'NONE'}`",  # Triggered deterministic checks.
        "",
        "## Chronological Timeline",  # Section heading for correlated events.
        "",
        "| Timestamp (UTC) | Type | Record ID | Summary |",  # Markdown table header.
        "| :--- | :--- | :--- | :--- |",  # Left-aligned separator.
    ]

    for event in timeline:  # Emit each correlated record in order.
        summary = event.summary.replace("|", "\\|")  # Escape pipes so table cells stay intact.
        lines.append(
            f"| `{event.timestamp_utc}` | `{event.event_type}` | `{event.record_id}` | {summary} |"
        )

    lines.extend(
        [
            "",
            "## Reviewer Sign-Off",  # Audit trail placeholder for Week 3 human verification.
            "",
            "- **Mode:** `deterministic_only`",  # Unassisted baseline before Claude draft step.
            "- **Reviewer ID:** `PENDING_HUMAN_REVIEW`",  # Placeholder until sign-off.
            "- **Verified Citations:** `false`",  # Enforce explicit human check.
        ]
    )
    return "\n".join(lines) + "\n"  # Trailing newline for POSIX/CI cleanliness.


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a Markdown case packet from a JSON fixture.")  # CLI setup.
    parser.add_argument("--input", required=True, type=Path, help="Path to case JSON file.")  # Input fixture.
    parser.add_argument("--output", required=True, type=Path, help="Output Markdown packet path.")  # Output path.
    args = parser.parse_args()  # Parse CLI flags.

    args.output.parent.mkdir(parents=True, exist_ok=True)  # Create packets/ if missing.
    markdown = render_markdown_packet(args.input)  # Generate packet content.
    args.output.write_text(markdown, encoding="utf-8")  # Persist packet to disk.


if __name__ == "__main__":
    main()  # Support `python -m src.render_packet ...`.