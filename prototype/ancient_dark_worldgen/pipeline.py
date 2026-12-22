from __future__ import annotations

import csv
import gc
import json
import time
import zipfile
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .biome_generator import BIOME_BY_ID, BIOME_DEFS, BIOME_IDS
from .config import WorldConfig
from .material_library import (
    ALL_MATERIALS,
    MATERIAL_BY_ID,
    ROCK_IDS,
    SOIL_IDS,
    SURFACE_IDS,
    export_material_catalog,
    generate_material_textures,
)
from .region_generator import generate_region
from .vegetation_generator import BIOME_VEGETATION, SPECIES, UNDERSTORY_DEFS, sample_tree_instances


def _json_ready(value):
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(item) for item in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, Path):
        return str(value)
    return value


def _write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_json_ready(value), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _array_exports(region: dict) -> dict[str, np.ndarray]:
    arrays: dict[str, np.ndarray] = {}
    arrays.update({
        f"terrain_{key}": value
        for key, value in region["terrain"].items()
        if isinstance(value, np.ndarray)
    })
    arrays.update({
        f"climate_{key}": value
        for key, value in region["climate"].items()
        if isinstance(value, np.ndarray)
    })
    arrays.update({
        f"hydrology_{key}": value
        for key, value in region["hydrology"].items()
        if isinstance(value, np.ndarray)
    })
    arrays.update({
        f"biome_{key}": value
        for key, value in region["biomes"].items()
        if isinstance(value, np.ndarray)
    })
    arrays["geology_rock_id"] = region["geology"]["rock_id"]
    arrays["soil_id"] = region["soils"]["soil_id"]
    arrays["surface_cover_id"] = region["soils"]["surface_cover_id"]
    arrays["vegetation_canopy_cover"] = region["vegetation"]["canopy_cover"]
    arrays["vegetation_species_map"] = region["vegetation"]["species_map"]
    config = region["config"]
    axis = np.arange(config.size, dtype=np.float32) * config.cell_size_blocks
    arrays["x_axis_blocks"] = axis
    arrays["y_axis_blocks"] = axis
    return arrays


def _summary(region: dict, config: WorldConfig, timings: dict, files: list[Path], output_dir: Path) -> dict:
    climate = region["climate"]
    terrain = region["terrain"]
    return {
        "project": "Ancient Dark",
        "prototype": "procedural regional world generation",
        "seed": config.seed,
        "fingerprint": region["fingerprint"],
        "grid": {
            "cells": config.size,
            "cell_size_blocks": config.cell_size_blocks,
            "region_blocks": config.region_width_blocks,
            "height_min_blocks": config.min_height_blocks,
            "height_max_blocks": config.max_height_blocks,
        },
        "config": config.to_dict(),
        "timings_seconds": timings,
        "climate_summary": {
            "temperature_c": {
                "mean": float(np.mean(climate["temperature_c"])),
                "min": float(np.min(climate["temperature_c"])),
                "max": float(np.max(climate["temperature_c"])),
            },
            "humidity": {
                "mean": float(np.mean(climate["humidity"])),
                "min": float(np.min(climate["humidity"])),
                "max": float(np.max(climate["humidity"])),
            },
            "aridity": {
                "mean": float(np.mean(climate["aridity"])),
                "min": float(np.min(climate["aridity"])),
                "max": float(np.max(climate["aridity"])),
            },
            "elevation_blocks": {
                "mean": float(np.mean(terrain["height_blocks"])),
                "min": float(np.min(terrain["height_blocks"])),
                "max": float(np.max(terrain["height_blocks"])),
            },
        },
        "hydrology": region["hydrology"].get("stats", {}),
        "biomes": region["biomes"]["stats"],
        "soils": region["soils"]["soil_stats"],
        "surface_materials": region["soils"]["surface_stats"],
        "rocks": region["geology"]["stats"],
        "vegetation": region["vegetation"]["stats"],
        "materials": {
            "count": len(ALL_MATERIALS),
            "soils": len(SOIL_IDS),
            "rocks": len(ROCK_IDS),
            "surface_materials": len(SURFACE_IDS),
        },
        "files": [str(path.relative_to(output_dir)) for path in files if path.exists()],
    }


