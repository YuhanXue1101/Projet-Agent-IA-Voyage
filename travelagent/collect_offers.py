"""Explicit, bounded SerpApi collection. Never persist URLs, tokens or raw responses."""

import argparse
import getpass
import json
import re
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, build_opener
from zoneinfo import ZoneInfo

from .models import Flight, Source, Stay

ROOT = Path(__file__).resolve().parents[1] / "data" / "offers"
ROUTES = {
    "Rome": ("FCO,CIA", "Europe/Rome"),
    "Barcelona": ("BCN", "Europe/Madrid"),
    "Lisbon": ("LIS", "Europe/Lisbon"),
}
START, END, ADULTS = "2027-05-10", "2027-05-14", 2


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Client:
    def __init__(self, key):
        self._key = key
        self.calls = 0
        self.opener = build_opener(NoRedirect)

    def _get(self, path, params):
        url = "https://serpapi.com/" + path + "?" + urlencode(dict(params, api_key=self._key))
        try:
            with self.opener.open(url, timeout=25) as r:
                body = json.load(r, parse_float=Decimal)
            if not isinstance(body, dict) or body.get("error"):
                raise ValueError
            return body
        except (OSError, ValueError):
            raise RuntimeError("SerpApi unavailable. Stopping without retries.") from None

    def remaining(self):
        account = self._get("account.json", {})
        return min(account["plan_searches_left"], account["total_searches_left"])

    def search(self, **params):
        if self.calls >= 9 or self.remaining() <= 1:
            raise RuntimeError("Search limit reached.")
        self.calls += 1
        return self._get(
            "search.json", dict(params, adults=ADULTS, currency="EUR", hl="en", gl="fr")
        )


def source(name):
    return Source(kind="historical", provider="SerpApi / Google " + name, as_of=datetime.now(UTC))


def price(value, divisor):
    if not isinstance(value, (Decimal, int)) or isinstance(value, bool) or value <= 0:
        return None
    cents = Decimal(value) * 100
    return int(cents / divisor) if cents % divisor == 0 else None


def hotels(client, city):
    data = client.search(
        engine="google_hotels", q="Hotels in " + city, check_in_date=START, check_out_date=END
    )
    return parse_hotels(data, city)


def parse_hotels(data, city):
    items = []
    for row in data.get("properties", []):
        rate = row.get("total_rate") or {}
        amount = price(rate.get("extracted_after_taxes_fees"), 4)
        provenance = source("Hotels")
        if not amount:
            amount = price(rate.get("extracted_lowest"), 4)
            provenance.kind = "estimated"
            provenance.provider += " (taxes unconfirmed)"
        if not amount:
            nightly = row.get("rate_per_night") or {}
            amount = price(
                nightly.get("extracted_after_taxes_fees") or nightly.get("extracted_lowest"), 1
            )
            provenance.provider = "SerpApi / Google Hotels (nightly estimate, taxes unconfirmed)"
        if amount and row.get("name"):
            items.append(
                Stay(
                    city=city,
                    source=provenance,
                    name=row["name"],
                    start=START,
                    end=END,
                    capacity=ADULTS,
                    nightly_cents=amount,
                )
            )
    return items


def departure(row, zone):
    local = row["flights"][0]["departure_airport"]["time"]
    return datetime.fromisoformat(local).replace(tzinfo=ZoneInfo(zone))


def flights(client, city):
    airports, zone = ROUTES[city]
    params = {
        "engine": "google_flights",
        "departure_id": "CDG,ORY",
        "arrival_id": airports,
        "type": 1,
        "outbound_date": START,
        "return_date": END,
        "stops": 1,
    }

    def options(data):
        return [
            r
            for k in ("best_flights", "other_flights")
            for r in data.get(k, [])
            if r.get("price") and r.get("flights")
        ]

    choices = [r for r in options(client.search(**params)) if r.get("departure_token")]
    if not choices:
        return []
    out = min(choices, key=lambda r: r["price"])
    returns = options(client.search(**params, departure_token=out["departure_token"]))
    items = []
    for back in returns:
        amount = price(back["price"], ADULTS)
        if not amount:
            continue
        name = " / ".join(r["flights"][0]["flight_number"] for r in (out, back))
        items.append(
            Flight(
                city=city,
                origin="Paris",
                source=source("Flights"),
                name=name,
                outbound=departure(out, "Europe/Paris"),
                inbound=departure(back, zone),
                minutes_each_way=max(out["total_duration"], back["total_duration"]),
                roundtrip_cents=amount,
            )
        )
    return items


def collect(client, hotels_only=False):
    pending = [
        (city, fn, ROOT / f"{city}-{fn.__name__}.json")
        for city in ROUTES
        for fn in ((hotels,) if hotels_only else (hotels, flights))
        if not (ROOT / f"{city}-{fn.__name__}.json").exists()
    ]
    if not pending:
        print("All requested files already exist.")
        return
    left = client.remaining()
    print("Available plan credits", left, flush=True)
    if left <= sum(2 if fn is flights else 1 for _, fn, _ in pending):
        raise RuntimeError("Insufficient credits to keep a reserve.")
    ROOT.mkdir(parents=True, exist_ok=True)
    for city, fn, path in pending:
        rows = fn(client, city)
        print(city, fn.__name__, len(rows), flush=True)
        if rows:
            payload = json.dumps(
                [r.model_dump(mode="json") for r in rows], ensure_ascii=False, indent=2
            )
            if client._key in payload or "https://" in payload or "api_key" in payload:
                raise RuntimeError("Unsafe content rejected.")
            with path.open("x", encoding="utf-8") as file:
                file.write(payload)
    print("Search attempts", client.calls, "Balance", client.remaining())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--window", action="store_true")
    parser.add_argument("--hotels-only", action="store_true")
    args = parser.parse_args()
    if args.window:
        from tkinter import Tk, simpledialog

        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        prompt = "Up to 3 hotel searches" if args.hotels_only else "Up to 9 searches"
        key = simpledialog.askstring(
            "TravelAgent - SerpApi",
            f"SerpApi key ({prompt}, never saved)",
            show="*",
            parent=root,
        )
        root.destroy()
    else:
        key = getpass.getpass("SerpApi key: ")
    if not key:
        return
    if not re.fullmatch("[a-fA-F0-9]{64}", key):
        raise SystemExit("Invalid key format.")
    try:
        collect(Client(key), args.hotels_only)
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        raise SystemExit("Collection interrupted. Check the response fields and network.") from None


if __name__ == "__main__":
    main()
