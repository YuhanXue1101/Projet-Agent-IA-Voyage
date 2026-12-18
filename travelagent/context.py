from .models import Request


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
