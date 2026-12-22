#!/usr/bin/env python3
"""Generate the assets and worldgen data for the Ordinary Plain biome.

Run from the repository root:
    python tools/generate_biome_assets.py

Vanilla oak assets are used as structural templates for the custom wood sets.
The script expects the Minecraft 1.20.1 client-extra jar in the local Gradle
cache (override with MC_CLIENT_JAR).
"""

from __future__ import annotations

import copy
import io
import json
import math
import os
import random
import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "src" / "main" / "resources"
ASSETS = RES / "assets" / "ancientdark"
DATA = RES / "data" / "ancientdark"
BLOCK_TEX = ASSETS / "textures" / "block"
ITEM_TEX = ASSETS / "textures" / "item"

DEFAULT_MC_JAR = Path(r"C:\Users\user\.gradle\caches\forge_gradle\minecraft_repo\versions\1.20.1\client-extra.jar")
MC_JAR = Path(os.environ.get("MC_CLIENT_JAR", str(DEFAULT_MC_JAR)))
if not MC_JAR.exists():
    raise SystemExit(f"Minecraft client-extra jar not found: {MC_JAR}")
ZIP = zipfile.ZipFile(MC_JAR)


SPECIES = [
    {
        "id": "yew", "ru": "тис", "en": "Yew",
        "bark": ["#1a110d", "#2a1c14", "#3d2b1f", "#523b2b", "#684d37"],
        "wood": ["#4e2e1b", "#6a4028", "#875433", "#a46a42", "#bd8357"],
        "leaves": ["#152211", "#1d3118", "#28441f", "#335429", "#3f6632"],
        "berries": ["#a83228", "#d64b36"],
        "canopy": (5.2, 4.3, 6.1),
        "tree": {
            "primary": ("yew_tree", "fancy", 4, 3, 2, 2, 2, 3, (19, 1)),
            "alternate": ("yew_tree_old", "fancy", 6, 3, 2, 3, 3, 4, (39, 1)),
        },
    },
    {
        "id": "poplar", "ru": "тополь", "en": "Poplar",
        "bark": ["#403d35", "#5d594e", "#777367", "#8f8b7c", "#a09c8d"],
        "wood": ["#8c7959", "#ad966f", "#c8b28a", "#ddc8a0", "#ead7b2"],
        "leaves": ["#294a28", "#365f31", "#47763c", "#59894a", "#70a05a"],
        "berries": [],
        "canopy": (4.0, 6.0, 6.5),
        "tree": {
            "primary": ("poplar_tree", "straight", 9, 2, 2, 2, 0, 4, (19, 1)),
            "alternate": ("poplar_tree_tall", "straight", 12, 3, 2, 2, 0, 5, (39, 1)),
        },
    },
    {
        "id": "alder", "ru": "ольха", "en": "Alder",
        "bark": ["#211c18", "#352e28", "#4a4138", "#5e5348", "#716558"],
        "wood": ["#5d422d", "#7e5d42", "#9a7658", "#b49170", "#c6a685"],
        "leaves": ["#182e20", "#243f2d", "#32533a", "#406648", "#4f7955"],
        "berries": [],
        "canopy": (5.3, 4.7, 6.0),
        "tree": {
            "primary": ("alder_tree", "fancy", 5, 3, 2, 2, 2, 4, (19, 1)),
            "alternate": ("alder_tree_wide", "fancy", 6, 4, 2, 3, 3, 4, (39, 1)),
        },
    },
    {
        "id": "rowan", "ru": "рябина", "en": "Rowan",
        "bark": ["#38322a", "#51493d", "#675e50", "#7e7462", "#938873"],
        "wood": ["#806143", "#a37e59", "#c09b72", "#d7b68d", "#e6caa4"],
        "leaves": ["#2a4d29", "#3b6439", "#4e7b45", "#618f52", "#79a764"],
        "berries": ["#c65422", "#e77a2c", "#f29a36"],
        "canopy": (4.7, 4.8, 6.0),
        "tree": {
            "primary": ("rowan_tree", "straight", 5, 2, 2, 2, 0, 3, (19, 1)),
            "alternate": ("rowan_tree_old", "straight", 8, 2, 1, 2, 0, 4, (39, 1)),
        },
    },
]

SPECIES_BY_ID = {species["id"]: species for species in SPECIES}

PLANTS = [
    ("feather_grass", "Ковыль", "Feather Grass"),
    ("blue_sedge", "Сизый ситник", "Blue Sedge"),
    ("golden_fescue", "Золотистая овсяница", "Golden Fescue"),
    ("crimson_clover", "Алый клевер", "Crimson Clover"),
]
PLANT_IDS = [plant[0] for plant in PLANTS]
PLANT_RU = {plant[0]: plant[1] for plant in PLANTS}
PLANT_EN = {plant[0]: plant[2] for plant in PLANTS}

WOOD_PARTS = [
    "log", "wood", "stripped_log", "stripped_wood", "planks", "leaves", "sapling",
    "stairs", "slab", "fence", "fence_gate", "pressure_plate", "button", "door", "trapdoor",
]

