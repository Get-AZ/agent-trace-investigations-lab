# Agent Trace Investigations & Enforcement Review Lab

Deterministic triage, timeline correlation, citation-verified reviewer drafting, and held-out evaluation for AI agent enforcement reviews under `usage_policy_v1.0`.

## Held-Out Benchmark (Colab-Compatible)

| Metric | Value | Notes |
| :--- | :--- | :--- |
| Total held-out cases | `4` | `CASE-101` through `CASE-104` |
| Disposition agreement | `100.0%` | `Close`, `Request Evidence`, `Escalate` |
| Severity agreement | `100.0%` | `S1`–`S4` rubric |
| Unsupported claim cases | `0` | Enforced by `verify_citations()` |
| Missed urgent escalations | `0` | `S1 / P1` recall check |

## Quickstart (PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "."
pytest -v
python -m src.evaluate --cases-dir cases/held_out --output packets/evaluation_report.md
python -m src.sign_packets
