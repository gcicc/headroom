"""HEADROOM: where open models are heading, and what runs on this machine.

    python run.py             # refresh from the Hub, record the snapshot, render docs/index.html
    python run.py --render    # rebuild the page from data/ only; no network

A failed refresh never blanks the page: the last good data is rendered with the failure
stated (SPEC done criterion 3). Spec: SPEC.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from headroom import trends
from headroom.collect import collect
from headroom.render import render

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LATEST = DATA / "latest.json"
HISTORY = DATA / "history.json"
STATUS = DATA / "status.json"
PAGE = ROOT / "docs" / "index.html"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--render", action="store_true", help="render from data/ without fetching")
    a = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}

    if not a.render:
        try:
            latest = collect(DATA)
            LATEST.write_text(json.dumps(latest), encoding="utf-8")
            today = datetime.fromisoformat(latest["fetched_at"]).date()
            history = trends.record(trends.load(HISTORY), today, latest["global"])
            HISTORY.write_text(json.dumps(history), encoding="utf-8")
            status = {"last_success": latest["fetched_at"], "last_error": None}
            print(f"refreshed: {len(latest['global'])} trending, "
                  f"{sum(map(len, latest['tasks'].values()))} task rows, "
                  f"{latest['detail_calls']} models sized")
        except Exception as exc:  # keep the last good data and say so
            status["last_error"] = {
                "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "error": str(exc)[:300],
            }
            print(f"refresh failed, rendering last good data: {exc}", file=sys.stderr)
        STATUS.write_text(json.dumps(status, indent=1), encoding="utf-8")

    if not LATEST.exists():
        print("no data yet; run without --render first", file=sys.stderr)
        return 2
    latest = json.loads(LATEST.read_text(encoding="utf-8"))
    history = trends.load(HISTORY)
    PAGE.parent.mkdir(exist_ok=True)
    PAGE.write_text(render(latest, history, status), encoding="utf-8")
    print(f"wrote {PAGE.relative_to(ROOT)}")
    # Exit 0 even after a failed refresh: the page stating the failure must still be
    # committed. The workflow log gets an annotation instead.
    if status.get("last_error") and not a.render:
        print(f"::warning::HEADROOM refresh failed: {status['last_error']['error'][:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
