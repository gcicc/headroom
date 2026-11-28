# HEADROOM

Where open models are heading, and what runs on an RTX 5060 Laptop (8 GB).
Two halves with equal billing: the Hub's trending models read as a field, and the trending
models in the tasks Greg's projects use, filtered to what this machine can run.

```
python run.py            # refresh from the HuggingFace Hub (no token), record, render
python run.py --render   # rebuild docs/index.html from data/ only
python -m pytest -q tests
```

Output: `docs/index.html`, one self-contained page. Spec and done criteria: `SPEC.md`.

## Fit labels (the rule that matters)

| Label | Meaning |
|---|---|
| ran here | A row in `data/ran_here.csv` with date, command and measured peak VRAM. Add rows by hand after a real trial. |
| fits · estimate | Weight files × 1.2 ≤ 6.1 GB measured free VRAM. Not run. |
| needs ≤24 GB | Fits the next computer. |
| too big / size unknown | Never shown as runnable. |

Sizes come from each repo's file listing. Ambiguity always makes a model look bigger:
GGUF repos use the smallest *complete* quantisation (checked against the parameter count,
≥1.5 bits/param), adapters and pipeline components (LoRA, VAE, text encoder) are never sized
as runnable, and a GGUF repo without a parameter count is "unknown".
Known limit: a component whose name gives no hint (e.g. a model "head") can still be sized
as if it ran alone.

## Files

| Path | Role |
|---|---|
| `headroom/hub.py` | Hub API access, per-model size cache in `data/cache/` |
| `headroom/fit.py` | Weight sizing and fit labels; constants for the GPU budget |
| `headroom/projects.py` | Task → project map; edit when projects start or stop |
| `headroom/trends.py` | Daily snapshots (`data/history.json`), movers, weekly trend points |
| `headroom/render.py` | The page |

Refresh: `.github/workflows/refresh.yml`, every 6 h. Stale banner in the browser after 24 h.
