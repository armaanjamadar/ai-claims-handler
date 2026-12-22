"""Score the backend's decisions against the handlers' decisions."""

import json
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
DECISIONS = ROOT / "data" / "evals" / "decisions.json"
BACKEND_URL = "http://localhost:8000"


def compare(
    expected: list[dict[str, Any]],
    actual: dict[str, dict[str, Any]],
) -> tuple[int, int]:
    """Return the decision and payout match counts."""
    decision_matches = 0
    payout_matches = 0
    for item in expected:
        recorded = actual.get(item["claim_id"], {}).get("decision")
        if recorded is None:
            continue
        if recorded.get("decision") == item["decision"]:
            decision_matches += 1
        payout = round(float(recorded.get("payout") or 0), 2)
        if payout == round(float(item["payout"]), 2):
            payout_matches += 1
    return decision_matches, payout_matches


def main() -> None:
    """Fetch the backend's claims and print match counts against the handlers."""
    expected = json.loads(DECISIONS.read_text(encoding="utf-8"))
    actual: dict[str, dict[str, Any]] = {}
    with httpx.Client(base_url=BACKEND_URL, timeout=30) as client:
        response = client.get("/api/claims")
        response.raise_for_status()
        for claim in response.json():
            detail = client.get(f"/api/claims/{claim['claim_id']}")
            detail.raise_for_status()
            actual[claim["claim_id"]] = detail.json()
    decision_matches, payout_matches = compare(expected, actual)
    total = len(expected)
    print(f"Decisions: {decision_matches}/{total} match")
    print(f"Payouts: {payout_matches}/{total} match")


if __name__ == "__main__":
    main()
