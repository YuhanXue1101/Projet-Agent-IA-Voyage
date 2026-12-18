import argparse
from pathlib import Path

from pydantic import ValidationError

from .harness import run
from .models import Request
from .store import save

REFERENCE = {
    "intent": "planning",
    "origin": "Paris",
    "destination": "Rome",
    "start": "2027-05-10",
    "end": "2027-05-14",
    "adults": 2,
    "budget_cents": 100000,
    "preferences": {"interests": ["histoire", "culture", "gastronomie"]},
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        state = run(Request.model_validate_json(args.file.read_bytes()) if args.file else REFERENCE)
    except (ValidationError, OSError, ValueError) as error:
        parser.error(str(error))
    print("Simulation locale | SQLite #", save(state))
    if state.plan:
        print(f"Total groupe : {state.plan.budget.total_cents / 100:.2f} EUR")
    print(state.model_dump_json(indent=2))
    return int(state.status != "ok")


if __name__ == "__main__":
    raise SystemExit(main())
