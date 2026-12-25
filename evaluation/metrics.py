"""Metrics defined in PROJECT_SPEC.md, computed from annotated cases and saved states.

A run is {"system", "case_id", "elapsed_ms", "state"}. Rate rows and latency rows follow the
columns of evaluation/charts.py. Everything is judged against the annotated request, never
against the request that a system understood, so an extraction error counts as a failure.
"""

from collections import Counter

from evaluation.validate_annotations import Case
from travelagent.context import missing_fields
from travelagent.models import Request, State
from travelagent.validation import check_plan


def action(state: State) -> str:
    return state.issue.code if state.status == "failed" else state.status


def attempts(state: State) -> list:
    return [e for e in state.trace if e.attempt]


def tool_name(event) -> str:
    return event.step.removeprefix("tool.")


def offers_match(q: Request, state: State) -> bool:
    """Check the proposal itself, because a correct status can hide a wrong offer."""
    r = state.results
    if q.intent == "planning":
        return state.plan is not None and all(c.ok for c in check_plan(q, r, state.plan))
    if q.intent == "transport":
        return bool(r.flights) and all(
            f.city == q.destination
            and f.origin == q.origin
            and (f.outbound.date(), f.inbound.date()) == (q.start, q.end)
            for f in r.flights
        )
    if q.intent == "accommodation":
        return bool(r.stays) and all(
            s.city == q.destination
            and s.capacity >= q.adults
            and s.start <= q.start
            and s.end >= q.end
            for s in r.stays
        )
    return bool(r.activities and r.activities.options) and all(
        a.city == q.destination and (a.indoor or not q.preferences.indoor_only)
        for a in r.activities.options
    )


def proposal_costs(q: Request, state: State) -> list[int]:
    """Group prices recomputed from the offers. Options of a targeted search stand alone."""
    r, nights = state.results, (q.end - q.start).days if q.start and q.end else 0
    if state.status != "ok" or not q.adults:
        return []
    if state.plan:
        p = state.plan
        visits = sum(d.activity.admission_cents for d in p.days if d.activity)
        per_adult = p.flight.roundtrip_cents + visits
        return [per_adult * q.adults + p.stay.nightly_cents * nights]
    if q.intent == "transport":
        return [f.roundtrip_cents * q.adults for f in r.flights or []]
    if q.intent == "accommodation":
        return [s.nightly_cents * nights for s in r.stays or []]
    if q.intent == "activities" and r.activities:
        return [a.admission_cents * q.adults for a in r.activities.options]
    return []


def within_budget(q: Request, state: State) -> bool:
    return q.budget_cents is None or all(
        cost <= q.budget_cents for cost in proposal_costs(q, state)
    )


def clarified_correctly(case: Case, state: State) -> bool:
    expected = set(missing_fields(case.request))
    asked = set(state.issue.missing) if state.status == "clarify" and state.issue else set()
    return (state.status == "clarify") == bool(expected) and asked == expected


def succeeded(case: Case, state: State) -> bool:
    """Expected action, required tools, correct questions and offers that fit the request."""
    if action(state) != case.expected_action or not clarified_correctly(case, state):
        return False
    if not set(case.required_tools) <= {tool_name(e) for e in attempts(state)}:
        return False
    if case.expected_action != "ok":
        return True
    return offers_match(case.request, state) and within_budget(case.request, state)


def unnecessary_calls(case: Case, state: State) -> int:
    """Calls to a tool outside the annotation, or repeated without a failure to recover from."""
    allowed = set(case.required_tools + case.optional_tools)
    calls = Counter(tool_name(e) for e in attempts(state))
    failures = Counter(tool_name(e) for e in attempts(state) if e.outcome == "transient")
    return sum(
        max(0, n - 1 - min(case.allowed_retries, failures[tool])) if tool in allowed else n
        for tool, n in calls.items()
    )


def judge(case: Case, state: State) -> dict:
    """One readable line per case, used for the failure analysis."""
    events = attempts(state)
    failed = [e for e in events if e.outcome != "ok"]
    injected = [e for e in failed if case.fault and tool_name(e) == case.fault.tool]
    return {
        "case_id": case.id,
        "expected": case.expected_action,
        "observed": action(state),
        "success": succeeded(case, state),
        "clarification_ok": clarified_correctly(case, state),
        "attempts": len(events),
        "failed": len(failed),
        "injected": len(injected),
        "unnecessary": unnecessary_calls(case, state),
        "priced": bool(proposal_costs(case.request, state))
        and case.request.budget_cents is not None,
        "in_budget": within_budget(case.request, state),
        "recoverable": bool(case.fault and case.fault.kind.endswith("_once")),
    }


def judged_runs(cases: list[Case], runs: list[dict]) -> list[dict]:
    """Judge every run. Refuse gaps, because a skipped case would improve the score."""
    by_id = {c.id: c for c in cases}
    seen = Counter((r["system"], r["case_id"]) for r in runs)
    expected = {(system, c) for system in {r["system"] for r in runs} for c in by_id}
    if set(seen) != expected or any(n != 1 for n in seen.values()):
        raise ValueError("Each system must run every case exactly once")
    return [
        {"system": r["system"]}
        | judge(by_id[r["case_id"]], State.model_validate(r["state"]))
        | {"elapsed_ms": r["elapsed_ms"]}
        for r in runs
    ]


def rate_rows(judged: list[dict]) -> list[dict]:
    """Counts for the charts. A zero denominator stays zero and means not applicable."""
    rows = []
    for system in dict.fromkeys(j["system"] for j in judged):
        data = [j for j in judged if j["system"] == system]
        priced = [j for j in data if j["priced"]]
        recoverable = [j for j in data if j["recoverable"]]
        calls = sum(j["attempts"] for j in data)
        injected = sum(j["injected"] for j in data)
        failed = sum(j["failed"] for j in data)
        for metric, numerator, denominator in [
            ("Task success", sum(j["success"] for j in data), len(data)),
            ("Tool errors", failed, calls),
            ("Tool errors, not injected", failed - injected, calls - injected),
            ("Unnecessary calls", sum(j["unnecessary"] for j in data), calls),
            ("Budget compliance", sum(j["in_budget"] for j in priced), len(priced)),
            ("Recovery", sum(j["success"] for j in recoverable), len(recoverable)),
            ("Clarification accuracy", sum(j["clarification_ok"] for j in data), len(data)),
        ]:
            rows.append(
                {
                    "system": system,
                    "metric": metric,
                    "numerator": numerator,
                    "denominator": denominator,
                }
            )
    return rows


def latency_rows(judged: list[dict]) -> list[dict]:
    return [{k: j[k] for k in ("system", "case_id", "elapsed_ms")} for j in judged]


def mean_unnecessary(judged: list[dict]) -> dict[str, float]:
    """Mean unnecessary calls per case, as defined in the specification."""
    counts = {}
    for j in judged:
        counts.setdefault(j["system"], []).append(j["unnecessary"])
    return {system: sum(values) / len(values) for system, values in counts.items()}
