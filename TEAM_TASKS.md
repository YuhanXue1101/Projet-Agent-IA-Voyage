# Working as a team of four

Keep `main` stable. Use short branches named `feat/p1-routing`, `feat/p2-tools`, `feat/p3-context` and `feat/p4-planning`. Merge small pull requests daily after peer review and passing CI. Update main before creating a new branch.

```sh
git switch main
git pull --ff-only
git switch -c feat/p1-routing
```

Substitute your branch name. Coordinate shared contracts before updating consumers. P1 integrates shared dependencies. Each member writes separate tests and contributes five English scenarios in `evaluation/test/pN.json` following the [protocol](PROJECT_SPEC.md). Everyone documents decisions and AI assistance, analyzes a failure and contributes to the report, slides and presentation.

## P1 · Agent and transport

Own `travelagent/harness.py`, `store.py`, `skills/transport.py` and the planned LLM and `evaluation/baseline.py` modules. Start with local tools and an injectable fake model. Preserve run, State and traces. Coordinate context with P3 and tools with P2. Prioritize routing and the baseline before live flight integrations.

In `tests/test_transport.py` and `tests/test_workflow.py` verify that a flight search skips accommodation, resuming a session preserves the correct budget and forbidden decisions are rejected. Provide a workflow diagram and model settings.

**Starter prompt**

> I am P1 on TravelAgent. Read AGENTS.md, TEAM_TASKS.md and DATA_CONTRACTS.md. Run tests, then implement English text extraction into Request behind an injectable interface using a deterministic double. Test clarification and flight-only searches. Preserve run and SQLite. Prepare the fixed baseline using the same tools. Coordinate LangGraph and Ollama dependencies and keep offline mode as the default. Explain decisions and limitations.

## P2 · Source review, tools and accommodation

### First task · Two to three hours at the start of day 2

Review these six sources to help the team decide which ones to integrate. Everyone else can continue with the synthetic catalogue.

| Candidate source | Priority check | Integration owner |
|---|---|---|
| SerpApi Google Flights | Round-trip prices, dates and adult count | P1 |
| SerpApi Google Hotels | Nightly versus stay prices, capacity and availability | P2 |
| Inside Airbnb | City coverage, collection dates and usable columns | P2 |
| OpenStreetMap / Overpass | Place categories and coordinates | P3 |
| Open-Meteo | Forecast horizon and historical data distinction | P3 |
| Wikivoyage | Useful RAG excerpts, attribution and reuse | P3 |

Check Rome, Barcelona and Lisbon coverage, pricing, quotas, key requirements, format, quality, ease of Python access, offline storage and redistribution rights. Where possible make a free request or load a small sample. Record access limitations and move on if blocked.

**P2 deliverables**

- `docs/DATA_SOURCES.md` with one row per source, official link, review date, tested versus documented claims, unknowns and a reasoned recommendation to adopt, defer or reject.
- `notebooks/data_exploration.ipynb` with reproducible checks. Isolate network calls in explicitly run cells and remove credentials from outputs.
- `data/samples/` for small anonymized samples permitted for redistribution. Otherwise document how to reproduce the check without publishing the data.

P4 consumes normalized results for planning and display. P2 shares findings at the end of the review and resumes technical work.

### Second task · Tools and accommodation

Own `travelagent/tools.py`, `offline.py`, `skills/accommodation.py` and `evaluation/dev.json`. The interface pairs fetch(Request) with a TypeAdapter. Inject transient failures with replace. P1 and P3 develop adapters in separate files. Consolidate annotated cases and verify their independence.

In `tests/test_tools.py` and `tests/test_accommodation.py` cover capacity, availability, full stay costs, timeouts, invalid output, attempt counts and traces. Document sources, dates and limitations.

**Starter prompt**

> I am P2 on TravelAgent. Read AGENTS.md, TEAM_TASKS.md and DATA_CONTRACTS.md. Start with the two to three hour review of all six sources. Produce docs/DATA_SOURCES.md and notebooks/data_exploration.ipynb. Separate observed results from documentation and report blocked access. Keep only anonymized, redistributable extracts in data/samples/. Leave flight integration to P1 and activities, weather and RAG to P3. Then test Runner and add a swappable accommodation adapter with failure, timeout and capacity tests. Preserve registry and offline mode. Propose an annotation validator for the four test files. Run the suite and explain what the controls guarantee.

## P3 · Context and activities

Own `travelagent/context.py`, `registry.py`, `skills/activities.py`, `evaluation/dev.ipynb` and the planned `evaluation/metrics.py`. Use weather fixtures and replay traces. Agree on minimal context with P1. Start with lexical retrieval over a few sourced local documents before deciding whether embeddings help.

In `tests/test_activities.py` and `tests/test_metrics.py` check rain, indoor preferences, missing weather, sourced excerpts and zero denominators. Deliver the notebook, formulas and failure analysis.

**Starter prompt**

> I am P3 on TravelAgent. Read AGENTS.md, TEAM_TASKS.md and PROJECT_SPEC.md. Build a pure function in context.py to select relevant constraints and information for a skill. Preserve route and missing_fields. Test activity relevance and missing weather with local fixtures. Prepare notebook metrics using development traces and distinguish them from the future benchmark. Explain decisions and test offline.

## P4 · Planning and interface

Own `travelagent/skills/planning.py`, `app.py` and the planned `evaluation/charts.py`. Start from `run(REFERENCE).results` and copy data locally to simulate incompatible offers. Planning consumes all three search results. Agree on approval status with P1 and chart columns with P3.

In `tests/test_planning.py` and `tests/test_app.py` check independent cost calculations, exact ceilings, infeasibility, rain, free days and readable traces. Deliver charts with sample sizes, the demo walkthrough and its limitations.

**Starter prompt**

> I am P4 on TravelAgent. Read AGENTS.md, TEAM_TASKS.md and DATA_CONTRACTS.md. Add an independent Python validator for itineraries and integer-cent budgets. Test overspending, incompatible constraints and rain. Then improve app.py to show constraints, sources and free days in English. Preserve the Rome case and AppTest checks. Leave registries unchanged. Run the tests and explain trade-offs.

## Schedule

| Day | Shared outcome |
|---|---|
| 1 | Local setup for everyone, v1 contracts, demo and reference tests |
| 2 | P2 shares the six-source review after two to three hours. Everyone develops on separate branches with doubles, unit tests and five proposed cases |
| 3 | Integrate skills and the first text route. Check three journeys as a team and freeze interfaces |
| 4 | Finalize limits, memory, recovery and baseline. Freeze held-out cases. Defer optional APIs if needed |
| 5 | Run paired comparisons under equal settings, retain traces, review errors and metrics |
| 6 | Write the report, prepare charts and slides, rehearse with a timer and verify on another computer |
| 7 | Make targeted fixes, rerun reproduction checks, record the video, tag the release and submit |
