"""Run systems on the same cases and faults, then print the metrics.

    python -m evaluation.benchmark --dev       development cases
    python -m evaluation.benchmark --partial   submitted held-out files only
    python -m evaluation.benchmark             all 20 held-out cases

A system is a function (case, tools, limits) -> State. When P1 adds evaluation/baseline.py
with a function of that shape named `run`, it is compared automatically.

The harness currently has no language model. It receives the annotated request instead of the
text, so its figures measure the controller and not language understanding.
"""

import argparse
import importlib.util
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from evaluation.metrics import judged_runs, mean_unnecessary, rate_rows
from evaluation.replay import cases as raw_dev_cases
from evaluation.validate_annotations import Case, Fault, validate
from travelagent.harness import run
from travelagent.tools import Limits, Tool, registry

RUNS = Path(__file__).with_name("runs")


def dev_cases() -> list[Case]:
    """Express dev.json with the held-out schema so that both use the same metrics."""
    converted = []
    for row in raw_dev_cases():
        expected = row["expected"]
        code = expected["code"] or expected["status"]
        timeout = Fault(tool="transport", kind="timeout_persistent")
        converted.append(
            Case(
                id=row["id"],
                text=f"Development case {row['id']}",
                request=row["request"],
                required_tools=list(dict.fromkeys(expected["tools"])),
                optional_tools=[],
                allowed_retries=1,
                fault=timeout if row["fault"] == "timeout" else None,
                expected_action="clarify" if code == "missing" else code,
                success_criteria="Match dev.json",
                budget_ceiling_cents=row["request"]["budget_cents"],
            )
        )
    return converted


def inject(tools: dict[str, Tool], fault: Fault | None) -> dict[str, Tool]:
    """Return a new registry whose faulty tool fails on schedule."""
    if fault is None:
        return dict(tools)
    original = tools[fault.tool].fetch
    calls = 0

    def fetch(q):
        nonlocal calls
        calls += 1
        if fault.kind.endswith("_once") and calls > 1:
            return original(q)
        if fault.kind.startswith("timeout"):
            raise TimeoutError
        if fault.kind.startswith("connection"):
            raise ConnectionError
        if fault.kind == "tool_error":
            raise RuntimeError("Injected failure")
        return [{"invalid": True}]

    return dict(tools) | {fault.tool: replace(tools[fault.tool], fetch=fetch)}


def harness(case: Case, tools: dict[str, Tool], limits: Limits):
    return run(case.request, tools=tools, limits=limits)


def systems() -> dict:
    found = {"harness": harness}
    if importlib.util.find_spec("evaluation.baseline"):
        found["baseline"] = importlib.import_module("evaluation.baseline").run
    return found


def execute(cases: list[Case], candidates: dict) -> list[dict]:
    """Give each system a fresh registry per case and alternate which one starts."""
    runs = []
    for i, case in enumerate(cases):
        names = list(candidates)
        for name in names[i % len(names) :] + names[: i % len(names)]:
            tools = inject(registry(), case.fault)
            limits = Limits(retries=case.allowed_retries)
            start = perf_counter()
            state = candidates[name](case, tools, limits)
            elapsed = (perf_counter() - start) * 1000
            runs.append(
                {
                    "system": name,
                    "case_id": case.id,
                    "elapsed_ms": elapsed,
                    "state": state.model_dump(mode="json"),
                }
            )
    return runs


def main():
    parser = argparse.ArgumentParser(description="Compare systems on annotated cases")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--dev", action="store_true")
    group.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    try:
        cases, missing = (dev_cases(), []) if args.dev else validate(partial=args.partial)
    except ValueError as error:
        parser.error(str(error))
    runs = execute(cases, systems())
    judged = judged_runs(cases, runs)
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{datetime.now(UTC):%Y%m%dT%H%M%S%f}.json"
    path.write_text(json.dumps(runs, indent=2), encoding="utf-8")
    print(f"{len(cases)} cases. Missing files: {', '.join(missing) or 'none'}. Raw runs: {path}")
    if "baseline" not in {r["system"] for r in runs}:
        print("No evaluation/baseline.py yet, so there is no comparison.")
    for r in rate_rows(judged):
        n = r["denominator"]
        value = f"{r['numerator'] / n:.0%}" if n else "not applicable"
        print(f"{r['system']:9} {r['metric']:27} {r['numerator']:3}/{n:<3} {value}")
    for system, mean in mean_unnecessary(judged).items():
        print(f"{system:9} Mean unnecessary calls per case: {mean:.2f}")
    for j in judged:
        if not j["success"]:
            print(f"FAILED {j['system']} {j['case_id']}: {j['expected']} / {j['observed']}")


if __name__ == "__main__":
    main()