WOOD_RU = {
    "yew": [
        "Тисовое бревно", "Тисовая древесина", "Обтёсанное тисовое бревно", "Обтёсанная тисовая древесина",
        "Тисовые доски", "Тисовая листва", "Саженец тиса", "Тисовая лестница", "Тисовая плита",
        "Тисовый забор", "Тисовые ворота", "Тисовая нажимная плита", "Тисовая кнопка", "Тисовая дверь",
        "Тисовый люк",
    ],
    "poplar": [
        "Тополиное бревно", "Тополиная древесина", "Обтёсанное тополиное бревно", "Обтёсанная тополиная древесина",
        "Тополиные доски", "Тополиная листва", "Саженец тополя", "Тополиная лестница", "Тополиная плита",
        "Тополиный забор", "Тополиные ворота", "Тополиная нажимная плита", "Тополиная кнопка", "Тополиная дверь",
        "Тополиный люк",
    ],
    "alder": [
        "Ольховое бревно", "Ольховая древесина", "Обтёсанное ольховое бревно", "Обтёсанная ольховая древесина",
        "Ольховые доски", "Ольховая листва", "Саженец ольхи", "Ольховая лестница", "Ольховая плита",
        "Ольховый забор", "Ольховые ворота", "Ольховая нажимная плита", "Ольховая кнопка", "Ольховая дверь",
        "Ольховый люк",
    ],
    "rowan": [
        "Рябиновое бревно", "Рябиновая древесина", "Обтёсанное рябиновое бревно", "Обтёсанная рябиновая древесина",
        "Рябиновые доски", "Рябиновая листва", "Саженец рябины", "Рябиновая лестница", "Рябиновая плита",
        "Рябиновый забор", "Рябиновые ворота", "Рябиновая нажимная плита", "Рябиновая кнопка", "Рябиновая дверь",
        "Рябиновый люк",
    ],
}

WOOD_EN = {
    "yew": [
        "Yew Log", "Yew Wood", "Stripped Yew Log", "Stripped Yew Wood", "Yew Planks", "Yew Leaves",
        "Yew Sapling", "Yew Stairs", "Yew Slab", "Yew Fence", "Yew Fence Gate", "Yew Pressure Plate",
        "Yew Button", "Yew Door", "Yew Trapdoor",
    ],
    "poplar": [
        "Poplar Log", "Poplar Wood", "Stripped Poplar Log", "Stripped Poplar Wood", "Poplar Planks",
        "Poplar Leaves", "Poplar Sapling", "Poplar Stairs", "Poplar Slab", "Poplar Fence",
        "Poplar Fence Gate", "Poplar Pressure Plate", "Poplar Button", "Poplar Door", "Poplar Trapdoor",
    ],
    "alder": [
        "Alder Log", "Alder Wood", "Stripped Alder Log", "Stripped Alder Wood", "Alder Planks",
        "Alder Leaves", "Alder Sapling", "Alder Stairs", "Alder Slab", "Alder Fence",
        "Alder Fence Gate", "Alder Pressure Plate", "Alder Button", "Alder Door", "Alder Trapdoor",
    ],
    "rowan": [
        "Rowan Log", "Rowan Wood", "Stripped Rowan Log", "Stripped Rowan Wood", "Rowan Planks",
        "Rowan Leaves", "Rowan Sapling", "Rowan Stairs", "Rowan Slab", "Rowan Fence",
        "Rowan Fence Gate", "Rowan Pressure Plate", "Rowan Button", "Rowan Door", "Rowan Trapdoor",
    ],
}


def rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


for species in SPECIES:
    species["bark_rgb"] = [rgb(c) for c in species["bark"]]
    species["wood_rgb"] = [rgb(c) for c in species["wood"]]
    species["leaves_rgb"] = [rgb(c) for c in species["leaves"]]
    species["berries_rgb"] = [rgb(c) for c in species["berries"]]


def clamp(value: float) -> int:
    return max(0, min(255, int(value)))


def shade(color, delta):
    return tuple(clamp(c + delta) for c in color)


def mix(a, b, t):
    return tuple(clamp(a[i] * (1 - t) + b[i] * t) for i in range(3))


def jitter(color, rng, amount):
    return shade(color, rng.randint(-amount, amount))


def setp(img, x, y, color, alpha=255):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), color + (alpha,))


def line(img, x0, y0, x1, y1, color, alpha=255):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        x = round(x0 + (x1 - x0) * i / steps)
        y = round(y0 + (y1 - y0) * i / steps)
        setp(img, x, y, color, alpha)


def save_block(img, name):
    BLOCK_TEX.mkdir(parents=True, exist_ok=True)
    img.convert("RGBA").save(BLOCK_TEX / f"{name}.png")


def save_item(img, name):
    ITEM_TEX.mkdir(parents=True, exist_ok=True)
    img.convert("RGBA").save(ITEM_TEX / f"{name}.png")


def make_soil(rng):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    palette = [(64, 47, 33), (76, 56, 39), (56, 41, 30), (89, 67, 47), (70, 51, 36)]
    for y in range(16):
        for x in range(16):
            c = jitter(rng.choice(palette), rng, 4)
            setp(img, x, y, c)
    for _ in range(4):
        x, y = rng.randrange(14), rng.randrange(14)
        stone = (115, 103, 86) if rng.random() < 0.5 else (91, 81, 67)
        setp(img, x, y, stone)
        setp(img, x + 1, y, shade(stone, 7))
        setp(img, x, y + 1, shade(stone, -10))
    for _ in range(3):
        x, y = rng.randrange(4, 12), rng.randrange(3, 13)
        line(img, x, y, x + rng.randint(2, 4), y + rng.randint(1, 3), (42, 30, 22))
    return img


def make_grass_top(rng):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    palette = [(83, 99, 58), (72, 89, 50), (93, 109, 64), (65, 81, 46), (103, 119, 71), (88, 98, 59)]
    weights = [3, 3, 2, 2, 1, 2]
    for y in range(16):
        for x in range(16):
            c = rng.choices(palette, weights=weights, k=1)[0]
            setp(img, x, y, jitter(c, rng, 5))
    for _ in range(14):
        x, y = rng.randrange(16), rng.randrange(16)
        setp(img, x, y, shade((125, 139, 86), rng.randint(-8, 6)))
        if rng.random() < 0.5:
            setp(img, (x + 1) % 16, y, (77, 93, 52))
    return img


