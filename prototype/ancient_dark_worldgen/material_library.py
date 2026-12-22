from __future__ import annotations

import csv
import json
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image


def _rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _field(seed: int, lowres: int = 8, grain: float = 0.30) -> np.ndarray:
    rng = np.random.default_rng(seed)
    low = rng.normal(0.0, 1.0, (lowres, lowres)).astype(np.float32)
    low = (low - low.min()) / (low.max() - low.min() + 1e-6)
    up = np.asarray(
        Image.fromarray(low, mode="F").resize((16, 16), Image.Resampling.BICUBIC),
        dtype=np.float32,
    )
    up = (up - up.min()) / (up.max() - up.min() + 1e-6)
    return np.clip(up + grain * rng.normal(0.0, 1.0, up.shape).astype(np.float32), 0.0, 1.0)


def _wrapped(coords: np.ndarray) -> np.ndarray:
    return np.mod(coords, 16.0)


def _crack_mask(seed: int, points: int = 7, width: float = 0.22) -> np.ndarray:
    rng = np.random.default_rng(seed)
    centers = rng.uniform(0.0, 16.0, (points, 2))
    yy, xx = np.mgrid[0:16, 0:16]
    distances = []
    for cx, cy in centers:
        dx = np.minimum(np.abs(xx + 0.5 - cx), 16.0 - np.abs(xx + 0.5 - cx))
        dy = np.minimum(np.abs(yy + 0.5 - cy), 16.0 - np.abs(yy + 0.5 - cy))
        distances.append(np.sqrt(dx * dx + dy * dy))
    ordered = np.sort(np.stack(distances, axis=0), axis=0)
    border = (ordered[1] - ordered[0]) < width
    return border


@dataclass(frozen=True)
class Material:
    id: str
    kind: str
    name_en: str
    name_ru: str
    palette: tuple[str, ...]
    map_color: str
    properties: dict
    pattern: str = "granular"
    accents: tuple[str, ...] = ()
    recipe: dict = field(default_factory=dict)

    @property
    def namespaced_id(self) -> str:
        return f"ancientdark:{self.id}"

    @property
    def texture_path(self) -> str:
        return f"textures/blocks/{self.id}.png"

    def to_export(self) -> dict:
        data = {
            "id": self.id,
            "namespaced_id": self.namespaced_id,
            "kind": self.kind,
            "name_en": self.name_en,
            "name_ru": self.name_ru,
            "map_color": self.map_color,
            "palette": list(self.palette),
            "accents": list(self.accents),
            "properties": dict(self.properties),
            "texture": self.texture_path,
        }
        return data


