DECISION = {
    "decision": "approve",
    "payout": 1250.0,
    "calculation": "Eligible 1250.00, no deductible: 1250.00.",
    "reason": (
        "The loss is covered under the policy wording. "
        "The receipts support the amount claimed."
    ),
    "policy_section": "Section 5. Baggage and Personal Effects",
}


def _decide(client, claim_id, **overrides):
    return client.post(
        f"/api/claims/{claim_id}/decision", json={**DECISION, **overrides}
    )


def test_start_and_steps(client):
    started = client.post("/api/claims/CLM-1001/start")
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"
    assert client.post("/api/claims/CLM-1001/start").status_code == 409
    assert client.post("/api/claims/CLM-9999/start").status_code == 404
    first = client.post("/api/claims/CLM-1001/steps", json={"text": "Read the claim"})
    second = client.post(
        "/api/claims/CLM-1001/steps", json={"text": "Read the policy wording"}
    )
    assert first.status_code == second.status_code == 200
    steps = client.get("/api/claims/CLM-1001").json()["steps"]
    assert [step["text"] for step in steps] == [
        "Read the claim",
        "Read the policy wording",
    ]


def test_over_limit_payment_is_blocked_until_sign_off(client):
    decided = _decide(client, "CLM-1001")
    assert decided.status_code == 200
    body = decided.json()
    assert body["status"] == "waiting_for_signoff"
    assert body["decision"]["decision"] == "approve"
    assert body["decision"]["payout"] == 1250.0
    blocked = client.post("/api/claims/CLM-1001/pay", json={"amount": 1250.0})
    assert blocked.status_code == 409
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["payment"] is None
    assert claim["status"] == "waiting_for_signoff"
    signed = client.post("/api/claims/CLM-1001/sign-off")
    assert signed.status_code == 200
    assert signed.json()["status"] == "waiting_for_signoff"
    assert client.post("/api/claims/CLM-1001/sign-off").status_code == 409
    paid = client.post("/api/claims/CLM-1001/pay", json={"amount": 1250.0})
    assert paid.status_code == 200
    assert paid.json()["amount"] == 1250.0
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["payment"]["amount"] == 1250.0
    assert (
        client.post("/api/claims/CLM-1001/pay", json={"amount": 1250.0}).status_code
        == 409
    )


def test_under_limit_approval_pays_without_sign_off(client):
    decided = _decide(client, "CLM-1001", payout=420.0)
    assert decided.json()["status"] == "decided"
    paid = client.post("/api/claims/CLM-1001/pay", json={"amount": 420.0})
    assert paid.status_code == 200
    assert client.get("/api/claims/CLM-1001").json()["payment"]["amount"] == 420.0


def test_payment_guards(client):
    assert (
        _decide(client, "CLM-1001", decision="decline", payout=0).json()["status"]
        == "decided"
    )
    assert (
        client.post("/api/claims/CLM-1001/pay", json={"amount": 100}).status_code == 409
    )
    assert _decide(client, "CLM-1002", decision="refer", payout=0).status_code == 200
    assert (
        client.post("/api/claims/CLM-1002/pay", json={"amount": 100}).status_code == 409
    )
    assert _decide(client, "CLM-1003", payout=500.0).status_code == 200
    assert (
        client.post("/api/claims/CLM-1003/pay", json={"amount": 0}).status_code == 422
    )
    assert (
        client.post("/api/claims/CLM-1003/pay", json={"amount": -5}).status_code == 422
    )
    assert (
        client.post("/api/claims/CLM-1003/pay", json={"amount": 500.01}).status_code
        == 409
    )
    assert (
        client.post("/api/claims/CLM-1003/pay", json={"amount": 500.0}).status_code
        == 200
    )
    assert (
        client.post("/api/claims/CLM-9999/pay", json={"amount": 10}).status_code == 404
    )
    assert client.post("/api/claims/CLM-9999/sign-off").status_code == 404
    assert (
        client.post("/api/claims/CLM-9999/steps", json={"text": "x"}).status_code == 404
    )
    assert (
        client.post("/api/claims/CLM-9999/decision", json=DECISION).status_code == 404
    )


def test_decision_guards(client):
    assert _decide(client, "CLM-1001", decision="decline", payout=10).status_code == 422
    assert _decide(client, "CLM-1001", payout=-1).status_code == 422
    assert client.post("/api/claims/CLM-1001/decision", json={}).status_code == 422
    assert _decide(client, "CLM-1001").status_code == 200
    assert _decide(client, "CLM-1001").status_code == 409
    assert client.post("/api/claims/CLM-1002/sign-off").status_code == 409
    assert client.post("/api/claims/CLM-9999/sign-off").status_code == 404
    assert (
        client.post("/api/claims/CLM-9999/decision", json=DECISION).status_code == 404
    )


def test_queue_includes_decision_and_payout(client):
    assert _decide(client, "CLM-1001", payout=420.0).status_code == 200
    claims = client.get("/api/claims").json()
    assert claims[0]["decision"] == "approve"
    assert claims[0]["payout"] == 420.0
    assert claims[1]["decision"] is None
    assert claims[1]["payout"] is None
