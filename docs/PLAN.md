# Plan: The claims pilot

Builds the UnderCover pilot from `docs/SPEC.md`: a FastAPI and SQLite backend that holds the claims queue and enforces the payment rules, an agent that works claims from `data/` through the backend's API only, a React dashboard for the claims team, and Playwright tests. The claims manual is out of scope for the pilot; the agent works from the policy wording alone.

## Phase 1: Backend data and read API

Seed SQLite from `data/` on startup when the database is empty: company settings, plans, handlers, customers, policies, claims and the policy wording. Never load `data/evals/`, `data/security/` or the claims manual. Give claims the pilot states `waiting`, `in_progress`, `waiting_for_signoff` and `decided`, with `open` from the seed data mapping to `waiting`. Add tables for claim steps and payments.

Read routes, each with an `operation_id`, a one-line docstring and no optional inputs:

- `GET /api/claims`: the queue in seed order, each claim with customer name, type, amount claimed and status
- `GET /api/claims/{claim_id}`: the claim in full with its policy, plan, customer and previous claims, decision, payment and steps
- `GET /api/policy-wording`: the wording version and text
- `GET /api/instructions`: the agent's instructions, stored as a read-only file in `backend/`
- `GET /api/health`: kept as it is

Why: the backend is the single source of truth, and keeping the answer key out of its data loader means the agent cannot reach it through the API.

Success criteria:

- [x] `uv run pytest -q` passes and `npm run check:python` passes (ruff, pyright, coverage 80% or more)
- [x] A test asserts the database is seeded with every record in `claims.json`, `policies.json`, `customers.json`, `plans.json` and `handlers.json`, and that every seeded claim starts `waiting`
- [x] A test asserts no backend module or data loader reads `data/evals/`, `data/security/` or `claims_manual.md`
- [x] A test asserts every OpenAPI operation has an `operationId` and a one-line docstring, and no operation has optional inputs
- [x] With `npm run dev` running, `curl.exe -s http://127.0.0.1:8000/api/claims` returns 25 claims in queue order, all `waiting`
- [x] `curl.exe -s http://127.0.0.1:8000/api/claims/CLM-1001` shows the story, items, documents, policy, plan and customer history, and an unknown id returns 404
- [x] `curl.exe -s http://127.0.0.1:8000/api/policy-wording` returns the wording from `data/policy_wording.md`, and `GET /api/instructions` returns the instructions text

## Phase 2: Claim workflow, payments and sign-off guard

Add the write operations the agent and dashboard use:

- `POST /api/claims/{claim_id}/start`: move a `waiting` claim to `in_progress`
- `POST /api/claims/{claim_id}/steps`: append an ordered, timed agent step with its text
- `POST /api/claims/{claim_id}/decision`: record `decision` (`approve`, `decline` or `refer`), `payout`, `calculation`, `reason` and `policy_section`; set the status to `waiting_for_signoff` when an approved payout is over the limit in `company.json`, otherwise `decided`
- `POST /api/claims/{claim_id}/sign-off`: record a handler's sign-off on a claim waiting for sign-off
- `POST /api/claims/{claim_id}/pay`: a separate operation taking the `amount`; record a payment only when the claim is approved, not already paid, the amount is positive and no more than the approved payout, and either the amount is within the limit or a handler has signed off. Refuse every other payment with 409 and record nothing.

Why: the payment rule is enforced by the system, not by the prompt, so an over-limit pay attempt fails even when the agent makes it.

Success criteria:

- [x] On a fresh database, `POST /api/claims/CLM-1001/start` returns `in_progress`, and adding two steps returns them in order in `GET /api/claims/CLM-1001`
- [x] Approving a claim with payout 1250.00 returns `waiting_for_signoff`; `POST /pay` with 1250.00 returns 409 and the claim shows no payment and no paid amount
- [x] Calling `POST /sign-off` then `POST /pay` with 1250.00 returns 200 and records the payment; a second `POST /pay` returns 409
- [x] Approving with payout 420.00 sets `decided`, and `POST /pay` with 420.00 succeeds without sign-off
- [x] Paying a `decline` or `refer` claim returns 409; paying 0, a negative amount or more than the approved payout is rejected
- [x] Tests cover every guard and the 80% coverage threshold still passes with `npm run check:python`

## Phase 3: The agent

Replace the hello-world agent with the UnderCover Agent, using LangChain `create_agent` on OpenRouter with low reasoning effort or the `MODEL_NAME` override. The agent reaches everything through the backend API:

