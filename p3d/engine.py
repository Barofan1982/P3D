from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

import numpy as np
from PIL import Image, ImageFilter

from p3d.onnx_depth import estimate_depth_onnx


ViewMode = Literal["parallel", "cross"]
QualityMode = Literal["soft", "normal", "strong"]


@dataclass(frozen=True)
class P3DSettings:
    view_mode: ViewMode = "parallel"
    quality_mode: QualityMode = "normal"
    max_side: int = 1800
    depth_blur: int = 15
    depth_layers: int = 9
    shape_protect: bool = True
    eye_distance_cm: float = 6.5
    view_distance_cm: float = 45.0
    display_width_cm: float = 14.0
    scene_depth_cm: float = 60.0
    screen_plane: float = 0.35
    max_parallax_cm: float = 0.45


@dataclass(frozen=True)
class P3DResult:
    original_path: Path
    depth_path: Path
    sbs_path: Path
    left_path: Path
    right_path: Path
    width: int
    height: int


def create_parallel_3d(
    input_path: str | Path,
    output_dir: str | Path,
    settings: P3DSettings | None = None,
) -> P3DResult:
    settings = settings or P3DSettings()
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    image = Image.open(input_path).convert("RGB")
    image = _resize_for_processing(image, settings.max_side)

    rgb = np.asarray(image, dtype=np.uint8)
    depth = estimate_depth(image, settings)
    left, right = render_stereo_pair(rgb, depth, settings)

    if settings.view_mode == "parallel":
        sbs = np.concatenate([left, right], axis=1)
    else:
        sbs = np.concatenate([right, left], axis=1)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stem = f"p3d_{stamp}"
    depth_path = output_dir / f"{stem}_depth.png"
    left_path = output_dir / f"{stem}_left.png"
    right_path = output_dir / f"{stem}_right.png"
    sbs_path = output_dir / f"{stem}_sbs.png"

    Image.fromarray((depth * 255).astype(np.uint8), mode="L").save(depth_path)
    Image.fromarray(left, mode="RGB").save(left_path)
    Image.fromarray(right, mode="RGB").save(right_path)
    Image.fromarray(sbs, mode="RGB").save(sbs_path)

    return P3DResult(
        original_path=input_path,
        depth_path=depth_path,
        sbs_path=sbs_path,
        left_path=left_path,
        right_path=right_path,
        width=image.width,
        height=image.height,
    )


