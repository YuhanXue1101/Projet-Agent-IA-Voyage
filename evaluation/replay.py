import json
from dataclasses import replace
from pathlib import Path
from time import perf_counter

from travelagent.harness import run
from travelagent.tools import Limits, registry


def timeout(_):
    raise TimeoutError


def cases():
    return json.loads(Path(__file__).with_name("dev.json").read_text(encoding="utf-8"))


def replay(case):
    tools = registry()
    if case["fault"] == "timeout":
        tools["transport"] = replace(tools["transport"], fetch=timeout)
    start = perf_counter()
    state = run(case["request"], tools=tools, limits=Limits())
    elapsed = (perf_counter() - start) * 1000
    observed = {
        "status": state.status,
        "code": state.issue.code if state.issue else None,
        "tools": [e.step.removeprefix("tool.") for e in state.trace if e.attempt],
    }
    return {
        "id": case["id"],
        "elapsed_ms": elapsed,
        "observed": observed,
        "matches": observed == case["expected"],
        "state": state.model_dump(mode="json"),
    }


if __name__ == "__main__":
    results = [replay(case) for case in cases()]
    for result in results:
        print(json.dumps(result))
    raise SystemExit(int(any(not r["matches"] for r in results)))
