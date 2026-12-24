# Demo walkthrough · Planning and interface (P4)

Everything below runs offline. Start with `python -m streamlit run app.py`.

## Script, about five minutes

| Step | Action | What to show |
|---|---|---|
| 1. Success | Keep the defaults and click **Search** | 736.00 € for the group, 264.00 € left, five visits, indoor visits on the two rainy days |
| 2. Verification | Scroll to **Independent checks** and **Sources** | Eleven checks pass. Each price has a provider, a type and a date |
| 3. Trace | Open **Execution trace** | Skills, three tool attempts, `check.plan`, `finish` |
| 4. Failure and approval | Set the budget to 100 and search | Refusal, 600.00 € minimum, no plan. Click **Keep my budget** first and show that nothing changes |
| 5. Recovery | Search again with 100, then **Approve 600.00 €** | New run, `approval.budget` first in the trace, four free days with a reason |
| 6. Ambiguity | Choose **Not specified** as the destination | Clarification with zero tool attempts |
| 7. Collected data | **Collected data > Explore detailed offers and activities**, Lisbon, budget 1000 | Archived prices. May 14 stays free because the return flight leaves at 06:00 |

Rehearse step 7 once before recording. It depends on the archived files in `data/offers`.

## Design choices and trade-offs

- **The validator is separate from the planner.** It recomputes every amount from the selected offers and never imports the planner. This duplicates a few lines of arithmetic on purpose. A shared helper would share its bugs.
- **A failed check stops the run.** Showing a plan with a warning would be friendlier but could present a wrong total as valid.
- **Approval lives in the interface.** `State` has no approval field, so the shared contract did not change. An approval is a new run with a new ceiling, and the refused run stays in SQLite. The cost is that the two runs are linked only by the trace event. P1 can move this step into LangGraph.
- **Refusals are not stored.** The original failed run already holds the unchanged budget.
- **Greedy planning.** One pass by day is easy to explain and to test. It can miss a cheaper or richer combination.
- **Flight time limits are 17:00 and 12:00.** They are simple assumptions about airport transfers, set as constants in `validation.py`. They are not measured.
- **Charts show k/n and a 95% Wilson interval.** The benchmark has about 20 cases, so a percentage alone would look more precise than it is. An empty denominator is shown as not applicable.

## A failure we found

With the archived offers, the first planner scheduled a Lisbon visit on May 14 although the selected return flight leaves at 06:00. In Rome it scheduled one on May 10 although the flight lands around 19:55. The synthetic catalogue hid the problem because its flights leave at 07:00 or 09:00 and return at 19:00. The planner now keeps those days free, the validator rejects such visits, and `tests/test_planning.py` covers both sides of each limit.

## Limitations

- Opening hours, distances between visits, meals and local transport are not checked.
- There is one visit per day at most. The hotel tax and availability limits in [DATA_SOURCES.md](DATA_SOURCES.md) also apply to totals.
- Rain is checked only when a forecast covers the dates. The archived forecast does not reach May 2027, so collected trips show "not checked".
- The planner uses the cheapest flight, even if its times cost a day of visits.
- Development charts count regression checks. They say nothing about a language model or the baseline.

## Chart columns for P3

`evaluation/charts.py` draws and does not aggregate. `metrics.py` should return rows with `system` (`harness` or `baseline`), `metric`, `numerator` and `denominator` for rates, and `system`, `case_id` and `elapsed_ms` for latency.

## Use of AI tools

Claude was used to write the validator, interface, charts, tests, scenarios and this page. Before submission, P4 reviews the code, runs the walkthrough and records here what was checked or changed by hand.
