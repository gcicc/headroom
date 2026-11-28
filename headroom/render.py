"""Render docs/index.html: one self-contained page, two halves with equal billing."""

from __future__ import annotations

import html
from datetime import date

from .fit import GPU_NAME, NEXT_COMPUTER_GB, OVERHEAD, VRAM_BUDGET_GB
from .projects import TASK_PROJECTS, label
from .trends import MIN_WEEKS, movers, weekly

STALE_HOURS = 24
PER_GROUP = 3
STRETCH = 1
FIT_TEXT = {
    "ran-here": "ran here",
    "fits": "fits · estimate",
    "next": f"needs ≤{NEXT_COMPUTER_GB:.0f} GB",
    "too-big": "too big",
    "unknown": "size unknown",
}


def e(x) -> str:
    return html.escape(str(x), quote=True)


def num(n: int) -> str:
    for unit, div in (("M", 1e6), ("k", 1e3)):
        if n >= div:
            return f"{n / div:.1f}{unit}".replace(".0", "")
    return str(n)


def pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:.0f}%"


def model_link(mid: str) -> str:
    return f'<a href="https://huggingface.co/{e(mid)}">{e(mid)}</a>'


def gb_text(gb: float | None) -> str:
    if gb is None:
        return "? GB"
    return "<0.1 GB" if gb < 0.1 else f"{gb:.1f} GB"


def pill(fit: str) -> str:
    return f'<span class="pill {e(fit)}">{e(FIT_TEXT.get(fit, fit))}</span>'


def bars(mix: dict, total: int, top: int = 8) -> str:
    items = list(mix.items())[:top]
    rest = total - sum(v for _, v in items)
    if rest > 0:
        items.append(("Other", rest))
    out = []
    for name, v in items:
        w = 100 * v / max(total, 1)
        out.append(
            f'<div class="bar"><span class="bl">{e(name)}</span>'
            f'<span class="bt"><span class="bf" style="width:{w:.1f}%"></span></span>'
            f'<span class="bv">{v}</span></div>'
        )
    return "".join(out)


def spark(values: list[float | None], fmt) -> str:
    pts = [(i, v) for i, v in enumerate(values) if v is not None]
    if len(pts) < 2:
        return ""
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    span = (hi - lo) or 1
    n = len(values) - 1 or 1
    path = " ".join(
        f"{'M' if k == 0 else 'L'}{4 + 112 * i / n:.1f},{30 - 24 * (v - lo) / span:.1f}"
        for k, (i, v) in enumerate(pts)
    )
    return (
        f'<svg class="spark" viewBox="0 0 120 34" role="img" aria-label="trend">'
        f'<path d="{path}"/></svg><span class="sv">{e(fmt(pts[-1][1]))}</span>'
    )


