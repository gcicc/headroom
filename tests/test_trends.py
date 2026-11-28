import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from headroom.trends import MIN_WEEKS, licence, movers, record, weekly  # noqa: E402


def row(i, rank, **kw):
    base = {
        "id": f"o/m{i}",
        "rank": rank,
        "score": 100 - rank,
        "task": "text-generation",
        "author": "o",
        "gb": 4.0,
        "fit": "fits",
        "gated": False,
        "licence": "open",
        "age_days": 5,
    }
    return {**base, **kw}


def test_licence_families():
    assert licence(["license:apache-2.0"]) == "open"
    assert licence(["license:cc-by-nc-4.0"]) == "non-commercial"
    assert licence(["license:llama3.1"]) == "custom / restricted"
    assert licence([]) == "none stated"


def test_same_day_refresh_replaces_snapshot():
    h = record([], date(2026, 11, 27), [row(1, 1)])
    h = record(h, date(2026, 11, 27), [row(2, 1)])
    assert len(h) == 1 and h[0]["top"][0]["id"] == "o/m2"


def test_movers_against_previous_day():
    h = record([], date(2026, 11, 26), [row(1, 1), row(2, 30)])
    h = record(h, date(2026, 11, 27), [row(2, 5), row(1, 6), row(3, 7)])
    m = movers(h, date(2026, 11, 27))
    assert m["since"] == "2026-11-26"
    assert [r["id"] for r in m["new"]] == ["o/m3"]
    assert [(r["id"], r["up"]) for r in m["climbers"]] == [("o/m2", 25)]


def test_first_day_has_no_movers():
    h = record([], date(2026, 11, 27), [row(1, 1)])
    assert movers(h, date(2026, 11, 27))["since"] is None


def test_weekly_keeps_latest_per_iso_week():
    h = []
    for d in (date(2026, 11, 2), date(2026, 11, 5), date(2026, 11, 10), date(2026, 11, 17)):
        h = record(h, d, [row(1, 1)])
    w = weekly(h)
    assert [x["date"] for x in w] == ["2026-11-05", "2026-11-10", "2026-11-17"]
    assert len(w) < MIN_WEEKS
