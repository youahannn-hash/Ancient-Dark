from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter

from .config import WorldConfig
from .noise import NoiseBank, make_coordinates, normalize01, normalize_signed


def _shift_from_west(values: np.ndarray, cells: int) -> np.ndarray:
    if cells <= 0:
        return values.copy()
    padded = np.pad(values, ((0, 0), (cells, 0)), mode="edge")
    return padded[:, : values.shape[1]]


def _base_humidity(terrain: dict, config: WorldConfig, bank: NoiseBank,
                   x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    height = terrain["height"]
    size = config.size
    smoothed_height = gaussian_filter(height, sigma=max(2.0, size * 0.018)).astype(np.float32)
    lags = sorted({max(1, int(round(size * lag))) for lag in (0.030, 0.055, 0.085, 0.125, 0.170)})
    upwind = np.stack([_shift_from_west(smoothed_height, lag) for lag in lags], axis=0)
    upwind_mean = upwind.mean(axis=0)
    upwind_max = upwind.max(axis=0)

    windward = np.clip((smoothed_height - upwind_mean) / 0.105, 0.0, 1.0).astype(np.float32)
    shadow = np.clip((upwind_max - smoothed_height) / 0.155, 0.0, 1.0).astype(np.float32)

    moisture_noise = normalize_signed(
        bank.warped_fbm("climate:humidity_low", x, y, 1.05, 4, 0.055, 1.2), 0.01, 0.99
    )
    local_detail = bank.fbm("climate:humidity_detail", x, y, 5.0, 4, 0.5)
    humidity_base = (
        0.56
        + 0.17 * moisture_noise
        - 0.055 * (x - 0.5)
        + 0.20 * windward
        - 0.25 * shadow
        + 0.035 * local_detail
        + config.humidity_bias
    )
    humidity_base = np.clip(humidity_base, 0.02, 0.98).astype(np.float32)
    return humidity_base, windward, shadow


def generate_base_climate(terrain: dict, config: WorldConfig, bank: NoiseBank) -> dict[str, np.ndarray]:
    x, y = make_coordinates(config.size)
    height = terrain["height"]
    size = config.size

    temperature_noise = normalize_signed(
        bank.warped_fbm("climate:temperature_noise", x, y, 1.0, 4, 0.055, 1.15), 0.01, 0.99
    )
    # North (top of the map) is cold; altitude cools all latitudes.
    temperature = (
        0.42
        + 0.38 * y
        - 0.32 * height
        + 0.055 * temperature_noise
        + config.temperature_bias
    )
    temperature = np.clip(temperature, 0.0, 1.0).astype(np.float32)

    humidity_base, windward, shadow = _base_humidity(terrain, config, bank, x, y)
    aridity = np.clip((1.0 - humidity_base) * (0.72 + 0.55 * temperature), 0.0, 1.0).astype(np.float32)

    return {
        "temperature": temperature,
        "temperature_c": (-8.0 + 30.0 * temperature).astype(np.float32),
        "humidity_base": humidity_base,
        "humidity": humidity_base.copy(),
        "aridity": aridity,
        "windward": windward,
        "rain_shadow": shadow,
        "temperature_noise": temperature_noise,
    }


def refine_climate_with_water(climate: dict, hydrology: dict, config: WorldConfig,
                              bank: NoiseBank) -> dict[str, np.ndarray]:
    x, y = make_coordinates(config.size)
    scale = max(4.0, config.size * 0.050)
    water_proximity = np.exp(-hydrology["distance_to_water"] / scale).astype(np.float32)
    evap_noise = bank.fbm01("climate:water_evap_detail", x, y, 3.2, 3)
    humidity = (
        climate["humidity_base"]
        + 0.24 * water_proximity
        + 0.04 * (evap_noise - 0.5)
        + config.humidity_bias * 0.5
    )
    humidity = np.clip(humidity, 0.0, 1.0).astype(np.float32)
    aridity = np.clip(
        (1.0 - humidity) * (0.72 + 0.55 * climate["temperature"]),
        0.0,
        1.0,
    ).astype(np.float32)

    result = dict(climate)
    result["humidity"] = humidity
    result["aridity"] = aridity
    result["water_proximity"] = water_proximity
    return result

