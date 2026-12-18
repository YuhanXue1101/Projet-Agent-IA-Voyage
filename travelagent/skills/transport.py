from ..models import State
from ..tools import Runner


def run(state: State, runner: Runner):
    q = state.request
    state.results.flights = sorted(
        (
            f
            for f in runner.call("transport", q)
            if f.city == q.destination
            and f.origin == q.origin
            and f.outbound.date() == q.start
            and f.inbound.date() == q.end
            and (
                q.intent == "planning"
                or q.budget_cents is None
                or f.roundtrip_cents * q.adults <= q.budget_cents
            )
        ),
        key=lambda f: f.roundtrip_cents,
    )
