# Contributor instructions

TravelAgent is a one-week university project for four students. The goal is to make LLM decisions in travel planning explainable, reproducible and verifiable.

Before major changes, read the [specification](PROJECT_SPEC.md), [architecture](ARCHITECTURE.md), [contracts](DATA_CONTRACTS.md) and [team assignments](TEAM_TASKS.md). Run `git status -sb` and preserve work in progress.

- P1 owns the workflow, SQLite, LLM, transport and baseline. P2 owns tools, data, accommodation and scenarios. P3 owns the skill registry, context, activities, RAG and metrics. P4 owns planning, budgets, UI and charts.
- P2 starts with a two to three hour review of the six travel sources in TEAM_TASKS.md. Consult `docs/DATA_SOURCES.md` when available. Each member integrates their own sources and can work with synthetic data meanwhile.
- Focus edits on your module and tests. Propose shared `models.py` changes in a small coordinated PR with an example, SQLite and consumer impacts, compatibility tests and updated contracts. Prefer optional additions over renames.
- Use English for project code, documentation, prompts, UI, examples and evaluation data. Keep compatibility with earlier saved requests. Calculate in integer euro cents. Preserve provenance, unknown values and statuses. Never fabricate prices or evaluation results.
- Follow UI → harness → skills → validated tools → providers. No implicit network calls. Keep injectable test doubles and the keyless offline demo. Bound calls and trace failures. Exclude secrets, personal data and local databases.
- Add a success test and a relevant failure test for each behavior change. In the virtual environment run `python -m ruff check .`, `python -m ruff format --check .`, `python -m pytest -q` and `python -m travelagent`. Run `python -m evaluation.replay` after behavior changes. Document new commands and limitations in the README. Never tune held-out cases to improve scores.
