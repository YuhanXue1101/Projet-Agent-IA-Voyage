from ..models import State
from ..tools import Runner


def run(state: State, runner: Runner):
    q = state.request
    nights = (q.end - q.start).days
    state.results.stays = sorted(
        (
            s
            for s in runner.call("accommodation", q)
            if s.city == q.destination
            and s.capacity >= q.adults
            and s.start <= q.start
            and s.end >= q.end
            and (
                q.intent == "planning"
                or q.budget_cents is None
                or s.nightly_cents * nights <= q.budget_cents
            )
        ),
        key=lambda s: s.nightly_cents,
    )
