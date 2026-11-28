"""Field-level trends ("where open models are heading") from dated snapshots.

One snapshot per UTC day is kept in data/history.json (a same-day refresh replaces it).
Movers compare with the most recent earlier day; trend lines use one point per ISO week and
appear once there are MIN_WEEKS of them (SPEC done criterion 4).
"""

from __future__ import annotations

import json
import statistics
from collections import Counter
from datetime import date
from pathlib import Path

from .projects import label

KEEP_DAYS = 180
MIN_WEEKS = 4
OPEN = ("apache-2.0", "mit", "bsd", "cc-by-4.0", "cc-by-sa", "cc0", "openrail", "unlicense")


def licence(tags: list[str]) -> str:
    lic = next((t.split(":", 1)[1] for t in tags or [] if t.startswith("license:")), "")
    if not lic:
        return "none stated"
    if "nc" in lic.split("-") or lic.endswith("-nc"):
        return "non-commercial"
    if lic.startswith(OPEN):
        return "open"
    return "custom / restricted"


def stats(rows: list[dict]) -> dict:
    n = len(rows) or 1
    gbs = [r["gb"] for r in rows if r["gb"] is not None]
    fit = Counter(r["fit"] for r in rows)
    return {
        "n": len(rows),
        "task_mix": dict(Counter(label(r["task"]) for r in rows).most_common()),
        "median_gb": round(statistics.median(gbs), 1) if gbs else None,
        "fit_share": {k: round(fit[k] / n, 3) for k in ("fits", "next", "too-big", "unknown")},
        "gated_share": round(sum(1 for r in rows if r["gated"]) / n, 3),
        "licence": dict(Counter(r["licence"] for r in rows).most_common()),
        "authors": dict(Counter(r["author"] for r in rows).most_common(10)),
        "fresh_share": round(sum(1 for r in rows if r["age_days"] <= 30) / n, 3),
    }


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def record(history: list[dict], today: date, rows: list[dict]) -> list[dict]:
    top = [
        {k: r[k] for k in ("id", "rank", "score", "task", "author", "gb", "fit")} for r in rows
    ]
    entry = {"date": today.isoformat(), "top": top, "stats": stats(rows)}
    kept = [h for h in history if h["date"] != entry["date"]] + [entry]
    kept.sort(key=lambda h: h["date"])
    cutoff = date.fromordinal(today.toordinal() - KEEP_DAYS).isoformat()
    return [h for h in kept if h["date"] >= cutoff]


def movers(history: list[dict], today: date) -> dict:
    """New entrants and climbers versus the most recent earlier day."""
    now = next((h for h in reversed(history) if h["date"] == today.isoformat()), None)
    prev = next((h for h in reversed(history) if h["date"] < today.isoformat()), None)
    if not now or not prev:
        return {"since": None, "new": [], "climbers": []}
    before = {r["id"]: r["rank"] for r in prev["top"]}
    new = [r for r in now["top"] if r["id"] not in before]
    climbers = sorted(
        (
            {**r, "up": before[r["id"]] - r["rank"]}
            for r in now["top"]
            if r["id"] in before and before[r["id"]] - r["rank"] >= 10
        ),
        key=lambda r: -r["up"],
    )
    return {"since": prev["date"], "new": new, "climbers": climbers}


def weekly(history: list[dict]) -> list[dict]:
    """The latest snapshot in each ISO week, oldest first."""
    by_week: dict[tuple, dict] = {}
    for h in history:
        y, w, _ = date.fromisoformat(h["date"]).isocalendar()
        by_week[(y, w)] = h
    return [by_week[k] for k in sorted(by_week)]
