![Agent Trace Investigations & Enforcement Review Lab](assets/agent-trace-investigations-lab-banner.png)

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

## Verification & Release History

### Reproducible Local & Clean-Clone Verification

All 12 unit and held-out regression tests and the held-out evaluation suite run deterministically from a fresh clone:

```bash
git clone --branch v1.0.5 --depth 1 [https://github.com/Get-AZ/agent-trace-investigations-lab.git](https://github.com/Get-AZ/agent-trace-investigations-lab.git)
cd agent-trace-investigations-lab
PYTHONPATH=. pytest -v
PYTHONPATH=. python -m src.evaluate --cases-dir cases/held_out --output /tmp/evaluation_report.md
```

- **Test Suite:** 12 passed (cases/starter + cases/held_out + read-only crm.query_deals regression test)
- **Held-Out Evaluation:** 100.0% disposition and severity agreement (0 unsupported claims, 0 missed urgent escalations)
- **CI Enforcement:** .github/workflows/ci.yml executes pytest -v, src.evaluate, and human sign-off checks (sign_off.mode == "assisted_human_verified", non-empty reviewer_id and signed_at_utc, plus citations[].verified_by_human == true) across packets/*_verified.json

### Release Milestones

| Release | Commit | Summary |
| :--- | :--- | :--- |
| v1.0.0 | 26e24c5 | Initial portfolio release: deterministic triage rules, JSON schemas, citation-verified reviewer assist, held-out evaluation, human-signed packets, and leadership brief |
| v1.0.1 | 3ab6b46 | Added GitHub Actions CI workflow (.github/workflows/ci.yml) for pytest and held-out evaluation |
| v1.0.2 | 23155b5 | Normalized line endings via .gitattributes and added signed-packet contract verification to CI |
| v1.0.3 | 8e1f8f3 | Repaired README verification block and release milestones table; published v1.0.3 release |
| v1.0.4 | 28c2d12 | Fixed CI sign_off schema validation on packets/*_verified.json and published v1.0.4 release |
| v1.0.5 | a23d946 | Aligned README sign_off contract description and linked Week 5 showcase artifacts (#1) |

## Showcase Artifacts

- [Leadership Brief](docs/leadership_brief.md)
- [Held-Out Evaluation Report](packets/evaluation_report.md)
- Verified Case Packets: [CASE-001](packets/CASE-001_verified.json), [CASE-002](packets/CASE-002_verified.json), [CASE-004](packets/CASE-004_verified.json)
