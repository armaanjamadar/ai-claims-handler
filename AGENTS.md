# UnderCover

UnderCover Travel Insurance is a fictional travel insurer. Its claims handlers work through a queue of claims by hand, and over the three weeks we build them a claims platform: a backend, a dashboard for the handlers, and the UnderCover Agent, which decides claims. The product grows with each build, and in Week 3 it goes into production on AWS.

## Start here

IMPORTANT: before you plan, build or change anything in the product, or answer questions about it, read each of these files in full:

1. `docs/SPEC.md`: what the business needs
2. `docs/TECH_STACK.md`: the tech choices
3. `docs/CODE_STANDARDS.md`: how to write the code
4. `docs/PROCESS.md`: how to plan, build and check the work
5. `docs/BRAND.md`: the look
6. `docs/STATUS.md`: what's built so far and how to run it
7. `docs/PLAN.md`: the plan for the pilot. Future plans go in their own documents, such as `docs/PLAN_HARNESS.md`, as we get there

## Folders

- `docs/`: the main documentation for the product build
- `backend/`, `agent/`, `dashboard/` and `e2e/`: the product
- `context/`: data governance's files, which become UnderCover's context layer on Week 3 Day 3
- `runtime/` and `agentcore/`: the platform team's files for AgentCore Runtime, from Week 3 Day 4
- `data/`: UnderCover's business data
- `labs/`: the course's Jupyter notebooks and the brief for each build day
- `guides/`: guides to the command line, git, Python and other foundations
- `setup/`: the setup notebook, the installation steps, the course guide and the git guide
- `assets/`: images used in the notebooks
- `community_contributions/`: students' contributions