from __future__ import annotations

import hashlib
import time

import numpy as np

from .biome_generator import generate_biomes
from .climate_generator import generate_base_climate, refine_climate_with_water
from .config import WorldConfig
from .geology_generator import generate_geology
from .noise import NoiseBank
from .river_generator import generate_hydrology
from .soil_generator import generate_soils
from .terrain_generator import generate_terrain
from .vegetation_generator import generate_vegetation


def fingerprint_region(region: dict) -> str:
    digest = hashlib.sha256()
    for key in ("height", "temperature", "humidity", "biome_id", "soil_id", "rock_id", "canopy_cover"):
        if key in region:
            array = region[key]
        else:
            array = None
        if array is not None:
            digest.update(np.ascontiguousarray(array).tobytes())
    # Include the arrays nested under modules as well.
    for module in ("terrain", "climate", "biomes", "geology", "soils", "vegetation"):
        section = region.get(module, {})
        for key in sorted(section):
            value = section[key]
            if isinstance(value, np.ndarray):
                digest.update(key.encode("ascii", errors="ignore"))
                digest.update(np.ascontiguousarray(value).tobytes())
    return digest.hexdigest()


def generate_region(config: WorldConfig, bank: NoiseBank | None = None, verbose: bool = False) -> dict:
    config.validate()
    bank = bank or NoiseBank(config.seed)
    timings = {}
    started = time.perf_counter()

    terrain = generate_terrain(config, bank)
    timings["terrain"] = time.perf_counter() - started
    started = time.perf_counter()
    climate_base = generate_base_climate(terrain, config, bank)
    hydrology = generate_hydrology(terrain, config)
    climate = refine_climate_with_water(climate_base, hydrology, config, bank)
    timings["climate_and_hydrology"] = time.perf_counter() - started
    started = time.perf_counter()
    biomes = generate_biomes(terrain, climate, hydrology, config, bank)
    timings["biomes"] = time.perf_counter() - started
    started = time.perf_counter()
    geology = generate_geology(terrain, climate, hydrology, biomes, config, bank)
    timings["geology"] = time.perf_counter() - started
    started = time.perf_counter()
    soils = generate_soils(terrain, climate, hydrology, biomes, geology, config, bank)
    timings["soils"] = time.perf_counter() - started
    started = time.perf_counter()
    vegetation = generate_vegetation(terrain, climate, hydrology, biomes, soils, config, bank)
    timings["vegetation"] = time.perf_counter() - started

    region = {
        "config": config,
        "terrain": terrain,
        "climate": climate,
        "hydrology": hydrology,
        "biomes": biomes,
        "geology": geology,
        "soils": soils,
        "vegetation": vegetation,
        "timings": timings,
    }
    region["fingerprint"] = fingerprint_region(region)
    if verbose:
        print(f"Region {config.seed}: {config.size}x{config.size}, fingerprint {region['fingerprint'][:16]}")
        for name, seconds in timings.items():
            print(f"  {name}: {seconds:.2f}s")
    return region

