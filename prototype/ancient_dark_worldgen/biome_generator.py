from __future__ import annotations

import numpy as np
from scipy.ndimage import binary_dilation

from .config import WorldConfig
from .noise import NoiseBank, make_coordinates, normalize01


BIOME_DEFS = [
    {
        "id": "old_deciduous_forest", "name_en": "Old Deciduous Forest", "name_ru": "Старый лиственный лес",
        "color": "#55733b",
        "description": "Temperate broadleaf forest with mature trees, ferns, mosses and small glades.",
    },
    {
        "id": "coniferous_forest", "name_en": "Coniferous Forest", "name_ru": "Хвойный лес",
        "color": "#304c43",
        "description": "Cool needle-leaf forest on podzolic soils with moss, boulders and variable density.",
    },
    {
        "id": "meadows", "name_en": "Meadows", "name_ru": "Луга",
        "color": "#8d9d54",
        "description": "Fertile open grasslands with flowers, grasses, rare trees and gentle hills.",
    },
    {
        "id": "steppe", "name_en": "Steppe", "name_ru": "Степь",
        "color": "#b09a5e",
        "description": "Dry open country with dark fertile soils, tall grasses and sparse shrubs.",
    },
    {
        "id": "rocky_highland", "name_en": "Rocky Highland", "name_ru": "Каменистое нагорье",
        "color": "#8e8578",
        "description": "High rocky slopes and crests with thin soils, cliffs and sparse vegetation.",
    },
    {
        "id": "mountain_valley", "name_en": "Mountain Valley", "name_ru": "Горная долина",
        "color": "#657e66",
        "description": "Sheltered high valleys with conifers, meadows, streams and small ponds.",
    },
    {
        "id": "peat_bog", "name_en": "Peat Bog", "name_ru": "Торфяное болото",
        "color": "#61573a",
        "description": "Wet low peatland with mosses, bog plants, pools and scattered stunted trees.",
    },
    {
        "id": "swamp_forest", "name_en": "Swamp Forest", "name_ru": "Заболоченный лес",
        "color": "#3d5849",
        "description": "Waterlogged lowland forest with alder, willow, shallow channels and moss.",
    },
    {
        "id": "ancient_forest", "name_en": "Ancient Forest", "name_ru": "Древний лес",
        "color": "#334c32",
        "description": "Rare old-growth relict forest with giant trees, unusual density and ancient humus.",
    },
    {
        "id": "corrupted_lands", "name_en": "Corrupted Lands", "name_ru": "Искажённые земли",
        "color": "#70567a",
        "description": "Rare lands changed by an old catastrophe: altered soils, mineral growths and deformed plants.",
    },
]

BIOME_IDS = [biome["id"] for biome in BIOME_DEFS]
BIOME_INDEX = {biome_id: index for index, biome_id in enumerate(BIOME_IDS)}
BIOME_BY_ID = {biome["id"]: biome for biome in BIOME_DEFS}

LAND_FORM_DEFS = [
    {"id": "water", "name_en": "Water", "color": "#2a5360"},
    {"id": "plain", "name_en": "Lowland plain", "color": "#788a58"},
    {"id": "hills", "name_en": "Rolling hills", "color": "#8f8a61"},
    {"id": "mountain_valley", "name_en": "Mountain valley", "color": "#6d8168"},
    {"id": "rocky_highland", "name_en": "Rocky highland", "color": "#9a9184"},
    {"id": "wetland_basin", "name_en": "Wetland basin", "color": "#56634c"},
]
LAND_FORM_IDS = [item["id"] for item in LAND_FORM_DEFS]
LAND_FORM_INDEX = {item["id"]: index for index, item in enumerate(LAND_FORM_DEFS)}


def _select_top_n(values: np.ndarray, eligible: np.ndarray, count: int) -> np.ndarray:
    selected = np.zeros(values.shape, dtype=bool)
    count = max(0, int(count))
    if count == 0:
        return selected
    indices = np.flatnonzero(eligible.ravel())
    if indices.size == 0:
        return selected
    if count >= indices.size:
        chosen = indices
    else:
        candidate_values = values.ravel()[indices]
        chosen = indices[np.argpartition(candidate_values, -count)[-count:]]
    selected.ravel()[chosen] = True
    return selected


