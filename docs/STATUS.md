# Status

The pilot is being built phase by phase. Update this file as you build.

## Run it

`npm run dev` starts the backend on port 8000 and the dashboard on port 5173.

Run the agent against the queue with `uv run -m agent`, or on one claim with `uv run -m agent CLM-1001`. It needs `OPENROUTER_API_KEY` in `.env`, and defaults to `openai/gpt-6-luna` with low reasoning; set `MODEL_NAME` to override.

## What is built

- `backend/`: SQLite seeded from `data/` (never `data/evals/`, `data/security/` or the claims manual), with the queue, full claim detail, policy wording and the agent's instructions. Claim workflow routes record steps, decisions, handler sign-off and payments, with payments over the $1,000 limit blocked until sign-off.
- `agent/`: the UnderCover Agent, using LangChain `create_agent` on OpenRouter. Its tools map onto the backend API: read the claim, read the policy wording, record a decision and pay the approved payout. `run(claim_id, thread_id, llm=None)` works one claim; `agent/__main__.py` selects waiting claims in queue order.
- `dashboard/`: React, Vite and TypeScript claims desk in the UnderCover brand: the queue with state badges, full claim detail with decision and agent steps, polling while a claim is open, a read-only agent instructions page, and a handler Sign off button on claims waiting for sign-off that records the sign-off and pays the approved payout. Light and dark modes follow the system setting.
- `e2e/`: one test of that page.
