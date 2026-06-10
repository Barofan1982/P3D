from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from p3d.paths import bundled_model_dir, model_dir


MODEL_CANDIDATES = (
    "depth_vits_int8.onnx",
    "depth_vits_fp32.onnx",
)


def find_depth_model() -> Path | None:
    for base in (model_dir(), bundled_model_dir()):
        for name in MODEL_CANDIDATES:
            path = base / name
            if path.exists():
                return path
    return None


def estimate_depth_onnx(image: Image.Image, input_size: int = 392) -> np.ndarray | None:
    model_path = find_depth_model()
    if model_path is None:
        return None

    try:
        import onnxruntime as ort
    except Exception:
        return None

    session = _session(str(model_path), ort)
    input_name = session.get_inputs()[0].name

    original_size = image.size
    tensor = _preprocess(image, input_size)
    output = session.run(None, {input_name: tensor})[0]
    depth = np.squeeze(output).astype(np.float32)
    depth = _normalize_depth(depth)

    depth_img = Image.fromarray((depth * 255).astype(np.uint8), mode="L")
    depth_img = depth_img.resize(original_size, Image.Resampling.BICUBIC)
    return np.asarray(depth_img, dtype=np.float32) / 255.0


@lru_cache(maxsize=2)
def _session(model_path: str, ort_module):
    providers = ["CPUExecutionProvider"]
    options = ort_module.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.graph_optimization_level = ort_module.GraphOptimizationLevel.ORT_ENABLE_ALL
    return ort_module.InferenceSession(model_path, sess_options=options, providers=providers)


def _preprocess(image: Image.Image, input_size: int) -> np.ndarray:
    resized = image.convert("RGB").resize((input_size, input_size), Image.Resampling.BICUBIC)
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    arr = (arr - mean) / std
    arr = np.transpose(arr, (2, 0, 1))[None, :, :, :]
    return np.ascontiguousarray(arr, dtype=np.float32)


def _normalize_depth(depth: np.ndarray) -> np.ndarray:
    depth = depth - float(depth.min())
    denom = float(depth.max())
    if denom <= 1e-6:
        return np.zeros_like(depth, dtype=np.float32)
    return np.clip(depth / denom, 0.0, 1.0)