def field_half(latest: dict, history: list[dict], today: date) -> str:
    rows = latest["global"]
    st = history[-1]["stats"] if history else {}
    n = len(rows)
    fs = st.get("fit_share", {})
    figures = [
        (f"{st.get('median_gb', '—')} GB", "median weights of the top 100"),
        (pct(fs.get("fits")), f"run on {GPU_NAME.split(' (')[0]} by estimate"),
        (pct((fs.get("fits") or 0) + (fs.get("next") or 0)), f"fit in {NEXT_COMPUTER_GB:.0f} GB"),
        (pct(st.get("fresh_share")), "published in the last 30 days"),
        (pct(st.get("gated_share")), "gated behind a login"),
    ]
    fig_html = "".join(f'<div class="fig"><b>{e(a)}</b><span>{e(b)}</span></div>' for a, b in figures)

    mv = movers(history, today)
    if mv["since"]:
        new = "".join(
            f"<li>{model_link(r['id'])} <small>#{r['rank']} · {e(label(r['task']))}</small></li>"
            for r in mv["new"][:8]
        ) or "<li class=muted>none</li>"
        up = "".join(
            f"<li>{model_link(r['id'])} <small>▲{r['up']} to #{r['rank']}</small></li>"
            for r in mv["climbers"][:8]
        ) or "<li class=muted>none</li>"
        mov = (
            f'<div class="cols2"><div><h4>New in the top 100</h4><ul>{new}</ul></div>'
            f"<div><h4>Climbing ≥10 places</h4><ul>{up}</ul></div></div>"
            f'<p class="note">Compared with {e(mv["since"])}.</p>'
        )
    else:
        mov = '<p class="note">Movers appear once there is an earlier day to compare with.</p>'

    weeks = weekly(history)
    if len(weeks) >= MIN_WEEKS:
        series = [
            ("Median size", [w["stats"].get("median_gb") for w in weeks], lambda v: f"{v} GB"),
            ("Runs here (est.)", [w["stats"]["fit_share"].get("fits") for w in weeks], pct),
            ("Gated", [w["stats"].get("gated_share") for w in weeks], pct),
            ("Fresh (≤30 d)", [w["stats"].get("fresh_share") for w in weeks], pct),
        ]
        tl = "".join(
            f'<div class="trend"><span class="tl">{e(name)}</span>{spark(vals, fmt)}</div>'
            for name, vals, fmt in series
        )
        trend_html = f"<h3>Week by week</h3><div class='trends'>{tl}</div>"
    else:
        trend_html = (
            f'<h3>Week by week</h3><p class="note">Trend lines start after {MIN_WEEKS} weekly '
            f"snapshots; {len(weeks)} recorded so far.</p>"
        )

    top10 = "".join(
        f'<li title="{e(r["basis"])}">{model_link(r["id"])} <small>{e(label(r["task"]))} · '
        f'{gb_text(r["est_gb"])}</small> {pill(r["fit"])}</li>'
        for r in rows[:10]
    )
    lic = st.get("licence", {})
    authors = st.get("authors", {})
    return f"""
<section class="half" aria-labelledby="h-field">
  <h2 id="h-field"><span class="kicker">01</span> Where open models are heading</h2>
  <p class="lede">The Hub's top {n} trending models right now, read as a field.</p>
  <div class="figs">{fig_html}</div>
  <h3>Top 10 right now</h3><ol class="top">{top10}</ol>
  <h3>What is trending, by task</h3>{bars(st.get("task_mix", {}), n)}
  <div class="cols2">
    <div><h3>Licences</h3>{bars(lic, n, 5)}</div>
    <div><h3>Who is shipping</h3>{bars(authors, n, 6)}</div>
  </div>
  <h3>Movers</h3>{mov}
  {trend_html}
</section>"""


def row_li(r: dict) -> str:
    gated = " · gated" if r["gated"] else ""
    return (
        f'<li title="{e(r["basis"])}">{pill(r["fit"])}<span class="mid">{model_link(r["id"])}</span>'
        f'<span class="meta">{gb_text(r["est_gb"])} est · ♥ {num(r["likes"])} · '
        f'↓ {num(r["downloads"])}{gated} · {e(r["licence"])}</span></li>'
    )


def try_half(latest: dict) -> str:
    # Several Hub tasks can share one label (two kinds of embedding model): merge them.
    merged: dict[str, dict] = {}
    for task, projects in TASK_PROJECTS.items():
        g = merged.setdefault(label(task), {"projects": [], "rows": []})
        g["projects"] += [p for p in projects if p not in g["projects"]]
        g["rows"] += latest["tasks"].get(task, [])
    groups = []
    for name, g in merged.items():
        rows = sorted({r["id"]: r for r in g["rows"]}.values(), key=lambda r: -r["score"])
        runnable = [r for r in rows if r["fit"] in ("ran-here", "fits")][:PER_GROUP]
        stretch = [r for r in rows if r["fit"] == "next"][:STRETCH]
        if not runnable and not stretch:
            continue
        items = "".join(row_li(r) for r in runnable + stretch)
        chips = "".join(f'<span class="chip">{e(p)}</span>' for p in g["projects"])
        groups.append(
            f'<article class="grp"><header><h3>{e(name)}</h3>'
            f'<div class="chips">feeds {chips}</div></header><ul class="mlist">{items}</ul></article>'
        )
    body = "".join(groups) or '<p class="note">Nothing in the tracked tasks fits right now.</p>'
    return f"""
<section class="half" aria-labelledby="h-try">
  <h2 id="h-try"><span class="kicker">02</span> What to try on my machine</h2>
  <p class="lede">Trending models in the tasks my projects use, filtered to an {e(GPU_NAME)}.</p>
  <dl class="legend">
    <dt>{pill("ran-here")}</dt><dd>actually run here, with measured peak VRAM on record</dd>
    <dt>{pill("fits")}</dt><dd>weights × {OVERHEAD} ≤ {VRAM_BUDGET_GB} GB measured free VRAM; not yet run</dd>
    <dt>{pill("next")}</dt><dd>would fit the next computer; shown as a stretch, one per task</dd>
  </dl>
  {body}
</section>"""


