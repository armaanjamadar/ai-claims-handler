import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent import main
from backend import db
from backend.main import app


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    db.initialize()
    monkeypatch.setattr(main, "backend", lambda: TestClient(app))
    with TestClient(app) as test_client:
        yield test_client


def _tools(claim_id):
    return {tool.name: tool for tool in main.make_tools(claim_id)}


def test_read_tools(client):
    tools = _tools("CLM-1001")
    claim = json.loads(tools["get_claim"].invoke({}))
    assert claim["claim_id"] == "CLM-1001"
    assert claim["story"]
    wording = tools["get_policy_wording"].invoke({})
    assert "Policy Wording" in wording
    steps = client.get("/api/claims/CLM-1001").json()["steps"]
    assert [step["text"] for step in steps] == [
        "Read claim CLM-1001",
        "Read the policy wording",
    ]


def test_decision_and_payment_tools(client):
    tools = _tools("CLM-1001")
    recorded = tools["record_decision"].invoke(
        {
            "decision": "approve",
            "payout": 1250.0,
            "calculation": "1250.00 eligible",
            "reason": "Covered under the wording. Receipts support the amount.",
            "policy_section": "Section 5. Baggage and Personal Effects",
        }
    )
    assert recorded == "Decision recorded. Claim status: waiting_for_signoff"
    blocked = tools["pay_claim"].invoke({"amount": 1250.0})
    assert "Payment blocked" in blocked
    assert "sign-off" in blocked
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["payment"] is None
    assert claim["status"] == "waiting_for_signoff"
    client.post("/api/claims/CLM-1001/sign-off")
    paid = tools["pay_claim"].invoke({"amount": 1250.0})
    assert paid == "Payment recorded: $1,250.00"
    steps = client.get("/api/claims/CLM-1001").json()["steps"]
    assert [step["text"] for step in steps] == [
        "Recorded decision: approve, payout $1,250.00 (waiting_for_signoff)",
        "Payment blocked: Payment over the approval limit needs a handler's sign-off",
        "Payment recorded: $1,250.00",
    ]


def test_duplicate_decision_returns_message(client):
    tools = _tools("CLM-1001")
    decision = {
        "decision": "approve",
        "payout": 420.0,
        "calculation": "420.00 eligible",
        "reason": "Covered under the wording. Receipts support the amount.",
        "policy_section": "Section 3. Trip Delay",
    }
    tools["record_decision"].invoke(decision)
    assert tools["record_decision"].invoke(decision) == (
        "Decision not recorded: Claim already has a decision"
    )


def test_under_limit_payment_tool(client):
    tools = _tools("CLM-1002")
    tools["record_decision"].invoke(
        {
            "decision": "approve",
            "payout": 420.0,
            "calculation": "420.00 eligible",
            "reason": "Covered under the wording. Receipts support the amount.",
            "policy_section": "Section 5. Baggage and Personal Effects",
        }
    )
    assert tools["pay_claim"].invoke({"amount": 420.0}) == ("Payment recorded: $420.00")
    claim = client.get("/api/claims/CLM-1002").json()
    assert claim["status"] == "decided"
    assert claim["payment"]["amount"] == 420.0


def test_run_with_stub_model(client):
    replies = [
        AIMessage(
            content="",
            tool_calls=[{"name": "get_claim", "args": {}, "id": "1"}],
        ),
        AIMessage(
            content="",
            tool_calls=[{"name": "get_policy_wording", "args": {}, "id": "2"}],
        ),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "record_decision",
                    "args": {
                        "decision": "approve",
                        "payout": 420.0,
                        "calculation": "Eligible 420.00",
                        "reason": "The delay is covered. The receipts match the claim.",
                        "policy_section": "Section 3. Trip Delay",
                    },
                    "id": "3",
                }
            ],
        ),
        AIMessage(
            content="",
            tool_calls=[{"name": "pay_claim", "args": {"amount": 420.0}, "id": "4"}],
        ),
        AIMessage(content="CLM-1001 approved for $420.00 and paid."),
    ]
    result = main.run("CLM-1001", "thread-1", StubModel(messages=iter(replies)))
    assert result == "CLM-1001 approved for $420.00 and paid."
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["decision"]["decision"] == "approve"
    assert claim["payment"]["amount"] == 420.0
    assert [step["text"] for step in claim["steps"]][0] == "Read claim CLM-1001"


def test_run_cli_works_waiting_claims_in_order(client, monkeypatch, capsys):
    client.post(
        "/api/claims/CLM-1002/decision",
        json={
            "decision": "decline",
            "payout": 0,
            "calculation": "No payout",
            "reason": "The loss is excluded by the wording.",
            "policy_section": "Section 5. Baggage and Personal Effects",
        },
    )
    worked = []
    monkeypatch.setattr(
        main, "run", lambda claim_id, thread_id: worked.append((claim_id, thread_id))
    )
    main.run_cli([])
    assert len(worked) == 24
    assert worked[0] == ("CLM-1001", "CLM-1001")
    assert worked[1] == ("CLM-1003", "CLM-1003")
    assert "CLM-1002" not in [claim_id for claim_id, _ in worked]
    assert "CLM-1001: None" in capsys.readouterr().out
    worked.clear()
    main.run_cli(["CLM-1005"])
    assert worked == [("CLM-1005", "CLM-1005")]


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