def _general_biome_map(temperature: np.ndarray, humidity: np.ndarray) -> np.ndarray:
    biome = np.full(temperature.shape, BIOME_INDEX["meadows"], dtype=np.int16)
    dry = humidity < 0.52
    forest = humidity >= 0.60
    cold = temperature < 0.46
    biome[dry] = BIOME_INDEX["steppe"]
    biome[~dry & forest & cold] = BIOME_INDEX["coniferous_forest"]
    biome[~dry & forest & ~cold] = BIOME_INDEX["old_deciduous_forest"]
    return biome


def generate_biomes(terrain: dict, climate: dict, hydrology: dict, config: WorldConfig,
                    bank: NoiseBank) -> dict:
    x, y = make_coordinates(config.size)
    height = terrain["height"]
    slope = terrain["slope"]
    local_relief = terrain["local_relief"]
    water_mask = hydrology["water_mask"].astype(bool)
    land = ~water_mask
    land_count = int(land.sum())
    slope_norm = normalize01(slope, 0.01, 0.99)
    height_norm = normalize01(height, 0.01, 0.99)
    temperature = climate["temperature"]
    humidity = climate["humidity"]
    aridity = climate["aridity"]
    water_proximity = climate["water_proximity"]

    highland_zone = land & (terrain["mountain_mask"] > 0.35)
    highland_count = int(highland_zone.sum())

    forest_score = 1.05 * humidity + 0.45 * temperature - 0.35 * aridity - 0.25 * slope_norm
    forest_suitability = normalize01(forest_score, 0.01, 0.99)

    # Rare corrupted lands: irregular low-frequency anomaly patches, always outside ordinary highlands.
    blight = normalize01(
        bank.warped_fbm("biomes:blight", x, y, 1.15 * config.biome_frequency, 4, 0.075, 1.15)
    )
    blight_detail = normalize01(bank.fbm("biomes:blight_detail", x, y, 3.4 * config.biome_frequency, 3))
    corruption_score = 0.78 * blight + 0.14 * blight_detail + 0.08 * (1.0 - slope_norm)
    corrupted_eligible = (
        land
        & ~highland_zone
        & (height_norm < 0.86)
        & (slope_norm < 0.88)
    )
    corrupted_count = int(land_count * config.corrupted_land_fraction)
    corrupted_mask = _select_top_n(corruption_score, corrupted_eligible, corrupted_count)

    # Ancient forest relict: old-growth preference in humid, reasonably gentle terrain.
    ancient_noise = normalize01(
        bank.warped_fbm("biomes:ancient_relict", x, y, 1.45 * config.biome_frequency, 4, 0.065, 1.12)
    )
    ancient_score = 0.62 * ancient_noise + 0.38 * forest_suitability
    ancient_eligible = (
        land
        & ~highland_zone
        & ~corrupted_mask
        & (humidity >= np.quantile(humidity[land], 0.45))
        & (temperature >= np.quantile(temperature[land], 0.18))
        & (height_norm <= 0.80)
        & (slope_norm <= 0.72)
    )
    ancient_count = int(land_count * config.ancient_forest_fraction)
    ancient_mask = _select_top_n(ancient_score, ancient_eligible, ancient_count)

    # Wetlands are chosen among low, humid, not-too-steep land near water.
    lowland_cut = np.quantile(height[land], 0.36)
    slope_cut = np.quantile(slope[land], 0.50)
    humidity_cut = np.quantile(humidity[land], 0.45)
    prox_cut = np.quantile(water_proximity[land], 0.40)
    wet_candidates = (
        land
        & ~highland_zone
        & ~corrupted_mask
        & ~ancient_mask
        & (height <= lowland_cut)
        & (slope <= slope_cut)
        & (humidity >= humidity_cut)
        & (water_proximity >= prox_cut)
    )
    wet_noise = bank.fbm01("biomes:wetland_patch", x, y, 2.1 * config.biome_frequency, 3)
    wet_score = (
        0.80 * water_proximity
        + 0.48 * humidity
        - 0.28 * slope_norm
        - 0.18 * height_norm
        + 0.16 * wet_noise
    )
    wetland_count = int(land_count * config.wetland_fraction)
    wetland_mask = _select_top_n(wet_score, wet_candidates, wetland_count)
    bog_noise = normalize01(bank.fbm("biomes:bog_split", x, y, 1.8 * config.biome_frequency, 3))
    bog_score = (
        0.55 * water_proximity
        + 0.40 * humidity
        + 0.34 * (1.0 - temperature)
        + 0.28 * (1.0 - forest_suitability)
        + 0.22 * bog_noise
        - 0.25 * slope_norm
    )
    if np.any(wetland_mask):
        bog_cut = np.quantile(bog_score[wetland_mask], 1.0 - config.peat_bog_share)
        peat_bog_mask = wetland_mask & (bog_score >= bog_cut)
    else:
        peat_bog_mask = wetland_mask.copy()
    swamp_forest_mask = wetland_mask & ~peat_bog_mask

    # Highland valleys are the lower-relief parts of the mountain belts.
    valley_score = -local_relief + 0.20 * water_proximity - 0.20 * slope_norm
    valley_count = int(highland_count * config.mountain_valley_share)
    valley_eligible = highland_zone & (slope_norm < 0.88)
    mountain_valley_mask = _select_top_n(valley_score, valley_eligible, valley_count)
    rocky_highland_mask = highland_zone & ~mountain_valley_mask

    # Climate-controlled matrix biomes fill everything else.
    biome = _general_biome_map(temperature, humidity)
    biome[rocky_highland_mask] = BIOME_INDEX["rocky_highland"]
    biome[mountain_valley_mask] = BIOME_INDEX["mountain_valley"]
    biome[peat_bog_mask] = BIOME_INDEX["peat_bog"]
    biome[swamp_forest_mask] = BIOME_INDEX["swamp_forest"]
    biome[ancient_mask] = BIOME_INDEX["ancient_forest"]
    biome[corrupted_mask] = BIOME_INDEX["corrupted_lands"]

    landform = np.full(biome.shape, LAND_FORM_INDEX["plain"], dtype=np.int8)
    landform[~land] = LAND_FORM_INDEX["water"]
    hill_mask = land & (slope_norm > 0.58)
    landform[hill_mask] = LAND_FORM_INDEX["hills"]
    landform[mountain_valley_mask] = LAND_FORM_INDEX["mountain_valley"]
    landform[rocky_highland_mask] = LAND_FORM_INDEX["rocky_highland"]
    landform[wetland_mask] = LAND_FORM_INDEX["wetland_basin"]

    land_biomes = biome[land]
    counts = np.bincount(land_biomes.astype(np.int64), minlength=len(BIOME_IDS))
    stats = {}
    for index, biome_id in enumerate(BIOME_IDS):
        stats[biome_id] = {
            "cells": int(counts[index]),
            "land_fraction": float(counts[index] / max(1, land_count)),
        }

    return {
        "biome_id": biome.astype(np.int16),
        "landform_id": landform,
        "highland_zone": highland_zone,
        "rocky_highland_mask": rocky_highland_mask,
        "mountain_valley_mask": mountain_valley_mask,
        "wetland_mask": wetland_mask,
        "peat_bog_mask": peat_bog_mask,
        "swamp_forest_mask": swamp_forest_mask,
        "ancient_mask": ancient_mask,
        "corrupted_mask": corrupted_mask,
        "forest_suitability": forest_suitability.astype(np.float32),
        "stats": stats,
        "land_count": land_count,
        "biome_ids": BIOME_IDS,
        "biome_defs": BIOME_DEFS,
        "landform_defs": LAND_FORM_DEFS,
    }
