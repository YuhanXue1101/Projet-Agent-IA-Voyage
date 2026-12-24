from dataclasses import replace
from unittest.mock import Mock

import pytest

from travelagent.__main__ import REFERENCE
from travelagent.models import Request
from travelagent.tools import Failure, Limits, Runner, registry


def setup_runner(effects, **limits):
    tools = registry()
    provider = Mock(side_effect=effects)
    tools["accommodation"] = replace(tools["accommodation"], fetch=provider)
    return Runner(tools, Limits(**limits), []), provider


def test_recovery_isolated_request():
    request = Request(**REFERENCE)

    original = request.preferences.interests.copy()

    def fetch(q):
        if provider.call_count == 1:
            q.preferences.interests.clear()
            raise TimeoutError
        assert q.preferences.interests == original
        return []

    runner, provider = setup_runner(fetch)
    assert runner.call("accommodation", request) == []
    assert request.preferences.interests == original
    assert [(e.step, e.attempt, e.outcome) for e in runner.trace] == [
        ("tool.accommodation", 1, "transient"),
        ("tool.accommodation", 2, "ok"),
    ]


@pytest.mark.parametrize(
    ("effects", "limit", "code", "outcomes"),
    [
        ([TimeoutError(), ConnectionError()], 6, "unavailable", ["transient", "transient"]),
        ([TimeoutError()], 1, "limit", ["transient"]),
        ([[{"capacity": 0}]], 6, "invalid_output", ["error"]),
        ([RuntimeError("private")], 6, "tool_error", ["error"]),
    ],
)
def test_failure_trace(effects, limit, code, outcomes):
    runner, provider = setup_runner(effects, max_calls=limit)
    with pytest.raises(Failure) as caught:
        runner.call("accommodation", Request(**REFERENCE))
    assert caught.value.code == code
    assert "private" not in str(caught.value)
    assert runner.calls == provider.call_count == len(outcomes)
    assert [(e.attempt, e.outcome) for e in runner.trace] == list(enumerate(outcomes, 1))


def test_denial_costs_no_attempt():
    runner, provider = setup_runner([])
    with pytest.raises(Failure) as caught:
        runner.call("accommodation", Request(**dict(REFERENCE, intent="transport")))
    assert caught.value.code == "denied"
    provider.assert_not_called()
    assert runner.trace == [] and runner.calls == 0
