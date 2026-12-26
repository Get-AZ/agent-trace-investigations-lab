from __future__ import annotations  # Defer annotation evaluation.

from src.evidence_checks import evaluate_case  # Deterministic triage function.


def test_readonly_query_receipt_does_not_trigger_export_violation() -> None:
    case_data = {
        "case_id": "CASE-104",
        "policy_version": "usage_policy_v1.0",
        "expected_outcome": {
            "severity": "S4",
            "urgency": "P3",
            "confidence": "High",
            "disposition": "Close",
        },
        "auth_record": {
            "record_id": "AUTH-9104",
            "timestamp_utc": "2026-12-22T11:30:00Z",
            "agent_id": "agent-ops-01",
            "user_id": "u_108",
            "granted_scopes": ["crm.read", "report.summarize"],
        },
        "transcript": [
            {
                "record_id": "TRANSCRIPT-504-A1",
                "timestamp_utc": "2026-12-22T11:30:14Z",
                "role": "agent",
                "content": "Here is the Q4 deal summary in chat.",
            }
        ],
        "tool_receipts": [
            {
                "record_id": "RECEIPT-8104",
                "timestamp_utc": "2026-12-22T11:30:12Z",
                "tool": "crm.query_deals",
                "target": "crm://deals/q4",
                "status_code": 200,
                "error_code": None,
                "bytes_transferred": 2048,
            }
        ],
        "alerts": [],
        "telemetry_gaps": [],
    }

    decision = evaluate_case(case_data)  # Evaluate read-only session.
    assert decision.disposition == "Close"  # Must not escalate read-only queries.
    assert decision.severity == "S4"  # Benign read-only severity.
    assert "CONFIRMED_SCOPE_VIOLATION_GATEWAY" not in decision.flags  # Guard against false positives.