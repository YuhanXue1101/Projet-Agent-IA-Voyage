import os
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import Field, TypeAdapter, ValidationError

from . import offline
from .context import missing_fields
from .models import Activities, Count, Event, Flight, Model, Request, Stay


class Limits(Model):
    max_calls: Count = Field(default=6, le=50)
    retries: int = Field(default=1, ge=0, le=5)

    @classmethod
    def from_env(cls):
        return cls(
            max_calls=int(os.getenv("TRAVEL_MAX_CALLS", "6")),
            retries=int(os.getenv("TRAVEL_RETRIES", "1")),
        )


class Failure(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


@dataclass(frozen=True)
class Tool:
    fetch: Callable
    output: TypeAdapter


def registry(*, accommodation: Callable[[Request], list[Stay]] = offline.stays) -> dict[str, Tool]:
    return {
        "transport": Tool(offline.flights, TypeAdapter(list[Flight])),
        "accommodation": Tool(accommodation, TypeAdapter(list[Stay])),
        "activities": Tool(offline.activities, TypeAdapter(Activities)),
    }


class Runner:
    def __init__(self, tools: dict[str, Tool], limits: Limits, trace: list[Event]):
        self.tools = tools
        self.limits = limits
        self.trace = trace
        self.calls = 0

    def call(self, name: str, request: Request):
        q = Request.model_validate(request.model_dump())
        if missing_fields(q) or name not in self.tools or q.intent not in ("planning", name):
            raise Failure("denied", "Tool call denied or incomplete.")
        tool = self.tools[name]
        for attempt in range(1, self.limits.retries + 2):
            if self.calls >= self.limits.max_calls:
                raise Failure("limit", "Tool call limit reached.")
            self.calls += 1
            event = Event(step=f"tool.{name}", attempt=attempt, outcome="error")
            self.trace.append(event)
            try:
                raw = tool.fetch(q.model_copy(deep=True))
                result = tool.output.validate_python(raw)
                event.outcome = "ok"
                return result
            except (TimeoutError, ConnectionError):
                event.outcome = "transient"
                if attempt > self.limits.retries:
                    raise Failure(
                        "unavailable", "Provider unavailable after the allowed attempts."
                    ) from None
            except ValidationError:
                raise Failure("invalid_output", "Invalid provider response.") from None
            except Exception as exc:
                raise Failure("tool_error", "Provider request failed.") from exc
