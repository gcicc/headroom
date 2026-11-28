"""SPEC done criterion 2: no false runnable claim."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from headroom.fit import GIB, Weights, classify, load_ran_here, weight_bytes  # noqa: E402


def f(name, gb):
    return {"rfilename": name, "size": int(gb * GIB)}


def test_gguf_uses_smallest_complete_quant_with_shards_summed():
    w = weight_bytes(
        [
            f("m-Q8_0.gguf", 8.0),
            f("m-Q4_K_M-00001-of-00002.gguf", 2.0),
            f("m-Q4_K_M-00002-of-00002.gguf", 2.5),
            f("m-Q2_K.gguf", 5.0),
        ],
        4_000_000_000,
    )
    assert w.bytes == int(2.0 * GIB) + int(2.5 * GIB)
    assert "Q4_K_M" in w.basis


def test_gguf_vision_projector_is_added_not_chosen():
    w = weight_bytes([f("m-Q4.gguf", 3.0), f("mmproj-f16.gguf", 0.5)], 4_000_000_000)
    assert w.bytes == int(3.0 * GIB) + int(0.5 * GIB)


def test_safetensors_drop_duplicate_original_copy():
    w = weight_bytes([f("model.safetensors", 4.0), f("original/consolidated.safetensors", 4.0)])
    assert w.bytes == int(4.0 * GIB)


def test_safetensors_preferred_over_bin_duplicates():
    w = weight_bytes([f("model.safetensors", 4.0), f("pytorch_model.bin", 4.0)])
    assert w.bytes == int(4.0 * GIB)


def test_missing_size_is_unknown_never_fits():
    w = weight_bytes([{"rfilename": "model.safetensors"}])
    assert w.bytes is None
    assert classify("x/y", w, {}).label == "unknown"


def test_no_weight_files_is_unknown():
    assert classify("x/y", weight_bytes([f("README.md", 0.001)]), {}).label == "unknown"


def test_budget_boundaries_apply_overhead():
    # 5.0 GiB x 1.2 = 6.0 <= 6.1 fits; 5.1 x 1.2 = 6.12 does not
    assert classify("a", Weights(int(5.0 * GIB), ""), {}).label == "fits"
    assert classify("a", Weights(int(5.1 * GIB), ""), {}).label == "next"
    assert classify("a", Weights(int(20.0 * GIB), ""), {}).label == "next"
    assert classify("a", Weights(int(20.1 * GIB), ""), {}).label == "too-big"


def test_ran_here_needs_a_complete_record(tmp_path):
    p = tmp_path / "ran_here.csv"
    p.write_text(
        "model_id,date,command,peak_vram_gb\n"
        "good/model,2026-11-27,python run.py,5.2\n"
        "half/model,2026-11-27,,\n",
        encoding="utf-8",
    )
    ledger = load_ran_here(p)
    assert set(ledger) == {"good/model"}
    big = Weights(int(50 * GIB), "")
    assert classify("good/model", big, ledger).label == "ran-here"
    assert classify("half/model", big, ledger).label == "too-big"


# Found in the first live run (2026-11-27): helper files were labelled "fits".
P26B = 26_000_000_000


def test_gguf_lora_and_draft_files_are_not_the_model():
    w = weight_bytes(
        [f("m-LoRA.gguf", 1.5), f("dspark-m-Q8_0.gguf", 3.3), f("m-Q4_K_M.gguf", 15.0)], P26B
    )
    assert "Q4_K_M" in w.basis and w.bytes == int(15.0 * GIB)


def test_gguf_file_below_parameter_floor_is_rejected():
    # 26B params x 1.5 bits = 4.5 GiB minimum; a 3 GiB "quant" cannot be the whole model
    w = weight_bytes([f("m-Q2.gguf", 3.0)], P26B)
    assert w.bytes is None and classify("x", w, {}).label == "unknown"


def test_gguf_without_parameter_count_is_unknown():
    assert weight_bytes([f("m-Q4.gguf", 3.0)]).bytes is None


def test_safetensors_below_parameter_floor_is_unknown():
    assert weight_bytes([f("model.safetensors", 1.0)], P26B).bytes is None


def test_adapter_repos_are_not_runnable_alone():
    assert "adapter" in weight_bytes([f("model.safetensors", 0.2)], None, "x/Char-Swap-LoRA").basis
    assert weight_bytes([f("model.safetensors", 0.7)], None, "x/Qwen-27B-pi-adapted").bytes is None
    assert weight_bytes([f("adapter_model.safetensors", 0.7)], None, "x/plain").bytes is None
    # a normal repo whose name merely contains other words still sizes normally
    assert weight_bytes([f("model.safetensors", 0.7)], None, "x/chronos-2").bytes is not None


def test_pipeline_components_are_not_runnable_alone():
    assert weight_bytes([f("vae.safetensors", 2.0)], None, "ostris/ostris_h3_image_vae").bytes is None
    assert weight_bytes([f("m.safetensors", 2.0)], None, "x/flux-text-encoder").bytes is None
    assert weight_bytes([f("m.safetensors", 2.0)], None, "x/vaecation-model").bytes is not None
