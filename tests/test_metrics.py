import json
import sys

import pytest

from evaluation import benchmark
from evaluation.benchmark import dev_cases, execute, harness, inject
from evaluation.charts import rate_table
from evaluation.metrics import judge, judged_runs, latency_rows, mean_unnecessary, rate_rows
from evaluation.validate_annotations import ROOT, Fault, validate
from travelagent.harness import run
from travelagent.models import Event
from travelagent.tools import registry

DEV = {c.id: c for c in dev_cases()}
HELD_OUT = {c.id: c for c in validate(partial=True)[0]}


def state_of(case):
    return run(case.request, tools=inject(registry(), case.fault))


def by_metric(rows, system="harness"):
    return {r["metric"]: (r["numerator"], r["denominator"]) for r in rows if r["system"] == system}


def test_development_counts():
    cases = list(DEV.values())
    judged = judged_runs(cases, execute(cases, {"harness": harness}))
    assert by_metric(rate_rows(judged)) == {
        "Task success": (7, 7),
        "Tool errors": (2, 10),
        "Tool errors, not injected": (0, 8),
        "Unnecessary calls": (0, 10),
        "Budget compliance": (2, 2),
        "Recovery": (0, 0),
        "Clarification accuracy": (7, 7),
    }
    assert mean_unnecessary(judged) == {"harness": 0}
    assert len(latency_rows(judged)) == 7
    table = rate_table(rate_rows(judged)).set_index("metric")
    assert table.loc["Recovery", "label"] == "n/a (0 cases)"


def test_unnecessary_calls():
    case = DEV["stay"]
    state = state_of(case)
    state.trace.append(Event(step="tool.transport", outcome="ok", attempt=1))
    state.trace.append(Event(step="tool.accommodation", outcome="ok", attempt=1))
    assert judge(case, state)["unnecessary"] == 2


def test_justified_retry_is_not_unnecessary():
    result = judge(HELD_OUT["p3-01"], state_of(HELD_OUT["p3-01"]))
    assert result["attempts"] == 2 and result["injected"] == 1
    assert result["unnecessary"] == 0 and result["recoverable"] and result["success"]


def test_correct_status_with_a_wrong_offer_fails():
    case = DEV["stay"]
    state = state_of(case)
    state.results.stays[0].capacity = 1
    assert not judge(case, state)["success"]


def test_judged_against_the_annotation_not_the_understood_request():
    case = DEV["rome"]
    understood = run(case.request.model_copy(update={"destination": "Lisbon"}))
    assert understood.status == "ok"
    assert not judge(case, understood)["success"]


def test_overspending_is_counted():
    case = DEV["rome"]
    state = state_of(case)
    state.plan.flight.roundtrip_cents = 90000
    result = judge(case, state)
    assert result["priced"] and not result["in_budget"] and not result["success"]


def test_wrong_question_fails():
    case = DEV["missing"]
    state = state_of(case)
    state.issue.missing = ["adults"]
    result = judge(case, state)
    assert not result["clarification_ok"] and not result["success"]


def test_incomplete_runs_are_rejected():
    cases = list(DEV.values())
    runs = execute(cases, {"harness": harness})
    for bad in (runs[1:], runs + runs[:1]):
        with pytest.raises(ValueError, match="exactly once"):
            judged_runs(cases, bad)


def test_two_systems_share_the_faults():
    case = HELD_OUT["p3-01"]
    runs = execute([case, DEV["rome"]], {"harness": harness, "baseline": harness})
    assert [r["system"] for r in runs] == ["harness", "baseline", "baseline", "harness"]
    judged = judged_runs([case, DEV["rome"]], runs)
    rows = rate_rows(judged)
    assert by_metric(rows)["Recovery"] == by_metric(rows, "baseline")["Recovery"] == (1, 1)


@pytest.mark.parametrize(
    "kind, code",
    [
        ("timeout_persistent", "unavailable"),
        ("connection_persistent", "unavailable"),
        ("invalid_output", "invalid_output"),
        ("tool_error", "tool_error"),
        ("timeout_once", None),
        ("connection_once", None),
    ],
)
def test_inject(kind, code):
    state = run(
        DEV["stay"].request, tools=inject(registry(), Fault(tool="accommodation", kind=kind))
    )
    assert (state.issue.code if state.issue else None) == code


def test_p3_annotations():
    raw = json.loads((ROOT / "test/p3.json").read_text(encoding="utf-8"))
    for row in raw:
        assert judge(HELD_OUT[row["id"]], state_of(HELD_OUT[row["id"]]))["success"], row["id"]


def test_command(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(benchmark, "RUNS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["benchmark", "--dev"])
    benchmark.main()
    assert "Task success" in capsys.readouterr().out
    assert len(json.loads(next(tmp_path.glob("*.json")).read_text(encoding="utf-8"))) >= 7
