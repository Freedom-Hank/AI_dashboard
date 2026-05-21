from __future__ import annotations

from collections import defaultdict

from .models import UsageRecord


def aggregate(records: list[UsageRecord]) -> dict:
    providers = sorted({r.provider for r in records})
    by_provider: dict[str, list[UsageRecord]] = defaultdict(list)
    for record in records:
        by_provider[record.provider].append(record)

    totals = {
        "requests": sum(r.requests for r in records),
        "accepted": sum(r.accepted for r in records),
        "rejected": sum(r.rejected for r in records),
        "lines_added": sum(r.lines_added for r in records),
        "lines_deleted": sum(r.lines_deleted for r in records),
        "spend_usd": round(sum(r.spend_usd or 0 for r in records), 2) if records else 0.0,
    }
    daily = {}
    for record in records:
        daily.setdefault(record.day.isoformat(), {"requests": 0, "accepted": 0, "rejected": 0, "spend_usd": 0.0})
        daily[record.day.isoformat()]["requests"] += record.requests
        daily[record.day.isoformat()]["accepted"] += record.accepted
        daily[record.day.isoformat()]["rejected"] += record.rejected
        daily[record.day.isoformat()]["spend_usd"] += record.spend_usd or 0
    return {
        "providers": providers,
        "by_provider": by_provider,
        "totals": totals,
        "daily": dict(sorted(daily.items())),
        "count": len(records),
    }
