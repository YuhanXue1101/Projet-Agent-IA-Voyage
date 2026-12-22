"""Fetch only dated prices. Calendar data never supplies flight times."""

import csv
import re
from datetime import UTC, datetime
from pathlib import Path

from .collect_offers import ADULTS, ROUTES, Client, price

ROOT = Path(__file__).resolve().parents[1] / "data" / "may2027"
FIRST, LAST = "2027-05-01", "2027-05-31"
LENGTHS = (4, 7, 14, 31)


class CalendarClient(Client):
    def search(self, **params):
        if self.calls >= 27:
            raise RuntimeError("Session limit reached.")
        account = self._get("account.json", {})
        left = min(account["plan_searches_left"], account["total_searches_left"])
        used = max(account["this_hour_searches"], account["last_hour_searches"])
        if left <= 10 or used >= min(50, account["account_rate_limit_per_hour"]) - 1:
            raise RuntimeError("Quota reserve reached.")
        self.calls += 1
        try:
            return self._get(
                "search.json", dict(params, adults=ADULTS, currency="EUR", hl="en", gl="fr")
            )
        except RuntimeError:
            print("No response for", params["engine"], flush=True)
            return {}


def fares(data, city, airport):
    for r in data.get("prices", []):
        start, end = r.get("outbound_date", ""), r.get("return_date", "")
        cents = price(r.get("price"), 1)
        if FIRST <= start <= LAST and end > start and cents and r.get("currency", "EUR") == "EUR":
            yield {
                "city": city,
                "origin": "CDG",
                "airport": airport,
                "departure": start,
                "return": end,
                "adults": ADULTS,
                "group_eur_cents": cents,
            }


def rates(data, city, name):
    for r in data.get("prices", []):
        day = r.get("date", "")
        total = price(r.get("extracted_after_taxes_fees"), 1)
        cents = total or price(r.get("extracted_display_price"), 1)
        if FIRST <= day <= "2027-06-30" and cents and r.get("currency", "EUR") == "EUR":
            yield {
                "city": city,
                "hotel": name,
                "night": day,
                "adults": ADULTS,
                "eur_cents": cents,
                "taxes_confirmed": bool(total),
            }


def save(path, items):
    if not items:
        return
    stamp = datetime.now(UTC).isoformat(timespec="seconds")
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=[*items[0], "captured_at"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(dict(r, captured_at=stamp) for r in items)
    tmp.replace(path)


def collect(client):
    ROOT.mkdir(parents=True, exist_ok=True)
    print("Initial balance", client.remaining(), flush=True)
    for city, (airports, _) in ROUTES.items():
        airport = airports.split(",")[0]
        path = ROOT / f"{city}-flights.csv"
        if not path.exists():
            items = []
            for nights in LENGTHS:
                data = client.search(
                    engine="google_flights_calendar",
                    departure_id="CDG",
                    arrival_id=airport,
                    type=1,
                    date_range_start=FIRST,
                    date_range_end="2027-06-30",
                    round_trip_days=nights,
                )
                items.extend(fares(data, city, airport))
                save(path, items)
                print(city, nights, len(items), "cumulative fares", flush=True)
        path = ROOT / f"{city}-hotels.csv"
        if path.exists():
            continue
        data = client.search(
            engine="google_hotels",
            q="Hotels in " + city,
            check_in_date="2027-05-10",
            check_out_date="2027-05-14",
        )
        props = [r for r in data.get("properties", []) if r.get("property_token") and r.get("name")]
        props.sort(key=lambda r: (r.get("total_rate") or {}).get("extracted_lowest") or 10**9)
        items = []
        seen = set()
        for prop in props:
            name = prop["name"]
            if name in seen or re.search(r"(?i)https?://|api_key|[0-9a-f]{64}|^[=+@-]", name):
                continue
            seen.add(name)
            data = client.search(
                engine="google_hotels_price_calendar",
                property_token=prop["property_token"],
                start_date=FIRST,
                end_date="2027-06-30",
            )
            items.extend(rates(data, city, name))
            save(path, items)
            print(city, len(items), "cumulative hotel nights", flush=True)
            if len(seen) == 4:
                break
    print("Attempts", client.calls, "remaining", client.remaining(), flush=True)


if __name__ == "__main__":
    from tkinter import Tk, simpledialog

    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    key = simpledialog.askstring(
        "TravelAgent - May 2027",
        "SerpApi key (27 searches maximum, key never saved)",
        show="*",
        parent=root,
    )
    root.destroy()
    if key and re.fullmatch("[a-fA-F0-9]{64}", key):
        try:
            collect(CalendarClient(key))
        except (RuntimeError, ValueError, OSError, KeyError, TypeError, AttributeError):
            raise SystemExit("Stopped. Check the quota or provider response.") from None
