# Status

The pilot is built through Phase 6 of `docs/PLAN.md`. Update this file as the product changes.

## Run it

Install with `uv sync` and `npm install`, and put `OPENROUTER_API_KEY` in `.env`. The agent defaults to `openai/gpt-6-luna` with low reasoning; set `MODEL_NAME` to override the model.

- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173. Open `http://localhost:5173`.
- `uv run -m agent CLM-1001` works one claim.
- `uv run -m agent` works every `waiting` claim in queue order and skips claims already decided.
- `uv run -m agent.evaluate` scores the backend's recorded decisions and payouts against `data/evals/decisions.json` while the backend is running.
- `npm run check` runs ruff, pyright, pytest with coverage, Prettier, ESLint, tsc, vitest with coverage and the Playwright end-to-end tests.

The backend reads `UNDERCOVER_DB` for its SQLite path, defaulting to `backend/undercover.db`. The end-to-end tests set it to `e2e/undercover-e2e.db`, run the backend and dashboard on ports 8010 and 5174, and Playwright's global setup deletes that file so the database reseeds. Tests never call a model.

## What is built

- `backend/`: SQLite seeded from `data/` (never `data/evals/`, `data/security/` or the claims manual), with the queue, full claim detail, policy wording and the agent's instructions. Claim workflow routes record steps, decisions, handler sign-off and payments, with payments over the $1,000 limit blocked until sign-off.
- `agent/`: the UnderCover Agent, using LangChain `create_agent` on OpenRouter. Its tools map onto the backend API: read the claim, read the policy wording, record a decision and pay the approved payout. `run(claim_id, thread_id, llm=None)` works one claim; `agent/__main__.py` selects waiting claims in queue order. `agent/evaluate.py` is the only module that reads `data/evals/`.
- `dashboard/`: React, Vite and TypeScript claims desk in the UnderCover brand: light `#E3ECEE` and dark `#04232E` backgrounds, Instrument Sans headings and body, and JetBrains Mono for money and identifiers. The queue shows state badges, decision chips, and decision and payout columns after State. Claim detail uses independently stacked two-column panels, with polling while a claim is open, a read-only agent instructions page, and a handler Sign off button on claims waiting for sign-off that records the sign-off and pays the approved payout. Dates use DD/MM/YYYY and timestamps use DD/MM/YYYY HH:MM:SS. Light and dark modes follow the system setting.
- `e2e/`: Playwright tests against an isolated, reseeded database covering the queue, claim detail, read-only instructions and the handler sign-off flow.

## Scoring

A full run over the queue (`uv run -m agent CLM-1001` followed by `uv run -m agent`, scored with `uv run -m agent.evaluate`) scored:

- Decisions: 16/25 match
- Payouts: 17/25 match

The run recorded 15 approvals, 5 declines and 5 referrals. Three over-limit approvals (CLM-1003, CLM-1008 and CLM-1011) are waiting for handler sign-off; the other 12 approvals were paid and decided. Every claim has its decision, payment status and ordered steps recorded for review.