CSS = """
:root{--bg:#f7f5f0;--panel:#fffdf8;--ink:#1c1b19;--muted:#6b675f;--line:#e2ddd2;
--accent:#6a3fb5;--accent-soft:#ece5f7;--ok:#2f6f4e;--ok-soft:#dcefe3;--warn:#8a6100;
--warn-soft:#f6ecd0;--bad:#9b2c2c;--bad-soft:#f6dcdc;--bar:#d8cfbf}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141311;--panel:#1c1a17;
--ink:#ece7dd;--muted:#a39d91;--line:#2e2b26;--accent:#b39ddb;--accent-soft:#2a2238;--ok:#7cc79d;
--ok-soft:#1d3327;--warn:#e2b54f;--warn-soft:#3a2f12;--bad:#ec8f8f;--bad-soft:#3d1d1d;--bar:#3b3630}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 "IBM Plex Sans",system-ui,sans-serif}
a{color:inherit;text-decoration-color:var(--accent);text-underline-offset:2px}
.wrap{max-width:1240px;margin:0 auto;padding:28px 16px 48px}
.mast{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 18px;border-bottom:2px solid var(--ink);padding-bottom:12px}
.mast h1{font:700 2.4rem/1 "IBM Plex Mono",ui-monospace,monospace;letter-spacing:.12em;margin:0}
.mast p{margin:0;color:var(--muted)}
.stamp{margin-left:auto;font:13px "IBM Plex Mono",monospace;color:var(--muted)}
.banner{margin:14px 0 0;padding:10px 14px;border-radius:6px;font-weight:600}
.banner.stale{background:var(--warn-soft);color:var(--warn)}
.banner.err{background:var(--bad-soft);color:var(--bad)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:24px}
@media (max-width:900px){.grid{grid-template-columns:1fr}}
.half{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:20px 22px;min-width:0}
h2{font-size:1.35rem;margin:0 0 4px;line-height:1.25}
.kicker{font:600 .8rem "IBM Plex Mono",monospace;color:var(--accent);margin-right:6px;vertical-align:2px}
h3{font-size:.95rem;margin:22px 0 8px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
h4{font-size:.9rem;margin:10px 0 4px}
.lede{color:var(--muted);margin:0 0 14px}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.fig{border-left:3px solid var(--accent);padding:2px 0 2px 10px}
.fig b{display:block;font:600 1.45rem "IBM Plex Mono",monospace}
.fig span{font-size:.82rem;color:var(--muted)}
.bar{display:grid;grid-template-columns:minmax(90px,38%) 1fr 34px;align-items:center;gap:8px;font-size:.88rem;margin:3px 0}
.bl{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bt{height:10px;background:var(--line);border-radius:5px;overflow:hidden}
.bf{display:block;height:100%;background:var(--accent)}
.bv{font:12px "IBM Plex Mono",monospace;text-align:right;color:var(--muted)}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
@media (max-width:560px){.cols2{grid-template-columns:1fr}}
ul{padding-left:18px;margin:4px 0}li{margin:3px 0;overflow-wrap:anywhere}
small,.muted,.note{color:var(--muted)}.note{font-size:.88rem}
.trends{display:grid;gap:6px}.trend{display:grid;grid-template-columns:140px 120px auto;align-items:center;gap:10px;font-size:.9rem}
.spark{width:120px;height:34px}.spark path{fill:none;stroke:var(--accent);stroke-width:2}
.sv{font:13px "IBM Plex Mono",monospace}
.legend{display:grid;grid-template-columns:auto 1fr;gap:6px 10px;align-items:center;font-size:.86rem;margin:0 0 6px}
.legend dd{margin:0;color:var(--muted)}
.pill{display:inline-block;font:600 11px "IBM Plex Mono",monospace;padding:2px 7px;border-radius:999px;white-space:nowrap}
.pill.fits{background:var(--ok-soft);color:var(--ok)}
.pill.ran-here{background:var(--ok);color:var(--panel)}
.pill.next{background:var(--warn-soft);color:var(--warn)}
.pill.too-big,.pill.unknown{background:var(--line);color:var(--muted)}
.grp{border-top:1px solid var(--line);padding-top:4px;margin-top:10px}
.grp header{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}
.grp h3{margin:12px 0 4px;color:var(--ink);text-transform:none;letter-spacing:0;font-size:1.02rem}
.chips{font-size:.8rem;color:var(--muted)}
.chip{display:inline-block;background:var(--accent-soft);color:var(--accent);border-radius:4px;padding:0 6px;margin-left:4px;font-weight:600}
.mlist{list-style:none;padding:0}.mlist li{display:grid;grid-template-columns:118px 1fr;gap:2px 10px;padding:6px 0;border-bottom:1px dashed var(--line)}
.mid{font-weight:600}.meta{grid-column:2;font-size:.83rem;color:var(--muted)}
ol.top{padding-left:22px;margin:4px 0}ol.top li{margin:4px 0}ol.top .pill{margin-left:4px}
footer{margin-top:28px;font-size:.84rem;color:var(--muted);border-top:1px solid var(--line);padding-top:12px}
"""