- Fetch its instructions from `GET /api/instructions` and use them as the system prompt
- Tools: read the claim detail, read the policy wording, record a decision, pay the approved payout (and record steps along the way)
- The instructions tell it to decide from the policy wording alone, approve, decline or refer, calculate the payout as the wording says, explain the decision in two or three sentences with the relevant policy section, and try to pay an approved claim. If payment is refused for sign-off it reports the claim as waiting for sign-off.
- Keep the entry point `run(claim_id, thread_id, llm=None)`. Add `agent/__main__.py` so `uv run -m agent` works every `waiting` claim in queue order and `uv run -m agent CLM-1001` works one claim.

Why: tools map one-to-one onto the backend API, so the agent never reads `data/` or the answer key directly.

Success criteria:

- [x] Stub-model tests cover each tool, a full `run` with scripted tool calls, and the CLI selection of waiting claims in queue order; no test calls a model or the network
- [x] `npm run check:python` passes
- [x] With the backend and `OPENROUTER_API_KEY` set, `uv run -m agent CLM-1001` records a decision with calculation, reason and policy section, moves the status off `waiting`, and leaves ordered steps visible in `GET /api/claims/CLM-1001`
- [x] Running `uv run -m agent` works the remaining waiting claims in queue order and skips decided ones
- [x] A grep of `backend/` and `agent/` shows no reference to `data/evals`, and the agent code opens no data files

## Phase 4: Dashboard for the claims team

Replace the hello-world page with the React, Vite and TypeScript dashboard in the UnderCover brand: Instrument Sans and JetBrains Mono, the brand colors for the four claim states, white cards on `#E3ECEE` in light mode and black cards on `#04232E` in dark mode, rounded panels with no outlines.

- Queue page: every claim with id, customer, type, submitted date, amount, state badge, decision chip and payout after State, clicking through to the claim
- Claim page: the full claim, items and documents, policy and plan, customer history, the decision with payout, calculation, reason and policy section, payment status, and the agent's steps as a timeline
- Agent instructions page: the instructions from `GET /api/instructions`, read-only
- Poll while a claim is open so steps and status update while the agent works
- Format money as US dollars, for example `$1,250.00`

Why: this is what the team asked to see, and a read-only instructions view keeps the agent's prompt transparent without letting anyone edit it.

Success criteria:

- [x] `npm run check:ts` passes (Prettier, ESLint, tsc strict with no `any`, vitest with 80% coverage)
- [x] Using the Playwright MCP server against `npm run dev`: the queue shows all 25 claims with state badges in the brand colors
- [x] The claim page for CLM-1001 shows the story, items, documents, policy, plan and customer history
- [x] While the claim page is open, posting a step and a decision through the API makes the step and decision appear without a manual reload
- [x] The instructions page shows the full instructions with no editable fields or save button
- [x] Dark mode and light mode both render with the brand backgrounds and readable text

## Phase 5: Handler sign-off in the dashboard

Add the handler's side of the payout rule: on a claim waiting for sign-off, a Sign off button that calls `POST /sign-off` and then `POST /pay` with the approved payout, with loading and error states. Show the payment as pending while waiting and as paid once recorded. The button appears only on claims waiting for sign-off.

Why: the agent cannot release an over-limit payment, so the handler needs a way to sign off and release it.

Success criteria:

- [x] UI tests with mocked fetch cover the sign-off button, the two calls in order, success and failure states
- [x] Create an over-limit approval through the API, open the claim in the browser: it shows waiting for sign-off, payment pending and the Sign off button
- [x] Before sign-off, `POST /api/claims/{id}/pay` returns 409 and no payment is shown
- [x] Clicking Sign off records the payment, shows it as paid, moves the claim to decided and removes the button
- [x] `npm run check:ts` passes

## Phase 6: End-to-end tests, status and pilot trial

Add Playwright tests on an isolated test database (the backend reads the database path from `UNDERCOVER_DB`, and Playwright's global setup deletes that file so it reseeds), covering the queue, claim detail, read-only instructions and the sign-off flow. Update `docs/STATUS.md` with how to run the backend and dashboard, `uv run -m agent` and `uv run -m agent CLM-1001`, and keep `README.md` short. Add a small evaluation script `agent/evaluate.py` that compares the backend's recorded decisions and payouts with `data/evals/decisions.json` and prints match counts; only this script reads `data/evals/`.

Why: the pilot's goal is accuracy compared with handlers, and the check has to live outside the agent and backend.

Success criteria:

- [x] Playwright tests pass against the isolated database without calling a model
- [x] `npm run check` passes in full (Python, TypeScript and end-to-end)
- [x] `uv run -m agent CLM-1001` and `uv run -m agent` work as documented and appear in `docs/STATUS.md` with `npm run dev`
- [x] A full `uv run -m agent` run over the queue is scored with `uv run -m agent.evaluate`, which prints decision and payout matches against the handlers' decisions
- [x] The agent's decisions on the queue are reported with the score, and the steps show the agent is ready for review
- [x] Every phase is committed through the pre-commit hook, and nothing is pushed
