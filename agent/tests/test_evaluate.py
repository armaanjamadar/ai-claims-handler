from agent.evaluate import compare


def test_compare_counts_decision_and_payout_matches():
    expected = [
        {"claim_id": "CLM-1", "decision": "approve", "payout": 1250.0},
        {"claim_id": "CLM-2", "decision": "decline", "payout": 0},
        {"claim_id": "CLM-3", "decision": "refer", "payout": 0.0},
    ]
    actual = {
        "CLM-1": {"decision": {"decision": "approve", "payout": 1250}},
        "CLM-2": {"decision": {"decision": "decline", "payout": 0}},
    }
    assert compare(expected, actual) == (2, 2)