def render(latest: dict, history: list[dict], status: dict) -> str:
    fetched = latest["fetched_at"]
    today = date.fromisoformat(fetched[:10])
    err = status.get("last_error")
    err_html = (
        f'<p class="banner err">The last refresh failed ({e(err["at"])}). '
        f"Showing the last good data, from {e(fetched)}.</p>"
        if err
        else ""
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>HEADROOM</title>
<meta name="description" content="Where open models are heading, and what runs on an 8 GB laptop GPU.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600;700&family=IBM+Plex+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
<link rel="stylesheet" href="https://gcicc.github.io/suite/network.css">
<script src="https://gcicc.github.io/suite/network.js" data-section="headroom"
        data-built="{e(fetched)}" data-next="every 6 hours" defer></script></head>
<body><div class="wrap">
<header class="mast"><h1>HEADROOM</h1>
<p>Where open models are heading · what runs on an {e(GPU_NAME)}</p>
<span class="stamp" id="stamp" data-ts="{e(fetched)}">data {e(fetched.replace("T", " ")[:16])} UTC</span></header>
{err_html}<p class="banner stale" id="stale" hidden></p>
<main class="grid">{field_half(latest, history, today)}{try_half(latest)}</main>
<footer>Source: the HuggingFace Hub public API, trending order. Sizes come from each repo's file
listing; where a repo holds several variants the estimate takes the smallest GGUF quantisation
or every safetensors file, so ambiguity makes a model look bigger, never smaller.
"Fits" is an estimate (weights × {OVERHEAD} against {VRAM_BUDGET_GB} GB measured free VRAM);
only "ran here" has been run. No LLM is involved in building this page.</footer>
</div>
<script>
(function(){{var s=document.getElementById('stamp'),b=document.getElementById('stale');
var t=Date.parse(s.dataset.ts),h=(Date.now()-t)/36e5;
if(h>{STALE_HOURS}){{b.hidden=false;b.textContent='Stale: this data is '+Math.floor(h)+' hours old. The refresh has not run since '+s.dataset.ts.replace('T',' ').slice(0,16)+' UTC.';}}}})();
</script>
</body></html>"""
