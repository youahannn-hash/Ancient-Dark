from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from .config import WorldConfig
from .noise import NoiseBank, make_coordinates, smoothstep


def _norm_signed(values: np.ndarray, low: float = 0.01, high: float = 0.99) -> np.ndarray:
    lo, hi = np.quantile(values, [low, high])
    centered = (values - 0.5 * (lo + hi)) / max(0.5 * (hi - lo), 1e-6)
    return np.clip(centered, -1.0, 1.0).astype(np.float32)


def _norm01(values: np.ndarray, low: float = 0.01, high: float = 0.99) -> np.ndarray:
    lo, hi = np.quantile(values, [low, high])
    return np.clip((values - lo) / max(hi - lo, 1e-6), 0.0, 1.0).astype(np.float32)


def _polyline_spine(x_points: np.ndarray, y_points: np.ndarray, samples: int = 900) -> np.ndarray:
    spline = CubicSpline(x_points, y_points, bc_type="natural")
    x_dense = np.linspace(float(x_points[0]), float(x_points[-1]), samples)
    return np.column_stack([x_dense, spline(x_dense)]).astype(np.float32)


def _mountain_spines(seed: int) -> list[dict]:
    rng = np.random.default_rng([int(seed) & 0xFFFFFFFF, 0x5EED])

    x1 = np.linspace(-0.14, 1.14, 8)
    phase1 = rng.uniform(0.0, 2.0 * np.pi)
    y1 = 0.22 + 0.235 * np.clip(x1, 0.0, 1.0) + 0.075 * np.sin(2.0 * np.pi * 0.82 * x1 + phase1)
    y1 = np.clip(y1 + rng.normal(0.0, 0.016, x1.size), 0.08, 0.82)

    x2 = np.linspace(0.45, 1.18, 6)
    phase2 = rng.uniform(0.0, 2.0 * np.pi)
    y2 = 0.30 - 0.23 * (x2 - 0.45) + 0.056 * np.sin(2.0 * np.pi * 1.10 * (x2 - 0.45) + phase2)
    y2 = np.clip(y2 + rng.normal(0.0, 0.014, x2.size), 0.05, 0.80)

    x3 = np.linspace(-0.12, 0.36, 5)
    phase3 = rng.uniform(0.0, 2.0 * np.pi)
    y3 = 0.76 + 0.11 * x3 + 0.041 * np.sin(2.0 * np.pi * 1.25 * x3 + phase3)
    y3 = np.clip(y3 + rng.normal(0.0, 0.014, x3.size), 0.12, 0.95)

    return [
        {"name": "primary", "points": _polyline_spine(x1, y1, 1100), "width": 0.065, "amplitude": 1.0},
        {"name": "north_east", "points": _polyline_spine(x2, y2, 800), "width": 0.052, "amplitude": 0.78},
        {"name": "south_west", "points": _polyline_spine(x3, y3, 500), "width": 0.041, "amplitude": 0.50},
    ]


