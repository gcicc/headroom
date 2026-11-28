"""Gather one refresh: trending lists, per-model sizes, fit labels."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

from . import hub
from .fit import classify, load_ran_here, weight_bytes
from .projects import TASK_PROJECTS
from .trends import licence

GLOBAL_N = 100
PER_TASK_N = 20


def age_days(created: str | None, now: datetime) -> int:
    try:
        return (now - datetime.fromisoformat(created.replace("Z", "+00:00"))).days
    except (AttributeError, ValueError):
        return 9999


def build_row(m: dict, rank: int, sib: list[dict], ran_here: dict, now: datetime) -> dict:
    params = (m.get("gguf") or {}).get("total") or (m.get("safetensors") or {}).get("total")
    w = weight_bytes(sib, params, m["id"])
    fit = classify(m["id"], w, ran_here)
    return {
        "id": m["id"],
        "rank": rank,
        "author": m.get("author") or m["id"].split("/")[0],
        "task": m.get("pipeline_tag"),
        "score": m.get("trendingScore") or 0,
        "likes": m.get("likes") or 0,
        "downloads": m.get("downloads") or 0,
        "gated": bool(m.get("gated")),
        "licence": licence(m.get("tags") or []),
        "age_days": age_days(m.get("createdAt"), now),
        "gb": round(w.bytes / 1024**3, 2) if w.bytes else None,
        "est_gb": fit.est_gb,
        "fit": fit.label,
        "basis": fit.basis,
    }


def collect(data_dir: Path) -> dict:
    now = datetime.now(timezone.utc)
    cache = data_dir / "cache"
    ran_here = load_ran_here(data_dir / "ran_here.csv")
    sib_cache: dict[str, list] = {}

    def sizes(m: dict) -> list[dict]:
        if m["id"] not in sib_cache:
            sib_cache[m["id"]] = hub.siblings(m, cache)
            time.sleep(0.05)
        return sib_cache[m["id"]]

    top = hub.trending(GLOBAL_N)
    global_rows = [build_row(m, i + 1, sizes(m), ran_here, now) for i, m in enumerate(top)]

    task_rows: dict[str, list[dict]] = {}
    for task in TASK_PROJECTS:
        listing = hub.trending(PER_TASK_N, pipeline_tag=task)
        task_rows[task] = [build_row(m, i + 1, sizes(m), ran_here, now) for i, m in enumerate(listing)]

    return {
        "fetched_at": now.isoformat(timespec="seconds"),
        "global": global_rows,
        "tasks": task_rows,
        "detail_calls": len(sib_cache),
    }
