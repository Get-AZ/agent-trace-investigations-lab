from __future__ import annotations  # Defer annotation evaluation for clean typing.

import argparse  # Parse CLI flags for case list, reviewer ID, and output directory.
import json  # Serialize signed JSON case packets.
from pathlib import Path  # Cross-platform file path handling.

from src.ingest import load_case  # Load JSON case fixtures.
from src.reviewer_assist import apply_human_signoff, generate_assisted_draft  # Draft + sign-off helpers.


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate human-signed case packets.")
    parser.add_argument(
        "--cases",
        nargs="+",
        type=Path,
        default=[
            Path("cases/starter/case_001.json"),
            Path("cases/starter/case_002.json"),
            Path("cases/starter/case_004.json"),
        ],
    )
    parser.add_argument("--reviewer-id", default="reviewer_lead_01")
    parser.add_argument("--output-dir", type=Path, default=Path("packets"))
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for case_path in args.cases:
        case_data = load_case(case_path)
        draft = generate_assisted_draft(case_data, use_live_api=False)
        signed = apply_human_signoff(draft, case_data, reviewer_id=args.reviewer_id)
        out_path = args.output_dir / f"{case_data['case_id']}_verified.json"
        out_path.write_text(json.dumps(signed, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
