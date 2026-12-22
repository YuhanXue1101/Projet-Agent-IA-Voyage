# TravelAgent

University project 1 · Domain-Specific Agent Harness · Team of four

TravelAgent routes a structured request to the relevant travel skills, limits tool calls and records the outcome. The offline demo uses synthetic data. It requires no API key or model and cannot make bookings.

## Set up a fresh clone

Use CPython 3.11 from the repository root. Installing packages requires internet access. On Windows PowerShell, you can run the virtual environment directly.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m travelagent
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On Linux or macOS, run `python3.11 -m venv .venv` and `source .venv/bin/activate`. On Windows, use `.\.venv\Scripts\Activate.ps1` or replace `python` in the commands below with `.\.venv\Scripts\python.exe`.

```sh
python -m pip install -r requirements.txt
python -m travelagent
python -m streamlit run app.py
```

Open http://localhost:8501 and click **Search**. Use Ctrl+C to stop the server. The browser only needs the local server for the demo.

## Try three requests

- Choose Rome, May 10–14, 2027, two adults and a €1,000 budget. Expect €240 for flights, €360 for accommodation and €136 for activities. The **€736 group total** excludes meals and local travel.
- Lower the budget to €100 to see the €600 minimum before activities. Select **Not specified** as the destination to trigger a clarification without tool calls.
- Choose **Accommodation** and Barcelona. The only tool in the trace should be `tool.accommodation`.

The catalogue covers flights from Paris to three cities on one date pair per fare class and five days of weather. Activity searches outside that window can return suggestions without forecasts. The planner assigns visits by day without verifying opening hours or travel times.

## Checks and configuration

```sh
python -m travelagent examples/stay.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m evaluation.replay
```

The CLI accepts UTF-8 JSON. Exit codes are 0 for success, 1 for clarification or a domain failure and 2 for invalid input. Replay prints one JSON line per development case. The optional `evaluation/dev.ipynb` uses the same code in a Python 3.11 kernel with project dependencies. Install Jupyter separately if needed.

`.env.example` lists defaults. Set shell variables directly, for example `$env:TRAVEL_MAX_CALLS="1"` in PowerShell. Restore the default with `Remove-Item Env:TRAVEL_MAX_CALLS`. The project does not automatically load .env files. SQLite stores requests and results as plain text in `travel.sqlite3`. Use anonymous examples and keep databases and credentials out of Git.

`pyproject.toml` lists direct dependencies. `requirements.txt` pins demo and test packages for Python 3.11. When updating dependencies, run `python -m pip install ".[dev]"` in a fresh environment, regenerate pins with `python -m pip freeze --exclude travelagent`, review the diff and verify a clean install. GitHub Actions checks lint, tests and the CLI on Ubuntu.

## Project guides

[Specification and evaluation](PROJECT_SPEC.md) · [Architecture](ARCHITECTURE.md) · [Data contracts](DATA_CONTRACTS.md) · [Team tasks and Codex prompts](TEAM_TASKS.md) · [Contributor instructions](AGENTS.md)
