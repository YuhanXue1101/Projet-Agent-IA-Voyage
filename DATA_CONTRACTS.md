# Shared data contracts · v1

The executable reference is `travelagent/models.py`. Generate schemas with `Request.model_json_schema()` or `State.model_json_schema()`. Unknown fields are rejected. Missing optional fields or `null` indicate unknown values. Zero is a known value.

## Requests

```json
{
  "intent": "planning",
  "origin": "Paris",
  "destination": "Rome",
  "start": "2027-05-10",
  "end": "2027-05-14",
  "adults": 2,
  "budget_cents": 100000,
  "preferences": {"interests": ["history", "culture", "gastronomy"], "indoor_only": false}
}
```

```json
{"intent":"accommodation","destination":"Lisbon","adults":2}
```

The second example asks for `start` and `end`. Request accepts partial input. Preferences default to an empty list and `false`. Missing intent triggers the first question.

| Intent | Required for execution |
|---|---|
| transport | destination, start, end, adults, origin |
| accommodation, activities | destination, start, end, adults |
| planning | destination, start, end, adults, origin, budget_cents |

- Origin is Paris. Use Rome, Barcelona or Lisbon. Local ISO dates use YYYY-MM-DD. Return must be after departure. N nights equal end minus start, giving N+1 inclusive days. ISO 8601 timestamps require a UTC offset. Durations use minutes. Adults must be a positive integer.
- All prices are nonnegative integer euro cents. The ceiling covers the group and the requested scope. Activity searches check each option separately. Lowercase interests are soft preferences. `indoor_only` is mandatory when true.
- Exclude offers missing a required price. Never substitute zero. Missing weather leaves activities unfiltered for rain. Requested dates do not guarantee availability.
- For compatibility, input validation converts legacy French city and interest labels to their English equivalents in requests and nested results. This includes `Barcelone` → `Barcelona`, `Lisbonne` → `Lisbon`, `histoire` → `history` and `gastronomie` → `gastronomy`. Consumers should compare canonical English values. Existing SQLite rows remain untouched. Historical names and messages retain their original wording.

## Results

| Object | Convention |
|---|---|
| Source | kind is synthetic, historical, estimated or live. provider identifies the source. as_of dates the capture or fixture version. No automatic refresh. |
| Flight | city is the destination. outbound and inbound are local departure timestamps for each leg. minutes_each_way is the duration per leg. roundtrip_cents covers one adult both ways. |
| Stay | start and end bound availability with checkout on the final day. capacity counts adults. nightly_cents covers the entire property. |
| Activities | options contains Activity objects with category, indoor and admission_cents per adult. weather contains Weather by day with rain and temperature_c in °C. |
| Results | flights, stays and activities. null indicates no result yet. An empty list means no matches. Partial results remain available after a failure. |
| Plan | flight, stay, days of type Day with day and optional activity, and a Budget object. |
| State | request, status, results, optional plan and issue, ordered trace. running is transient. Terminal states are ok, clarify and failed. |

`Budget.total_cents` is computed and excluded from JSON. Add the three group amounts. Transport equals round-trip fare times adults. Accommodation equals nightly rate times nights. Activities equal the sum of selected admission prices times adults.

```json
{"transport_cents":24000,"accommodation_cents":36000,"activities_cents":13600}
```

## Public interfaces

From the repository root, inject an empty provider without changing the global registry.

```python
from dataclasses import replace
from travelagent.harness import run
from travelagent.models import Request
from travelagent.tools import Limits, registry
from travelagent.store import save, load

q = Request(
    intent="accommodation", destination="Rome", adults=2, start="2027-05-10", end="2027-05-14"
)
tools = registry()
tools["accommodation"] = replace(tools["accommodation"], fetch=lambda request: [])
state = run(q, tools=tools, limits=Limits(max_calls=2, retries=0))
assert state.issue.code == "no_match"
assert load(save(state)) == state
```

- `run(request, *, tools=None, limits=None) -> State` accepts a dictionary or Request. Malformed input raises ValidationError before any search. Valid incomplete requests return Issue with code missing and a missing list.
- `SKILLS[name](state, runner)` updates its own result or plan. Planning expects three populated search results with sorted offers. Searches use `runner.call(name, state.request)`.
- `Tool.fetch(Request)` receives a copy and returns a list of Flight, a list of Stay or an Activities object. TypeAdapter also accepts matching dictionaries. TimeoutError and ConnectionError signal transient failures. Other provider failures are terminal.
- `Issue.code` distinguishes denied, limit, unavailable, invalid_output, tool_error, no_match, budget and invalid_plan. The UI displays message. Events prefixed skill. record selection. check.plan records the final itinerary checks as ok or error. The UI puts approval.budget first when the user approved a higher ceiling. Each tool. event has an attempt starting at 1 and an outcome of ok, transient or error. finish records the final code or ok. Count every attempt, including failures.
- `store.save` returns a local integer ID. `store.load` restores State without rerunning tools. Calling run directly does not write to disk.
