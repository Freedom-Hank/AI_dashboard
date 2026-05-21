from __future__ import annotations

from html import escape
from pathlib import Path
from string import Template


TEMPLATE_PATH = Path(__file__).with_name("templates").joinpath("dashboard.html")


def page(title: str, body: str) -> str:
    template = Template(TEMPLATE_PATH.read_text(encoding="utf-8"))
    return template.safe_substitute(title=escape(title), body=body)