def make_log_side(species):
    rng = random.Random(f"{species['id']}-log-side")
    pal = species["bark_rgb"]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    fissures = set(rng.sample(range(1, 15), 3))
    for y in range(16):
        for x in range(16):
            base = pal[1 + ((x * 3 + y // 5) % 2)]
            d = rng.randint(-6, 6)
            if x in fissures and rng.random() < 0.9:
                base = pal[0]
                d = rng.randint(-2, 3)
            elif (x - 1) in fissures or (x + 1) in fissures:
                d += 8
            setp(img, x, y, shade(base, d))
    for _ in range(2):
        y = rng.randrange(2, 14)
        x0 = rng.randrange(0, 10)
        for x in range(x0, min(16, x0 + rng.randint(3, 6))):
            setp(img, x, y, pal[0])
    if species["id"] in ("alder", "yew"):
        for _ in range(10):
            x, y = rng.randrange(16), rng.randrange(11, 16)
            setp(img, x, y, jitter((55, 83, 54), rng, 7))
    return img


def make_log_top(species, stripped=False):
    rng = random.Random(f"{species['id']}-log-top-{stripped}")
    pal = species["wood_rgb"] if stripped else species["bark_rgb"]
    wood = species["wood_rgb"]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            r = math.hypot(dx, dy)
            if not stripped and r > 6.9:
                c = pal[1 + ((x + y) % 3) % 2]
            else:
                ring = int(r * 1.4)
                c = wood[2] if ring % 2 == 0 else wood[3]
                if r < 1.1:
                    c = wood[1]
                if stripped and r > 7.2:
                    c = wood[1]
            setp(img, x, y, jitter(c, rng, 5))
    for angle in (0.35, 2.25, 4.15):
        x, y = 7, 7
        for step in range(6):
            x = round(7.5 + math.cos(angle) * step)
            y = round(7.5 + math.sin(angle) * step)
            if 0 <= x < 16 and 0 <= y < 16:
                setp(img, x, y, wood[0])
    return img


def make_stripped_side(species):
    rng = random.Random(f"{species['id']}-stripped-side")
    wood = species["wood_rgb"]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    columns = [wood[1 + ((x * 5) % 3)] for x in range(16)]
    for y in range(16):
        for x in range(16):
            c = jitter(columns[x], rng, 6)
            if rng.random() < 0.13:
                c = shade(c, rng.choice([-10, 9]))
            setp(img, x, y, c)
    for _ in range(4):
        x = rng.randrange(2, 14)
        y0 = rng.randrange(1, 11)
        line(img, x, y0, x, y0 + rng.randint(2, 5), wood[0])
    kx, ky = rng.randrange(4, 12), rng.randrange(4, 12)
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        setp(img, kx + dx, ky + dy, wood[0] if (dx + dy) % 2 == 0 else wood[1])
    return img


def make_planks(species):
    rng = random.Random(f"{species['id']}-planks")
    wood = species["wood_rgb"]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    joints = [3, 11, 6, 13]
    for y in range(16):
        board, row = divmod(y, 4)
        for x in range(16):
            c = wood[2] if board % 2 == 0 else shade(wood[2], -5)
            c = jitter(c, rng, 5)
            if row == 3:
                c = jitter(wood[0], rng, 2)
            elif row == 0:
                c = shade(c, 9)
            if x == joints[board]:
                c = jitter(wood[0], rng, 2)
            if (x * 7 + board * 11 + row * 3) % 13 == 0 and row != 3 and x != joints[board]:
                c = shade(c, -6)
            setp(img, x, y, c)
    return img


def make_leaves(species):
    rng = random.Random(f"{species['id']}-leaves")
    pal = species["leaves_rgb"]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    weights = [2, 4, 5, 4, 2]
    for cy in range(0, 16, 2):
        for cx in range(0, 16, 2):
            base = rng.choices(pal, weights=weights, k=1)[0]
            for dy in range(2):
                for dx in range(2):
                    c = jitter(base, rng, 6)
                    if (cx + dx + cy + dy) % 5 == 0:
                        c = shade(c, 10)
                    setp(img, cx + dx, cy + dy, c)
    berries = species["berries_rgb"]
    if berries:
        for _ in range(4):
            bx, by = rng.randrange(1, 14), rng.randrange(1, 14)
            setp(img, bx, by, berries[0])
            setp(img, bx + 1, by, berries[1])
            setp(img, bx, by + 1, berries[1])
    return img


def make_sapling(species):
    rng = random.Random(f"{species['id']}-sapling")
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    pal = species["leaves_rgb"]
    rx, ry, cy = species["canopy"]
    for y in range(16):
        for x in range(16):
            nx, ny = (x - 7.5) / rx, (y - cy) / ry
            if nx * nx + ny * ny <= 1.0 and rng.random() < 0.86:
                base = rng.choice(pal)
                c = jitter(base, rng, 6)
                if y <= cy:
                    c = shade(c, 6)
                else:
                    c = shade(c, -6)
                setp(img, x, y, c)
    for y in range(10, 16):
        setp(img, 7, y, jitter(species["bark_rgb"][1], rng, 4))
        setp(img, 8, y, jitter(species["bark_rgb"][2], rng, 4))
    line(img, 7, 11, 5, 9, species["bark_rgb"][1])
    line(img, 8, 10, 10, 8, species["bark_rgb"][2])
    berries = species["berries_rgb"]
    if berries:
        for _ in range(4):
            bx, by = rng.randrange(3, 12), rng.randrange(2, 10)
            if img.getpixel((bx, by))[3] != 0:
                setp(img, bx, by, berries[0])
                setp(img, bx + 1, by, berries[1])
    return img


def make_door(species):
    rng = random.Random(f"{species['id']}-door")
    wood = species["wood_rgb"]
    metal = [(43, 48, 50), (77, 85, 87), (24, 27, 29)]

    def fill_door(img, top):
        for y in range(16):
            for x in range(16):
                c = jitter(wood[2], rng, 5)
                if x in (0, 15) or y in (0, 15) or x == 7:
                    c = jitter(wood[0], rng, 2)
                setp(img, x, y, c)
        if top:
            for y in range(2, 8):
                for x in range(4, 12):
                    img.putpixel((x, y), (0, 0, 0, 0))
            for x in range(3, 13):
                setp(img, x, 1, wood[0])
                setp(img, x, 8, wood[0])
            for y in range(2, 8):
                setp(img, 3, y, wood[0])
                setp(img, 12, y, wood[0])
                for x in (7, 8):
                    setp(img, x, y, wood[0])
            for x in range(4, 12):
                setp(img, x, 4, wood[0])
            for y in (2, 3):
                for x in (1, 2):
                    setp(img, x, y, metal[1] if y == 2 else metal[0])
            for x in range(1, 15):
                setp(img, x, 9, mix(wood[1], metal[0], 0.35))
        else:
            for y in (2, 3, 11, 12):
                for x in range(1, 15):
                    setp(img, x, y, jitter(metal[1] if y in (2, 11) else metal[0], rng, 4))
            for x in (11, 12):
                for y in (6, 7, 8):
                    setp(img, x, y, metal[0] if y != 7 else metal[1])
            for y in (2, 3, 12, 13):
                for x in (1, 2):
                    setp(img, x, y, metal[1])
        return img

    top = fill_door(Image.new("RGBA", (16, 16), (0, 0, 0, 0)), True)
    bottom = fill_door(Image.new("RGBA", (16, 16), (0, 0, 0, 0)), False)

    item = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(1, 16):
        for x in range(4, 12):
            c = jitter(wood[2], rng, 5)
            if x in (4, 11) or y in (1, 15):
                c = wood[0]
            setp(item, x, y, c)
    for y in range(3, 7):
        for x in range(6, 10):
            setp(item, x, y, (48, 58, 61) if (x + y) % 3 else (83, 99, 103))
    setp(item, 9, 9, metal[1])
    setp(item, 9, 10, metal[0])
    return top, bottom, item


def make_trapdoor(species):
    rng = random.Random(f"{species['id']}-trapdoor")
    wood = species["wood_rgb"]
    metal = [(43, 48, 50), (77, 85, 87)]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    for y in range(16):
        for x in range(16):
            c = jitter(wood[2], rng, 5)
            if x in (0, 15) or y in (0, 15) or x in (7, 8) or y in (7, 8):
                c = wood[0]
            elif y % 3 == 0:
                c = shade(c, -5)
            setp(img, x, y, c)
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        setp(img, x, y, metal[1])
        setp(img, x, y + 1, metal[0])
    for x in range(3, 13, 3):
        setp(img, x, 1, metal[0])
        setp(img, x, 14, metal[0])
    return img


def make_plant(kind):
    rng = random.Random(f"plant-{kind}")
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    if kind == "feather_grass":
        stems = [(2, 0, 9), (4, -1, 4), (7, 0, 7), (10, 1, 3), (12, -1, 8), (14, 0, 5)]
        stem_palette = [(93, 111, 73), (119, 137, 92), (75, 92, 58)]
        tips = [(207, 198, 165), (230, 222, 192), (180, 169, 137)]
        for base_x, shift, top_y in stems:
            for y in range(top_y, 16):
                t = (y - top_y) / max(1, 15 - top_y)
                x = round(base_x + shift * t)
                setp(img, x, y, rng.choice(stem_palette))
            tx = base_x + shift
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (2, 0), (-2, 1)):
                if rng.random() < 0.8:
                    setp(img, tx + dx, top_y + dy, rng.choice(tips))
        for base_x in (5, 9, 12):
            line(img, base_x, 15, base_x + rng.choice([-2, 2]), 11, rng.choice(stem_palette))
    elif kind == "blue_sedge":
        stems = [(2, 0, 8), (5, -1, 5), (8, 0, 9), (11, 1, 4), (13, -1, 7)]
        stem_palette = [(57, 99, 94), (79, 124, 116), (43, 76, 73)]
        heads = [(102, 76, 46), (132, 100, 60)]
        for base_x, shift, top_y in stems:
            for y in range(top_y, 16):
                t = (y - top_y) / max(1, 15 - top_y)
                setp(img, round(base_x + shift * t), y, rng.choice(stem_palette))
            tx = base_x + shift
            for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 1)):
                if rng.random() < 0.75:
                    setp(img, tx + dx, top_y + dy, rng.choice(heads))
        for base_x in (4, 7, 10, 12):
            line(img, base_x, 15, base_x + rng.choice([-1, 1, 2]), 10, rng.choice(stem_palette))
    elif kind == "golden_fescue":
        stems = [(2, 0, 7), (5, 1, 4), (8, -1, 8), (11, 0, 3), (13, 1, 6)]
        stem_palette = [(104, 119, 56), (130, 144, 67), (80, 95, 44)]
        tips = [(196, 169, 74), (219, 192, 91), (163, 137, 59)]
        for base_x, shift, top_y in stems:
            for y in range(top_y, 16):
                t = (y - top_y) / max(1, 15 - top_y)
                setp(img, round(base_x + shift * t), y, rng.choice(stem_palette))
            tx = base_x + shift
            for dx, dy in ((0, 0), (1, 1), (-1, 0), (0, 2), (1, 0)):
                if rng.random() < 0.8:
                    setp(img, tx + dx, top_y + dy, rng.choice(tips))
        for base_x in (4, 7, 9, 12):
            line(img, base_x, 15, base_x + rng.choice([-2, 1, 2]), 11, rng.choice(stem_palette))
    elif kind == "crimson_clover":
        leaf_palette = [(37, 67, 42), (52, 87, 54), (68, 106, 66), (84, 122, 79)]
        leaf_centers = [(3, 10), (8, 12), (12, 9), (5, 13), (11, 13)]
        for cx, cy in leaf_centers:
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)):
                if rng.random() < 0.82:
                    setp(img, cx + dx, cy + dy, rng.choice(leaf_palette))
        for base_x, top_x, top_y in ((3, 3, 6), (8, 7, 4), (12, 12, 6)):
            for y in range(top_y, 16):
                t = (y - top_y) / max(1, 15 - top_y)
                setp(img, round(base_x + (top_x - base_x) * t), y, (48, 80, 50))
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (1, 1), (-1, 1)):
                if rng.random() < 0.7:
                    setp(img, top_x + dx, top_y + dy, rng.choice([(143, 36, 48), (176, 50, 60), (198, 73, 77)]))
        for x, y in ((2, 15), (4, 14), (9, 15), (13, 14)):
            setp(img, x, y, leaf_palette[1])
    return img


