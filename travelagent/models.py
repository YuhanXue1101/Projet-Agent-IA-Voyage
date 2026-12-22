from datetime import date
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, model_validator


# Normalize labels from earlier requests and SQLite snapshots on input only.
def normalize_city(value: object) -> object:
    if isinstance(value, str):
        return {"Barcelone": "Barcelona", "Lisbonne": "Lisbon"}.get(value, value)
    return value


def normalize_interest(value: object) -> object:
    if isinstance(value, str):
        return {"histoire": "history", "gastronomie": "gastronomy"}.get(value, value)
    return value


City = Annotated[Literal["Rome", "Barcelona", "Lisbon"], BeforeValidator(normalize_city)]
Intent = Literal["transport", "accommodation", "activities", "planning"]
Money = Annotated[int, Field(strict=True, ge=0)]
Count = Annotated[int, Field(strict=True, gt=0)]
Name = Annotated[str, Field(min_length=1)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Preferences(Model):
    interests: list[Annotated[Name, BeforeValidator(normalize_interest)]] = []
    indoor_only: bool = False


class Request(Model):
    intent: Intent | None = None
    origin: Literal["Paris"] | None = None
    destination: City | None = None
    start: date | None = None
    end: date | None = None
    adults: Count | None = None
    budget_cents: Money | None = None
    preferences: Preferences = Preferences()

    @model_validator(mode="after")
    def check_range(self) -> Self:
        if self.start and self.end and self.end <= self.start:
            raise ValueError("Return date must be after departure.")
        return self


class Source(Model):
    kind: Literal["synthetic", "historical", "estimated", "live"]
    provider: Name
    as_of: AwareDatetime


class Item(Model):
    city: City
    source: Source


class Flight(Item):
    name: Name
    origin: Literal["Paris"]
    outbound: AwareDatetime
    inbound: AwareDatetime
    minutes_each_way: Count
    roundtrip_cents: Money

    @model_validator(mode="after")
    def check_times(self) -> Self:
        if self.inbound <= self.outbound:
            raise ValueError("Invalid roundtrip")
        return self


class Stay(Item):
    name: Name
    start: date
    end: date
    capacity: Count
    nightly_cents: Money

    @model_validator(mode="after")
    def check_stay(self) -> Self:
        if self.end <= self.start:
            raise ValueError("Invalid stay")
        return self


class Activity(Item):
    name: Name
    category: Annotated[Name, BeforeValidator(normalize_interest)]
    indoor: bool
    admission_cents: Money


class Weather(Item):
    day: date
    rain: bool
    temperature_c: float = Field(ge=-90, le=65)


class Activities(Model):
    options: list[Activity]
    weather: list[Weather]


class Results(Model):
    flights: list[Flight] | None = None
    stays: list[Stay] | None = None
    activities: Activities | None = None


class Day(Model):
    day: date
    activity: Activity | None = None


class Budget(Model):
    transport_cents: Money
    accommodation_cents: Money
    activities_cents: Money

    @property
    def total_cents(self) -> int:
        return self.transport_cents + self.accommodation_cents + self.activities_cents


class Plan(Model):
    flight: Flight
    stay: Stay
    days: list[Day]
    budget: Budget


class Issue(Model):
    code: Name
    message: Name
    missing: list[Name] = []


class Event(Model):
    step: Name
    outcome: Name
    attempt: Count | None = None


class State(Model):
    request: Request
    status: Literal["running", "clarify", "failed", "ok"] = "running"
    results: Results = Results()
    plan: Plan | None = None
    issue: Issue | None = None
    trace: list[Event] = []