def generate_terrain(config: WorldConfig, bank: NoiseBank) -> dict[str, np.ndarray]:
    config.validate()
    x, y = make_coordinates(config.size)
    size = config.size

    # Domain-warped coordinates avoid straight, artificial-looking belts.
    wx = x + 0.035 * bank.fbm("terrain:warp_x", x, y, 1.7, 4)
    wy = y + 0.035 * bank.fbm("terrain:warp_y", x, y, 1.7, 4)
    grid_points = np.column_stack([wx.ravel(), wy.ravel()])

    width_mod = 0.70 + 0.62 * _norm01(bank.fbm("terrain:width_mod", x, y, 1.25, 3))
    province = 0.58 + 0.42 * _norm01(bank.fbm("terrain:mountain_province", x, y, 1.05, 3))
    range_mod = 0.70 + 0.30 * _norm01(bank.fbm("terrain:range_mod", x, y, 1.45, 3))
    pass_mod = 0.72 + 0.28 * _norm01(bank.fbm("terrain:passes", x, y, 3.10, 3))
    primary_belt = np.zeros_like(x, dtype=np.float32)
    combined_belt = np.zeros_like(x, dtype=np.float32)
    for spine in _mountain_spines(config.seed):
        tree = cKDTree(spine["points"])
        distance = tree.query(grid_points, k=1)[0].reshape(x.shape).astype(np.float32)
        width = np.float32(spine["width"]) * width_mod
        belt = np.exp(-np.square(distance / width)).astype(np.float32)
        if spine["name"] == "primary":
            primary_belt = belt
        combined_belt = np.maximum(combined_belt, belt * spine["amplitude"])

    mountain_mask = smoothstep(0.08, 0.84, combined_belt) * (0.72 + 0.28 * province)
    mountain_mask = np.clip(mountain_mask, 0.0, 1.0).astype(np.float32)

    ridge_wx = x + 0.045 * bank.fbm("terrain:ridge_warp_x", x, y, 2.10, 4)
    ridge_wy = y + 0.045 * bank.fbm("terrain:ridge_warp_y", x, y, 2.10, 4)
    ridge_coarse = bank.ridged("terrain:ridge_coarse", ridge_wx, ridge_wy, 3.30, 5, 0.52)
    ridge_fine = bank.ridged("terrain:ridge_fine", ridge_wx, ridge_wy, 7.70, 4, 0.48)
    ridge_detail = np.clip(
        0.64 * _norm01(ridge_coarse, 0.005, 0.995) + 0.36 * _norm01(ridge_fine, 0.005, 0.995),
        0.0, 1.0,
    )

    macro = _norm_signed(bank.warped_fbm("terrain:macro", x, y, 1.05, 4, 0.045, 1.3), 0.01, 0.99)
    basin = _norm01(bank.warped_fbm("terrain:basin", x, y, 1.35, 4, 0.05, 1.2), 0.01, 0.99)
    hilliness = _norm01(bank.fbm("terrain:hilliness", x, y, 1.65, 3), 0.01, 0.99)
    hills = _norm_signed(
        bank.warped_fbm("terrain:hills", x, y, 4.2 * config.hill_frequency, 5, 0.03, 1.7),
        0.01, 0.99,
    )
    detail = _norm_signed(bank.fbm("terrain:detail", x, y, 15.0 * config.hill_frequency, 3, 0.48), 0.01, 0.99)

    # Broad plains sit around 0.28-0.40; the long belts create one connected system.
    lowland_bias = basin * (1.0 - mountain_mask * 0.75)
    base = 0.275 + 0.085 * macro + 0.045 * (lowland_bias - 0.5)
    hill_term = hills * (0.050 + 0.035 * hilliness) * smoothstep(0.75, 0.15, mountain_mask)
    detail_term = detail * 0.007
    mountain_term = combined_belt * (
        0.22 + 0.56 * (ridge_detail ** 1.06)
    ) * province * range_mod * pass_mod * config.mountain_strength
    raw = base + hill_term + detail_term + mountain_term

    lo, hi = np.quantile(raw, [0.01, 0.995])
    height = np.clip((raw - lo) / (hi - lo + 1e-9), 0.0, 1.0).astype(np.float32)

    # Gentle lowlands should still carry real variation; this also gives river valleys something to cut into.
    smooth_height = gaussian_filter(height, sigma=max(4.0, size * 0.012)).astype(np.float32)
    local_relief = (height - gaussian_filter(height, sigma=max(3.0, size * 0.014))).astype(np.float32)
    gradient_y, gradient_x = np.gradient(height)
    slope = np.hypot(gradient_x, gradient_y).astype(np.float32)
    slope_blocks = slope * config.height_scale_blocks / config.region_width_blocks
    height_blocks = config.min_height_blocks + height * config.height_scale_blocks

    return {
        "height": height,
        "height_blocks": height_blocks.astype(np.float32),
        "height_smooth": smooth_height,
        "local_relief": local_relief,
        "slope": slope,
        "slope_blocks": slope_blocks.astype(np.float32),
        "mountain_mask": mountain_mask,
        "primary_belt": primary_belt,
        "combined_belt": combined_belt,
        "ridge_detail": ridge_detail,
        "ridge_coarse": ridge_coarse,
        "province": province.astype(np.float32),
        "lowland_bias": lowland_bias.astype(np.float32),
        "hilliness": hilliness.astype(np.float32),
    }
