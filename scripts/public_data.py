"""Collect public snapshots explicitly, without credentials."""

import csv
import gzip
import io
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1] / "data"
CITIES = {
    "Rome": ("Rome", 41.9, 12.5, "italy/lazio/rome/2026-09-17", "Europe/Rome"),
    "Barcelona": (
        "Barcelona",
        41.39,
        2.17,
        "spain/catalonia/barcelona/2026-09-17",
        "Europe/Madrid",
    ),
    "Lisbon": ("Lisbon", 38.72, -9.14, "portugal/lisbon/lisbon/2026-09-19", "Europe/Lisbon"),
}


def fetch(url, **params):
    req = Request(
        url + ("?" + urlencode(params) if params else ""),
        headers={
            "User-Agent": "TravelAgentESILV/1.0 (academic travel research; one snapshot per city)"
        },
    )
    return urlopen(req, timeout=40)


def read_json(url, **params):
    with fetch(url, **params) as r:
        return json.load(r)


def airbnb(city, info):
    path = info[3]
    url = f"https://data.insideairbnb.com/{path}/data/listings.csv.gz"
    fields = [
        "last_scraped",
        "room_type",
        "accommodates",
        "price",
        "minimum_nights",
        "availability_365",
    ]
    with fetch(url) as r, gzip.GzipFile(fileobj=r) as archive:
        rows = csv.DictReader(io.TextIOWrapper(archive, encoding="utf-8"))
        return [dict(city=city, **{k: row[k] for k in fields}) for row in rows]


def wiki(city, info):
    data = read_json(
        "https://en.wikivoyage.org/w/api.php",
        action="query",
        format="json",
        prop="extracts|info",
        explaintext=1,
        exchars=5000,
        titles=info[0],
        redirects=1,
    )
    page = next(iter(data["query"]["pages"].values()))
    return [
        {
            "city": city,
            "url": "https://en.wikivoyage.org/w/index.php?oldid=" + str(page["lastrevid"]),
            "text": page["extract"],
        }
    ]


def climate(city, info):
    daily = read_json(
        "https://archive-api.open-meteo.com/v1/archive",
        latitude=info[1],
        longitude=info[2],
        timezone=info[4],
        start_date="2022-05-01",
        end_date="2026-05-31",
        daily="temperature_2m_mean,precipitation_sum",
    )["daily"]
    return [
        {"city": city, "day": d, "temperature_c": t, "precipitation_mm": p}
        for d, t, p in zip(
            daily["time"], daily["temperature_2m_mean"], daily["precipitation_sum"], strict=True
        )
        if d[5:7] == "05" and t is not None and p is not None
    ]


def weather(city, info):
    data = read_json(
        "https://api.open-meteo.com/v1/forecast",
        latitude=info[1],
        longitude=info[2],
        timezone=info[4],
        forecast_days=16,
        daily="temperature_2m_mean,precipitation_sum",
    )["daily"]
    return [
        {"city": city, "day": d, "temperature_c": t, "precipitation_mm": p}
        for d, t, p in zip(
            data["time"], data["temperature_2m_mean"], data["precipitation_sum"], strict=True
        )
        if t is not None and p is not None
    ]


def places(city, info):
    query = f'[out:json][timeout:25];(nwr["tourism"~"^(museum|attraction|gallery|viewpoint)$"]["name"](around:3500,{info[1]},{info[2]});nwr["leisure"="park"]["name"](around:3500,{info[1]},{info[2]}););out center;'
    for host in ["overpass-api.de", "overpass.kumi.systems", "overpass.private.coffee"]:
        try:
            data = read_json(f"https://{host}/api/interpreter", data=query)
            if data.get("remark") or not data.get("elements"):
                continue
            break
        except OSError as e:
            print(host, str(e))
    else:
        raise ValueError("No complete response")
    rows = []
    for item in data["elements"]:
        tags = item["tags"]
        pos = item.get("center", item)
        rows.append(
            {
                "city": city,
                "osm_id": f"{item['type']}/{item['id']}",
                "name": tags["name"],
                "category": tags.get("tourism") or tags.get("leisure"),
                "latitude": pos["lat"],
                "longitude": pos["lon"],
                "fee": tags.get("fee", ""),
                "indoor": tags.get("indoor", ""),
            }
        )
    return rows


if __name__ == "__main__":
    sources = {fn.__name__: fn for fn in (airbnb, wiki, weather, places, climate)}
    failed = False
    for name in sys.argv[1:] or sources:
        for city, info in CITIES.items():
            dest = ROOT / name / (city + ".csv")
            try:
                rows = sources[name](city, info)
                if not rows:
                    raise ValueError("Empty result")
                stamp = datetime.now(UTC).isoformat(timespec="seconds")
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix(".tmp")
                with tmp.open("w", encoding="utf-8", newline="") as file:
                    writer = csv.DictWriter(
                        file, fieldnames=[*rows[0], "captured_at"], lineterminator="\n"
                    )
                    writer.writeheader()
                    writer.writerows(dict(row, captured_at=stamp) for row in rows)
                tmp.replace(dest)
                print(name, city, len(rows), flush=True)
            except (ValueError, KeyError, OSError, csv.Error) as e:
                print(name, city, "FAILED", str(e), flush=True)
                failed = True
    sys.exit(int(failed))
