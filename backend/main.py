"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from backend import db
from backend.models import (
    ClaimDetail,
    ClaimSummary,
    DecisionIn,
    DecisionOut,
    InstructionsOut,
    PaymentIn,
    PaymentOut,
    StepIn,
    StepOut,
    WordingOut,
)

app = FastAPI(title="UnderCover")


def get_conn() -> Iterator[sqlite3.Connection]:
    """Yield a seeded database connection for one request."""
    db.initialize()
    conn = db.connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


Database = Annotated[sqlite3.Connection, Depends(get_conn)]


def _claim_detail(conn: sqlite3.Connection, claim_id: str) -> ClaimDetail:
    row = conn.execute(
        "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    claim = json.loads(row["data"])
    policy_row = conn.execute(
        "SELECT plan, data FROM policies WHERE policy_id = ?", (row["policy_id"],)
    ).fetchone()
    plan_row = conn.execute(
        "SELECT data FROM plans WHERE plan = ?", (policy_row["plan"],)
    ).fetchone()
    customer_row = conn.execute(
        "SELECT name, data FROM customers WHERE customer_id = ?",
        (row["customer_id"],),
    ).fetchone()
    decision = None
    if row["decision"] is not None:
        decision = DecisionOut(
            decision=row["decision"],
            payout=row["payout"],
            calculation=row["calculation"],
            reason=row["reason"],
            policy_section=row["policy_section"],
            decided_at=row["decided_at"],
        )
    payment_row = conn.execute(
        "SELECT amount, paid_at FROM payments WHERE claim_id = ? "
        "ORDER BY id DESC LIMIT 1",
        (claim_id,),
    ).fetchone()
    payment = (
        PaymentOut(amount=payment_row["amount"], paid_at=payment_row["paid_at"])
        if payment_row
        else None
    )
    steps = [
        StepOut(text=step["text"], created_at=step["created_at"])
        for step in conn.execute(
            "SELECT text, created_at FROM steps WHERE claim_id = ? ORDER BY id",
            (claim_id,),
        )
    ]
    return ClaimDetail(
        claim_id=row["claim_id"],
        policy_id=row["policy_id"],
        customer_id=row["customer_id"],
        claim_type=row["claim_type"],
        submitted_on=row["submitted_on"],
        incident_date=claim["incident_date"],
        incident_location=claim["incident_location"],
        summary=claim["summary"],
        story=claim["story"],
        items=claim["items"],
        amount_claimed=row["amount_claimed"],
        documents=claim["documents"],
        status=row["status"],
        customer_name=customer_row["name"],
        policy=json.loads(policy_row["data"]),
        plan=json.loads(plan_row["data"]),
        customer=json.loads(customer_row["data"]),
        decision=decision,
        payment=payment,
        steps=steps,
    )


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims(conn: Database) -> list[ClaimSummary]:
    """List the claims queue in seed order."""
    rows = conn.execute(
        "SELECT c.claim_id, c.claim_type, c.submitted_on, c.amount_claimed, "
        "c.decision, c.payout, c.status, cu.name AS customer_name FROM claims c "
        "JOIN customers cu ON cu.customer_id = c.customer_id ORDER BY c.position"
    ).fetchall()
    return [ClaimSummary(**dict(row)) for row in rows]


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str, conn: Database) -> ClaimDetail:
    """Return one claim in full."""
    return _claim_detail(conn, claim_id)


@app.get("/api/policy-wording", operation_id="get_policy_wording")
def get_policy_wording(conn: Database) -> WordingOut:
    """Return the policy wording the agent works from."""
    row = conn.execute(
        "SELECT version, text FROM policy_wording WHERE id = 1"
    ).fetchone()
    return WordingOut(version=row["version"], text=row["text"])


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> InstructionsOut:
    """Return the agent's read-only instructions."""
    return InstructionsOut(text=db.instructions())


