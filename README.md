# UnderCover

UnderCover is a fictional travel insurer. This repository holds the claims pilot: a FastAPI and SQLite backend that enforces the payment rules, the UnderCover Agent that decides claims from the policy wording through the backend API, a React dashboard for claims handlers, and Playwright end-to-end tests.

## Run it

Install dependencies once with `uv sync` and `npm install`. Put `OPENROUTER_API_KEY` in `.env`.

- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173.
- `uv run -m agent` works every waiting claim in queue order.
- `uv run -m agent CLM-1001` works one claim.
- `npm run check` runs the Python, TypeScript and end-to-end checks.

The backend seeds SQLite from `data/` when the database is empty; set `UNDERCOVER_DB` to use another database file. It never loads `data/evals/`, `data/security/` or the claims manual.

To score the backend's decisions against the handlers' decisions, run `uv run -m agent.evaluate` while the backend is running.

## Docs

The product brief, technical choices, standards and current status are in `docs/`, starting with `docs/SPEC.md`, `docs/TECH_STACK.md` and `docs/STATUS.md`.
