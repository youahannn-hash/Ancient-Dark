from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter

from .biome_generator import BIOME_INDEX, BIOME_IDS
from .config import WorldConfig
from .material_library import MATERIAL_BY_ID
from .noise import NoiseBank, make_coordinates, normalize01, smoothstep
from .soil_generator import SURFACE_INDEX


@dataclass(frozen=True)
class TreeSpecies:
    id: str
    name_en: str
    name_ru: str
    form: str
    height_min: float
    height_max: float
    crown_min: float
    crown_max: float
    color: str
    accent: str
    trunk_color: str
    berries: str | None = None


SPECIES = [
    TreeSpecies("yew", "Yew", "Тис", "conifer", 8, 14, 2.2, 3.3, "#1f3628", "#4d6a4a", "#4a3a2d", "#b3452f"),
    TreeSpecies("poplar", "Poplar", "Тополь", "columnar", 14, 24, 2.2, 3.0, "#4e7038", "#76914f", "#6b5b4a"),
    TreeSpecies("alder", "Alder", "Ольха", "broadleaf", 9, 16, 2.8, 3.8, "#385b3c", "#5e7f50", "#4b4034"),
    TreeSpecies("rowan", "Rowan", "Рябина", "broadleaf", 6, 11, 2.6, 3.8, "#607b3f", "#8c9f5d", "#5c4b38", "#c76434"),
    TreeSpecies("silver_beech", "Silver Beech", "Серебристый бук", "broadleaf", 15, 23, 4.2, 5.8, "#537248", "#87a269", "#9a8a79"),
    TreeSpecies("black_linden", "Black Linden", "Чёрная липа", "broadleaf", 12, 20, 3.8, 5.0, "#445f3a", "#718a52", "#5a4a39"),
    TreeSpecies("mountain_fir", "Mountain Fir", "Горная пихта", "conifer", 15, 28, 2.8, 4.0, "#294a40", "#4a6b5c", "#4d3e32"),
    TreeSpecies("stone_pine", "Stone Pine", "Каменная сосна", "conifer", 10, 18, 3.0, 4.4, "#365643", "#5a785f", "#594a39"),
    TreeSpecies("bog_pine", "Bog Pine", "Болотная сосна", "conifer", 4, 9, 1.6, 2.6, "#3c5845", "#617e61", "#4d4034"),
    TreeSpecies("white_willow", "White Willow", "Белая ива", "drooping", 8, 15, 3.5, 5.0, "#5b794b", "#99aa76", "#7b6f5b"),
    TreeSpecies("elder_tree", "Elder Tree", "Древо-старейшина", "ancient", 23, 36, 5.8, 8.0, "#3d5935", "#869a58", "#67523e", "#d7b05a"),
    TreeSpecies("giant_yew", "Giant Yew", "Гигантский тис", "ancient", 18, 30, 4.0, 6.0, "#1d362a", "#526e50", "#4f3b2b", "#c25a3b"),
    TreeSpecies("steppe_elm", "Steppe Elm", "Степной вяз", "broadleaf", 6, 12, 2.4, 3.8, "#627243", "#8d9a68", "#5d4e3d"),
    TreeSpecies("juniper", "Juniper", "Можжевельник", "shrub", 2, 5, 1.0, 1.8, "#3a5245", "#6b826c", "#4e4135"),
    TreeSpecies("twisted_rowan", "Twisted Rowan", "Искажённая рябина", "twisted", 3, 7, 1.6, 2.6, "#6a5b3f", "#8f7c59", "#4f4038", "#9b4f56"),
    TreeSpecies("blight_thorn", "Blight Thorn", "Гнилошип", "thorn", 1, 4, 1.2, 2.0, "#4f3d49", "#7a5c78", "#3d343b", "#b67b43"),
]
SPECIES_BY_ID = {species.id: species for species in SPECIES}
SPECIES_IDS = [species.id for species in SPECIES]
SPECIES_INDEX = {species.id: index for index, species in enumerate(SPECIES)}


