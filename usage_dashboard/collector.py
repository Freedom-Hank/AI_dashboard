from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta

from .config import load_settings
from .providers import AVAILABLE_PROVIDERS, create_provider
from .storage import init_db, upsert_records


def parse_day(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def main():
    settings = load_settings()
    parser = argparse.ArgumentParser(description="Fetch usage data into SQLite.")
    parser.add_argument("provider", choices=AVAILABLE_PROVIDERS, help="Usage provider to fetch.")
    parser.add_argument("--start", type=parse_day, default=date.today() - timedelta(days=7))
    parser.add_argument("--end", type=parse_day, default=date.today())
    args = parser.parse_args()

    init_db(settings.db_path)
    try:
        provider = create_provider(args.provider, cursor_api_key=settings.cursor_api_key)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    records = provider.fetch(args.start, args.end)
    saved = upsert_records(settings.db_path, records)
    print(f"Saved {saved} records to {settings.db_path}")


if __name__ == "__main__":
    main()