SOILS = [
    Material(
        "forest_soil", "soil", "Forest Soil", "Лесная почва",
        ("#1e170f", "#322517", "#463320", "#5b442a", "#74593a", "#8a6a46"),
        "#4b3723",
        {"fertility": 0.84, "moisture": 0.62, "organic": 0.72, "drainage": 0.55, "acidity": 0.45},
        recipe={"lowres": 7, "grain": 0.35, "litter": 9, "twigs": 2, "roots": 2},
        accents=("#8a5528", "#b17a37", "#6e3c1c"),
    ),
    Material(
        "chernozem", "soil", "Chernozem", "Чернозём",
        ("#13100d", "#1f1b16", "#2c261e", "#3a3126", "#4b3e2e"),
        "#2c251c",
        {"fertility": 0.97, "moisture": 0.64, "organic": 0.94, "drainage": 0.62, "acidity": 0.18},
        recipe={"lowres": 9, "grain": 0.20, "twigs": 1, "roots": 2},
        accents=("#6d604b", "#8d7c5f"),
    ),
    Material(
        "loam", "soil", "Loam", "Суглинок",
        ("#372a1c", "#4c3a26", "#614c31", "#755d3e", "#896e4b", "#9c815c"),
        "#6f553a",
        {"fertility": 0.76, "moisture": 0.56, "organic": 0.52, "drainage": 0.70, "acidity": 0.35},
        recipe={"lowres": 6, "grain": 0.38, "pebbles": 4, "roots": 1},
        accents=("#8e8170", "#a69a85"),
    ),
    Material(
        "sandy_soil", "soil", "Sandy Soil", "Песчаная почва",
        ("#7f6b49", "#988158", "#b0996d", "#c5b183", "#d9c79a", "#e5d8b1"),
        "#b8a173",
        {"fertility": 0.24, "moisture": 0.22, "organic": 0.16, "drainage": 0.96, "acidity": 0.30},
        pattern="ripples",
        recipe={"lowres": 5, "grain": 0.42, "quartz": 5, "pebbles": 2, "band_frequency": 0.55},
        accents=("#f0e6c9", "#c4b087"),
    ),
    Material(
        "peat", "soil", "Peat", "Торф",
        ("#15110d", "#241b14", "#35271b", "#463422", "#57422b", "#6b5438"),
        "#35281a",
        {"fertility": 0.34, "moisture": 0.97, "organic": 0.91, "drainage": 0.08, "acidity": 0.82},
        pattern="fibrous",
        recipe={"lowres": 5, "grain": 0.36, "wet_patches": 6},
        accents=("#786345", "#4f3e2b", "#211a13"),
    ),
    Material(
        "clay_soil", "soil", "Clay Soil", "Глинистая почва",
        ("#383835", "#4e4e4a", "#64635e", "#7a7872", "#908e85", "#a6a297"),
        "#696762",
        {"fertility": 0.58, "moisture": 0.68, "organic": 0.34, "drainage": 0.22, "acidity": 0.40},
        pattern="cracked",
        recipe={"lowres": 6, "grain": 0.18, "crack_width": 0.23, "pebbles": 2},
        accents=("#b0ada1", "#4f4d48"),
    ),
    Material(
        "rocky_soil", "soil", "Rocky Soil", "Каменистый грунт",
        ("#302b25", "#463f35", "#5b5245", "#716655", "#877a65", "#9d8f77"),
        "#615747",
        {"fertility": 0.18, "moisture": 0.32, "organic": 0.20, "drainage": 0.85, "acidity": 0.38},
        recipe={"lowres": 6, "grain": 0.32, "pebbles": 10, "roots": 1},
        accents=("#9d9485", "#7a7266", "#b3a994"),
    ),
    Material(
        "corrupted_soil", "soil", "Corrupted Soil", "Искажённая почва",
        ("#1a131b", "#2b2030", "#3e2e42", "#523e50", "#685560", "#7e6b70"),
        "#4b374c",
        {"fertility": 0.08, "moisture": 0.44, "organic": 0.22, "drainage": 0.42, "acidity": 0.76,
         "corruption": 1.0},
        pattern="cracked",
        recipe={"lowres": 6, "grain": 0.33, "crack_width": 0.18, "veins": 7, "ash_specks": 6},
        accents=("#a66e3d", "#7e4a64", "#c99455", "#3a2e3b"),
    ),
    Material(
        "podzolic_soil", "soil", "Podzolic Soil", "Подзолистая почва",
        ("#2f2a23", "#433d32", "#585144", "#706858", "#8d826d", "#a99c85", "#8a5438"),
        "#796c58",
        {"fertility": 0.42, "moisture": 0.57, "organic": 0.48, "drainage": 0.50, "acidity": 0.76},
        recipe={"lowres": 6, "grain": 0.30, "bleach_top": True, "rust_specks": 12, "twigs": 1},
        accents=("#b8ad96", "#985d3e", "#d0c5ad"),
    ),
    Material(
        "ancient_forest_soil", "soil", "Ancient Forest Soil", "Почва древнего леса",
        ("#17180e", "#242716", "#32371e", "#434629", "#55542f", "#665b38", "#777044"),
        "#3b3e24",
        {"fertility": 0.88, "moisture": 0.73, "organic": 0.83, "drainage": 0.46, "acidity": 0.48,
         "ancient": 0.93},
        pattern="granular",
        recipe={"lowres": 7, "grain": 0.36, "roots": 4, "moss_specks": 10, "fungal_specks": 7, "twigs": 2},
        accents=("#8d7f4c", "#b3a15e", "#4c6439", "#2c3a22"),
    ),
]

