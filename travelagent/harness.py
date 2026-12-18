from .context import missing_fields, route
from .models import Event, Issue, Request, State
from .registry import SKILLS
from .tools import Failure, Limits, Runner, Tool, registry


def run(
    request: Request | dict, *, tools: dict[str, Tool] | None = None, limits: Limits | None = None
) -> State:
    q = Request.model_validate(request)
    state = State(request=q)
    runner = Runner(
        registry() if tools is None else tools, limits or Limits.from_env(), state.trace
    )
    missing = missing_fields(q)
    if missing:
        state.status = "clarify"
        state.issue = Issue(
            code="missing", message="Merci de préciser les champs manquants.", missing=missing
        )
    else:
        try:
            for name in route(q):
                state.trace.append(Event(step=f"skill.{name}", outcome="selected"))
                SKILLS[name](state, runner)
                r = state.results
                if (
                    r.flights == []
                    or r.stays == []
                    or (
                        name == "activities"
                        and q.intent == "activities"
                        and not r.activities.options
                    )
                ):
                    raise Failure(
                        "no_match", f"Aucune offre compatible dans le catalogue ({name})."
                    )
            state.status = "ok"
        except Failure as error:
            state.status = "failed"
            state.issue = Issue(code=error.code, message=str(error))
    state.trace.append(
        Event(step="finish", outcome=state.issue.code if state.issue else state.status)
    )
    return state
