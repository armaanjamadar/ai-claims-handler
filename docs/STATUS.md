# Status

The pilot is being built phase by phase. Update this file as you build.

## Run it

`npm run dev` starts the backend on port 8000 and the dashboard on port 5173.

## What is built

- `backend/`: SQLite seeded from `data/` (never `data/evals/`, `data/security/` or the claims manual), with the queue, full claim detail, policy wording and the agent's instructions. Claim workflow routes record steps, decisions, handler sign-off and payments, with payments over the $1,000 limit blocked until sign-off.
- `agent/`: the hello-world skeleton so far.
- `dashboard/`: one page that shows whether the backend is up.
- `e2e/`: one test of that page.