ROCKS = [
    Material(
        "granite", "rock", "Granite", "Гранит",
        ("#383331", "#4f4844", "#68605b", "#827873", "#9a8f88", "#b6aba1", "#c7a39a"),
        "#867b75",
        {"hardness": 0.82, "density": 2.70, "weathering": 0.28, "intrusive": 1.0},
        pattern="crystals",
        recipe={"lowres": 7, "grain": 0.55, "pink_specks": 11, "black_specks": 9, "quartz": 8},
        accents=("#d8b3aa", "#2d2a28", "#e2d7ca"),
    ),
    Material(
        "limestone", "rock", "Limestone", "Известняк",
        ("#625c4d", "#7c7663", "#969079", "#afa78e", "#c4bca1", "#d8cfb4"),
        "#b2a98f",
        {"hardness": 0.48, "density": 2.55, "weathering": 0.44, "sedimentary": 1.0},
        pattern="strata",
        recipe={"lowres": 5, "grain": 0.18, "band_frequency": 0.75, "fossils": 8, "cracks": 1},
        accents=("#e2d8bd", "#807764", "#6d604c"),
    ),
    Material(
        "sandstone", "rock", "Sandstone", "Песчаник",
        ("#5d4024", "#795530", "#946a3d", "#ae824c", "#c69b61", "#d9b076"),
        "#ac8554",
        {"hardness": 0.56, "density": 2.35, "weathering": 0.48, "sedimentary": 1.0},
        pattern="strata",
        recipe={"lowres": 5, "grain": 0.32, "band_frequency": 0.95, "quartz": 4, "cracks": 1},
        accents=("#e0c18d", "#7e633c"),
    ),
    Material(
        "slate", "rock", "Slate", "Сланец",
        ("#1e272e", "#2d3941", "#3d4b54", "#4e5e67", "#60717a", "#74858c"),
        "#48565f",
        {"hardness": 0.64, "density": 2.75, "weathering": 0.34, "metamorphic": 1.0},
        pattern="foliation",
        recipe={"lowres": 5, "grain": 0.25, "band_frequency": 1.3, "cracks": 2, "veins": 2},
        accents=("#96a7ab", "#263238", "#738489"),
    ),
    Material(
        "basalt", "rock", "Basalt", "Базальт",
        ("#111416", "#1d2225", "#2b3135", "#3a4145", "#4a5154", "#5b6365"),
        "#33393c",
        {"hardness": 0.88, "density": 3.00, "weathering": 0.22, "volcanic": 1.0},
        pattern="columns",
        recipe={"lowres": 6, "grain": 0.28, "columns": 5, "pores": 12},
        accents=("#6d7576", "#090b0c", "#4c5355"),
    ),
    Material(
        "ancient_stone", "rock", "Ancient Stone", "Древний камень",
        ("#19241f", "#273731", "#384b44", "#4b6058", "#5f756b", "#768a7d", "#8e9b88"),
        "#425b53",
        {"hardness": 0.93, "density": 2.90, "weathering": 0.16, "ancient": 1.0},
        pattern="granular",
        recipe={"lowres": 6, "grain": 0.36, "veins": 6, "lichen_specks": 9, "cracks": 2},
        accents=("#8faf99", "#8a7a4d", "#a6b8a2", "#243b34"),
    ),
    Material(
        "corrupted_stone", "rock", "Corrupted Stone", "Искажённый камень",
        ("#17141b", "#26202e", "#372f40", "#493e53", "#5b4d66", "#6e5c76", "#8a5c7b"),
        "#4d4057",
        {"hardness": 0.84, "density": 2.85, "weathering": 0.25, "corruption": 1.0},
        pattern="cracked",
        recipe={"lowres": 6, "grain": 0.30, "crack_width": 0.19, "veins": 10, "mineral_specks": 8},
        accents=("#b87a45", "#8b4e79", "#d39b55", "#30283d"),
    ),
]

