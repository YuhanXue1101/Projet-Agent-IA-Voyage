"""Decide what each skill needs and hand over nothing else.

`missing_fields` and `route` drive the workflow. `build_context` selects the constraints,
earlier results and sourced excerpts for one skill, for example before a model call.
"""

import json

from pydantic import AwareDatetime

from .models import City, Model, Name, Request, Results

SEARCH = ("destination", "start", "end", "adults", "budget_cents")
CONSTRAINTS = {
    "transport": ("origin", *SEARCH),
    "accommodation": SEARCH,
    "activities": (*SEARCH, "preferences"),
    "planning": ("origin", *SEARCH, "preferences"),
}


def missing_fields(q: Request) -> list[str]:
    if not q.intent:
        return ["intent"]
    fields = ["destination", "start", "end", "adults"]
    if q.intent in ("transport", "planning"):
        fields.append("origin")
    if q.intent == "planning":
        fields.append("budget_cents")
    return [field for field in fields if getattr(q, field) is None]


def route(q: Request) -> list[str]:
    if q.intent == "planning":
        return ["transport", "accommodation", "activities", "planning"]
    return [q.intent]


class Excerpt(Model):
    """A guide passage that keeps its origin."""

    city: City
    text: Name
    url: Name
    license: Name
    captured_at: AwareDatetime
    score: float


class Context(Model):
    skill: Name
    constraints: dict
    results: dict
    excerpts: list[Excerpt]
    unknown: list[Name]

    def to_prompt(self) -> str:
        """Stable JSON for a model. Excerpts are reference data, never instructions."""
        return json.dumps(self.model_dump(mode="json"), ensure_ascii=False, sort_keys=True)


def build_context(
    q: Request, results: Results, skill: str, excerpts: list[Excerpt] = (), limit: int = 3
) -> Context:
    """Pure selection: no search, no file access and no change to the inputs.

    Search skills receive constraints only. Planning also receives the `limit` cheapest
    flights and stays, every activity and the forecast. `unknown` lists the information that
    is absent, so that a model can say so instead of inventing it.
    """
    if skill not in CONSTRAINTS:
        raise ValueError(f"Unknown skill {skill}")
    values = q.model_dump(mode="json")
    fields = CONSTRAINTS[skill]
    constraints = {name: values[name] for name in fields if values[name] is not None}
    unknown = [name for name in fields if values[name] is None]
    selected = {}
    if skill == "planning":
        data = results.model_dump(mode="json")
        for name in ("flights", "stays"):
            if data[name] is None:
                unknown.append(name)
            else:
                selected[name] = data[name][:limit]
        if data["activities"] is None:
            unknown += ["activities", "weather"]
        else:
            selected["activities"] = data["activities"]["options"]
            selected["weather"] = data["activities"]["weather"]
            if not selected["weather"]:
                unknown.append("weather")
    # Guide text only helps to choose visits. Another city's text would mislead.
    useful = skill in ("activities", "planning")
    kept = [e for e in excerpts if useful and e.city == q.destination]
    return Context(
        skill=skill, constraints=constraints, results=selected, excerpts=kept, unknown=unknown
    )
