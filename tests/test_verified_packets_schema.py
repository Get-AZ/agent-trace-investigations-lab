import json
import pathlib


def test_verified_packets_have_valid_sign_off():
    packets = sorted(pathlib.Path("packets").glob("*_verified.json"))
    assert packets, "No *_verified.json packets found"

    for path in packets:
        data = json.loads(path.read_text(encoding="utf-8"))
        sign_off = data.get("sign_off") or {}
        assert sign_off.get("mode") == "assisted_human_verified", f"{path} invalid sign_off.mode"
        assert sign_off.get("reviewer_id"), f"{path} missing sign_off.reviewer_id"
        assert sign_off.get("signed_at_utc"), f"{path} missing sign_off.signed_at_utc"