UNDERSTORY_DEFS = [
    {"id": "fern", "name_en": "Fern", "color": "#4f6b35", "form": "fern", "height": [0.7, 1.2]},
    {"id": "moss_carpet", "name_en": "Moss carpet", "color": "#4d6a38", "form": "moss", "height": [0.1, 0.2]},
    {"id": "wood_anemone", "name_en": "Wood anemone", "color": "#e7e2c8", "form": "flower", "height": [0.3, 0.6]},
    {"id": "wild_garlic", "name_en": "Wild garlic", "color": "#83934f", "form": "flower", "height": [0.3, 0.5]},
    {"id": "bramble", "name_en": "Bramble", "color": "#51472e", "form": "shrub", "height": [0.5, 1.0]},
    {"id": "tall_grass", "name_en": "Tall grass", "color": "#8d9c60", "form": "grass", "height": [0.6, 1.3]},
    {"id": "feather_grass", "name_en": "Feather grass", "color": "#b8b386", "form": "grass", "height": [0.5, 1.1]},
    {"id": "dry_grass", "name_en": "Dry grass", "color": "#a8996c", "form": "grass", "height": [0.3, 0.8]},
    {"id": "heather", "name_en": "Heather", "color": "#7b5669", "form": "shrub", "height": [0.3, 0.7]},
    {"id": "stonecrop", "name_en": "Stonecrop", "color": "#7f8c61", "form": "succulent", "height": [0.1, 0.3]},
    {"id": "bog_cotton", "name_en": "Bog cotton", "color": "#d7d8c6", "form": "sedge", "height": [0.4, 0.9]},
    {"id": "sedge", "name_en": "Sedge", "color": "#587054", "form": "grass", "height": [0.4, 0.9]},
    {"id": "blight_grass", "name_en": "Blight grass", "color": "#6e566b", "form": "grass", "height": [0.3, 0.7]},
    {"id": "lichen", "name_en": "Lichen", "color": "#a2ad8e", "form": "lichen", "height": [0.05, 0.15]},
    {"id": "mushroom", "name_en": "Mushroom", "color": "#b89a6e", "form": "mushroom", "height": [0.2, 0.5]},
]
UNDERSTORY_BY_ID = {entry["id"]: entry for entry in UNDERSTORY_DEFS}


BIOME_VEGETATION = {
    "old_deciduous_forest": {
        "base_canopy": 0.78,
        "species": {
            "silver_beech": 0.28, "black_linden": 0.22, "rowan": 0.15, "poplar": 0.15,
            "alder": 0.12, "yew": 0.08,
        },
        "understory": {
            "fern": 0.28, "moss_carpet": 0.22, "wood_anemone": 0.16, "wild_garlic": 0.12,
            "bramble": 0.12, "tall_grass": 0.10,
        },
    },
    "coniferous_forest": {
        "base_canopy": 0.72,
        "species": {
            "mountain_fir": 0.38, "stone_pine": 0.24, "yew": 0.22, "rowan": 0.10,
            "silver_beech": 0.06,
        },
        "understory": {
            "fern": 0.26, "moss_carpet": 0.30, "bramble": 0.14, "heather": 0.12,
            "mushroom": 0.10, "tall_grass": 0.08,
        },
    },
    "meadows": {
        "base_canopy": 0.16,
        "species": {"rowan": 0.40, "silver_beech": 0.20, "steppe_elm": 0.20, "juniper": 0.20},
        "understory": {
            "tall_grass": 0.32, "feather_grass": 0.22, "wood_anemone": 0.18,
            "wild_garlic": 0.12, "dry_grass": 0.10, "bramble": 0.06,
        },
    },
    "steppe": {
        "base_canopy": 0.07,
        "species": {"steppe_elm": 0.55, "juniper": 0.25, "rowan": 0.20},
        "understory": {"feather_grass": 0.44, "dry_grass": 0.30, "heather": 0.14, "stonecrop": 0.12},
    },
    "rocky_highland": {
        "base_canopy": 0.18,
        "species": {"juniper": 0.35, "stone_pine": 0.25, "yew": 0.20, "rowan": 0.20},
        "understory": {"heather": 0.24, "moss_carpet": 0.20, "stonecrop": 0.28, "fern": 0.14, "lichen": 0.14},
    },
    "mountain_valley": {
        "base_canopy": 0.55,
        "species": {
            "mountain_fir": 0.30, "yew": 0.22, "rowan": 0.20, "silver_beech": 0.16, "alder": 0.12,
        },
        "understory": {
            "fern": 0.24, "moss_carpet": 0.22, "wild_garlic": 0.16, "tall_grass": 0.18,
            "bramble": 0.10, "heather": 0.10,
        },
    },
    "peat_bog": {
        "base_canopy": 0.22,
        "species": {"bog_pine": 0.35, "alder": 0.30, "yew": 0.15, "white_willow": 0.20},
        "understory": {
            "bog_cotton": 0.34, "moss_carpet": 0.30, "heather": 0.14, "sedge": 0.14, "fern": 0.08,
        },
    },
    "swamp_forest": {
        "base_canopy": 0.65,
        "species": {"white_willow": 0.35, "alder": 0.30, "poplar": 0.15, "bog_pine": 0.20},
        "understory": {
            "moss_carpet": 0.30, "fern": 0.20, "sedge": 0.22, "bog_cotton": 0.18, "mushroom": 0.10,
        },
    },
    "ancient_forest": {
        "base_canopy": 0.88,
        "species": {
            "elder_tree": 0.35, "giant_yew": 0.28, "black_linden": 0.15, "silver_beech": 0.12, "yew": 0.10,
        },
        "understory": {
            "fern": 0.24, "moss_carpet": 0.26, "wood_anemone": 0.14, "wild_garlic": 0.16,
            "bramble": 0.10, "mushroom": 0.10,
        },
    },
    "corrupted_lands": {
        "base_canopy": 0.28,
        "species": {"twisted_rowan": 0.40, "blight_thorn": 0.30, "juniper": 0.15, "steppe_elm": 0.15},
        "understory": {"blight_grass": 0.36, "dry_grass": 0.26, "heather": 0.18, "lichen": 0.20},
    },
}


