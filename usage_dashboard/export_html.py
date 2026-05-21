from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_settings
from .dashboard import build_dashboard_body
from .html import page
from .storage import init_db, load_records


def main():
    settings = load_settings()
    parser = argparse.ArgumentParser(description="Export the usage dashboard as a standalone HTML file.")
    parser.add_argument("--output", type=Path, default=settings.db_path.with_name("usage-dashboard.html"))
    args = parser.parse_args()

    init_db(settings.db_path)
    records = load_records(settings.db_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    html = page("Usage Dashboard", build_dashboard_body(records))
    args.output.write_text(html, encoding="utf-8")
    print(f"Exported dashboard to {args.output}")


if __name__ == "__main__":
    main()