def make_textures():
    BLOCK_TEX.mkdir(parents=True, exist_ok=True)
    ITEM_TEX.mkdir(parents=True, exist_ok=True)
    soil = make_soil(random.Random("plain-soil"))
    grass_top = make_grass_top(random.Random("plain-grass-top"))
    save_block(soil, "plain_soil")
    save_block(grass_top, "plain_grass_block_top")

    side = soil.copy()
    rng = random.Random("plain-grass-side")
    grass_palette = [(83, 99, 58), (72, 89, 50), (93, 109, 64), (65, 81, 46), (103, 119, 71)]
    for x in range(16):
        depth = rng.choice([3, 3, 4, 4, 5])
        for y in range(depth):
            setp(side, x, y, jitter(rng.choice(grass_palette), rng, 5))
        if rng.random() < 0.55:
            setp(side, x, depth, shade(rng.choice(grass_palette), -8))
        if rng.random() < 0.25:
            setp(side, x, depth + 1, shade(rng.choice(grass_palette), -17))
    save_block(side, "plain_grass_block_side")

    for species in SPECIES:
        sid = species["id"]
        save_block(make_log_side(species), f"{sid}_log")
        save_block(make_log_top(species, False), f"{sid}_log_top")
        save_block(make_log_top(species, True), f"stripped_{sid}_log_top")
        save_block(make_stripped_side(species), f"stripped_{sid}_log")
        save_block(make_planks(species), f"{sid}_planks")
        save_block(make_leaves(species), f"{sid}_leaves")
        save_block(make_sapling(species), f"{sid}_sapling")
        door_top, door_bottom, door_item = make_door(species)
        save_block(door_top, f"{sid}_door_top")
        save_block(door_bottom, f"{sid}_door_bottom")
        save_item(door_item, f"{sid}_door")
        save_block(make_trapdoor(species), f"{sid}_trapdoor")

    for kind in PLANT_IDS:
        save_block(make_plant(kind), kind)

    # A small preview sheet for humans; not shipped to Minecraft.
    preview_dir = ROOT / "art" / "biome"
    preview_dir.mkdir(parents=True, exist_ok=True)
    sheet_items = [
        ("plain_grass_block_top", Image.open(BLOCK_TEX / "plain_grass_block_top.png")),
        ("plain_grass_block_side", Image.open(BLOCK_TEX / "plain_grass_block_side.png")),
        ("plain_soil", Image.open(BLOCK_TEX / "plain_soil.png")),
        ("feather_grass", Image.open(BLOCK_TEX / "feather_grass.png")),
        ("blue_sedge", Image.open(BLOCK_TEX / "blue_sedge.png")),
        ("golden_fescue", Image.open(BLOCK_TEX / "golden_fescue.png")),
        ("crimson_clover", Image.open(BLOCK_TEX / "crimson_clover.png")),
    ]
    for species in SPECIES:
        sid = species["id"]
        sheet_items.extend([
            (f"{sid}_log", Image.open(BLOCK_TEX / f"{sid}_log.png")),
            (f"{sid}_log_top", Image.open(BLOCK_TEX / f"{sid}_log_top.png")),
            (f"{sid}_planks", Image.open(BLOCK_TEX / f"{sid}_planks.png")),
            (f"{sid}_leaves", Image.open(BLOCK_TEX / f"{sid}_leaves.png")),
            (f"{sid}_sapling", Image.open(BLOCK_TEX / f"{sid}_sapling.png")),
        ])
    cols, cell = 5, 16 * 8 + 24
    rows = (len(sheet_items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 20)), (18, 22, 25))
    draw = ImageDraw.Draw(sheet)
    for index, (label, texture) in enumerate(sheet_items):
        x = (index % cols) * cell + 12
        y = (index // cols) * (cell + 20) + 8
        sheet.paste(texture.convert("RGB").resize((128, 128), Image.Resampling.NEAREST), (x, y))
        draw.text((x, y + 132), label, fill=(210, 220, 214))
    sheet.save(preview_dir / "plain_textures.png")


def read_zip_text(path):
    return ZIP.read(path).decode("utf-8")


def read_zip_json(path):
    return json.loads(read_zip_text(path))


def write_json(relative_path, value):
    path = RES / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def wood_name(template_name, species_id):
    return template_name.replace("stripped_oak", f"stripped_{species_id}").replace("oak", species_id)


def transform_asset_text(text, species_id):
    text = text.replace("minecraft:block/stripped_oak_", f"ancientdark:block/stripped_{species_id}_")
    text = text.replace("minecraft:item/stripped_oak_", f"ancientdark:item/stripped_{species_id}_")
    text = text.replace("minecraft:block/oak_", f"ancientdark:block/{species_id}_")
    text = text.replace("minecraft:item/oak_", f"ancientdark:item/{species_id}_")
    return text


def transform_id_text(text, species_id):
    text = text.replace("minecraft:stripped_oak_", f"ancientdark:stripped_{species_id}_")
    text = text.replace("minecraft:oak_", f"ancientdark:{species_id}_")
    return text


def write_wood_assets():
    blockstates = [
        "oak_log", "oak_wood", "stripped_oak_log", "stripped_oak_wood", "oak_planks", "oak_leaves",
        "oak_sapling", "oak_stairs", "oak_slab", "oak_fence", "oak_fence_gate", "oak_pressure_plate",
        "oak_button", "oak_door", "oak_trapdoor",
    ]
    block_models = [
        "oak_log", "oak_log_horizontal", "oak_wood", "stripped_oak_log", "stripped_oak_log_horizontal",
        "stripped_oak_wood", "oak_planks", "oak_leaves", "oak_sapling",
        "oak_stairs", "oak_stairs_inner", "oak_stairs_outer", "oak_slab", "oak_slab_top",
        "oak_fence_post", "oak_fence_side", "oak_fence_inventory",
        "oak_fence_gate", "oak_fence_gate_open", "oak_fence_gate_wall", "oak_fence_gate_wall_open",
        "oak_pressure_plate", "oak_pressure_plate_down", "oak_button", "oak_button_pressed",
        "oak_button_inventory", "oak_door_bottom_left", "oak_door_bottom_left_open",
        "oak_door_bottom_right", "oak_door_bottom_right_open", "oak_door_top_left",
        "oak_door_top_left_open", "oak_door_top_right", "oak_door_top_right_open",
        "oak_trapdoor_bottom", "oak_trapdoor_top", "oak_trapdoor_open",
    ]
    item_models = [
        "oak_log", "oak_wood", "stripped_oak_log", "stripped_oak_wood", "oak_planks", "oak_leaves",
        "oak_sapling", "oak_stairs", "oak_slab", "oak_fence", "oak_fence_gate", "oak_pressure_plate",
        "oak_button", "oak_door", "oak_trapdoor",
    ]
    recipes = [
        "oak_planks", "oak_wood", "oak_stairs", "oak_slab", "oak_fence", "oak_fence_gate",
        "oak_pressure_plate", "oak_button", "oak_door", "oak_trapdoor",
    ]
    loot = [
        "oak_log", "oak_wood", "stripped_oak_log", "stripped_oak_wood", "oak_planks", "oak_leaves",
        "oak_sapling", "oak_stairs", "oak_slab", "oak_fence", "oak_fence_gate", "oak_pressure_plate",
        "oak_button", "oak_door", "oak_trapdoor",
    ]

    for species in SPECIES:
        sid = species["id"]
        for template in blockstates:
            text = transform_asset_text(read_zip_text(f"assets/minecraft/blockstates/{template}.json"), sid)
            path = ROOT / "src" / "main" / "resources" / "assets" / "ancientdark" / "blockstates" / f"{wood_name(template, sid)}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        for template in block_models:
            text = transform_asset_text(read_zip_text(f"assets/minecraft/models/block/{template}.json"), sid)
            path = ROOT / "src" / "main" / "resources" / "assets" / "ancientdark" / "models" / "block" / f"{wood_name(template, sid)}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        for template in item_models:
            text = transform_asset_text(read_zip_text(f"assets/minecraft/models/item/{template}.json"), sid)
            path = ROOT / "src" / "main" / "resources" / "assets" / "ancientdark" / "models" / "item" / f"{wood_name(template, sid)}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        for template in recipes:
            text = transform_id_text(read_zip_text(f"data/minecraft/recipes/{template}.json"), sid)
            path = ROOT / "src" / "main" / "resources" / "data" / "ancientdark" / "recipes" / f"{wood_name(template, sid)}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        for template in loot:
            text = transform_id_text(read_zip_text(f"data/minecraft/loot_tables/blocks/{template}.json"), sid)
            path = ROOT / "src" / "main" / "resources" / "data" / "ancientdark" / "loot_tables" / "blocks" / f"{wood_name(template, sid)}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")


