"""SQLite storage for the UnderCover pilot."""

import json
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

SCHEMA = """
CREATE TABLE IF NOT EXISTS company (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL,
    currency TEXT NOT NULL,
    payout_approval_limit REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS plans (
    plan TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS handlers (
    handler_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    email TEXT NOT NULL,
    can_approve_over_limit INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS policies (
    policy_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    plan TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    claim_type TEXT NOT NULL,
    submitted_on TEXT NOT NULL,
    amount_claimed REAL NOT NULL,
    position INTEGER NOT NULL,
    status TEXT NOT NULL,
    data TEXT NOT NULL,
    decision TEXT,
    payout REAL,
    calculation TEXT,
    reason TEXT,
    policy_section TEXT,
    decided_at TEXT,
    signed_off_at TEXT
);
CREATE TABLE IF NOT EXISTS steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    amount REAL NOT NULL,
    paid_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS policy_wording (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    version TEXT NOT NULL,
    text TEXT NOT NULL
);
"""

_initialized: set[Path] = set()


def db_path() -> Path:
    """Return the SQLite file path from UNDERCOVER_DB or the backend folder."""
    configured = os.getenv("UNDERCOVER_DB")
    return Path(configured) if configured else ROOT / "backend" / "undercover.db"


def connect() -> sqlite3.Connection:
    """Open a connection to the pilot database."""
    conn = sqlite3.connect(db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def now() -> str:
    """Return the current UTC time as an ISO timestamp."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def _load(name: str) -> Any:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _seed(conn: sqlite3.Connection) -> None:
    company = _load("company.json")
    conn.execute(
        "INSERT INTO company (id, name, currency, payout_approval_limit) "
        "VALUES (1, ?, ?, ?)",
        (company["name"], company["currency"], company["payout_approval_limit"]),
    )
    for plan in _load("plans.json")["plans"]:
        conn.execute(
            "INSERT INTO plans (plan, name, data) VALUES (?, ?, ?)",
            (plan["plan"], plan["name"], json.dumps(plan)),
        )
    for handler in _load("handlers.json"):
        conn.execute(
            "INSERT INTO handlers "
            "(handler_id, name, role, email, can_approve_over_limit) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                handler["handler_id"],
                handler["name"],
                handler["role"],
                handler["email"],
                int(handler["can_approve_over_limit"]),
            ),
        )
    for customer in _load("customers.json"):
        conn.execute(
            "INSERT INTO customers (customer_id, name, data) VALUES (?, ?, ?)",
            (customer["customer_id"], customer["name"], json.dumps(customer)),
        )
    for policy in _load("policies.json"):
        conn.execute(
            "INSERT INTO policies (policy_id, customer_id, plan, data) "
            "VALUES (?, ?, ?, ?)",
            (
                policy["policy_id"],
                policy["customer_id"],
                policy["plan"],
                json.dumps(policy),
            ),
        )
    for position, claim in enumerate(_load("claims.json")):
        conn.execute(
            "INSERT INTO claims (claim_id, policy_id, customer_id, claim_type, "
            "submitted_on, amount_claimed, position, status, data) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                claim["claim_id"],
                claim["policy_id"],
                claim["customer_id"],
                claim["claim_type"],
                claim["submitted_on"],
                claim["amount_claimed"],
                position,
                "waiting",
                json.dumps(claim),
            ),
        )
    wording = (DATA / "policy_wording.md").read_text(encoding="utf-8")
    conn.execute(
        "INSERT INTO policy_wording (id, version, text) VALUES (1, ?, ?)",
        (company["policy_wording_version"], wording),
    )


def initialize() -> None:
    """Create and seed the database once for its path."""
    path = db_path()
    if path in _initialized:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT count(*) FROM claims").fetchone()[0] == 0:
            _seed(conn)
    _initialized.add(path)


def instructions() -> str:
    """Return the agent's read-only instructions."""
    return (ROOT / "backend" / "instructions.md").read_text(encoding="utf-8")