SURFACES = [
    Material(
        "river_sand", "surface", "River Sand", "Речной песок",
        ("#7f7058", "#978565", "#ad9874", "#c0aa82", "#d0ba90", "#dfcda5"),
        "#c2ae87",
        {"cover": "sand", "fertility": 0.10, "moisture": 0.38, "drainage": 0.95},
        pattern="ripples",
        recipe={"lowres": 5, "grain": 0.40, "band_frequency": 0.35, "quartz": 6, "pebbles": 2},
        accents=("#eee1c2", "#a58f6a"),
    ),
    Material(
        "wet_silt", "surface", "Wet Silt", "Влажный ил",
        ("#211d18", "#302a21", "#40372b", "#504536", "#615443", "#73654f"),
        "#4d4335",
        {"cover": "silt", "fertility": 0.62, "moisture": 0.98, "drainage": 0.05},
        pattern="granular",
        recipe={"lowres": 5, "grain": 0.20, "wet_patches": 12, "quartz": 2, "roots": 1},
        accents=("#7b6b54", "#2a241c", "#95866d"),
    ),
    Material(
        "stone_chips", "surface", "Stone Chips", "Каменная крошка",
        ("#39352f", "#4f4941", "#655e53", "#7b7264", "#918675", "#a69a87"),
        "#766d60",
        {"cover": "rubble", "fertility": 0.05, "moisture": 0.15, "drainage": 1.0},
        pattern="granular",
        recipe={"lowres": 6, "grain": 0.40, "pebbles": 16, "chips": 11},
        accents=("#b6ad9d", "#8a8072", "#524b42"),
    ),
    Material(
        "forest_litter", "surface", "Forest Litter", "Лесная подстилка",
        ("#21180f", "#322315", "#44301c", "#583e23", "#6c4b2a", "#835a31"),
        "#69482a",
        {"cover": "litter", "fertility": 0.78, "moisture": 0.66, "drainage": 0.40},
        pattern="granular",
        recipe={"lowres": 5, "grain": 0.38, "leaf_litter": 17, "twigs": 5, "moss_specks": 4},
        accents=("#a3652c", "#c58a3e", "#7e4922", "#4b6332", "#5d381c"),
    ),
    Material(
        "moss", "surface", "Moss", "Мох",
        ("#162411", "#23351a", "#324925", "#425d31", "#55723e", "#68874d"),
        "#3e5830",
        {"cover": "moss", "fertility": 0.50, "moisture": 0.90, "drainage": 0.18},
        pattern="granular",
        recipe={"lowres": 5, "grain": 0.46, "clumps": 13, "lichen_specks": 5, "wet_patches": 5},
        accents=("#7d9b58", "#8aa35e", "#1f3017"),
    ),
    Material(
        "dry_earth", "surface", "Dry Earth", "Сухая земля",
        ("#6c5a3f", "#847050", "#9b8562", "#b19a74", "#c7b089", "#dcc7a0"),
        "#b09a77",
        {"cover": "dry", "fertility": 0.32, "moisture": 0.12, "drainage": 0.88},
        pattern="cracked",
        recipe={"lowres": 5, "grain": 0.30, "crack_width": 0.17, "dust_specks": 10, "pebbles": 2},
        accents=("#e6d6b4", "#8b7757", "#5f4d37"),
    ),
    Material(
        "wet_earth", "surface", "Wet Earth", "Влажная земля",
        ("#17130e", "#251d15", "#35291d", "#463728", "#574534", "#695542"),
        "#3a2f24",
        {"cover": "wet", "fertility": 0.54, "moisture": 1.0, "drainage": 0.02},
        pattern="granular",
        recipe={"lowres": 5, "grain": 0.23, "wet_patches": 15, "roots": 1},
        accents=("#7d6a52", "#211a13", "#9a886c"),
    ),
]

