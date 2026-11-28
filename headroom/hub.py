"""HuggingFace Hub access for HEADROOM. Stdlib only, no token.

Verified 2026-11-27 without a token:
  /api/models?sort=trendingScore&direction=-1&limit=N&expand[]=...   trending list with
      likes, downloads, trendingScore, pipeline_tag, tags (licence), createdAt,
      lastModified, author, gated; also filterable by pipeline_tag
  /api/models/<id>?blobs=true   per-file sizes (siblings[].size)

Model details are cached under data/cache/ keyed by model id and reused while the listing's
lastModified is unchanged, so a refresh makes few detail calls.
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://huggingface.co/api"
UA = "HEADROOM/0.1 (+https://gcicc.github.io/headroom)"
EXPAND = (
    "author",
    "likes",
    "downloads",
    "trendingScore",
    "pipeline_tag",
    "tags",
    "createdAt",
    "lastModified",
    "gated",
    "library_name",
    "gguf",
    "safetensors",
)


def get_json(url: str, retries: int = 3, pause: float = 2.0):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # network, HTTP, JSON: all retried, then raised
            last = exc
            time.sleep(pause * (attempt + 1))
    raise RuntimeError(f"{url}: {last}")


def trending(limit: int = 100, pipeline_tag: str | None = None) -> list[dict]:
    params = [("sort", "trendingScore"), ("direction", "-1"), ("limit", str(limit))]
    params += [("expand[]", f) for f in EXPAND]
    if pipeline_tag:
        params.append(("pipeline_tag", pipeline_tag))
    return get_json(f"{API}/models?{urllib.parse.urlencode(params)}")


def siblings(model: dict, cache_dir: Path) -> list[dict]:
    """Per-file sizes for one model, from cache when its lastModified is unchanged."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / (model["id"].replace("/", "__") + ".json")
    if path.exists():
        cached = json.loads(path.read_text(encoding="utf-8"))
        if cached.get("lastModified") == model.get("lastModified"):
            return cached["siblings"]
    detail = get_json(f"{API}/models/{urllib.parse.quote(model['id'], safe='/')}?blobs=true")
    sib = [{"rfilename": s.get("rfilename"), "size": s.get("size")} for s in detail.get("siblings", [])]
    path.write_text(
        json.dumps({"lastModified": model.get("lastModified"), "siblings": sib}), encoding="utf-8"
    )
    return sib
