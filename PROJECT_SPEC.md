# TravelAgent — A Domain-Specific Agent Harness for Intelligent and Constraint-Aware Travel Planning

## Project 1 research question

With comparable models and data, does a controller that limits tool access, validates results and requests relevant clarifications improve travel task success and reduce unnecessary calls?

The MVP covers targeted searches and round trips from Paris to Rome, Barcelona or Lisbon for adults using EUR. Users should be able to clarify constraints, revise itineraries and understand estimates. Payments, bookings and sensitive personal data are excluded.

## Requirements and implementation status

| Requirement | Available now | Final demonstration target |
|---|---|---|
| Understand the task and select at least three skills | Form, four functions in registry.SKILLS | Free text, validated intent proposed by Ollama |
| Tools and retrieval | Tool registry, Pydantic, synthetic catalogue with provenance | Adapters with timeouts, document retrieval where useful |
| Context builder | Field and route checks in context | Select relevant constraints, results and sources |
| Persistent state and workflow | Python sequence, SQLite snapshots | LangGraph, session recovery and revisions |
| Controls and human intervention | Budget, capacity, clarification, limits and retries | Independent final validation, approval before relaxing constraints, bounded correction |
| Traces and demonstration | CLI, Streamlit, JSON and development notebook | Recorded inference replay, success and recovered failure |
| Experimental comparison | Seven annotated development cases and replay script | Baseline, at least 20 held-out cases, outputs and analysis |

## Protocol to freeze before evaluation

1. Tune only on `evaluation/dev.json`. Run `python -m evaluation.replay` to check status, error code and actual tool sequence with injected failures. These regression checks do not measure model performance.
2. Each member contributes five new cases to `evaluation/test/pN.json`. P2 removes duplicates and freezes 20 cases before day 5. Cover simple searches, complete trips, ambiguity, missing fields, impossible budgets, capacity, transient and persistent failures. Store an ID, English user text, hidden reference constraints, required and optional tools, allowed retries, injected fault, expected clarification or action, success criteria and budget ceiling. Never expose labels to the model.
3. P1 builds a simple extraction prompt and fixed pipeline baseline. Give both systems the same data and price calculations. Freeze model, version, temperature, hardware, failure schedule and limits. Isolate memory per case, alternate run order, repeat where possible and report deviations. Disclose inference outages.
4. Save anonymized inputs, raw answers, traces, monotonic timing, code version and parameters per case and system. Keep local runs in `evaluation/runs/` and select sanitized evidence for submission. Review disagreements in pairs with the same rubric.

| Metric | Definition |
|---|---|
| Task Success Rate | Cases meeting all annotated criteria / evaluated cases, including expected refusals and clarifications |
| Tool Error Rate | Failed attempts / all attempts, with injected failures reported separately |
| Unnecessary Tool Calls | Mean count per case of calls outside the allowed set or above permitted counts |
| Budget Compliance Rate | Proposals within the recalculated ceiling / priced proposals with a ceiling. Also track missing proposals |
| Recovery Rate | Resolved cases with recoverable failures / cases with recoverable failures |
| Clarification Accuracy | Correct ask-or-proceed decisions including required fields / annotated cases |
| Latency | End-to-end median and p95 in ms excluding human wait time, with cold starts identified |

Report numerators and denominators. Mark undefined ratios as not applicable. Compare paired outcomes, analyze representative failures and discuss the small sample. No comparative results are available yet.

## Deliverables and grading

- Report of up to 10 pages covering the problem, architecture diagram, workflow, data, model, experiments, results, limitations and improvements. Attribute contributions and AI tool use.
- Frozen repository snapshot with modular code, tests, versions, example configuration and reproducible setup without credentials.
- Streamlit application, notebook and a 5–8 minute video showing success, trace and an ambiguity or failure. Provide offline replay if inference is unavailable.
- Annotated cases, baseline and harness, scripts or notebook, sanitized raw outputs, metrics and representative traces.
- About 10–15 slides covering the use case, architecture, findings, one failure and conclusions. All four members present and explain their choices.

The score out of 100 is divided by five. Evaluation and analysis carry 20%, domain functionality 15%, controlled architecture 15%, reproducibility, testing and protection 15%, live demo and recovery 15%, code and report 10%, and presentation and understanding 10%. Verify that all four members registered on the course sheet before the stated November 13 deadline.