def write_custom_block_assets():
    write_json("assets/ancientdark/blockstates/plain_grass_block.json", {
        "variants": {
            "snowy=false": {"model": "ancientdark:block/plain_grass_block"},
            "snowy=true": {"model": "ancientdark:block/plain_grass_block"},
        }
    })
    write_json("assets/ancientdark/models/block/plain_grass_block.json", {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {
            "top": "ancientdark:block/plain_grass_block_top",
            "bottom": "ancientdark:block/plain_soil",
            "side": "ancientdark:block/plain_grass_block_side",
        },
    })
    write_json("assets/ancientdark/models/item/plain_grass_block.json", {
        "parent": "ancientdark:block/plain_grass_block",
    })
    write_json("assets/ancientdark/blockstates/plain_soil.json", {
        "variants": {"": {"model": "ancientdark:block/plain_soil"}}
    })
    write_json("assets/ancientdark/models/block/plain_soil.json", {
        "parent": "minecraft:block/cube_all",
        "textures": {"all": "ancientdark:block/plain_soil"},
    })
    write_json("assets/ancientdark/models/item/plain_soil.json", {
        "parent": "ancientdark:block/plain_soil",
    })
    for plant in PLANT_IDS:
        write_json(f"assets/ancientdark/blockstates/{plant}.json", {
            "variants": {"": {"model": f"ancientdark:block/{plant}"}}
        })
        write_json(f"assets/ancientdark/models/block/{plant}.json", {
            "parent": "minecraft:block/cross",
            "textures": {"cross": f"ancientdark:block/{plant}"},
        })
        write_json(f"assets/ancientdark/models/item/{plant}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"ancientdark:block/{plant}"},
        })

    grass_loot = transform_loot_block(
        read_zip_text("data/minecraft/loot_tables/blocks/grass_block.json"),
        "ancientdark:plain_grass_block",
        {"minecraft:grass_block": "ancientdark:plain_grass_block", "minecraft:dirt": "ancientdark:plain_soil"},
    )
    write_text("data/ancientdark/loot_tables/blocks/plain_grass_block.json", grass_loot)
    soil_loot = transform_loot_block(
        read_zip_text("data/minecraft/loot_tables/blocks/dirt.json"),
        "ancientdark:plain_soil",
        {"minecraft:dirt": "ancientdark:plain_soil"},
    )
    write_text("data/ancientdark/loot_tables/blocks/plain_soil.json", soil_loot)
    for plant in PLANT_IDS:
        write_json(f"data/ancientdark/loot_tables/blocks/{plant}.json", {
            "type": "minecraft:block",
            "pools": [{
                "bonus_rolls": 0.0,
                "entries": [{
                    "type": "minecraft:item",
                    "name": f"ancientdark:{plant}",
                }],
                "rolls": 1.0,
            }],
        })


