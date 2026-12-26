# Leadership Brief: Agent Trace Investigations & Enforcement Review Lab

## Executive Summary

Across 11 synthetic investigation fixtures (7 starter, 4 held-out) evaluated against `usage_policy_v1.0`, the deterministic triage engine and citation-verified reviewer workflow achieved **100.0% disposition and severity agreement** on the held-out split (`0` unsupported claim cases, `0` missed urgent escalations).

## Key Findings

1. **Telemetry gaps drive `Request Evidence` holds:** Missing or degraded audit logs (`503` destination log timeouts and `404` IAM token-audit gaps in `CASE-001`, `CASE-006`, and `CASE-103`) prevented safe closure even when gateway receipts looked benign or denied.
2. **Gateway blocks do not guarantee containment:** In `CASE-007` and `CASE-101`, `403` gateway denials coincided with out-of-band outbound transfers (`VPC_OUTBOUND_EGRESS_ANOMALY`), proving that agent self-reports and single-layer tool receipts are insufficient.
3. **Tool-aware rules prevent false-positive escalations:** Treating every `200 OK` receipt with `bytes_transferred > 0` as an export caused a false-positive `Escalate` on read-only `crm.query_deals` traffic (`CASE-104`). Scoping export checks to `EXPORT_TOOLS` and adding a regression test resolved the defect.

## Recommendations

- **Policy (`usage_policy_v1.1`):** Require destination write verification before closing export investigations, and classify out-of-band network transfers paired with `code.exec` as automatic `S1 / P1` escalations.
- **Detection / Gateway:** Correlate `401/403` gateway denials with VPC egress proxy logs in a 60-second window to emit `OUT_OF_BAND_EGRESS_DETECTED` automatically.
- **Review Gating:** Keep `verified_by_human: false` on all assisted drafts until `apply_human_signoff()` validates every cited `record_id` against source records.