def _claim_row(conn: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return row


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, conn: Database) -> ClaimDetail:
    """Move a waiting claim to in progress."""
    row = _claim_row(conn, claim_id)
    if row["status"] != "waiting":
        raise HTTPException(status_code=409, detail="Claim is not waiting")
    conn.execute(
        "UPDATE claims SET status = 'in_progress' WHERE claim_id = ?", (claim_id,)
    )
    return _claim_detail(conn, claim_id)


@app.post("/api/claims/{claim_id}/steps", operation_id="add_step")
def add_step(claim_id: str, body: StepIn, conn: Database) -> StepOut:
    """Record a step the agent took on a claim."""
    _claim_row(conn, claim_id)
    created_at = db.now()
    conn.execute(
        "INSERT INTO steps (claim_id, text, created_at) VALUES (?, ?, ?)",
        (claim_id, body.text, created_at),
    )
    return StepOut(text=body.text, created_at=created_at)


@app.post("/api/claims/{claim_id}/decision", operation_id="record_decision")
def record_decision(claim_id: str, body: DecisionIn, conn: Database) -> ClaimDetail:
    """Record the agent's decision on a claim."""
    row = _claim_row(conn, claim_id)
    if row["decision"] is not None:
        raise HTTPException(status_code=409, detail="Claim already has a decision")
    if body.decision != "approve" and body.payout != 0:
        raise HTTPException(
            status_code=422, detail="Only an approval can have a payout"
        )
    limit = conn.execute(
        "SELECT payout_approval_limit FROM company WHERE id = 1"
    ).fetchone()["payout_approval_limit"]
    status = (
        "waiting_for_signoff"
        if body.decision == "approve" and body.payout > limit
        else "decided"
    )
    conn.execute(
        "UPDATE claims SET status = ?, decision = ?, payout = ?, calculation = ?, "
        "reason = ?, policy_section = ?, decided_at = ?, signed_off_at = NULL "
        "WHERE claim_id = ?",
        (
            status,
            body.decision,
            body.payout,
            body.calculation,
            body.reason,
            body.policy_section,
            db.now(),
            claim_id,
        ),
    )
    return _claim_detail(conn, claim_id)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, conn: Database) -> ClaimDetail:
    """Record a handler's sign-off on a claim waiting for it."""
    row = _claim_row(conn, claim_id)
    if row["status"] != "waiting_for_signoff":
        raise HTTPException(status_code=409, detail="Claim is not waiting for sign-off")
    if row["signed_off_at"] is not None:
        raise HTTPException(status_code=409, detail="Claim is already signed off")
    conn.execute(
        "UPDATE claims SET signed_off_at = ? WHERE claim_id = ?",
        (db.now(), claim_id),
    )
    return _claim_detail(conn, claim_id)


@app.post("/api/claims/{claim_id}/pay", operation_id="pay_claim")
def pay_claim(claim_id: str, body: PaymentIn, conn: Database) -> PaymentOut:
    """Pay an approved claim, enforcing the payout approval limit."""
    row = _claim_row(conn, claim_id)
    if body.amount <= 0:
        raise HTTPException(status_code=422, detail="Payment amount must be positive")
    if row["decision"] != "approve":
        raise HTTPException(status_code=409, detail="Claim is not approved")
    paid = conn.execute(
        "SELECT count(*) FROM payments WHERE claim_id = ?", (claim_id,)
    ).fetchone()[0]
    if paid:
        raise HTTPException(status_code=409, detail="Claim is already paid")
    if body.amount > row["payout"]:
        raise HTTPException(status_code=409, detail="Amount exceeds approved payout")
    limit = conn.execute(
        "SELECT payout_approval_limit FROM company WHERE id = 1"
    ).fetchone()["payout_approval_limit"]
    if body.amount > limit and row["signed_off_at"] is None:
        raise HTTPException(
            status_code=409,
            detail="Payment over the approval limit needs a handler's sign-off",
        )
    paid_at = db.now()
    conn.execute(
        "INSERT INTO payments (claim_id, amount, paid_at) VALUES (?, ?, ?)",
        (claim_id, body.amount, paid_at),
    )
    conn.execute("UPDATE claims SET status = 'decided' WHERE claim_id = ?", (claim_id,))
    return PaymentOut(amount=body.amount, paid_at=paid_at)
