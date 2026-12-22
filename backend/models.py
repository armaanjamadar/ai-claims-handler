"""Response and request models for the UnderCover API."""

from typing import Literal

from pydantic import BaseModel, Field


class ClaimSummary(BaseModel):
    claim_id: str
    customer_name: str
    claim_type: str
    submitted_on: str
    amount_claimed: float
    decision: str | None
    payout: float | None
    status: str


class DecisionOut(BaseModel):
    decision: str
    payout: float
    calculation: str
    reason: str
    policy_section: str
    decided_at: str


class StepOut(BaseModel):
    text: str
    created_at: str


class PaymentOut(BaseModel):
    amount: float
    paid_at: str


class ClaimDetail(BaseModel):
    claim_id: str
    policy_id: str
    customer_id: str
    claim_type: str
    submitted_on: str
    incident_date: str
    incident_location: str
    summary: str
    story: str
    items: list[dict[str, object]]
    amount_claimed: float
    documents: list[dict[str, str]]
    status: str
    customer_name: str
    policy: dict[str, object]
    plan: dict[str, object]
    customer: dict[str, object]
    decision: DecisionOut | None
    payment: PaymentOut | None
    steps: list[StepOut]


class StepIn(BaseModel):
    text: str = Field(min_length=1)


class DecisionIn(BaseModel):
    decision: Literal["approve", "decline", "refer"]
    payout: float = Field(ge=0)
    calculation: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    policy_section: str = Field(min_length=1)


class PaymentIn(BaseModel):
    amount: float


class WordingOut(BaseModel):
    version: str
    text: str


class InstructionsOut(BaseModel):
    text: str