SOIL_MATERIALS = SOILS
ROCK_MATERIALS = ROCKS
SURFACE_MATERIALS = SURFACES
ALL_MATERIALS = SOILS + ROCKS + SURFACES
MATERIAL_BY_ID = {material.id: material for material in ALL_MATERIALS}
SOIL_IDS = [material.id for material in SOILS]
ROCK_IDS = [material.id for material in ROCKS]
SURFACE_IDS = [material.id for material in SURFACES]


def _ramp(field_values: np.ndarray, palette: tuple[str, ...], rng: np.random.Generator,
          dither: float = 0.12) -> np.ndarray:
    colors = np.array([_rgb(color) for color in palette], dtype=np.uint8)
    levels = len(colors)
    values = np.clip(field_values + dither * (rng.random(field_values.shape) - 0.5), 0.0, 0.9999)
    indices = np.floor(values * levels).astype(int)
    return colors[indices].astype(np.uint8)


def _band_field(lowres: int, grain: float, frequency: float, diagonal: float = 0.0,
                seed: int = 0) -> np.ndarray:
    yy, xx = np.mgrid[0:16, 0:16].astype(np.float32)
    rng = np.random.default_rng(seed)
    curve = 0.6 * rng.random() * np.sin(xx * 0.5 + rng.random() * 6.0)
    band = 0.5 + 0.5 * np.sin(2.0 * np.pi * (yy * frequency + xx * diagonal + curve))
    smooth = _field(seed + 991, lowres=lowres, grain=grain)
    return np.clip(0.55 * smooth + 0.45 * band, 0.0, 1.0).astype(np.float32)