def export_region(region: dict, output_dir: str | Path) -> list[Path]:
    output_dir = Path(output_dir)
    exports_dir = output_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)
    config = region["config"]
    files: list[Path] = []

    arrays_path = exports_dir / "world_arrays.npz"
    np.savez_compressed(arrays_path, **_array_exports(region))
    files.append(arrays_path)

    tree_path = exports_dir / "trees.npz"
    tree_instances = region["vegetation"]["tree_instances"]
    np.savez_compressed(tree_path, **tree_instances)
    files.append(tree_path)

    config_path = output_dir / "config.json"
    _write_json(config_path, config.to_dict())
    files.append(config_path)
    region_params = config.to_dict()
    region_params.update({
        "region_width_blocks": config.region_width_blocks,
        "height_range_blocks": config.height_scale_blocks,
        "biome_count": len(BIOME_IDS),
        "material_count": len(ALL_MATERIALS),
        "soil_count": len(SOIL_IDS),
        "rock_count": len(ROCK_IDS),
        "surface_material_count": len(SURFACE_IDS),
        "noise": [
            "gradient noise", "fractal Brownian motion", "ridged noise",
            "domain warping", "priority-flood hydrology", "D8 flow accumulation",
        ],
    })
    params_path = exports_dir / "region_parameters.json"
    _write_json(params_path, region_params)
    files.append(params_path)

    biome_rows = []
    for biome_id in BIOME_IDS:
        stats = region["biomes"]["stats"][biome_id]
        biome_info = BIOME_BY_ID[biome_id]
        biome_rows.append({
            "id": biome_id,
            "name_en": biome_info["name_en"],
            "name_ru": biome_info["name_ru"],
            "cells": stats["cells"],
            "land_fraction": stats["land_fraction"],
            "map_color": biome_info["color"],
        })
    biome_csv = exports_dir / "biome_stats.csv"
    _write_csv(biome_csv, ["id", "name_en", "name_ru", "cells", "land_fraction", "map_color"], biome_rows)
    files.append(biome_csv)
    _write_json(exports_dir / "biome_legend.json", {
        "biomes": [
            {"id": biome_id, **BIOME_BY_ID[biome_id], "stats": region["biomes"]["stats"][biome_id]}
            for biome_id in BIOME_IDS
        ],
        "landforms": region["biomes"]["landform_defs"],
    })
    files.append(exports_dir / "biome_legend.json")

    for filename, key, ids in (
        ("soil_stats.csv", "soil_stats", SOIL_IDS),
        ("geology_stats.csv", "stats", ROCK_IDS),
    ):
        source = region["soils"] if key == "soil_stats" else region["geology"]
        rows = []
        for material_id in ids:
            material = MATERIAL_BY_ID[material_id]
            stats = source[key][material_id]
            rows.append({
                "id": material_id,
                "name_en": material.name_en,
                "name_ru": material.name_ru,
                "cells": stats["cells"],
                "land_fraction": stats["land_fraction"],
                "map_color": material.map_color,
            })
        target = exports_dir / filename
        _write_csv(target, ["id", "name_en", "name_ru", "cells", "land_fraction", "map_color"], rows)
        files.append(target)

    surface_rows = []
    for surface_id in SURFACE_IDS:
        material = MATERIAL_BY_ID[surface_id]
        stats = region["soils"]["surface_stats"][surface_id]
        surface_rows.append({
            "id": surface_id,
            "name_en": material.name_en,
            "name_ru": material.name_ru,
            "cells": stats["cells"],
            "land_fraction": stats["land_fraction"],
            "map_color": material.map_color,
        })
    surface_csv = exports_dir / "surface_stats.csv"
    _write_csv(surface_csv, ["id", "name_en", "name_ru", "cells", "land_fraction", "map_color"], surface_rows)
    files.append(surface_csv)

    _write_json(exports_dir / "vegetation_profiles.json", {
        "species": [
            {
                "id": species.id, "name_en": species.name_en, "name_ru": species.name_ru,
                "form": species.form, "height_min": species.height_min, "height_max": species.height_max,
                "crown_min": species.crown_min, "crown_max": species.crown_max,
                "color": species.color, "accent": species.accent, "berries": species.berries,
            }
            for species in SPECIES
        ],
        "understory": UNDERSTORY_DEFS,
        "biomes": BIOME_VEGETATION,
        "stats": region["vegetation"]["stats"],
    })
    files.append(exports_dir / "vegetation_profiles.json")

    textures = generate_material_textures(output_dir)
    files.extend(textures)
    material_summary = export_material_catalog(output_dir)
    files.append(exports_dir / "materials.json")
    files.append(exports_dir / "materials.csv")

    region.setdefault("_material_summary", material_summary)
    return files


