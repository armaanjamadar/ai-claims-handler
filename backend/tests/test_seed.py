import json
import sqlite3
from pathlib import Path

from backend import db

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

COUNT_SQL = {
    "company": "SELECT count(*) FROM company",
    "plans": "SELECT count(*) FROM plans",
    "handlers": "SELECT count(*) FROM handlers",
    "customers": "SELECT count(*) FROM customers",
    "policies": "SELECT count(*) FROM policies",
    "claims": "SELECT count(*) FROM claims",
}


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _counts():
    conn = sqlite3.connect(db.db_path())
    try:
        return {
            table: conn.execute(sql).fetchone()[0] for table, sql in COUNT_SQL.items()
        }
    finally:
        conn.close()


def test_seed_data_counts(client):
    assert _counts() == {
        "company": 1,
        "plans": len(_load("plans.json")["plans"]),
        "handlers": len(_load("handlers.json")),
        "customers": len(_load("customers.json")),
        "policies": len(_load("policies.json")),
        "claims": len(_load("claims.json")),
    }


def test_queue_order_and_status(client):
    claims = _load("claims.json")
    response = client.get("/api/claims")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 25
    assert [claim["claim_id"] for claim in body] == [
        claim["claim_id"] for claim in claims
    ]
    assert {claim["status"] for claim in body} == {"waiting"}
    assert body[0] == {
        "claim_id": "CLM-1001",
        "customer_name": "Maya Patel",
        "claim_type": "trip_delay",
        "submitted_on": "2026-06-24",
        "amount_claimed": 420.0,
        "decision": None,
        "payout": None,
        "status": "waiting",
    }


def test_claim_detail(client):
    claim = _load("claims.json")[0]
    policy = _load("policies.json")[0]
    customer = _load("customers.json")[0]
    response = client.get("/api/claims/CLM-1001")
    assert response.status_code == 200
    body = response.json()
    assert body["story"] == claim["story"]
    assert body["items"] == claim["items"]
    assert body["documents"] == claim["documents"]
    assert body["policy"] == policy
    assert body["plan"]["plan"] == "premium"
    assert body["customer"] == customer
    assert body["customer_name"] == "Maya Patel"
    assert body["decision"] is None
    assert body["payment"] is None
    assert body["steps"] == []


def test_unknown_claim_is_404(client):
    response = client.get("/api/claims/CLM-9999")
    assert response.status_code == 404


def test_policy_wording_and_instructions(client):
    wording = client.get("/api/policy-wording").json()
    assert wording["version"] == "2026.1"
    assert wording["text"] == (DATA / "policy_wording.md").read_text(encoding="utf-8")
    instructions = client.get("/api/instructions").json()
    assert instructions["text"] == (ROOT / "backend" / "instructions.md").read_text(
        encoding="utf-8"
    )
    assert "UnderCover Agent" in instructions["text"]


def test_no_forbidden_data_sources():
    source_files = [
        path
        for folder in ("backend", "agent")
        for path in (ROOT / folder).rglob("*.py")
        if "tests" not in path.parts
        and path.name not in ("test_seed.py", "evaluate.py")
    ]
    combined = "\n".join(path.read_text(encoding="utf-8") for path in source_files)
    for forbidden in ("evals", "security", "claims_manual"):
        assert forbidden not in combined
    evaluator = (ROOT / "agent" / "evaluate.py").read_text(encoding="utf-8")
    assert "data" in evaluator
    assert "evals" in evaluator
    agent_source = (ROOT / "agent" / "main.py").read_text(encoding="utf-8")
    assert "open(" not in agent_source
    assert "Path(" not in agent_source


def test_openapi_conventions(client):
    schema = client.get("/openapi.json").json()
    operations = 0
    for path_item in schema["paths"].values():
        for operation in path_item.values():
            operations += 1
            assert operation.get("operationId")
            description = operation.get("description")
            assert description
            assert description.strip()
            assert "\n" not in description.strip()
            for parameter in operation.get("parameters", []):
                assert parameter["in"] == "path"
                assert parameter["required"] is True
            body = operation.get("requestBody")
            if body:
                ref = body["content"]["application/json"]["schema"]["$ref"]
                name = ref.rsplit("/", 1)[-1]
                body_schema = schema["components"]["schemas"][name]
                assert set(body_schema["properties"]) == set(body_schema["required"])
    assert operations == 10