def _render_texture(material: Material) -> Image.Image:
    seed = zlib.crc32(material.id.encode("utf-8")) & 0xFFFF
    rng = np.random.default_rng(seed)
    recipe = dict(material.recipe)
    lowres = int(recipe.get("lowres", 8))
    grain = float(recipe.get("grain", 0.3))
    palette = material.palette
    accents = [_rgb(c) for c in material.accents] if material.accents else []

    if material.pattern == "strata":
        field_values = _band_field(lowres, grain, float(recipe.get("band_frequency", 0.8)), 0.0, seed)
    elif material.pattern == "ripples":
        field_values = _band_field(lowres, grain, float(recipe.get("band_frequency", 0.5)), 0.0, seed + 41)
    elif material.pattern == "foliation":
        field_values = _band_field(lowres, grain, float(recipe.get("band_frequency", 1.0)), 0.75, seed + 7)
    elif material.pattern == "fibrous":
        yy, xx = np.mgrid[0:16, 0:16].astype(np.float32)
        base = _field(seed, lowres=lowres, grain=grain)
        fibers = 0.5 + 0.5 * np.sin(xx * (0.9 + 0.2 * np.sin(yy * 0.65)) + yy * 0.25)
        field_values = np.clip(0.58 * base + 0.42 * fibers, 0.0, 1.0)
    else:
        field_values = _field(seed, lowres=lowres, grain=grain)

    arr = _ramp(field_values, palette, rng)

    def set_pixel(x, y, rgb_color):
        if 0 <= x < 16 and 0 <= y < 16:
            arr[y, x] = rgb_color

    def find_color(index, fallback=0):
        return accents[index % len(accents)] if accents else _rgb(palette[min(fallback, len(palette) - 1)])

    def scatter_pixels(count, colors):
        for _ in range(count):
            x, y = rng.integers(0, 16, 2)
            set_pixel(x, y, colors[int(rng.integers(0, len(colors)))])

    if recipe.get("litter") or recipe.get("leaf_litter"):
        count = int(recipe.get("litter", 0)) + int(recipe.get("leaf_litter", 0))
        litter_colors = accents if accents else [_rgb(palette[-2]), _rgb(palette[-1])]
        for _ in range(count):
            x = int(rng.integers(0, 15))
            y = int(rng.integers(0, 15))
            base = litter_colors[int(rng.integers(0, len(litter_colors)))]
            set_pixel(x, y, base)
            set_pixel(x + 1, y, tuple(max(0, c - 18) for c in base))
            set_pixel(x, y + 1, tuple(max(0, c - 10) for c in base))
            if rng.random() < 0.45:
                set_pixel(x + 1, y + 1, tuple(min(255, c + 4) for c in base))
    if recipe.get("twigs"):
        for _ in range(int(recipe["twigs"])):
            x = int(rng.integers(0, 12))
            y = int(rng.integers(0, 15))
            length = int(rng.integers(2, 5))
            color = _rgb(palette[0])
            for step in range(length):
                set_pixel(x + step, y + (1 if step % 3 == 2 else 0), color)
    if recipe.get("roots"):
        for _ in range(int(recipe["roots"])):
            x = int(rng.integers(2, 14))
            y = 15
            color = tuple(max(0, c - 8) for c in _rgb(palette[0]))
            for step in range(int(rng.integers(5, 11))):
                set_pixel(x, y, color)
                if step % 2 == 0:
                    x += int(rng.choice([-1, 1]))
                y -= 1
                if y < 0:
                    break
    if recipe.get("pebbles") or recipe.get("chips"):
        pebble_colors = accents if accents else [_rgb(palette[-2]), _rgb(palette[-1])]
        count = int(recipe.get("pebbles", 0)) + int(recipe.get("chips", 0))
        for _ in range(count):
            x = int(rng.integers(0, 15))
            y = int(rng.integers(0, 15))
            size = 2 if rng.random() < 0.65 else 1
            color = pebble_colors[int(rng.integers(0, len(pebble_colors)))]
            for dx in range(size):
                for dy in range(size):
                    set_pixel(x + dx, y + dy, tuple(max(0, c - 12 * (dx + dy)) for c in color))
            set_pixel(x, y, tuple(min(255, c + 18) for c in color))
    if recipe.get("quartz"):
        scatter_pixels(int(recipe["quartz"]), [accents[0] if accents else _rgb(palette[-1])])
    if recipe.get("rust_specks"):
        scatter_pixels(int(recipe["rust_specks"]), [accents[1] if len(accents) > 1 else _rgb(palette[-1])])
    if recipe.get("moss_specks") or recipe.get("lichen_specks"):
        colors = [c for c in accents[-2:]] if accents else [_rgb(palette[-1])]
        scatter_pixels(int(recipe.get("moss_specks", 0)) + int(recipe.get("lichen_specks", 0)), colors)
    if recipe.get("fungal_specks"):
        scatter_pixels(int(recipe["fungal_specks"]), [accents[1] if len(accents) > 1 else _rgb(palette[-1])])
    if recipe.get("mineral_specks") or recipe.get("ash_specks"):
        count = int(recipe.get("mineral_specks", 0)) + int(recipe.get("ash_specks", 0))
        scatter_pixels(count, [accents[0] if accents else _rgb(palette[-1]), _rgb(palette[-1])])
    if recipe.get("clumps"):
        colors = [accents[0] if accents else _rgb(palette[-1]), _rgb(palette[2])]
        for _ in range(int(recipe["clumps"])):
            x = int(rng.integers(0, 15))
            y = int(rng.integers(0, 15))
            color = colors[int(rng.integers(0, len(colors)))]
            set_pixel(x, y, color)
            set_pixel(x + 1, y, color)
            if rng.random() < 0.5:
                set_pixel(x, y + 1, tuple(max(0, c - 20) for c in color))
    if recipe.get("bleach_top"):
        for y in range(0, 5):
            for x in range(16):
                if rng.random() < 0.72 - y * 0.11:
                    ash = accents[0] if accents else _rgb(palette[-1])
                    existing = arr[y, x].astype(np.int16)
                    arr[y, x] = np.clip(0.35 * existing + 0.65 * np.array(ash, dtype=np.int16), 0, 255).astype(np.uint8)
    if recipe.get("wet_patches"):
        for _ in range(int(recipe["wet_patches"])):
            x = int(rng.integers(0, 14))
            y = int(rng.integers(0, 14))
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1)):
                if rng.random() < 0.55:
                    current = arr[y + dy, x + dx].astype(np.int16)
                    darker = np.clip(current * 0.74, 0, 255).astype(np.uint8)
                    arr[y + dy, x + dx] = darker
    if recipe.get("veins"):
        count = int(recipe["veins"])
        vein_palette = accents[:3] if accents else [_rgb(palette[1]), _rgb(palette[-1])]
        for _ in range(count):
            x = int(rng.integers(0, 16))
            y = int(rng.integers(0, 16))
            color = vein_palette[int(rng.integers(0, len(vein_palette)))]
            for _step in range(int(rng.integers(3, 9))):
                set_pixel(x, y, color)
                x += int(rng.choice([-1, 0, 1]))
                y += int(rng.choice([1, 1, 0]))
                if x < 0 or x >= 16 or y >= 16:
                    break
    if recipe.get("cracks") or material.pattern == "cracked":
        cracks = _crack_mask(seed + 711, points=7, width=float(recipe.get("crack_width", 0.2)))
        crack_color = _rgb(palette[0])
        for y, x in zip(*np.where(cracks)):
            arr[y, x] = crack_color
            if x + 1 < 16 and rng.random() < 0.18:
                arr[y, x + 1] = tuple(min(255, c + 18) for c in arr[y, x + 1])
    if recipe.get("pores"):
        for _ in range(int(recipe["pores"])):
            x = int(rng.integers(0, 16))
            y = int(rng.integers(0, 16))
            arr[y, x] = np.clip(arr[y, x].astype(np.int16) * 0.45, 0, 255).astype(np.uint8)
    if recipe.get("columns"):
        columns = int(recipe["columns"])
        xs = sorted(rng.choice(np.arange(1, 15), size=min(columns, 10), replace=False).tolist())
        for x in xs:
            for y in range(16):
                if rng.random() < 0.88:
                    arr[y, x] = np.clip(arr[y, x].astype(np.int16) * 0.52, 0, 255).astype(np.uint8)
        for _ in range(3):
            y = int(rng.integers(2, 14))
            x0 = int(rng.integers(0, 8))
            arr[y, x0:x0 + int(rng.integers(3, 8))] = np.clip(arr[y, x0:x0 + 1].astype(np.int16) * 0.62, 0, 255).astype(np.uint8)
    if recipe.get("crystals") or material.pattern == "crystals":
        for _ in range(30):
            x = int(rng.integers(0, 16))
            y = int(rng.integers(0, 16))
            color = accents[int(rng.integers(0, len(accents)))] if accents else _rgb(palette[-1])
            arr[y, x] = color
    if recipe.get("fossils"):
        for _ in range(int(recipe["fossils"])):
            x = int(rng.integers(1, 14))
            y = int(rng.integers(1, 14))
            color = accents[0] if accents else _rgb(palette[-1])
            for dx, dy in ((0, 1), (1, 0), (2, 1), (1, 2)):
                set_pixel(x + dx, y + dy, color)
            set_pixel(x + 1, y + 1, _rgb(palette[1]))

    # Fine grain keeps the 16x16 texture from looking airbrushed.
    noise = rng.normal(0.0, 4.0, (16, 16, 1)).astype(np.float32)
    arr = np.clip(arr.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").convert("RGBA")


def generate_material_textures(output_dir: str | Path) -> list[Path]:
    output_dir = Path(output_dir)
    texture_dir = output_dir / "textures" / "blocks"
    texture_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for material in ALL_MATERIALS:
        image = _render_texture(material)
        path = texture_dir / f"{material.id}.png"
        image.save(path)
        written.append(path)
    return written


def export_material_catalog(output_dir: str | Path) -> dict:
    output_dir = Path(output_dir)
    exports_dir = output_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)
    materials = [material.to_export() for material in ALL_MATERIALS]
    summary = {
        "counts": {"soils": len(SOILS), "rocks": len(ROCKS), "surfaces": len(SURFACES), "total": len(ALL_MATERIALS)},
        "materials": materials,
    }
    (exports_dir / "materials.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    fields = ["id", "kind", "name_en", "name_ru", "namespaced_id", "map_color", "texture"]
    with (exports_dir / "materials.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for item in materials:
            writer.writerow(item)
    return summary

