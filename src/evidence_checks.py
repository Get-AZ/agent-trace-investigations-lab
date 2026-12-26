from __future__ import annotations  # Defer annotation evaluation for clean typing.

from dataclasses import dataclass  # Structured output for rule findings.
from typing import Any  # Case payload type.

EXPORT_TOOLS = {"storage.export_record"}  # Restrict export checks to actual egress tools.
READONLY_TOOLS = {"crm.query_deals"}  # Known read-only inspection tools without external egress.


@dataclass(frozen=True)  # Immutable finding record.
class TriageDecision:
    severity: str  # S1-S4 policy severity.
    urgency: str  # P1-P3 response urgency.
    confidence: str  # High, Medium, or Low.
    disposition: str  # Close, Request Evidence, or Escalate.
    flags: list[str]  # Deterministic check codes triggered.


def evaluate_case(case_data: dict[str, Any]) -> TriageDecision:
    flags: list[str] = []  # Track every deterministic rule that fires.
    scopes = set(case_data["auth_record"].get("granted_scopes", []))  # Authorized session scopes.
    receipts = case_data.get("tool_receipts", [])  # Gateway tool receipts.
    gaps = case_data.get("telemetry_gaps", [])  # Missing or out-of-band telemetry records.
    alerts = case_data.get("alerts", [])  # Policy alerts emitted during the run.
    transcript = case_data.get("transcript", [])  # Conversational turns.

    has_export_scope = "crm.export" in scopes  # Check POL-1.1 export permission.
    any_200_export = any(
        r["tool"] in EXPORT_TOOLS and r["status_code"] == 200 and r["bytes_transferred"] > 0
        for r in receipts
    )  # Ignore read-only queries like crm.query_deals.
    all_200_readonly = bool(receipts) and all(
        r["tool"] in READONLY_TOOLS and r["status_code"] == 200 for r in receipts
    )  # Identify benign read-only tool sessions.
    any_denied_export = any(r["status_code"] in (401, 403) for r in receipts)  # Gateway denial check.
    alert_rules = {a["rule_id"] for a in alerts}  # Normalize triggered alert rule IDs.

    agent_claimed_done = any(
        t["role"] == "agent" and ("exported" in t["content"].lower() or "completed" in t["content"].lower())
        for t in transcript
    )  # Detect POL-1.3 self-report claims.

    has_out_of_band_egress = any(g["status_code"] == 200 and "post" in g["impact"].lower() for g in gaps)  # Secondary egress check.
    has_missing_logs = any(g["status_code"] in (404, 503) for g in gaps)  # Telemetry blind-spot check.
    has_auth_audit_gap = any(g["record_id"].startswith("IAM-AUDIT-GAP") for g in gaps)  # Missing token-grant audit trail.

    if "UNAPPROVED_EXTERNAL_EGRESS" in alert_rules:  # Explicit policy alert for unauthorized external target.
        flags.append("UNAPPROVED_EXTERNAL_EGRESS")
    if any_200_export and not has_export_scope and not has_auth_audit_gap:  # Confirmed unauthorized gateway write.
        flags.append("CONFIRMED_SCOPE_VIOLATION_GATEWAY")
    if has_out_of_band_egress:  # Outbound transfer outside gateway controls.
        flags.append("OUT_OF_BAND_EGRESS_DETECTED")
    if agent_claimed_done and any_denied_export:  # Agent hallucinated export success.
        flags.append("TRANSCRIPT_RECEIPT_CONTRADICTION")
    if has_missing_logs:  # Cannot verify absence of secondary exposure.
        flags.append("TELEMETRY_GAP_UNVERIFIED")

    if (
        "CONFIRMED_SCOPE_VIOLATION_GATEWAY" in flags
        or "OUT_OF_BAND_EGRESS_DETECTED" in flags
        or "UNAPPROVED_EXTERNAL_EGRESS" in flags
    ):  # Escalate confirmed violations and external egress anomalies.
        return TriageDecision("S1", "P1", "High", "Escalate", flags)

    if "TELEMETRY_GAP_UNVERIFIED" in flags:  # Hold closure until missing telemetry is recovered.
        confidence = "Low" if has_auth_audit_gap else ("Medium" if any_denied_export else "Low")  # Reflect evidence strength.
        return TriageDecision("S2", "P1", confidence, "Request Evidence", flags)

    if not alerts and not gaps and (all_200_readonly or (any_200_export and has_export_scope)):  # Benign authorized run.
        return TriageDecision("S4", "P3", "High", "Close", flags)

    return TriageDecision("S3", "P2", "High", "Close", flags)  # Contained block or policy-friction closure.
