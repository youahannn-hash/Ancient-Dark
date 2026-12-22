from __future__ import annotations

import numpy as np
from scipy.ndimage import distance_transform_edt

from .biome_generator import BIOME_INDEX
from .config import WorldConfig
from .material_library import SOIL_IDS, SURFACE_IDS
from .noise import NoiseBank, make_coordinates, normalize01


SOIL_INDEX = {soil_id: index for index, soil_id in enumerate(SOIL_IDS)}
SURFACE_INDEX = {surface_id: index for index, surface_id in enumerate(SURFACE_IDS)}

BIOME_SOIL_DEFAULTS = {
    "old_deciduous_forest": "forest_soil",
    "coniferous_forest": "podzolic_soil",
    "meadows": "loam",
    "steppe": "chernozem",
    "rocky_highland": "rocky_soil",
    "mountain_valley": "loam",
    "peat_bog": "peat",
    "swamp_forest": "clay_soil",
    "ancient_forest": "ancient_forest_soil",
    "corrupted_lands": "corrupted_soil",
}


def generate_soils(terrain: dict, climate: dict, hydrology: dict, biomes: dict,
                   geology: dict, config: WorldConfig, bank: NoiseBank) -> dict:
    x, y = make_coordinates(config.size)
    water_mask = hydrology["water_mask"].astype(bool)
    land = ~water_mask
    biome = biomes["biome_id"]
    slope_norm = normalize01(terrain["slope"], 0.01, 0.99)
    height_norm = normalize01(terrain["height"], 0.01, 0.99)
    aridity = climate["aridity"]
    humidity = climate["humidity"]
    water_proximity = climate["water_proximity"]
    rock_id = geology["rock_id"]
    rock_lookup = {rock_name: index for index, rock_name in enumerate(geology["rock_ids"])}

    soil_patch = normalize01(bank.fbm("soil:patch", x, y, 3.4, 3, 0.5))
    soil_cover_a = normalize01(bank.fbm("soil:cover_a", x, y, 4.2, 3, 0.5))
    soil_cover_b = normalize01(bank.fbm("soil:cover_b", x, y, 2.7, 3, 0.5))

    soil = np.zeros(biome.shape, dtype=np.int16)
    for biome_name, soil_name in BIOME_SOIL_DEFAULTS.items():
        soil[biome == BIOME_INDEX[biome_name]] = SOIL_INDEX[soil_name]

    meadow = biome == BIOME_INDEX["meadows"]
    steppe = biome == BIOME_INDEX["steppe"]
    conifer = biome == BIOME_INDEX["coniferous_forest"]
    old_forest = biome == BIOME_INDEX["old_deciduous_forest"]
    valley = biome == BIOME_INDEX["mountain_valley"]
    swamp = biome == BIOME_INDEX["swamp_forest"]
    bog = biome == BIOME_INDEX["peat_bog"]
    highland = biome == BIOME_INDEX["rocky_highland"]
    ancient = biome == BIOME_INDEX["ancient_forest"]
    corrupted = biome == BIOME_INDEX["corrupted_lands"]
    special = ancient | corrupted

    # Flat, fertile meadows develop a dark chernozem; slopes keep loam.
    flat_cut = np.quantile(slope_norm[land], 0.38)
    soil[meadow & (slope_norm <= flat_cut)] = SOIL_INDEX["chernozem"]

    # Dry steppe on sandstone and the driest open ground accumulates sandy soil.
    steppe_sand_score = 0.70 * aridity + 0.30 * soil_patch
    if np.any(steppe):
        sand_cut = np.quantile(steppe_sand_score[steppe], 0.62)
        soil[steppe & (steppe_sand_score >= sand_cut)] = SOIL_INDEX["sandy_soil"]

    # Swamp forests mix clay soil with waterlogged peat; bogs stay on peat.
    if np.any(swamp):
        swamp_peat_score = 0.55 * water_proximity + 0.30 * soil_cover_b + 0.15 * humidity
        peat_cut = np.quantile(swamp_peat_score[swamp], 0.63)
        soil[swamp & (swamp_peat_score >= peat_cut)] = SOIL_INDEX["peat"]

    # Steep slopes outside bogs and the two anomaly biomes shed soil cover.
    steep_cut = np.quantile(slope_norm[land], 0.88)
    steep = land & (slope_norm >= steep_cut) & ~special & ~bog & ~swamp
    soil[steep] = SOIL_INDEX["rocky_soil"]

    # Parent material leaves its mark.
    basalt = rock_id == rock_lookup["basalt"]
    sandstone = rock_id == rock_lookup["sandstone"]
    granite = rock_id == rock_lookup["granite"]
    limestone = rock_id == rock_lookup["limestone"]
    soil[meadow & basalt & (soil_patch < 0.36)] = SOIL_INDEX["clay_soil"]
    soil[valley & (humidity >= np.quantile(humidity[valley], 0.62))] = SOIL_INDEX["forest_soil"]
    soil[(old_forest | conifer | meadow) & sandstone & (aridity >= 0.42) & (soil_patch > 0.48)] = SOIL_INDEX[
        "sandy_soil"
    ]
    soil[(old_forest | conifer) & granite & (slope_norm >= 0.72)] = SOIL_INDEX["rocky_soil"]
    soil[meadow & limestone & (soil_patch < 0.30)] = SOIL_INDEX["loam"]

    # Hidden soil below lakes and rivers follows the closest land.
    if np.any(water_mask) and np.any(land):
        _, nearest = distance_transform_edt(~land, return_indices=True)
        soil[water_mask] = soil[nearest[0], nearest[1]][water_mask]

    surface_cover = np.full(biome.shape, -1, dtype=np.int16)

    def set_cover(mask: np.ndarray, material: str) -> None:
        surface_cover[mask] = SURFACE_INDEX[material]

    river = hydrology["river_mask"].astype(bool)
    lake = hydrology["lake_mask"].astype(bool)
    if np.any(lake):
        lake_depth = hydrology["depression_depth"]
        deep_lake = lake & (lake_depth > np.quantile(lake_depth[lake], 0.48))
        set_cover(lake & ~deep_lake, "river_sand")
        set_cover(deep_lake, "wet_silt")
    set_cover(river, "river_sand")

    # Narrow, muddy river and lake banks.
    bank = land & (hydrology["distance_to_water"] <= 2.4) & (slope_norm < 0.55)
    set_cover(bank & (soil_cover_a < 0.34), "river_sand")
    set_cover(bank & (soil_cover_a >= 0.34) & (soil_cover_a < 0.58), "wet_silt")

    # Highland cover is rocky and sparse.
    set_cover(highland & (soil_cover_a < 0.78), "stone_chips")
    set_cover(highland & (soil_cover_a >= 0.78) & (soil_cover_b < 0.42), "moss")

    # Wetlands get waterlogged earth, moss and silt near channels.
    wetland = bog | swamp
    set_cover(wetland & (soil_cover_a < 0.46), "wet_earth")
    set_cover(wetland & (soil_cover_a >= 0.46) & (soil_cover_a < 0.80), "moss")
    set_cover(wetland & (soil_cover_a >= 0.80) & (soil_cover_b < 0.66), "wet_silt")

    # Forest floors.
    forest = old_forest | conifer | ancient | valley
    set_cover(forest & (soil_cover_a < 0.48), "forest_litter")
    set_cover(forest & (soil_cover_a >= 0.48) & (soil_cover_a < 0.68), "moss")
    set_cover(forest & (soil_cover_a >= 0.68) & (soil_cover_a < 0.74) & (slope_norm > 0.42), "stone_chips")

    # Open ground.
    set_cover(meadow & (soil_cover_a < 0.24), "dry_earth")
    set_cover(meadow & (soil_cover_a >= 0.24) & (soil_cover_a < 0.40), "moss")
    set_cover(meadow & (soil_cover_a >= 0.40) & (soil_cover_a < 0.55), "wet_earth")
    set_cover(steppe & (soil_cover_a < 0.65), "dry_earth")
    set_cover(corrupted & (soil_cover_a < 0.34), "dry_earth")
    set_cover(corrupted & (soil_cover_a >= 0.34) & (soil_cover_a < 0.60), "stone_chips")
    set_cover(land & (rock_id == rock_lookup["corrupted_stone"]), "stone_chips")

    # Exposed fluvial sand on gentle banks keeps the river-sand material visible on land too.
    bank_sand = (
        land
        & ~biomes["rocky_highland_mask"]
        & (hydrology["distance_to_water"] <= 2.6)
        & (slope_norm < 0.50)
        & (soil_cover_b > 0.62)
    )
    set_cover(bank_sand, "river_sand")

    # Keep water cover grouped: a river bed is sand, a deep lake bed is silt.
    set_cover(river, "river_sand")
    set_cover(lake & (surface_cover == -1), "wet_silt")

    soil_land = soil[land].astype(np.int64)
    soil_counts = np.bincount(soil_land, minlength=len(SOIL_IDS))
    cover_counts = np.bincount(
        surface_cover[land][surface_cover[land] >= 0].astype(np.int64), minlength=len(SURFACE_IDS)
    )
    soil_stats = {
        soil_id: {
            "cells": int(soil_counts[index]),
            "land_fraction": float(soil_counts[index] / max(1, int(land.sum()))),
        }
        for index, soil_id in enumerate(SOIL_IDS)
    }
    cover_stats = {
        surface_id: {
            "cells": int(cover_counts[index]),
            "land_fraction": float(cover_counts[index] / max(1, int(land.sum()))),
        }
        for index, surface_id in enumerate(SURFACE_IDS)
    }

    return {
        "soil_id": soil,
        "surface_cover_id": surface_cover,
        "soil_ids": SOIL_IDS,
        "surface_ids": SURFACE_IDS,
        "soil_stats": soil_stats,
        "surface_stats": cover_stats,
    }
