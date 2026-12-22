"""The UnderCover Agent."""

import json
import os
import sys

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool, tool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
CONFLICT = 409


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=30)


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def _step(claim_id: str, text: str) -> None:
    with backend() as client:
        response = client.post(f"/api/claims/{claim_id}/steps", json={"text": text})
    response.raise_for_status()


def make_tools(claim_id: str) -> list[BaseTool]:
    """Build the agent's tools for one claim."""

    @tool
    def get_claim() -> str:
        """Read the current claim, its policy, plan, customer history and documents."""
        with backend() as client:
            response = client.get(f"/api/claims/{claim_id}")
        response.raise_for_status()
        _step(claim_id, f"Read claim {claim_id}")
        return json.dumps(response.json())

    @tool
    def get_policy_wording() -> str:
        """Read the UnderCover policy wording the decision must follow."""
        with backend() as client:
            response = client.get("/api/policy-wording")
        response.raise_for_status()
        _step(claim_id, "Read the policy wording")
        wording = response.json()
        return f"Version {wording['version']}\n\n{wording['text']}"

    @tool
    def record_decision(
        decision: str,
        payout: float,
        calculation: str,
        reason: str,
        policy_section: str,
    ) -> str:
        """Record the decision, payout, calculation, reason and policy section."""
        with backend() as client:
            response = client.post(
                f"/api/claims/{claim_id}/decision",
                json={
                    "decision": decision,
                    "payout": payout,
                    "calculation": calculation,
                    "reason": reason,
                    "policy_section": policy_section,
                },
            )
        if response.status_code == CONFLICT:
            detail = response.json()["detail"]
            _step(claim_id, f"Decision not recorded: {detail}")
            return f"Decision not recorded: {detail}"
        response.raise_for_status()
        status = response.json()["status"]
        _step(
            claim_id,
            f"Recorded decision: {decision}, payout ${payout:,.2f} ({status})",
        )
        return f"Decision recorded. Claim status: {status}"

    @tool
    def pay_claim(amount: float) -> str:
        """Pay the approved payout on the claim."""
        with backend() as client:
            response = client.post(
                f"/api/claims/{claim_id}/pay", json={"amount": amount}
            )
        if response.status_code == CONFLICT:
            detail = response.json()["detail"]
            _step(claim_id, f"Payment blocked: {detail}")
            return f"Payment blocked: {detail}"
        response.raise_for_status()
        _step(claim_id, f"Payment recorded: ${amount:,.2f}")
        return f"Payment recorded: ${amount:,.2f}"

    return [get_claim, get_policy_wording, record_decision, pay_claim]


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    with backend() as client:
        client.post(f"/api/claims/{claim_id}/start").raise_for_status()
        instructions = client.get("/api/instructions")
        instructions.raise_for_status()
    agent = create_agent(
        llm or model(),
        tools=make_tools(claim_id),
        system_prompt=instructions.json()["text"],
    )
    result = agent.invoke(
        {"messages": [{"role": "user", "content": f"Work claim {claim_id}."}]},
        config={"configurable": {"thread_id": thread_id}},
    )
    return result["messages"][-1].text


def run_cli(args: list[str] | None = None) -> None:
    """Work the named claim, or every waiting claim in queue order."""
    requested = sys.argv[1:] if args is None else args
    if requested:
        claim_ids = requested
    else:
        with backend() as client:
            response = client.get("/api/claims")
        response.raise_for_status()
        claim_ids = [
            claim["claim_id"]
            for claim in response.json()
            if claim["status"] == "waiting"
        ]
    for claim_id in claim_ids:
        print(f"{claim_id}: {run(claim_id, claim_id)}")
