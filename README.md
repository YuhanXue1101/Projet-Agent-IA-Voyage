# TravelAgent

## Accommodation and evaluation

Use `registry(accommodation=archived_stays)` with `archived_stays` from
`travelagent.catalogue` and `registry` from `travelagent.tools` to replace only the
accommodation provider. Pass the resulting dictionary to `run(request, tools=tools)`.
The archived adapter accepts two adults for May 10–14, 2027. The default synthetic
catalogue also supports shorter stays inside that window. The skill checks every
night, adult capacity and the whole-property cost in cents. Planning applies the
group budget after combining travel costs. Runner retries only provider-raised
timeouts and connection failures. Local calls have no wall-clock deadline.

Run `python -m evaluation.validate_annotations --partial` to check submitted
files and list missing contributors. Run `python -m evaluation.validate_annotations`
before freezing all four files. Each contributor supplies five English cases in
`evaluation/test/pN.json` using the P2 schema. Only the text field goes to the model.
The validator checks field types, budget consistency, clarification, tool and fault
compatibility, duplicate IDs, normalized prompts and request/fault combinations
against submitted files and structured development cases. Review paraphrases and
the meaning of each success criterion manually before freezing the benchmark.

P2 used AI assistance to implement the adapters, source review, checks and draft
annotations. The [source review](docs/DATA_SOURCES.md) documents the missing hotel
tax fields and the resulting estimation policy.

## Planning, approval and charts

Every plan passes eleven checks in `travelagent/validation.py` before it is shown. The
validator recomputes costs from the selected offers without importing the planner. A failed
check stops the run with `invalid_plan` and leaves a `check.plan` event in the trace.
Travel days stay free when the flight lands after 17:00 or the return leaves before 12:00.

If the budget is too low, the app shows the cheapest feasible amount and waits for a click.
Approval starts a new run whose trace begins with `approval.budget`. Refusal keeps the budget.

Run `python -m streamlit run evaluation/charts.py` to preview charts with sample sizes on the
development cases. The [demo walkthrough](docs/DEMO.md) covers the script, design choices,
trade-offs and limitations.

## Context, retrieval and metrics

`build_context` in `travelagent/context.py` selects the constraints, results and sourced guide
passages that one skill needs. `retrieve` in `travelagent/retrieval.py` ranks the local
Wikivoyage excerpts with BM25 and returns nothing when no word matches.

```sh
python -m evaluation.benchmark --dev
python -m evaluation.benchmark --partial
python -m evaluation.benchmark
```

The commands run the development cases, the submitted held-out files and the full benchmark.
Raw runs go to `evaluation/runs/`, which Git ignores. Open `evaluation/dev.ipynb` for tables,
charts and failures. The [context and evaluation page](docs/CONTEXT_EVALUATION.md) covers
formulas, results, limitations and how to connect the baseline.

## Team datasets

Choose **Collected data > Compare May prices** in Streamlit to compare 4, 7, 14 or 31 nights for two adults departing on any day in May. The team table is in [comparisons.csv](data/may2027/comparisons.csv). Rebuild it offline with `python -m travelagent.calendar_prices` after refreshing the calendars.
For a detailed itinerary, choose **Collected data > Explore detailed offers and activities** and May 10-14, 2027. **Simulation** stays selected by default.
Both modes work offline. Read the [source review](docs/DATA_SOURCES.md)
and [exploration notebook](notebooks/data_exploration.ipynb) before using the data.

### Optional collection commands

Run these commands from the repository root with the project environment active.
No collection is required to use the included snapshots.

- `python scripts/public_data.py wiki climate` replaces the English guide excerpts and historical May weather. Other selectors are `airbnb`, `weather` and `places`. Omitting selectors refreshes all public datasets.
- `python -m travelagent.may` collects missing May calendar files with at most 27 searches per run. It uses a masked desktop prompt and checks both hourly and monthly allowances. Check every file for gaps after an interrupted run. Existing files are skipped, including partial ones.
- `python -m travelagent.collect_offers --window` fills missing detailed quotes for May 10-14 with at most nine searches. Add `--hotels-only` for up to three hotel searches. Keep credentials private.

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
