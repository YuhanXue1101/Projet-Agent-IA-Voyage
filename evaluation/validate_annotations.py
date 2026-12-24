"""Check held-out annotations without running the agent or exposing labels."""

import argparse
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import Field, TypeAdapter, ValidationError, model_validator

from travelagent.context import missing_fields, route
from travelagent.models import Model, Money, Name, Request

ToolName = Literal["transport", "accommodation", "activities"]
ROOT = Path(__file__).parent


class Fault(Model):
    tool: ToolName
    kind: Literal[
        "timeout_once",
        "timeout_persistent",
        "connection_once",
        "connection_persistent",
        "invalid_output",
        "tool_error",
    ]


class Case(Model):
    id: Name
    text: Name
    request: Request
    required_tools: list[ToolName]
    optional_tools: list[ToolName]
    allowed_retries: int = Field(strict=True, ge=0, le=5)
    fault: Fault | None
    expected_action: Literal[
        "ok",
        "clarify",
        "no_match",
        "budget",
        "unavailable",
        "invalid_output",
        "tool_error",
        "limit",
        "denied",
    ]
    success_criteria: Name
    budget_ceiling_cents: Money | None

    @model_validator(mode="after")
    def consistent(self):
        if self.request.budget_cents != self.budget_ceiling_cents:
            raise ValueError("Budget ceiling differs from request")
        tools = self.required_tools + self.optional_tools
        incomplete = bool(missing_fields(self.request))
        if incomplete != (self.expected_action == "clarify") or (incomplete and tools):
            raise ValueError("Clarification must precede all tool calls")
        if len(set(tools)) != len(tools) or not set(tools) <= set(route(self.request)):
            raise ValueError("Duplicate or incompatible tool")
        if self.fault and self.fault.tool not in self.required_tools:
            raise ValueError("Fault must target a required tool")
        if not incomplete and not self.required_tools and self.expected_action == "ok":
            raise ValueError("A successful search requires tools")
        return self


def signature(q, fault):
    data = q.model_dump(mode="json", exclude_none=True)
    data["preferences"]["interests"] = sorted(set(q.preferences.interests))
    if q.intent in ("accommodation", "activities"):
        data.pop("origin", None)
    if q.intent in ("accommodation", "transport"):
        data.pop("preferences", None)
    return json.dumps([data, fault], sort_keys=True)


def validate(root=ROOT, *, partial=False):
    dev = json.loads((root / "dev.json").read_text(encoding="utf-8"))
    seen = {}

    def unique(key, label):
        if key in seen:
            raise ValueError(f"{label} duplicates {seen[key]} ({key[0]})")
        seen[key] = label

    for row in dev:
        fault = (
            {"tool": "transport", "kind": "timeout_persistent"}
            if row["fault"] == "timeout"
            else row["fault"]
        )
        unique(("id", row["id"].casefold()), row["id"])
        unique(("scenario", signature(Request.model_validate(row["request"]), fault)), row["id"])
    files = [root / "test" / f"p{i}.json" for i in range(1, 5)]
    missing = [p.name for p in files if not p.exists()]
    if missing and (not partial or len(missing) == 4):
        raise ValueError("Missing files: " + ", ".join(missing))
    cases = []
    for path in files:
        if not path.exists():
            continue
        batch = TypeAdapter(list[Case]).validate_json(path.read_bytes())
        if len(batch) != 5:
            raise ValueError(f"{path.name} requires five cases")
        for case in batch:
            label = f"{path.name}/{case.id}"
            unique(("id", case.id.casefold()), label)
            unique(("text", " ".join(re.findall(r"\w+", case.text.casefold()))), label)
            unique(
                (
                    "scenario",
                    signature(case.request, case.fault.model_dump() if case.fault else None),
                ),
                label,
            )
            cases.append(case)
    return cases, missing


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--partial", action="store_true")
    try:
        cases, missing = validate(partial=parser.parse_args().partial)
    except (ValidationError, ValueError) as error:
        parser.error(str(error))
    print(f"{len(cases)} cases checked. Missing files: {', '.join(missing) or 'none'}")