def _species_order(biome_id: str) -> tuple[list[str], np.ndarray]:
    profile = BIOME_VEGETATION[biome_id]
    species = list(profile["species"].keys())
    weights = np.array([profile["species"][name] for name in species], dtype=np.float64)
    weights = weights / weights.sum()
    return species, np.cumsum(weights)


def sample_tree_instances(canopy: np.ndarray, species_map: np.ndarray, config: WorldConfig,
                          seed: int, stride: int | None = None, window: tuple[int, int, int, int] | None = None,
                          acceptance: float = 0.92) -> dict[str, np.ndarray]:
    size = config.size
    if window is None:
        row0, row1, col0, col1 = 0, size, 0, size
    else:
        row0, row1, col0, col1 = window
    row0, row1 = max(0, row0), min(size, row1)
    col0, col1 = max(0, col0), min(size, col1)
    if stride is None:
        stride = max(3, size // 160)
    stride = max(1, int(stride))
    rng = np.random.default_rng([int(seed) & 0xFFFFFFFF, 0x7A11])

    rows = np.arange(row0, row1, stride)
    cols = np.arange(col0, col1, stride)
    if rows.size == 0 or cols.size == 0:
        empty = np.zeros(0, dtype=np.float32)
        return {"row": np.zeros(0, dtype=np.int32), "col": np.zeros(0, dtype=np.int32),
                "x_norm": empty, "y_norm": empty, "x_blocks": empty, "y_blocks": empty,
                "species_id": np.zeros(0, dtype=np.int16), "height_blocks": empty,
                "crown_radius_blocks": empty}
    grid_r, grid_c = np.meshgrid(rows, cols, indexing="ij")
    pos_r = grid_r + 0.5 * stride + rng.uniform(-0.45 * stride, 0.45 * stride, grid_r.shape)
    pos_c = grid_c + 0.5 * stride + rng.uniform(-0.45 * stride, 0.45 * stride, grid_c.shape)
    cell_r = np.clip(np.floor(pos_r).astype(np.int32), row0, row1 - 1)
    cell_c = np.clip(np.floor(pos_c).astype(np.int32), col0, col1 - 1)

    probability = np.clip(canopy[cell_r, cell_c] * acceptance, 0.0, 1.0)
    species = species_map[cell_r, cell_c]
    accepted = (rng.random(grid_r.shape) < probability) & (species >= 0)
    rows_acc = pos_r[accepted]
    cols_acc = pos_c[accepted]
    species_acc = species[accepted].astype(np.int16)

    if species_acc.size == 0:
        empty = np.zeros(0, dtype=np.float32)
        return {"row": np.zeros(0, dtype=np.int32), "col": np.zeros(0, dtype=np.int32),
                "x_norm": empty, "y_norm": empty, "x_blocks": empty, "y_blocks": empty,
                "species_id": np.zeros(0, dtype=np.int16), "height_blocks": empty,
                "crown_radius_blocks": empty}

    height_min = np.array([species.height_min for species in SPECIES], dtype=np.float32)[species_acc]
    height_max = np.array([species.height_max for species in SPECIES], dtype=np.float32)[species_acc]
    crown_min = np.array([species.crown_min for species in SPECIES], dtype=np.float32)[species_acc]
    crown_max = np.array([species.crown_max for species in SPECIES], dtype=np.float32)[species_acc]
    heights = rng.uniform(height_min, height_max)
    crowns = rng.uniform(crown_min, crown_max)
    x_norm = (cols_acc / max(1, size - 1)).astype(np.float32)
    y_norm = (rows_acc / max(1, size - 1)).astype(np.float32)
    x_blocks = cols_acc * config.cell_size_blocks
    y_blocks = rows_acc * config.cell_size_blocks
    return {
        "row": cell_r[accepted].astype(np.int32),
        "col": cell_c[accepted].astype(np.int32),
        "x_norm": x_norm,
        "y_norm": y_norm,
        "x_blocks": x_blocks.astype(np.float32),
        "y_blocks": y_blocks.astype(np.float32),
        "species_id": species_acc,
        "height_blocks": heights.astype(np.float32),
        "crown_radius_blocks": crowns.astype(np.float32),
    }


def generate_vegetation(terrain: dict, climate: dict, hydrology: dict, biomes: dict,
                        soils: dict, config: WorldConfig, bank: NoiseBank) -> dict:
    x, y = make_coordinates(config.size)
    biome = biomes["biome_id"]
    land = ~hydrology["water_mask"].astype(bool)
    soil_id = soils["soil_id"]
    cover_id = soils["surface_cover_id"]
    slope_norm = normalize01(terrain["slope"], 0.01, 0.99)
    canopy_cover = np.zeros(biome.shape, dtype=np.float32)
    clump = normalize01(
        bank.warped_fbm("vegetation:canopy_clump", x, y, 2.3 * config.biome_frequency, 4, 0.055, 1.5)
    )
    steepness = smoothstep(0.50, 0.92, slope_norm)

    fertility_table = np.array(
        [float(MATERIAL_BY_ID[soil].properties.get("fertility", 0.5)) for soil in soils["soil_ids"]],
        dtype=np.float32,
    )
    moisture_table = np.array(
        [float(MATERIAL_BY_ID[soil].properties.get("moisture", 0.5)) for soil in soils["soil_ids"]],
        dtype=np.float32,
    )
    fertility = fertility_table[soil_id]
    moisture = moisture_table[soil_id]

    for biome_id in BIOME_IDS:
        mask = biome == BIOME_INDEX[biome_id]
        base = BIOME_VEGETATION[biome_id]["base_canopy"]
        canopy_cover[mask] = base
    canopy_cover = (
        canopy_cover
        * (0.85 + 0.35 * clump)
        * (0.80 + 0.25 * fertility)
        * (1.0 - 0.34 * steepness)
        * config.forest_density
    )
    stone = cover_id == SURFACE_INDEX["stone_chips"]
    sand = cover_id == SURFACE_INDEX["river_sand"]
    silt = cover_id == SURFACE_INDEX["wet_silt"]
    canopy_cover[stone] *= 0.55
    canopy_cover[sand | silt] *= 0.78
    canopy_cover[~land] = 0.0
    canopy_cover = np.clip(canopy_cover, 0.0, 0.98).astype(np.float32)

    species_map = np.full(biome.shape, -1, dtype=np.int16)
    mix_field = normalize01(
        bank.warped_fbm("vegetation:species_mix", x, y, 1.20 * config.biome_frequency, 4, 0.045, 1.35)
    )
    for biome_id in BIOME_IDS:
        mask = (biome == BIOME_INDEX[biome_id]) & land & (canopy_cover > 0.025)
        if not np.any(mask):
            continue
        species_names, cumulative = _species_order(biome_id)
        local_mix = mix_field[mask]
        chosen_positions = np.searchsorted(cumulative, local_mix, side="right")
        chosen_positions = np.clip(chosen_positions, 0, len(species_names) - 1)
        species_map[mask] = np.array([SPECIES_INDEX[name] for name in species_names], dtype=np.int16)[
            chosen_positions
        ]

    tree_instances = sample_tree_instances(
        canopy_cover, species_map, config, config.seed + 0x5151, stride=max(3, config.size // 160)
    )
    species_counts = np.bincount(tree_instances["species_id"].astype(np.int64), minlength=len(SPECIES))
    vegetation_stats = {
        "tree_instances": int(tree_instances["species_id"].size),
        "species_counts": {
            species.id: {
                "name_en": species.name_en,
                "name_ru": species.name_ru,
                "instances": int(species_counts[index]),
            }
            for index, species in enumerate(SPECIES)
        },
        "mean_canopy_by_biome": {
            biome_id: float(canopy_cover[biome == BIOME_INDEX[biome_id]].mean())
            for biome_id in BIOME_IDS
        },
    }

    return {
        "canopy_cover": canopy_cover,
        "species_map": species_map,
        "tree_instances": tree_instances,
        "species": SPECIES,
        "species_ids": SPECIES_IDS,
        "species_map_ids": SPECIES_INDEX,
        "understory": UNDERSTORY_DEFS,
        "biome_profiles": BIOME_VEGETATION,
        "stats": vegetation_stats,
    }
