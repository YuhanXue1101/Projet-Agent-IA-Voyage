# Travel data sources

All six sources were queried on December 22, 2026 for Rome, Barcelona and Lisbon. Prices are archived estimates for two adults in EUR. The app reads local files. It never submits a booking or calls a provider.

## May 2027 calendar

Open **Collected data ? Compare May prices** in Streamlit or use [the comparison table](../data/may2027/comparisons.csv). Each row represents one destination, departure and length of stay. Money columns are integer euro cents for the group. Blank amounts are unknown. The source CSV files record UTC collection timestamps.

| Destination | Return fares | May nightly rates | June nightly rates | Hotels with prices | Complete comparisons |
|---|---:|---:|---:|---:|---:|
| Rome | 124 | 122 | 116 | 4 | 124 |
| Barcelona | 124 | 116 | 113 | 4 | 124 |
| Lisbon | 124 | 62 | 45 | 3 | 123 |

- [Google Flights Calendar](https://serpapi.com/google-flights-calendar-api) supplied return prices for every May departure for 4, 7, 14 and 31 nights. Routes start at Paris CDG and end at FCO, BCN or LIS. We treat the returned price as the group fare for two adults. Verify passenger pricing before booking. Calendar fares do not provide flight numbers, schedules or a guarantee of nonstop service.
- [Google Hotels Price Calendar](https://serpapi.com/google-hotels-price-calendar-api) supplied separate nightly prices from May 1 through June 30. We sampled four low-priced properties per city from the May 10-14 search. One Lisbon property returned no usable calendar. A night uses the tax-inclusive price if present, otherwise the displayed price. Check taxes before relying on a total.
- Each comparison uses the lowest sum for a single property with a rate on every night before checkout. Independent nightly rates do not guarantee a continuous reservation. No property covered May 31 through June 30 inclusive in Lisbon. That trip returns July 1. Its hotel and total fields are empty. Meals, activities and local transport are excluded.
- Run `python -m travelagent.calendar_prices` to rebuild the table offline. The calendar view reads the source files directly. The detailed planner requires actual flight times, so it remains separate.

## Detailed quotes and public data

| Source | Evidence and selection | Use and limits |
|---|---|---|
| [Google Flights](https://serpapi.com/google-flights-api) | 19 round trips from Paris CDG or Orly, May 10-14, 2027. One outbound per city and associated returns. | Direct flights only. Group fare divided by two for the per-adult model. The longer flight duration represents both legs. |
| [Google Hotels](https://serpapi.com/google-hotels-api) | 60 offers for the same dates. The lowest total divided by four gives the average nightly rate. | Taxes unconfirmed. Capacity records the two adults requested. Maximum occupancy is unknown. A nightly estimate is used only if a usable stay total is missing. |
| [Inside Airbnb](https://insideairbnb.com/get-the-data/) | September 17, 2026 releases for Rome and Barcelona, September 19 for Lisbon. 77,707 listings, 68,586 with prices. Each row has its own scrape date. | Historical analysis only. Raw price strings retain the source symbol. No date-specific availability inferred. Selected columns exclude identifying details. Inside Airbnb, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). |
| [Overpass](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html) | 1,140 named museums, galleries, attractions, viewpoints and parks within 3.5 km of the city reference points. Areas use centre coordinates. Public guidance suggests staying below 10,000 calls and 1 GB per day. | Only explicit fee=no entries enter the budget. Museums and galleries are assumed indoors for weather ranking. Strict indoor requests require an explicit tag. Adapted from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Attribute and share derivative databases under the same conditions. |
| [Open-Meteo](https://open-meteo.com/en/pricing) | 48 archived forecast days across the three cities from December 22, 2026 through January 6, 2027. [Historical reanalysis](https://open-meteo.com/en/docs/historical-weather-api) adds 465 daily records for May 2022-2026. | No May 2027 forecast. Mean temperature in degrees Celsius and precipitation in mm. Positive forecast precipitation serves as a rain indicator. Historical data is for context only. Open-Meteo, CC BY 4.0. Free noncommercial allowance of 10,000 calls per day. |
| [Wikivoyage](https://en.wikivoyage.org/) | English plain-text excerpts up to about 5,000 characters, with revision links. No fixed quota verified. | Guide material for future retrieval. Adapted from contributors to [Rome](https://en.wikivoyage.org/w/index.php?oldid=5438158), [Barcelona](https://en.wikivoyage.org/w/index.php?oldid=5467524) and [Lisbon](https://en.wikivoyage.org/w/index.php?oldid=5463699), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). |

## Reproduction and safeguards

Use the [README](../README.md) commands from a local checkout. The public collector uses Python's standard library without a key. Public datasets are UTF-8 CSV files. The detailed offers use validated Flight and Stay JSON records. Call `run(request, tools=snapshot_registry())` with the registry from `travelagent.catalogue` for the detailed quotes. Default runs preserve the synthetic baseline.

The [free SerpApi plan](https://serpapi.com/pricing) shares 250 searches per month and 50 per hour across engines. The initial detailed collection used nine credits over twelve attempts. The May collector made 27 attempts, including three hotel discovery searches. It checks the [account balance](https://serpapi.com/account-api) before each search and reserves ten monthly credits and one hourly slot. Billing counters can lag. Keep the key out of files, logs and notebooks. Only selected fields are retained. Check [SerpApi terms](https://serpapi.com/legal) and upstream rights before publishing price data outside the team.
