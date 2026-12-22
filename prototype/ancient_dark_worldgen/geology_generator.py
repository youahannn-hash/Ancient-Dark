from __future__ import annotations

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt

from .biome_generator import BIOME_INDEX, _select_top_n
from .config import WorldConfig
from .material_library import ROCK_IDS
from .noise import NoiseBank, make_coordinates, normalize01


def _rock_index() -> dict[str, int]:
    return {rock_id: index for index, rock_id in enumerate(ROCK_IDS)}


def generate_geology(terrain: dict, climate: dict, hydrology: dict, biomes: dict,
                     config: WorldConfig, bank: NoiseBank) -> dict:
    x, y = make_coordinates(config.size)
    land = ~hydrology["water_mask"].astype(bool)
    height_norm = normalize01(terrain["height"], 0.01, 0.99)
    slope_norm = normalize01(terrain["slope"], 0.01, 0.99)
    humidity = climate["humidity"]
    aridity = climate["aridity"]
    rock_index = _rock_index()
    rock = np.full(land.shape, -1, dtype=np.int16)

    # Corrupted rock follows the corrupted biome and a narrow altered halo.
    corrupted_rock = binary_dilation(
        biomes["corrupted_mask"].astype(bool), iterations=2
    ) & land
    rock[corrupted_rock] = rock_index["corrupted_stone"]

    standard = land & ~corrupted_rock
    standard_count = int(standard.sum())
    remaining = standard.copy()

    volcanic = normalize01(bank.warped_fbm("geology:volcanic", x, y, 1.15, 4, 0.065, 1.20))
    craton = normalize01(bank.warped_fbm("geology:craton", x, y, 1.25, 4, 0.055, 1.15))
    granite_field = normalize01(bank.fbm("geology:granite", x, y, 1.35, 4, 0.5))
    slate_field = normalize01(bank.fbm("geology:slate", x, y, 1.55, 4, 0.5))
    limestone_field = normalize01(bank.warped_fbm("geology:limestone", x, y, 1.30, 4, 0.050, 1.20))
    sandstone_field = normalize01(bank.fbm("geology:sandstone", x, y, 1.30, 4, 0.5))
    detail = normalize01(bank.fbm("geology:detail", x, y, 4.2, 3, 0.5))

    scores = {
        "basalt": (
            0.72 * volcanic
            + 0.16 * (1.0 - np.abs(height_norm - 0.42))
            + 0.08 * slope_norm
            + 0.04 * detail
        ),
        "ancient_stone": (
            0.52 * craton
            + 0.22 * terrain["mountain_mask"]
            + 0.18 * biomes["ancient_mask"].astype(np.float32)
            + 0.08 * slope_norm
        ),
        "granite": (
            0.42 * granite_field
            + 0.40 * terrain["mountain_mask"]
            + 0.13 * slope_norm
            + 0.05 * detail
        ),
        "slate": (
            0.34 * slate_field
            + 0.30 * slope_norm
            + 0.20 * height_norm
            + 0.12 * detail
            + 0.04 * (1.0 - humidity)
        ),
        "limestone": (
            0.44 * limestone_field
            + 0.22 * humidity
            + 0.14 * climate["water_proximity"]
            + 0.14 * (1.0 - height_norm)
            + 0.06 * (1.0 - slope_norm)
        ),
        "sandstone": (
            0.52 * sandstone_field
            + 0.34 * aridity
            + 0.10 * (1.0 - height_norm)
            + 0.04 * detail
        ),
    }

    allocation = [
        ("basalt", 0.050),
        ("ancient_stone", 0.080),
        ("granite", 0.250),
        ("slate", 0.220),
        ("limestone", 0.220),
        ("sandstone", 0.180),
    ]
    for rock_id, fraction in allocation:
        count = int(round(standard_count * fraction))
        chosen = _select_top_n(scores[rock_id], remaining, count)
        rock[chosen] = rock_index[rock_id]
        remaining &= ~chosen

    if np.any(remaining):
        # Integer rounding can leave a few cells; the lowest sandstone score is the natural default.
        rock[remaining] = rock_index["sandstone"]

    # Lakes and other water cells inherit the nearest land bedrock, keeping the subsurface coherent.
    if np.any(~land):
        _, nearest = distance_transform_edt(~land, return_indices=True)
        water_rock = rock[nearest[0], nearest[1]]
        rock[~land] = water_rock[~land]

    rock_land = rock[land]
    counts = np.bincount(rock_land.astype(np.int64), minlength=len(ROCK_IDS))
    stats = {
        rock_id: {
            "cells": int(counts[index]),
            "land_fraction": float(counts[index] / max(1, int(land.sum()))),
        }
        for index, rock_id in enumerate(ROCK_IDS)
    }
    return {
        "rock_id": rock,
        "stats": stats,
        "corrupted_stone_mask": corrupted_rock,
        "rock_ids": ROCK_IDS,
    }

