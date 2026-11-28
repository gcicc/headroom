"""Will it run on this machine? Fit labels for HEADROOM's to-try half.

SPEC done criterion 2: no false "runs" claim. Every model gets exactly one label:

    ran-here   only with a record in data/ran_here.csv (date, command, measured peak VRAM)
    fits       estimated weights x OVERHEAD <= VRAM_BUDGET_GB (measured free VRAM)
    next       estimate <= NEXT_COMPUTER_GB
    too-big    estimate above that
    unknown    weight size not determinable; never shown as fitting

Every ambiguity in the estimate resolves toward a larger number, so a mistake makes a model
look harder to run, never easier.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

# Measured, not assumed: ~6.1 GiB free of 8151 MiB on the RTX 5060 Laptop with the desktop
# resident (02-Maintain/headroom/lanes.toml, from mini-reachy). Update when hardware changes.
GPU_NAME = "RTX 5060 Laptop (8 GB)"
VRAM_BUDGET_GB = 6.1
NEXT_COMPUTER_GB = 24.0  # the stated knee from 02-Maintain/next-computer
OVERHEAD = 1.2  # activations / KV cache on top of raw weights

GIB = 1024**3
WEIGHT_EXT = (".safetensors", ".bin", ".pt", ".pth", ".ckpt")
SHARD = re.compile(r"-\d{5}-of-\d{5}(?=\.gguf$)")
# Files in GGUF repos that are not the model itself.
AUX = re.compile(r"lora|adapter|mmproj|draft|dspark|imatrix|mtp|eagle", re.I)
# A LoRA / adapter repo is not runnable on its own. Matched on the repo id, or when every
# weight file is an adapter (adapter_model.safetensors, *-lora.gguf).
ADAPTER = re.compile(r"lora|adapter|-adapted\b", re.I)
# One part of a pipeline (an image VAE, a text encoder) is not a model you can try alone.
COMPONENT = re.compile(r"(^|[-_/])(vae|text[-_]?encoder)([-_]|$)", re.I)
MIN_BITS = 1.5  # below ternary (1.58 bits): no complete model is smaller than this per parameter
LABELS = ("ran-here", "fits", "next", "too-big", "unknown")


@dataclass(frozen=True)
class Weights:
    bytes: int | None
    basis: str  # what the number was computed from, shown on the page


@dataclass(frozen=True)
class Fit:
    label: str
    est_gb: float | None  # weights x OVERHEAD, GiB
    basis: str


def weight_bytes(
    siblings: list[dict], params: int | None = None, repo_id: str = ""
) -> Weights:
    """Bytes you would load for this repo, from the per-file sizes in ?blobs=true.

    GGUF repos hold one file (or shard set) per quantisation; you load one, so the smallest
    complete quantisation is used and named. "Complete" is checked against the parameter
    count: no full model is smaller than MIN_BITS per parameter, so adapters, draft models and
    other helper files that slip past the name filter cannot be mistaken for the model. A GGUF
    repo without a parameter count is unknown. Otherwise every safetensors file counts (a
    duplicate `original/` or `consolidated` copy is dropped); with no safetensors, the other
    weight formats are summed. Anything ambiguous adds bytes.
    """
    files = [(s.get("rfilename", ""), s.get("size")) for s in siblings]
    if any(size is None for name, size in files if name.endswith((".gguf",) + WEIGHT_EXT)):
        return Weights(None, "file sizes missing")
    floor = params * MIN_BITS / 8 if params else None
    weights = [n for n, _ in files if n.endswith((".gguf",) + WEIGHT_EXT)]
    all_adapters = weights and all(ADAPTER.search(Path(n).name) for n in weights)
    if (repo_id and ADAPTER.search(repo_id)) or all_adapters:
        return Weights(None, "adapter: runs only on top of its base model")
    if repo_id and COMPONENT.search(repo_id):
        return Weights(None, "component: one part of a larger pipeline")

    ggufs = [(n, s) for n, s in files if n.endswith(".gguf")]
    if ggufs:
        quants: dict[str, int] = {}
        for name, size in ggufs:
            if not AUX.search(Path(name).name):
                key = SHARD.sub("", name)
                quants[key] = quants.get(key, 0) + size
        if not floor:
            return Weights(None, "GGUF repo without a parameter count")
        whole = {k: v for k, v in quants.items() if v >= floor}
        if not whole:
            return Weights(None, "no GGUF file large enough to be the whole model")
        key = min(whole, key=whole.get)
        extra = sum(s for n, s in ggufs if "mmproj" in n.lower())
        return Weights(whole[key] + extra, f"smallest GGUF quant: {Path(key).stem}")

    st = [(n, s) for n, s in files if n.endswith(".safetensors")]
    if st:
        primary = [
            (n, s)
            for n, s in st
            if not n.startswith("original/") and "consolidated" not in Path(n).name
        ]
        use = primary or st
        total = sum(s for _, s in use)
        if floor and total < floor:
            return Weights(None, "safetensors smaller than the parameter count allows")
        return Weights(total, f"{len(use)} safetensors file(s)")

    other = [(n, s) for n, s in files if n.endswith(WEIGHT_EXT)]
    if other:
        return Weights(sum(s for _, s in other), f"{len(other)} weight file(s)")
    return Weights(None, "no weight files listed")


def load_ran_here(path: Path) -> dict[str, dict]:
    """The hand-kept ledger of real trials. A row needs all of: model_id, date, command,
    peak_vram_gb; incomplete rows are ignored rather than trusted."""
    if not path.exists():
        return {}
    out = {}
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if all((row.get(k) or "").strip() for k in ("model_id", "date", "command", "peak_vram_gb")):
                out[row["model_id"].strip()] = row
    return out


def classify(model_id: str, weights: Weights, ran_here: dict[str, dict]) -> Fit:
    if model_id in ran_here:
        r = ran_here[model_id]
        return Fit("ran-here", float(r["peak_vram_gb"]), f"measured {r['date']}")
    if weights.bytes is None:
        return Fit("unknown", None, weights.basis)
    est = weights.bytes * OVERHEAD / GIB
    if est <= VRAM_BUDGET_GB:
        label = "fits"
    elif est <= NEXT_COMPUTER_GB:
        label = "next"
    else:
        label = "too-big"
    return Fit(label, round(est, 1), weights.basis)
