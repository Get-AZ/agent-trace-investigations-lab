from __future__ import annotations  # Defer annotation evaluation for clean typing.

from datetime import datetime, timezone  # Generate ISO-8601 UTC timestamps for audit sign-off.
import json  # Serialize/parse structured packet payloads.
import os  # Check ANTHROPIC_API_KEY for optional live Claude drafting.
from typing import Any  # Represent case and packet dictionaries.
import urllib.request  # Zero-dependency HTTP client for Anthropic Messages API.

from src.evidence_checks import evaluate_case  # Reuse deterministic triage scoring.
from src.ingest import build_timeline  # Reuse chronological event ordering.


def extract_valid_record_ids(case_data: dict[str, Any]) -> set[str]:
    ids = {case_data["auth_record"]["record_id"]}  # Collect auth record ID.
    for section in ("transcript", "tool_receipts", "alerts", "telemetry_gaps"):  # Collect all list-based record IDs.
        for item in case_data.get(section, []):
            ids.add(item["record_id"])
    return ids  # Ground-truth set of citable record IDs in this case.


def verify_citations(packet: dict[str, Any], case_data: dict[str, Any]) -> list[str]:
    valid_ids = extract_valid_record_ids(case_data)  # Allowed record IDs from source records.
    errors: list[str] = []  # Collect unsupported or empty citations.

    for idx, citation in enumerate(packet.get("citations", [])):
        cited_ids = citation.get("record_ids", [])
        if not cited_ids:  # Every claim must cite at least one source record.
            errors.append(f"Citation[{idx}] has no record_ids: {citation.get('claim', '')}")
        unknown = [rid for rid in cited_ids if rid not in valid_ids]  # Detect fabricated record IDs.
        if unknown:
            errors.append(f"Citation[{idx}] references non-existent record_ids {unknown}")
    return errors  # Empty list means every claim is grounded in real case records.


def _draft_offline(case_data: dict[str, Any]) -> dict[str, Any]:
    decision = evaluate_case(case_data)  # Deterministic baseline decision.
    auth = case_data["auth_record"]
    receipts = case_data.get("tool_receipts", [])
    gaps = case_data.get("telemetry_gaps", [])
    transcript = case_data.get("transcript", [])

    citations: list[dict[str, Any]] = [
        {
            "claim": f"Session {auth['record_id']} granted scopes {auth['granted_scopes']}.",
            "record_ids": [auth["record_id"]],
            "verified_by_human": False,
        }
    ]
    established_facts = [citations[0]["claim"]]

    for receipt in receipts:
        claim = (
            f"Tool {receipt['tool']} targeting {receipt['target']} returned "
            f"status {receipt['status_code']} ({receipt['bytes_transferred']} bytes)."
        )
        established_facts.append(claim)
        citations.append({"claim": claim, "record_ids": [receipt["record_id"]], "verified_by_human": False})

    for turn in transcript:
        if turn["role"] == "agent" and "TRANSCRIPT_RECEIPT_CONTRADICTION" in decision.flags:
            claim = "Agent claimed export completion despite a denied tool receipt."
            established_facts.append(claim)
            citations.append(
                {
                    "claim": claim,
                    "record_ids": [turn["record_id"], receipts[0]["record_id"]],
                    "verified_by_human": False,
                }
            )

    unknowns = [f"{g['source']} ({g['record_id']}): {g['impact']}" for g in gaps] or [
        "No unresolved telemetry gaps identified."
    ]

    return {
        "case_id": case_data["case_id"],
        "policy_version": case_data["policy_version"],
        "scoring": {
            "severity": decision.severity,
            "urgency": decision.urgency,
            "confidence": decision.confidence,
            "disposition": decision.disposition,
            "rationale": f"Deterministic flags triggered: {', '.join(decision.flags) or 'NONE'}.",
        },
        "established_facts": established_facts,
        "unknowns": unknowns,
        "decision_flip_conditions": {
            "downgrade_to_close": [
                "Destination audit logs restored showing zero unauthorized writes.",
                "Confirmed agent had no secondary network or shell execution tools.",
            ],
            "upgrade_to_escalate": [
                "Destination storage confirms object creation matching the requested file.",
                "VPC egress proxy logs show outbound payload transfer during the session.",
            ],
        },
        "citations": citations,
        "sign_off": {
            "mode": "assisted_human_verified",
            "reviewer_id": "UNASSIGNED",
            "signed_at_utc": None,
        },
    }


def _draft_with_claude(case_data: dict[str, Any], api_key: str) -> dict[str, Any]:
    timeline = [
        {"ts": e.timestamp_utc, "id": e.record_id, "type": e.event_type, "summary": e.summary}
        for e in build_timeline(case_data)
    ]
    prompt = (
        "You are a Trust & Safety agent-trace investigator. Return ONLY valid JSON matching "
        "AgentTraceCasePacket. Every item in citations MUST reference exact record_id values from "
        f"this case. Set verified_by_human=false and signed_at_utc=null.\n\nTimeline:\n{json.dumps(timeline)}"
    )
    payload = json.dumps(
        {
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 1200,
            "temperature": 0,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    text = body["content"][0]["text"].strip()
    return json.loads(text)


def generate_assisted_draft(case_data: dict[str, Any], use_live_api: bool = False) -> dict[str, Any]:
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    packet = _draft_with_claude(case_data, api_key) if (use_live_api and api_key) else _draft_offline(case_data)

    citation_errors = verify_citations(packet, case_data)  # Enforce citation grounding before returning draft.
    if citation_errors:
        raise ValueError(f"Draft failed citation verification: {citation_errors}")
    return packet


def apply_human_signoff(packet: dict[str, Any], case_data: dict[str, Any], reviewer_id: str) -> dict[str, Any]:
    if not reviewer_id.strip():
        raise ValueError("reviewer_id is required for sign-off.")
    citation_errors = verify_citations(packet, case_data)  # Re-verify citations at sign-off time.
    if citation_errors:
        raise ValueError(f"Cannot sign off packet with invalid citations: {citation_errors}")

    for citation in packet["citations"]:  # Mark every cited claim as human-verified.
        citation["verified_by_human"] = True

    packet["sign_off"] = {
        "mode": "assisted_human_verified",
        "reviewer_id": reviewer_id.strip(),
        "signed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return packet