def estimate_depth(image: Image.Image, settings: P3DSettings) -> np.ndarray:
    depth = estimate_depth_onnx(image)
    if depth is not None:
        depth = _smooth_depth(depth, max(1, settings.depth_blur // 2))
        return np.clip(depth, 0.0, 1.0)

    depth = estimate_depth_fallback(image, settings)
    if settings.shape_protect:
        depth = _protect_shape_depth(depth, settings.depth_layers, settings.depth_blur)
    return np.clip(depth, 0.0, 1.0)


def estimate_depth_fallback(image: Image.Image, settings: P3DSettings) -> np.ndarray:
    """Small built-in fallback depth estimator.

    This is not AI depth. It exists so the portable shell can run before an ONNX
    model is bundled. The production path should replace this with ONNX depth.
    """

    rgb = np.asarray(image, dtype=np.float32) / 255.0
    h, w, _ = rgb.shape
    lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    maxc = rgb.max(axis=2)
    minc = rgb.min(axis=2)
    sat = np.divide(maxc - minc, np.maximum(maxc, 1e-6))

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = (w - 1) / 2.0
    cy = (h - 1) / 2.0
    radius = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    center_near = 1.0 - np.clip(radius / max(cx, cy, 1.0), 0.0, 1.0)
    vertical_near = yy / max(h - 1, 1)

    depth = center_near * 0.42 + vertical_near * 0.24 + lum * 0.16 + sat * 0.18
    depth -= float(depth.min())
    depth /= float(depth.max() + 1e-6)

    blur_radius = max(1, int(settings.depth_blur))
    depth_img = Image.fromarray((depth * 255).astype(np.uint8), mode="L")
    depth_img = depth_img.filter(ImageFilter.GaussianBlur(radius=blur_radius / 2.0))
    depth = np.asarray(depth_img, dtype=np.float32) / 255.0

    return np.clip(depth, 0.0, 1.0)


def render_stereo_pair(
    rgb: np.ndarray,
    depth: np.ndarray,
    settings: P3DSettings,
) -> tuple[np.ndarray, np.ndarray]:
    params = _stereo_params(rgb.shape[1], settings)
    left = _render_eye(rgb, depth, params, eye_sign=1)
    right = _render_eye(rgb, depth, params, eye_sign=-1)
    return left, right


def _render_eye(
    rgb: np.ndarray,
    depth: np.ndarray,
    params: dict[str, float],
    eye_sign: int,
) -> np.ndarray:
    h, w, _ = rgb.shape
    x_grid = np.broadcast_to(np.arange(w, dtype=np.float32), (h, w))
    disparity = _disparity_map(depth, params)
    source_x = np.clip(x_grid - eye_sign * disparity * 0.5, 0, w - 1)
    x0 = np.floor(source_x).astype(np.int32)
    x1 = np.clip(x0 + 1, 0, w - 1)
    t = (source_x - x0)[..., None]

    y = np.arange(h)[:, None]
    left = rgb[y, x0].astype(np.float32)
    right = rgb[y, x1].astype(np.float32)
    sampled = left * (1.0 - t) + right * t
    return np.clip(sampled, 0, 255).astype(np.uint8)


def _splat(
    src: np.ndarray,
    dst: np.ndarray,
    zbuf: np.ndarray,
    tx: int,
    ty: int,
    sx: int,
    depth: float,
    weight: float,
) -> None:
    if weight <= 0.0 or tx < 0 or ty < 0 or ty >= dst.shape[0] or tx >= dst.shape[1]:
        return

    z = depth + weight * 0.001
    if z < zbuf[ty, tx]:
        return

    zbuf[ty, tx] = z
    dst[ty, tx] = src[ty, sx]


def _fill_holes(image: np.ndarray, valid: np.ndarray) -> None:
    h, w, _ = image.shape
    mask = ~valid.copy()

    for y in range(h):
        last = None
        for x in range(w):
            if not mask[y, x]:
                last = image[y, x].copy()
            elif last is not None:
                image[y, x] = last
                mask[y, x] = False

        last = None
        for x in range(w - 1, -1, -1):
            if not mask[y, x]:
                last = image[y, x].copy()
            elif last is not None:
                image[y, x] = last
                mask[y, x] = False

    for x in range(w):
        last = None
        for y in range(h):
            if not mask[y, x]:
                last = image[y, x].copy()
            elif last is not None:
                image[y, x] = last
                mask[y, x] = False


def _stereo_params(width: int, settings: P3DSettings) -> dict[str, float]:
    px_per_cm = width / settings.display_width_cm
    focal_px = settings.view_distance_cm * px_per_cm
    front_cm = settings.scene_depth_cm * settings.screen_plane
    back_cm = settings.scene_depth_cm * (1.0 - settings.screen_plane)
    near_z = max(6.0, settings.view_distance_cm - front_cm)
    far_z = max(near_z + 1.0, settings.view_distance_cm + back_cm)
    max_parallax_px = settings.max_parallax_cm * px_per_cm

    return {
        "eye_distance_cm": settings.eye_distance_cm,
        "focal_px": focal_px,
        "near_z": near_z,
        "far_z": far_z,
        "zero_z": settings.view_distance_cm,
        "max_parallax_px": max_parallax_px,
    }


def _disparity_for_depth(depth: float, params: dict[str, float]) -> float:
    z = params["far_z"] - depth * (params["far_z"] - params["near_z"])
    raw = params["focal_px"] * params["eye_distance_cm"] * (
        (1.0 / z) - (1.0 / params["zero_z"])
    )
    return float(np.clip(raw, -params["max_parallax_px"], params["max_parallax_px"]))


def _disparity_map(depth: np.ndarray, params: dict[str, float]) -> np.ndarray:
    z = params["far_z"] - depth * (params["far_z"] - params["near_z"])
    raw = params["focal_px"] * params["eye_distance_cm"] * (
        (1.0 / np.maximum(z, 1e-6)) - (1.0 / params["zero_z"])
    )
    return np.clip(raw, -params["max_parallax_px"], params["max_parallax_px"]).astype(np.float32)


def _protect_shape_depth(depth: np.ndarray, layers: int, blur_radius: int) -> np.ndarray:
    depth_img = Image.fromarray((depth * 255).astype(np.uint8), mode="L")
    depth_img = depth_img.filter(ImageFilter.GaussianBlur(radius=max(4.0, blur_radius)))
    flat = np.asarray(depth_img, dtype=np.float32) / 255.0

    denom = max(1, int(layers) - 1)
    layered = np.round(flat * denom) / denom
    return layered * 0.82 + depth * 0.18


def _smooth_depth(depth: np.ndarray, blur_radius: int) -> np.ndarray:
    depth_img = Image.fromarray((depth * 255).astype(np.uint8), mode="L")
    depth_img = depth_img.filter(ImageFilter.GaussianBlur(radius=max(1.0, blur_radius / 2.0)))
    return np.asarray(depth_img, dtype=np.float32) / 255.0


def _resize_for_processing(image: Image.Image, max_side: int) -> Image.Image:
    if max(image.size) <= max_side:
        return image

    scale = max_side / max(image.size)
    size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
    return image.resize(size, Image.Resampling.LANCZOS)


def settings_for_preset(preset: QualityMode) -> P3DSettings:
    if preset == "soft":
        return P3DSettings(
            quality_mode="soft",
            depth_blur=17,
            depth_layers=7,
            max_parallax_cm=0.16,
            scene_depth_cm=45.0,
        )
    if preset == "strong":
        return P3DSettings(
            quality_mode="strong",
            depth_blur=11,
            depth_layers=11,
            max_parallax_cm=0.42,
            scene_depth_cm=70.0,
        )
    return P3DSettings(max_parallax_cm=0.28)