def write_text(relative_path, text):
    path = RES / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def transform_loot_block(text, new_block, replacements):
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def write_tree_features():
    simple = read_zip_json("data/minecraft/worldgen/configured_feature/oak.json")
    fancy = read_zip_json("data/minecraft/worldgen/configured_feature/fancy_oak.json")

    for species in SPECIES:
        sid = species["id"]
        for variant_key in ("primary", "alternate"):
            feature_name, shape, base, rand_a, rand_b, radius, offset, foliage_height, weights = species["tree"][variant_key]
            template = copy.deepcopy(fancy if shape == "fancy" else simple)
            config = template["config"]
            config["dirt_provider"]["state"]["Name"] = "ancientdark:plain_soil"
            config["trunk_provider"]["state"]["Name"] = f"ancientdark:{sid}_log"
            config["trunk_provider"]["state"]["Properties"] = {"axis": "y"}
            config["foliage_provider"]["state"]["Name"] = f"ancientdark:{sid}_leaves"
            config["foliage_provider"]["state"]["Properties"] = {
                "distance": "7",
                "persistent": "false",
                "waterlogged": "false",
            }
            config["trunk_placer"].update({
                "base_height": base,
                "height_rand_a": rand_a,
                "height_rand_b": rand_b,
            })
            config["foliage_placer"].update({
                "radius": radius,
                "offset": offset,
                "height": foliage_height,
            })
            write_json(f"data/ancientdark/worldgen/configured_feature/{feature_name}.json", template)
            write_json(f"data/ancientdark/worldgen/placed_feature/{feature_name}.json", {
                "feature": f"ancientdark:{feature_name}",
                "placement": [
                    {
                        "type": "minecraft:count",
                        "count": {
                            "type": "minecraft:weighted_list",
                            "distribution": [
                                {"data": 0, "weight": weights[0]},
                                {"data": 1, "weight": weights[1]},
                            ],
                        },
                    },
                    {"type": "minecraft:in_square"},
                    {"type": "minecraft:surface_water_depth_filter", "max_water_depth": 0},
                    {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR"},
                    {
                        "type": "minecraft:block_predicate_filter",
                        "predicate": {
                            "type": "minecraft:would_survive",
                            "state": {
                                "Name": f"ancientdark:{sid}_sapling",
                                "Properties": {"stage": "0"},
                            },
                        },
                    },
                    {"type": "minecraft:biome"},
                ],
            })


def write_plant_features():
    counts = {
        "feather_grass": 2,
        "blue_sedge": 1,
        "golden_fescue": 1,
        "crimson_clover": 1,
    }
    for plant in PLANT_IDS:
        configured = {
            "type": "minecraft:flower",
            "config": {
                "feature": {
                    "feature": {
                        "type": "minecraft:simple_block",
                        "config": {
                            "to_place": {
                                "type": "minecraft:simple_state_provider",
                                "state": {"Name": f"ancientdark:{plant}"},
                            }
                        },
                    },
                    "placement": [{
                        "type": "minecraft:block_predicate_filter",
                        "predicate": {"type": "minecraft:matching_blocks", "blocks": "minecraft:air"},
                    }],
                },
                "tries": 14,
                "xz_spread": 5,
                "y_spread": 2,
            },
        }
        write_json(f"data/ancientdark/worldgen/configured_feature/{plant}_patch.json", configured)
        write_json(f"data/ancientdark/worldgen/placed_feature/{plant}_patch.json", {
            "feature": f"ancientdark:{plant}_patch",
            "placement": [
                {"type": "minecraft:count", "count": counts[plant]},
                {"type": "minecraft:in_square"},
                {"type": "minecraft:heightmap", "heightmap": "WORLD_SURFACE_WG"},
                {"type": "minecraft:biome"},
            ],
        })


def write_biome():
    biome = read_zip_json("data/minecraft/worldgen/biome/plains.json")
    placed = []
    for species in SPECIES:
        primary = species["tree"]["primary"][1]
        alternate = species["tree"]["alternate"][1]
        placed.append(f"ancientdark:{species['tree']['primary'][0]}")
        placed.append(f"ancientdark:{species['tree']['alternate'][0]}")
    for plant in PLANT_IDS:
        placed.append(f"ancientdark:{plant}_patch")

    biome["features"][9] = placed
    biome["temperature"] = 0.7
    biome["downfall"] = 0.4
    biome["effects"]["sky_color"] = int("7C9B9B", 16)
    biome["effects"]["fog_color"] = int("B5C8C0", 16)
    biome["effects"]["water_color"] = int("3E6A6C", 16)
    biome["effects"]["water_fog_color"] = int("29494C", 16)
    biome["effects"]["foliage_color"] = int("6F8854", 16)
    biome["effects"]["grass_color"] = int("788B57", 16)
    write_json("data/ancientdark/worldgen/biome/ordinary_plain.json", biome)
    write_json("data/ancientdark/../minecraft/tags/worldgen/biome/is_overworld.json", {
        "replace": False,
        "values": ["ancientdark:ordinary_plain"],
    })


def write_tags():
    blocks = {}
    items = {}

    def add(tag_map, tag, name):
        tag_map.setdefault(tag, set()).add(name)

    for species in SPECIES:
        sid = species["id"]
        log_blocks = [f"{sid}_log", f"{sid}_wood", f"stripped_{sid}_log", f"stripped_{sid}_wood"]
        for b in log_blocks:
            add(blocks, "minecraft:logs", b)
            add(blocks, "minecraft:logs_that_burn", b)
            add(blocks, f"ancientdark:{sid}_logs", b)
            add(items, "minecraft:logs", b)
            add(items, "minecraft:logs_that_burn", b)
            add(items, f"ancientdark:{sid}_logs", b)
            add(blocks, "minecraft:mineable/axe", b)
        groups = {
            "planks": ("minecraft:planks", "block"),
            "stairs": ("minecraft:wooden_stairs", "block"),
            "slab": ("minecraft:wooden_slabs", "block"),
            "fence": ("minecraft:wooden_fences", "block"),
            "fence_gate": ("minecraft:fence_gates", "block"),
            "pressure_plate": ("minecraft:wooden_pressure_plates", "block"),
            "button": ("minecraft:wooden_buttons", "block"),
            "door": ("minecraft:wooden_doors", "block"),
            "trapdoor": ("minecraft:wooden_trapdoors", "block"),
            "leaves": ("minecraft:leaves", "block"),
            "sapling": ("minecraft:saplings", "block"),
        }
        for part, (tag, _) in groups.items():
            block_id = f"{sid}_{part}"
            add(blocks, tag, block_id)
            add(items, tag, block_id)
        for b in (f"{sid}_planks", f"{sid}_stairs", f"{sid}_slab", f"{sid}_fence", f"{sid}_fence_gate",
                  f"{sid}_pressure_plate", f"{sid}_button", f"{sid}_door", f"{sid}_trapdoor"):
            add(blocks, "minecraft:mineable/axe", b)
        add(blocks, "minecraft:mineable/hoe", f"{sid}_leaves")

    for block_id in ("plain_grass_block", "plain_soil"):
        add(blocks, "minecraft:dirt", block_id)
        add(blocks, "minecraft:mineable/shovel", block_id)

    for tag, values in blocks.items():
        namespace, path = tag.split(":", 1)
        write_json(f"data/{namespace}/tags/blocks/{path}.json", {
            "replace": False,
            "values": sorted(f"ancientdark:{v}" for v in values),
        })
    for tag, values in items.items():
        namespace, path = tag.split(":", 1)
        write_json(f"data/{namespace}/tags/items/{path}.json", {
            "replace": False,
            "values": sorted(f"ancientdark:{v}" for v in values),
        })


def write_lang():
    en_path = ASSETS / "lang" / "en_us.json"
    ru_path = ASSETS / "lang" / "ru_ru.json"
    en = json.loads(en_path.read_text(encoding="utf-8")) if en_path.exists() else {}
    ru = json.loads(ru_path.read_text(encoding="utf-8")) if ru_path.exists() else {}

    en["itemGroup.ancientdark.main"] = "Ancient Dark"
    ru["itemGroup.ancientdark.main"] = "Ancient Dark"
    en["biome.ancientdark.ordinary_plain"] = "Ordinary Plain"
    ru["biome.ancientdark.ordinary_plain"] = "Обычная равнина"
    en["entity.ancientdark.undead_knight"] = "Undead Knight"
    ru["entity.ancientdark.undead_knight"] = "Рыцарь-нежить"
    en["item.ancientdark.undead_knight_spawn_egg"] = "Undead Knight Spawn Egg"
    ru["item.ancientdark.undead_knight_spawn_egg"] = "Яйцо призыва рыцаря-нежити"
    en["block.ancientdark.plain_grass_block"] = "Plain Grass Block"
    ru["block.ancientdark.plain_grass_block"] = "Дёрн равнины"
    en["block.ancientdark.plain_soil"] = "Plain Soil"
    ru["block.ancientdark.plain_soil"] = "Почва равнины"
    for plant in PLANT_IDS:
        en[f"block.ancientdark.{plant}"] = PLANT_EN[plant]
        ru[f"block.ancientdark.{plant}"] = PLANT_RU[plant]
    for species in SPECIES:
        sid = species["id"]
        for part, en_name, ru_name in zip(WOOD_PARTS, WOOD_EN[sid], WOOD_RU[sid]):
            if part in ("stripped_log", "stripped_wood"):
                block_id = f"stripped_{sid}_{part.split('_', 1)[1]}"
            else:
                block_id = f"{sid}_{part}"
            en[f"block.ancientdark.{block_id}"] = en_name
            ru[f"block.ancientdark.{block_id}"] = ru_name

    for mapping in (en, ru):
        for key in list(mapping):
            if key not in ("entity.ancientdark.undead_knight", "item.ancientdark.undead_knight_spawn_egg"):
                pass
    en_path.write_text(json.dumps(dict(sorted(en.items())), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ru_path.write_text(json.dumps(dict(sorted(ru.items())), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    make_textures()
    write_wood_assets()
    write_custom_block_assets()
    write_tree_features()
    write_plant_features()
    write_biome()
    write_tags()
    write_lang()
    print("Generated textures, block/item assets, recipes, loot, tags, worldgen data and language files.")
    print(f"Species: {', '.join(species['id'] for species in SPECIES)}")
    print(f"Plants: {', '.join(PLANT_IDS)}")


if __name__ == "__main__":
    main()