def verify_determinism(config: WorldConfig, smoke_size: int = 160) -> dict:
    smoke = config.with_changes(size=min(config.size, smoke_size))
    first = generate_region(smoke)
    second = generate_region(smoke)
    return {
        "seed": smoke.seed,
        "smoke_size": smoke.size,
        "first_fingerprint": first["fingerprint"],
        "second_fingerprint": second["fingerprint"],
        "identical": first["fingerprint"] == second["fingerprint"],
    }


def run_region_pipeline(config: WorldConfig, output_dir: str | Path, render: bool = True,
                        verbose: bool = True) -> dict:
    config.validate()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    timings = {}
    total_start = time.perf_counter()
    if verbose:
        print(f"[Ancient Dark] generating seed {config.seed}, {config.size}x{config.size} cells")
    generation_start = time.perf_counter()
    region = generate_region(config, verbose=False)
    timings["generation"] = time.perf_counter() - generation_start
    if verbose:
        print(f"[Ancient Dark] region fingerprint {region['fingerprint'][:16]}")
        print(f"[Ancient Dark] generating {len(ALL_MATERIALS)} material textures")
    material_start = time.perf_counter()
    files = export_region(region, output_dir)
    timings["export_and_materials"] = time.perf_counter() - material_start

    rendered: dict[str, list[str]] = {"maps": [], "renders": [], "biome_plates": []}
    if render:
        from .visualization import (
            render_biome_plates,
            render_material_atlas,
            render_region_3d_python,
            render_region_maps,
        )
        if verbose:
            print("[Ancient Dark] rendering maps")
        map_start = time.perf_counter()
        maps = render_region_maps(region, output_dir)
        rendered["maps"] = [str(path.relative_to(output_dir)) for path in maps]
        timings["maps"] = time.perf_counter() - map_start
        files.extend(maps)
        gc.collect()
        if verbose:
            print("[Ancient Dark] rendering 3D regional view")
        render_start = time.perf_counter()
        view_path = render_region_3d_python(region, output_dir)
        rendered["renders"].append(str(view_path.relative_to(output_dir)))
        timings["3d_overview"] = time.perf_counter() - render_start
        files.append(view_path)
        gc.collect()
        if verbose:
            print("[Ancient Dark] rendering ten biome plates")
        plate_start = time.perf_counter()
        plate_paths = render_biome_plates(region, output_dir)
        rendered["biome_plates"] = [str(path.relative_to(output_dir)) for path in plate_paths]
        timings["biome_plates"] = time.perf_counter() - plate_start
        files.extend(plate_paths)
        contact = output_dir / "renders" / "biome_contact_sheet.png"
        if contact.exists():
            files.append(contact)
        atlas = render_material_atlas(output_dir)
        files.append(atlas)

    timings["total_before_summary"] = time.perf_counter() - total_start
    summary = _summary(region, config, timings, files, output_dir)
    summary["rendered"] = rendered
    summary_path = output_dir / "summary.json"
    _write_json(summary_path, summary)
    files.append(summary_path)
    # Refresh file list after the summary and write a manifest for the downloaded archive.
    manifest_files = sorted(
        str(path.relative_to(output_dir)) for path in output_dir.rglob("*")
        if path.is_file() and path.name not in {f"ancient_dark_region_{config.seed}.zip"}
    )
    _write_json(output_dir / "manifest.json", {"seed": config.seed, "files": manifest_files})
    files.append(output_dir / "manifest.json")

    archive = output_dir / f"ancient_dark_region_{config.seed}.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as handle:
        for path in sorted(output_dir.rglob("*")):
            if path.is_file() and path != archive:
                handle.write(path, path.relative_to(output_dir))
    if verbose:
        print(f"[Ancient Dark] complete in {time.perf_counter() - total_start:.1f}s")
        print(f"[Ancient Dark] output: {output_dir}")
        print(f"[Ancient Dark] archive: {archive}")
    return summary

