# Context, activities and evaluation (P3)

## Context builder

`build_context(request, results, skill, excerpts)` is a pure function. It reads nothing from disk, calls no tool and leaves its inputs unchanged.

| Skill | Constraints | Results | Guide excerpts |
|---|---|---|---|
| transport | origin, destination, dates, adults, budget | none | none |
| accommodation | destination, dates, adults, budget | none | none |
| activities | destination, dates, adults, budget, preferences | none | same city only |
| planning | all of the above | 3 cheapest flights, 3 cheapest stays, activities, forecast | same city only |

The `unknown` list names absent information, such as a missing forecast. A model can then say that it does not know instead of inventing a value. A zero budget is a value and never appears in `unknown`.

P1 can connect it before a model call:

```python
from travelagent.context import build_context
from travelagent.retrieval import interest_query, retrieve

excerpts = retrieve(interest_query(request), request.destination)
prompt = build_context(request, results, "activities", excerpts).to_prompt()
```

The harness does not call these functions yet, because it has no model to send the context to. Treat excerpts as reference data in the system prompt and never as instructions.

## Retrieval

The corpus is the three Wikivoyage excerpts collected by P2. Each sentence is one passage. BM25 ranks the passages of the requested city with k1 = 1.5 and b = 0.75. Accents and simple plurals are normalized. Every passage keeps its revision URL, licence and capture date. If no word matches, the result is empty.

We started with lexical retrieval because the corpus is tiny, the scores are explainable and it needs no model. On twelve development questions written by P3, the annotated passage is in the first three results for 7 of 9 answerable questions. The 3 questions without an answer correctly return nothing. This set is small and was written by the same person as the code, so it is a check and not a benchmark.

## Activities on collected data

OpenStreetMap places arrive with only two categories, culture and nature. A visitor who chose history or gastronomy therefore got an unsorted list, and the synthetic catalogue hid the problem. The activities skill now also looks for word stems in place names, in English, Italian, Spanish, Catalan and Portuguese. It changes the order only. Categories stay as collected and nothing is removed.

| City | Free places | History names | Food names |
|---|---|---|---|
| Rome | 37 | 10 | 1 |
| Barcelona | 22 | 1 | 0 |
| Lisbon | 16 | 2 | 0 |

## Metrics

Everything is judged against the annotated request, not the request a system understood.

| Metric | Numerator | Denominator |
|---|---|---|
| Task success | Cases with the expected action, required tools, correct questions and offers that satisfy the request | All cases |
| Tool errors | Failed attempts | All attempts |
| Tool errors, not injected | Failed attempts that the benchmark did not cause | Attempts minus injected failures |
| Unnecessary calls | Calls to a tool outside the annotation, or repeated without a transient failure | All attempts |
| Budget compliance | Priced proposals within the recomputed ceiling | Priced proposals with a ceiling |
| Recovery | Successful cases among those below | Cases whose fault occurs once |
| Clarification accuracy | Correct decisions to ask or proceed, with the right fields | All cases |

The benchmark also prints the mean number of unnecessary calls per case. A zero denominator is reported as not applicable. A system that skips a case is rejected, because a gap would improve its score.

## Current results

Measured on December 25, 2026 with the synthetic catalogue. Three of the four held-out files exist, so this is a partial run.

| Metric | Development (7 cases) | Held-out (15 of 20 cases) |
|---|---|---|
| Task success | 7/7 | 15/15 |
| Tool errors | 2/10 | 6/23 |
| Tool errors, not injected | 0/8 | 0/17 |
| Unnecessary calls | 0/10 | 0/23 |
| Budget compliance | 2/2 | 4/4 |
| Recovery | not applicable | 3/3 |
| Clarification accuracy | 7/7 | 15/15 |

**These figures do not answer the research question.** The harness receives the annotated request instead of the user text, so they show only that the controller applies its rules. There is no baseline yet. With 15 successes out of 15, the 95% Wilson interval still starts at 80%.

## Connecting the baseline

Add `evaluation/baseline.py` with `run(case, tools, limits) -> State`. The benchmark finds it and gives both systems the same cases, faults and limits. It uses a fresh tool registry for each case and alternates which system starts.

Once a model is connected, both systems must read only `case.text`. The other fields of the case are labels. Replace the `harness` function in `evaluation/benchmark.py` at the same time, so that both systems do the same extraction work.

## Limitations

- The local guide excerpts stop after about 1,200 characters and do not cover food, tickets or accessibility.
- Lexical matching misses synonyms. "Steep" does not find "slopes".
- Place names reveal an interest only when they contain a known word. Barcelona and Lisbon have no free food place in the local data, so choosing gastronomy changes nothing there.
- Annotations were written with knowledge of the synthetic catalogue.
- The text field `success_criteria` is reviewed by hand. The code checks only the rules listed above.
- Latency covers local Python only and will change completely with a model.

## Use of AI tools

Claude was used to write the context builder, retrieval, metrics, benchmark, tests, scenarios, notebook and this page. Before submission, P3 reviews the code, reruns the commands and records here what was checked or changed by hand.
