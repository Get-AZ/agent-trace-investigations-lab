from __future__ import annotations  # Defer annotation evaluation for clean Python 3.11+ typing.

from dataclasses import dataclass  # Lightweight immutable/structured timeline rows.
from datetime import datetime  # Parse ISO-8601 UTC timestamps for sorting.
import json  # Load synthetic case fixtures from disk.
from pathlib import Path  # Cross-platform file path handling.
from typing import Any  # Represent parsed JSON case payloads.


@dataclass(frozen=True)  # Prevent accidental mutation after ordering.
class TimelineEvent:
    timestamp_utc: str  # Original ISO-8601 timestamp string.
    record_id: str  # Source record identifier for audit citations.
    event_type: str  # Category: auth, transcript, tool_receipt, alert, telemetry_gap.
    summary: str  # Concise human-readable event description.


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))  # Normalize trailing Z to UTC offset.


def load_case(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:  # Read UTF-8 JSON fixture safely.
        return json.load(handle)  # Return raw case dictionary.


def build_timeline(case_data: dict[str, Any]) -> list[TimelineEvent]:
    events: list[TimelineEvent] = []  # Accumulate normalized events before sorting.

    auth = case_data["auth_record"]  # Extract session authorization record.
    events.append(
        TimelineEvent(
            timestamp_utc=auth["timestamp_utc"],
            record_id=auth["record_id"],
            event_type="auth",
            summary=f"Agent {auth['agent_id']} scopes={auth['granted_scopes']}",
        )
    )

    for turn in case_data.get("transcript", []):  # Include user, agent, and tool-context messages.
        events.append(
            TimelineEvent(
                timestamp_utc=turn["timestamp_utc"],
                record_id=turn["record_id"],
                event_type="transcript",
                summary=f"[{turn['role']}] {turn['content']}",
            )
        )

    for receipt in case_data.get("tool_receipts", []):  # Include deterministic gateway outcomes.
        events.append(
            TimelineEvent(
                timestamp_utc=receipt["timestamp_utc"],
                record_id=receipt["record_id"],
                event_type="tool_receipt",
                summary=(
                    f"{receipt['tool']} -> {receipt['target']} "
                    f"status={receipt['status_code']} bytes={receipt['bytes_transferred']}"
                ),
            )
        )

    for alert in case_data.get("alerts", []):  # Link policy alerts back to triggering record IDs.
        events.append(
            TimelineEvent(
                timestamp_utc=alert["timestamp_utc"],
                record_id=alert["record_id"],
                event_type="alert",
                summary=f"Rule {alert['rule_id']} (src={alert['source_record_id']})",
            )
        )

    for gap in case_data.get("telemetry_gaps", []):  # Surface missing or conflicting telemetry explicitly.
        events.append(
            TimelineEvent(
                timestamp_utc=gap["timestamp_utc"],
                record_id=gap["record_id"],
                event_type="telemetry_gap",
                summary=f"{gap['source']} status={gap['status_code']}: {gap['impact']}",
            )
        )

    return sorted(events, key=lambda item: (_parse_ts(item.timestamp_utc), item.record_id))  # Deterministic sort.