from __future__ import annotations

import json
import math
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import LightSource, LinearSegmentedColormap, Normalize, to_rgb
from matplotlib.patches import FancyBboxPatch, Patch
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label, uniform_filter

from .biome_generator import BIOME_BY_ID, BIOME_DEFS, BIOME_IDS, BIOME_INDEX, LAND_FORM_DEFS
from .material_library import (
    ALL_MATERIALS,
    MATERIAL_BY_ID,
    ROCK_IDS,
    SOIL_IDS,
    SURFACE_IDS,
)
from .vegetation_generator import (
    BIOME_VEGETATION,
    SPECIES,
    SPECIES_BY_ID,
    UNDERSTORY_BY_ID,
    sample_tree_instances,
)


PAPER = "#f2eee4"
INK = "#29251f"
CREAM = "#f0eadc"
WATER = "#214b58"
WATER_RGB = np.array(to_rgb(WATER), dtype=np.float32)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "text.color": INK,
    "axes.labelcolor": INK,
    "figure.facecolor": PAPER,
    "savefig.facecolor": PAPER,
})


def _rgb_hex(value: str) -> np.ndarray:
    return np.array(to_rgb(value), dtype=np.float32)


BIOME_COLORS = np.array([_rgb_hex(BIOME_BY_ID[biome_id]["color"]) for biome_id in BIOME_IDS])
LANDFORM_COLORS = np.array([_rgb_hex(item["color"]) for item in LAND_FORM_DEFS])
SOIL_COLORS = np.array([_rgb_hex(MATERIAL_BY_ID[soil_id].map_color) for soil_id in SOIL_IDS])
ROCK_COLORS = np.array([_rgb_hex(MATERIAL_BY_ID[rock_id].map_color) for rock_id in ROCK_IDS])
SURFACE_COLORS = np.array([_rgb_hex(MATERIAL_BY_ID[surface_id].map_color) for surface_id in SURFACE_IDS])

SOIL_NAMES = {soil_id: MATERIAL_BY_ID[soil_id].name_en for soil_id in SOIL_IDS}
ROCK_NAMES = {rock_id: MATERIAL_BY_ID[rock_id].name_en for rock_id in ROCK_IDS}
SURFACE_NAMES = {surface_id: MATERIAL_BY_ID[surface_id].name_en for surface_id in SURFACE_IDS}
SPECIES_COLORS = np.array([_rgb_hex(species.color) for species in SPECIES])


def _safe_relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _footer(fig: plt.Figure, region: dict, color: str = INK, extra: str = "") -> None:
    config = region["config"]
    text = (
        f"Ancient Dark world-generation prototype | seed {config.seed} | "
        f"{config.size}x{config.size} cells = {config.region_width_blocks}x{config.region_width_blocks} blocks | "
        f"cell {config.cell_size_blocks} blocks"
    )
    if extra:
        text += f" | {extra}"
    fig.text(0.012, 0.012, text, fontsize=8.5, color=color, ha="left", va="bottom")


def _save(fig: plt.Figure, path: Path, facecolor: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, facecolor=facecolor or fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def _shade(region: dict) -> np.ndarray:
    config = region["config"]
    elevation = region["terrain"]["height_blocks"].astype(np.float64)
    light = LightSource(azdeg=315.0, altdeg=42.0)
    # Rows grow south; flip so the light direction is interpreted in map orientation, then flip back.
    shade = light.hillshade(
        elevation[::-1],
        vert_exag=2.1,
        dx=float(config.cell_size_blocks),
        dy=float(config.cell_size_blocks),
    )[::-1]
    return shade.astype(np.float32)


def _apply_shade(rgb: np.ndarray, region: dict, strength: float = 0.55) -> np.ndarray:
    shade = _shade(region)
    factor = (1.0 - strength) + strength * (0.35 + 1.15 * shade)
    return np.clip(rgb * factor[..., None], 0.0, 1.0)


def top_material_rgb(region: dict) -> np.ndarray:
    soils = region["soils"]
    soil_colors = SOIL_COLORS[soils["soil_id"].astype(np.int64)]
    surface_colors = np.zeros_like(soil_colors)
    cover = soils["surface_cover_id"]
    valid = cover >= 0
    surface_colors[valid] = SURFACE_COLORS[cover[valid].astype(np.int64)]
    result = np.where(valid[..., None], surface_colors, soil_colors).astype(np.float32)
    return result


def _top_rgb_with_water(region: dict) -> np.ndarray:
    rgb = top_material_rgb(region).copy()
    water = region["hydrology"]["water_mask"].astype(bool)
    rgb[water] = WATER_RGB
    return rgb


def _box_legend(ax, entries: list[tuple[str, str]], **kwargs):
    handles = [Patch(facecolor=color, edgecolor="none", label=label) for label, color in entries]
    return ax.legend(handles=handles, **kwargs)


def _title(fig: plt.Figure, ax, title: str, subtitle: str = "", color: str = INK) -> None:
    ax.set_title(title, loc="left", fontsize=22, color=color, pad=14)
    if subtitle:
        ax.text(
            0.0, 1.005, subtitle, transform=ax.transAxes, fontsize=11.5,
            color=color, va="bottom", ha="left", alpha=0.82,
        )


def _discrete_map(region: dict, data: np.ndarray, palette: np.ndarray, entries: list[tuple[str, str]],
                  title: str, path: Path, *, water_overlay: bool = True,
                  footer_extra: str = "", shade_strength: float = 0.52) -> None:
    rgb = palette[data.astype(np.int64)]
    rgb = _apply_shade(rgb, region, shade_strength)
    if water_overlay:
        water = region["hydrology"]["water_mask"].astype(bool)
        rgb[water] = WATER_RGB
    fig, ax = plt.subplots(figsize=(12.8, 10.2))
    ax.imshow(rgb, interpolation="nearest", origin="upper")
    ax.set_axis_off()
    _title(fig, ax, title)
    legend_entries = list(entries)
    if water_overlay:
        legend_entries.append(("Water", WATER))
    _box_legend(
        ax, legend_entries, title="Legend", loc="upper left", bbox_to_anchor=(1.015, 1.0),
        frameon=False, fontsize=9.5, title_fontsize=11, borderaxespad=0.2, labelspacing=0.75,
    )
    _footer(fig, region, extra=footer_extra)
    _save(fig, path, PAPER)


def _continuous_map(region: dict, field: np.ndarray, title: str, colorbar_label: str,
                    cmap, path: Path, *, vmin: float | None = None, vmax: float | None = None,
                    water_overlay: bool = True, footer_extra: str = "") -> None:
    vmin = float(np.nanmin(field) if vmin is None else vmin)
    vmax = float(np.nanmax(field) if vmax is None else vmax)
    norm = Normalize(vmin=vmin, vmax=vmax)
    rgba = cmap(norm(field))
    rgb = _apply_shade(rgba[..., :3], region, 0.42)
    if water_overlay:
        rgb[region["hydrology"]["water_mask"].astype(bool)] = WATER_RGB
    fig, ax = plt.subplots(figsize=(10.5, 9.2))
    image = ax.imshow(rgb, interpolation="bilinear", origin="upper")
    ax.set_axis_off()
    _title(fig, ax, title)
    scalar = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    scalar.set_array(field)
    colorbar = fig.colorbar(scalar, ax=ax, fraction=0.038, pad=0.02)
    colorbar.set_label(colorbar_label, fontsize=11)
    colorbar.ax.tick_params(labelsize=9)
    _footer(fig, region, extra=footer_extra)
    _save(fig, path, PAPER)


def _elevation_colormap() -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list(
        "ancient_dark_elevation",
        ["#263d3b", "#38574a", "#58724f", "#788a5c", "#9b9972", "#b8a889", "#d6cbb5", "#eee8dd"],
    )


def _temperature_colormap() -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list(
        "ancient_dark_temperature",
        ["#203f5a", "#48707d", "#7f9584", "#b8ac7a", "#cf9f59", "#b55f34"],
    )


def _humidity_colormap() -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list(
        "ancient_dark_humidity",
        ["#7e6640", "#ae9863", "#b8ae7d", "#809a78", "#4d7e72", "#25545b"],
    )


def _aridity_colormap() -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list(
        "ancient_dark_aridity",
        ["#32635c", "#668b70", "#9ba06e", "#c3ad6f", "#b78852", "#8b5532"],
    )


def render_heightmap(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "01_heightmap.png"
    elevation = region["terrain"]["height_blocks"].astype(np.float32)
    cmap = _elevation_colormap()
    norm = Normalize(vmin=float(elevation.min()), vmax=float(elevation.max()))
    rgb = cmap(norm(elevation))[..., :3]
    rgb = _apply_shade(rgb, region, 0.62)
    rgb[region["hydrology"]["water_mask"].astype(bool)] = WATER_RGB
    fig, ax = plt.subplots(figsize=(10.5, 9.4))
    ax.imshow(rgb, interpolation="bilinear", origin="upper")
    ax.set_axis_off()
    _title(fig, ax, "Regional Relief", "Elevation, river valleys and water surfaces")
    scalar = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    scalar.set_array(elevation)
    colorbar = fig.colorbar(scalar, ax=ax, fraction=0.036, pad=0.02)
    colorbar.set_label("Elevation, blocks", fontsize=11)
    colorbar.ax.tick_params(labelsize=9)
    _footer(fig, region, extra="hillshade azimuth 315 degrees")
    _save(fig, path, PAPER)
    return path


def render_biome_map(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "02_biome_map.png"
    entries = [(BIOME_BY_ID[biome_id]["name_en"], BIOME_BY_ID[biome_id]["color"]) for biome_id in BIOME_IDS]
    _discrete_map(
        region, region["biomes"]["biome_id"], BIOME_COLORS, entries,
        "Biomes of the Region",
        path,
        footer_extra="ten land biomes; water is shown as a separate overlay",
    )
    return path


def render_climate_maps(region: dict, maps_dir: Path) -> list[Path]:
    paths = []
    specs = [
        (
            "temperature_c", "Temperature", "Temperature, degrees Celsius",
            _temperature_colormap(), "03_climate_temperature.png",
        ),
        (
            "humidity", "Relative Humidity", "Relative humidity index (0-1)",
            _humidity_colormap(), "04_climate_humidity.png",
        ),
        (
            "aridity", "Aridity", "Aridity index (0-1)",
            _aridity_colormap(), "05_climate_aridity.png",
        ),
    ]
    for field, title, label, cmap, filename in specs:
        path = maps_dir / filename
        _continuous_map(
            region, region["climate"][field], title, label, cmap, path,
            footer_extra="climate fields include altitude lapse and water proximity",
        )
        paths.append(path)

    fig, axes = plt.subplots(1, 3, figsize=(20.5, 6.8))
    for ax, (field, title, label, cmap, _filename) in zip(axes, specs):
        values = region["climate"][field]
        norm = Normalize(vmin=float(np.nanmin(values)), vmax=float(np.nanmax(values)))
        rgba = cmap(norm(values))
        rgb = _apply_shade(rgba[..., :3], region, 0.36)
        rgb[region["hydrology"]["water_mask"].astype(bool)] = WATER_RGB
        ax.imshow(rgb, interpolation="bilinear", origin="upper")
        ax.set_axis_off()
        ax.set_title(title, loc="left", fontsize=16)
        scalar = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
        scalar.set_array(values)
        cb = fig.colorbar(scalar, ax=ax, fraction=0.04, pad=0.015)
        cb.set_label(label, fontsize=9.5)
        cb.ax.tick_params(labelsize=8)
    fig.suptitle("Climate Fields", x=0.012, y=0.99, ha="left", fontsize=22, color=INK)
    _footer(fig, region, extra="temperature includes a stylized 0.32 lapse term")
    fig.subplots_adjust(left=0.03, right=0.985, top=0.86, bottom=0.10, wspace=0.12)
    _save(fig, maps_dir / "06_climate_composite.png", PAPER)
    paths.append(maps_dir / "06_climate_composite.png")
    return paths


def render_soil_map(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "07_soil_map.png"
    entries = [(SOIL_NAMES[soil_id], MATERIAL_BY_ID[soil_id].map_color) for soil_id in SOIL_IDS]
    _discrete_map(
        region, region["soils"]["soil_id"], SOIL_COLORS, entries, "Soils",
        path, footer_extra="soil classes follow biome, relief, water proximity and parent rock",
    )
    return path


def render_geology_map(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "08_geology.png"
    entries = [(ROCK_NAMES[rock_id], MATERIAL_BY_ID[rock_id].map_color) for rock_id in ROCK_IDS]
    _discrete_map(
        region, region["geology"]["rock_id"], ROCK_COLORS, entries, "Geology",
        path, footer_extra="bedrock provinces: cratons, intrusions, volcanic fields and sedimentary basins",
    )
    return path


def render_water_map(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "09_water_map.png"
    elevation = region["terrain"]["height_blocks"].astype(np.float32)
    cmap = _elevation_colormap()
    norm = Normalize(vmin=float(elevation.min()), vmax=float(elevation.max()))
    rgb = _apply_shade(cmap(norm(elevation))[..., :3], region, 0.58)
    hydro = region["hydrology"]
    river = hydro["river_mask"].astype(bool)
    lake = hydro["lake_mask"].astype(bool)
    order = hydro["stream_order"]
    rgb[river & (order <= 1)] = _rgb_hex("#4b8493")
    rgb[river & (order == 2)] = _rgb_hex("#2e6475")
    rgb[river & (order >= 3)] = _rgb_hex("#173d4e")
    rgb[lake] = _rgb_hex("#1e4654")
    fig, ax = plt.subplots(figsize=(12.6, 10.0))
    ax.imshow(rgb, interpolation="nearest", origin="upper")
    ax.set_axis_off()
    _title(fig, ax, "Hydrology", "Rivers, lakes and their surrounding relief")
    entries = [
        ("Small stream", "#4b8493"),
        ("River", "#2e6475"),
        ("Main river", "#173d4e"),
        ("Lake", "#1e4654"),
    ]
    _box_legend(
        ax, entries, title="Water", loc="upper left", bbox_to_anchor=(1.015, 1.0),
        frameon=False, fontsize=10, title_fontsize=11, borderaxespad=0.2, labelspacing=0.75,
    )
    stats = hydro.get("stats", {})
    _footer(
        fig, region,
        extra=f"lakes: {stats.get('lake_count', 0)}; water covers {stats.get('water_fraction', 0.0) * 100:.1f}% of the region",
    )
    _save(fig, path, PAPER)
    return path


def render_surface_map(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "10_surface_materials.png"
    cover = region["soils"]["surface_cover_id"].copy()
    bare_color = "#d4c8b2"
    bare_index = len(SURFACE_IDS)
    display = cover.copy()
    display[display < 0] = bare_index
    palette = np.vstack([SURFACE_COLORS, _rgb_hex(bare_color)[None, :]])
    entries = [(SURFACE_NAMES[surface_id], MATERIAL_BY_ID[surface_id].map_color) for surface_id in SURFACE_IDS]
    entries.append(("Exposed soil", bare_color))
    _discrete_map(
        region, display, palette, entries, "Surface Materials",
        path, footer_extra="surface cover over the soil map; bare soil remains visible where no cover is present",
    )
    return path


def render_canopy_map(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "11_canopy_cover.png"
    canopy = region["vegetation"]["canopy_cover"].astype(np.float32)
    cmap = LinearSegmentedColormap.from_list(
        "ancient_dark_canopy", ["#d9ccae", "#b3b278", "#7d995c", "#4d754b", "#254a39", "#122e2a"]
    )
    _continuous_map(
        region, canopy, "Vegetation Cover", "Relative canopy cover (0-1)", cmap, path,
        vmin=0.0, vmax=1.0,
        footer_extra="tree density combines biome, soil fertility, water proximity and slope",
    )
    return path


def render_landform_map(region: dict, maps_dir: Path) -> Path:
    path = maps_dir / "12_landforms.png"
    entries = [(item["name_en"], item["color"]) for item in LAND_FORM_DEFS]
    _discrete_map(
        region, region["biomes"]["landform_id"], LANDFORM_COLORS, entries, "Landforms",
        path, water_overlay=False, footer_extra="relief classes used by the regional generator",
    )
    return path


def render_region_maps(region: dict, output_dir: str | Path) -> list[Path]:
    output_dir = Path(output_dir)
    maps_dir = output_dir / "maps"
    maps_dir.mkdir(parents=True, exist_ok=True)
    paths = [
        render_heightmap(region, maps_dir),
        render_biome_map(region, maps_dir),
    ]
    paths.extend(render_climate_maps(region, maps_dir))
    paths.extend([
        render_soil_map(region, maps_dir),
        render_geology_map(region, maps_dir),
        render_water_map(region, maps_dir),
        render_surface_map(region, maps_dir),
        render_canopy_map(region, maps_dir),
        render_landform_map(region, maps_dir),
    ])
    return paths


def _font(size: int, bold: bool = False):
    try:
        path = font_manager.findfont("DejaVu Sans", fallback_to_default=True)
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def render_material_atlas(output_dir: str | Path) -> Path:
    output_dir = Path(output_dir)
    texture_dir = output_dir / "textures" / "blocks"
    materials_dir = output_dir / "materials"
    materials_dir.mkdir(parents=True, exist_ok=True)

    # Machine-readable atlas layout for a future Minecraft resource pack.
    atlas_layout = {}
    atlas_width = 8 * 16
    atlas_height = int(math.ceil(len(ALL_MATERIALS) / 8)) * 16
    atlas = Image.new("RGBA", (atlas_width, atlas_height), (0, 0, 0, 0))
    for index, material in enumerate(ALL_MATERIALS):
        row, col = divmod(index, 8)
        extension = Image.open(texture_dir / f"{material.id}.png").convert("RGBA")
        atlas.paste(extension, (col * 16, row * 16))
        atlas_layout[material.id] = {
            "namespaced_id": material.namespaced_id,
            "row": row,
            "column": col,
            "u0": col / 8,
            "v0": row / max(1, atlas_height // 16),
            "u1": (col + 1) / 8,
            "v1": (row + 1) / max(1, atlas_height // 16),
        }
    atlas.save(materials_dir / "texture_atlas.png")
    (materials_dir / "texture_atlas_layout.json").write_text(
        json.dumps(atlas_layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    sections = [
        ("SOILS", SOIL_IDS, "pedological materials"),
        ("ROCKS", ROCK_IDS, "geological bedrock units"),
        ("SURFACE MATERIALS", SURFACE_IDS, "thin covers over soil"),
    ]
    columns = 4
    tile = 128
    cell_w = 350
    row_h = 236
    margin = 36
    header_h = 44
    top_h = 96
    width = margin * 2 + columns * cell_w
    total_rows = sum(int(math.ceil(len(ids) / columns)) for _, ids, _ in sections)
    height = top_h + len(sections) * header_h + total_rows * row_h + margin
    canvas = Image.new("RGB", (width, height), "#10161b")
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 24), "ANCIENT DARK", font=_font(34, True), fill="#eee5d1")
    draw.text(
        (margin, 62),
        "PROCEDURAL MATERIAL LIBRARY  /  24 OWN BLOCKS  /  16x16 TEXTURE PROTOTYPES",
        font=_font(14), fill="#c5a66a",
    )
    y = top_h
    for section_title, ids, subtitle in sections:
        draw.rectangle([margin, y, width - margin, y + 32], fill="#1b2a2c")
        draw.text((margin + 12, y + 7), section_title, font=_font(18, True), fill="#e6d7b4")
        draw.text((margin + 270, y + 10), subtitle.upper(), font=_font(11), fill="#8fa19b")
        y += header_h
        for local_index, material_id in enumerate(ids):
            material = MATERIAL_BY_ID[material_id]
            row, col = divmod(local_index, columns)
            tile_x = margin + col * cell_w + (cell_w - tile) // 2
            tile_y = y + row * row_h + 10
            tile_image = Image.open(texture_dir / f"{material.id}.png").convert("RGB")
            tile_image = tile_image.resize((tile, tile), Image.Resampling.NEAREST)
            canvas.paste(tile_image, (tile_x, tile_y))
            draw.rectangle([tile_x - 2, tile_y - 2, tile_x + tile + 1, tile_y + tile + 1], outline="#3b4b4c", width=2)
            label_y = tile_y + tile + 12
            draw.text((margin + col * cell_w + 22, label_y), material.name_en, font=_font(18, True), fill="#f0eadc")
            draw.text(
                (margin + col * cell_w + 22, label_y + 27),
                material.name_ru,
                font=_font(14), fill="#c7c0ae",
            )
            draw.text(
                (margin + col * cell_w + 22, label_y + 48),
                material.namespaced_id,
                font=_font(12), fill="#8e9b94",
            )
        y += int(math.ceil(len(ids) / columns)) * row_h
    board_path = materials_dir / "material_atlas.png"
    canvas.save(board_path)
    return board_path


def _display_height(region: dict) -> np.ndarray:
    height = region["terrain"]["height"].copy()
    lake = region["hydrology"]["lake_mask"].astype(bool)
    height[lake] = region["hydrology"]["filled"][lake]
    return height.astype(np.float32)


def _shaded_surface_rgb(region: dict) -> np.ndarray:
    rgb = _apply_shade(top_material_rgb(region), region, 0.58)
    rgb[region["hydrology"]["water_mask"].astype(bool)] = WATER_RGB
    return rgb.astype(np.float32)


def _add_gradient_background(fig: plt.Figure, top_color, bottom_color) -> None:
    top = np.asarray(top_color, dtype=float)
    bottom = np.asarray(bottom_color, dtype=float)
    gradient = np.linspace(top, bottom, 256)[:, None, :]
    gradient = np.repeat(gradient, 2, axis=1)
    background = fig.add_axes([0, 0, 1, 1], zorder=-10)
    background.imshow(gradient, aspect="auto", origin="upper", interpolation="bilinear")
    background.set_axis_off()


def _prepare_3d_grid(region: dict, window, max_cells: int, shaded_rgb: np.ndarray,
                     display_height: np.ndarray) -> dict:
    config = region["config"]
    size = config.size
    if window is None:
        row0, row1, col0, col1 = 0, size, 0, size
    else:
        row0, row1, col0, col1 = window
    span = max(row1 - row0, col1 - col0)
    step = max(1, int(math.ceil(span / max_cells)))
    row_idx = np.arange(row0, row1, step)
    col_idx = np.arange(col0, col1, step)
    height = display_height[row0:row1:step, col0:col1:step]
    rgb = shaded_rgb[row0:row1:step, col0:col1:step]
    height_units = max(1.0, float(span) * 0.43)
    x_mesh, y_mesh = np.meshgrid(col_idx, row_idx)
    z = height * height_units
    facecolors = np.dstack([np.clip(rgb, 0.0, 1.0), np.ones(rgb.shape[:2], dtype=np.float32)])
    return {
        "window": (row0, row1, col0, col1),
        "step": step,
        "row_idx": row_idx,
        "col_idx": col_idx,
        "x": x_mesh,
        "y": y_mesh,
        "z": z,
        "facecolors": facecolors,
        "height_units": height_units,
    }


def _draw_surface(ax, grid: dict) -> None:
    ax.plot_surface(
        grid["x"], grid["y"], grid["z"],
        facecolors=grid["facecolors"],
        rstride=1, cstride=1,
        linewidth=0, antialiased=False, shade=False,
    )


def _tree_scatter(ax, region: dict, grid: dict, display_height: np.ndarray, window,
                  tree_instances: dict, marker_scale: float = 1.0,
                  limit: int = 4000) -> tuple[int, float]:
    config = region["config"]
    if tree_instances is None or tree_instances["species_id"].size == 0:
        return 0, 0.0
    rows = tree_instances["row"]
    cols = tree_instances["col"]
    valid = tree_instances["species_id"] >= 0
    if window is not None:
        row0, row1, col0, col1 = window
        valid &= (rows >= row0) & (rows < row1) & (cols >= col0) & (cols < col1)
    indices = np.flatnonzero(valid)
    if indices.size == 0:
        return 0, 0.0
    if indices.size > limit:
        rng = np.random.default_rng(int(config.seed) ^ 0x71EE)
        indices = rng.choice(indices, size=limit, replace=False)
    rows = rows[indices]
    cols = cols[indices]
    species_id = tree_instances["species_id"][indices]
    ground_z = display_height[rows, cols].astype(np.float32) * grid["height_units"]
    tree_exaggeration = 2.35
    tree_height = (
        tree_instances["height_blocks"][indices]
        / max(1.0, config.height_scale_blocks)
        * grid["height_units"]
        * tree_exaggeration
    )
    top_z = ground_z + tree_height
    sizes = np.clip(8.0 + 3.2 * tree_instances["crown_radius_blocks"][indices], 8.0, 125.0) * marker_scale
    colors = SPECIES_COLORS[species_id]
    ax.scatter(
        cols, rows, top_z,
        s=sizes, c=colors, alpha=0.88,
        edgecolors="none", depthshade=False,
    )
    return int(indices.size), float(top_z.max()) if top_z.size else 0.0


def _info_panel(fig: plt.Figure, rect, accent_color: np.ndarray):
    panel = fig.add_axes(rect, zorder=4)
    panel.set_xlim(0.0, 1.0)
    panel.set_ylim(0.0, 1.0)
    panel.set_facecolor((0.0, 0.0, 0.0, 0.0))
    panel.set_xticks([])
    panel.set_yticks([])
    for spine in panel.spines.values():
        spine.set_visible(False)
    panel.patch.set_alpha(0.0)
    box = FancyBboxPatch(
        (0.018, 0.018), 0.964, 0.964,
        boxstyle="round,pad=0.0,rounding_size=0.025",
        transform=panel.transAxes,
        facecolor=(0.025, 0.035, 0.043, 0.48),
        edgecolor=tuple(np.concatenate([accent_color, [0.35]])),
        linewidth=1.0,
    )
    panel.add_patch(box)
    return panel


def _accent_color(color: str) -> np.ndarray:
    base = np.array(to_rgb(color), dtype=np.float32)
    return np.clip(base * 0.95 + 0.30, 0.0, 1.0)


def _largest_component_center(mask: np.ndarray) -> tuple[int, int] | None:
    labels, count = label(mask.astype(bool), structure=np.ones((3, 3), dtype=np.int32))
    if count == 0:
        return None
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0
    component = int(np.argmax(sizes))
    if sizes[component] == 0:
        return None
    ys, xs = np.where(labels == component)
    return int(round(float(ys.mean()))), int(round(float(xs.mean())))


def _select_patch_window(region: dict, target_mask: np.ndarray, patch_size: int,
                         water_penalty: float) -> tuple[int, int, int, int] | None:
    size = region["config"].size
    if not np.any(target_mask):
        return None
    water = region["hydrology"]["water_mask"].astype(np.float32)
    target_fraction = uniform_filter(
        target_mask.astype(np.float32), size=patch_size, mode="constant"
    )
    water_fraction = uniform_filter(water, size=patch_size, mode="constant")
    score = target_fraction - water_penalty * water_fraction
    half = patch_size // 2
    low = half
    high = size - (patch_size - half)
    if high <= low:
        center_r = center_c = size // 2
    else:
        allowed = score[low:high, low:high]
        local = np.unravel_index(int(np.argmax(allowed)), allowed.shape)
        center_r = int(local[0]) + low
        center_c = int(local[1]) + low
    row0 = int(np.clip(center_r - half, 0, size - patch_size))
    col0 = int(np.clip(center_c - half, 0, size - patch_size))
    return row0, row0 + patch_size, col0, col0 + patch_size


def _top_named_species(profile: dict, key: str, count: int = 3) -> list[str]:
    values = profile.get(key, {})
    ordered = sorted(values.items(), key=lambda item: item[1], reverse=True)[:count]
    return [name for name, _weight in ordered]


def _top_material_names(values: np.ndarray, names_by_index: list[str]) -> list[str]:
    counts = np.bincount(values.astype(np.int64), minlength=len(names_by_index))
    order = np.argsort(counts)[::-1]
    result = [names_by_index[int(index)] for index in order if counts[int(index)] > 0]
    return result


def _biome_panel_text(region: dict, biome_id: str, patch_size: int) -> tuple[str, str]:
    config = region["config"]
    index = BIOME_INDEX[biome_id]
    land = ~region["hydrology"]["water_mask"].astype(bool)
    mask = (region["biomes"]["biome_id"] == index) & land
    profile = BIOME_VEGETATION[biome_id]
    stats = region["biomes"]["stats"][biome_id]
    count = int(mask.sum())
    description = textwrap.fill(BIOME_BY_ID[biome_id]["description"], width=37)
    if count == 0:
        return "BIOME RECORD", description

    trees = textwrap.fill(", ".join(_top_named_species(profile, "species")), width=34)
    understory = textwrap.fill(", ".join(_top_named_species(profile, "understory")), width=34)
    soils = ", ".join(
        _top_material_names(
            region["soils"]["soil_id"][mask], [SOIL_NAMES[soil_id] for soil_id in SOIL_IDS]
        )[:2]
    )
    rocks = ", ".join(
        _top_material_names(
            region["geology"]["rock_id"][mask], [ROCK_NAMES[rock_id] for rock_id in ROCK_IDS]
        )[:2]
    )
    mean_temp = float(region["climate"]["temperature_c"][mask].mean())
    mean_humidity = float(region["climate"]["humidity"][mask].mean())
    mean_aridity = float(region["climate"]["aridity"][mask].mean())
    mean_elevation = float(region["terrain"]["height_blocks"][mask].mean())
    mean_canopy = float(region["vegetation"]["canopy_cover"][mask].mean())
    body = (
        f"Area: {stats['land_fraction'] * 100:.1f}% of land\n"
        f"Representative tile: {patch_size} x {patch_size} cells = "
        f"{patch_size * config.cell_size_blocks} x {patch_size * config.cell_size_blocks} blocks\n"
        f"Mean elevation: {mean_elevation:.0f} blocks\n"
        f"Temperature: {mean_temp:.1f} °C\n"
        f"Humidity: {mean_humidity:.2f}   Aridity: {mean_aridity:.2f}\n"
        f"Mean canopy: {mean_canopy:.2f}\n\n"
        f"SOILS\n{soils}\n"
        f"PARENT ROCKS\n{rocks}\n"
        f"TREES\n{trees}\n"
        f"UNDERSTORY\n{understory}\n\n"
        f"{description}"
    )
    return "BIOME RECORD", body


def _draw_title(fig: plt.Figure, title: str, subtitle: str, accent: np.ndarray) -> None:
    fig.text(0.03, 0.957, title, fontsize=25, color=CREAM, ha="left", va="top", fontweight="bold")
    fig.text(
        0.032, 0.920, subtitle, fontsize=14.5,
        color=tuple(np.clip(accent, 0.0, 1.0)), ha="left", va="top",
    )
    line = plt.Line2D([0.031, 0.185], [0.898, 0.898], color=tuple(np.clip(accent, 0.0, 1.0)),
                      linewidth=1.0, transform=fig.transFigure)
    fig.add_artist(line)


def _save_full(fig: plt.Figure, path: Path, dpi: int = 150) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)


def render_region_3d_python(region: dict, output_dir: str | Path) -> Path:
    output_dir = Path(output_dir)
    config = region["config"]
    shaded = _shaded_surface_rgb(region)
    display_height = _display_height(region)
    grid = _prepare_3d_grid(region, None, 210, shaded, display_height)
    trees = region["vegetation"]["tree_instances"]

    fig = plt.figure(figsize=(16, 9), facecolor="#0b1115")
    _add_gradient_background(fig, (0.075, 0.13, 0.14), (0.015, 0.024, 0.030))
    ax = fig.add_axes([0.006, 0.035, 0.72, 0.86], projection="3d")
    ax.set_facecolor((0, 0, 0, 0))
    ax.patch.set_alpha(0.0)
    _draw_surface(ax, grid)
    tree_count, tree_max = _tree_scatter(
        ax, region, grid, display_height, None, trees, marker_scale=0.62, limit=4200
    )
    ax.set_xlim(grid["col_idx"][0], grid["col_idx"][-1])
    ax.set_ylim(grid["row_idx"][0], grid["row_idx"][-1])
    ax.set_zlim(0.0, max(grid["height_units"] * 1.04, tree_max * 1.05))
    ax.set_box_aspect((1.0, 1.0, 0.48))
    ax.view_init(elev=34, azim=-58)
    ax.set_axis_off()

    accent = np.array([0.86, 0.72, 0.43], dtype=np.float32)
    _draw_title(
        fig, "ANCIENT DARK — PROCEDURAL REGION",
        f"seed {config.seed}  |  {config.size} x {config.size} cells  |  "
        f"{config.region_width_blocks} x {config.region_width_blocks} blocks",
        accent,
    )
    panel = _info_panel(fig, [0.735, 0.060, 0.25, 0.81], accent)
    panel.text(0.075, 0.955, "REGION RECORD", fontsize=16, color=tuple(accent), va="top", fontweight="bold")
    biome_lines = []
    for biome_id in BIOME_IDS:
        biome_lines.append(
            f"{BIOME_BY_ID[biome_id]['name_en']}  {region['biomes']['stats'][biome_id]['land_fraction'] * 100:.1f}%"
        )
    water_stats = region["hydrology"].get("stats", {})
    water_fraction = water_stats.get("water_fraction", float(region["hydrology"]["water_mask"].mean()))
    body = (
        f"Seed: {config.seed}\n"
        f"Grid: {config.size} x {config.size} cells\n"
        f"Cell size: {config.cell_size_blocks} blocks\n"
        f"Water: {water_fraction * 100:.1f}%  |  lakes: {int(region['hydrology']['lake_count'])}\n"
        f"Tree sample: {tree_count:,} instances\n\n"
        f"LAND BIOMES\n" + "\n".join(biome_lines)
    )
    panel.text(0.075, 0.875, body, fontsize=9.5, color=CREAM, va="top", linespacing=1.48)
    _footer(fig, region, color="#b8b09d", extra="3D view with vertical relief exaggeration")
    path = output_dir / "renders" / "region_3d_python.png"
    _save_full(fig, path)
    return path


def render_biome_plate(region: dict, biome_id: str, output_dir: str | Path) -> Path | None:
    output_dir = Path(output_dir)
    config = region["config"]
    index = BIOME_INDEX[biome_id]
    land = ~region["hydrology"]["water_mask"].astype(bool)
    mask = (region["biomes"]["biome_id"] == index) & land
    patch_size = min(128, max(64, int(config.size * 0.21)))
    patch_size = min(patch_size, config.size)
    water_penalties = {
        "old_deciduous_forest": 0.34,
        "coniferous_forest": 0.28,
        "meadows": 0.22,
        "steppe": 0.20,
        "rocky_highland": 0.10,
        "mountain_valley": 0.16,
        "peat_bog": 0.0,
        "swamp_forest": 0.0,
        "ancient_forest": 0.30,
        "corrupted_lands": 0.18,
    }
    window = _select_patch_window(
        region, mask, patch_size, water_penalties.get(biome_id, 0.2)
    )
    if window is None:
        return None
    row0, row1, col0, col1 = window

    shaded = _shaded_surface_rgb(region)
    display_height = _display_height(region)
    grid = _prepare_3d_grid(region, window, 120, shaded, display_height)
    stride = max(2, patch_size // 42)
    trees = sample_tree_instances(
        region["vegetation"]["canopy_cover"], region["vegetation"]["species_map"], config,
        config.seed + 1009 * (index + 1) + 77, stride=stride, window=window,
    )

    base_color = np.array(to_rgb(BIOME_BY_ID[biome_id]["color"]), dtype=np.float32)
    top = np.clip(base_color * 0.38 + np.array([0.035, 0.045, 0.050]), 0.0, 1.0)
    bottom = np.clip(base_color * 0.10 + np.array([0.010, 0.015, 0.018]), 0.0, 1.0)
    accent = _accent_color(BIOME_BY_ID[biome_id]["color"])
    fig = plt.figure(figsize=(16, 9), facecolor="#0b1115")
    _add_gradient_background(fig, top, bottom)
    ax = fig.add_axes([0.003, 0.032, 0.69, 0.85], projection="3d")
    ax.set_facecolor((0, 0, 0, 0))
    ax.patch.set_alpha(0.0)
    _draw_surface(ax, grid)
    tree_count, tree_max = _tree_scatter(
        ax, region, grid, display_height, window, trees, marker_scale=1.0, limit=3800
    )
    ax.set_xlim(grid["col_idx"][0], grid["col_idx"][-1])
    ax.set_ylim(grid["row_idx"][0], grid["row_idx"][-1])
    ax.set_zlim(0.0, max(grid["height_units"] * 1.04, tree_max * 1.05))
    ax.set_box_aspect((1.0, 1.0, 0.48))
    ax.view_init(elev=33 + (index % 2) * 3, azim=-56 + ((index % 3) - 1) * 7)
    ax.set_axis_off()

    _draw_title(
        fig, BIOME_BY_ID[biome_id]["name_en"].upper(),
        f"{BIOME_BY_ID[biome_id]['name_ru']}  |  representative landscape",
        accent,
    )
    panel_title, body = _biome_panel_text(region, biome_id, patch_size)
    panel = _info_panel(fig, [0.708, 0.060, 0.278, 0.81], accent)
    panel.text(0.075, 0.955, panel_title, fontsize=16, color=tuple(accent), va="top", fontweight="bold")
    panel.text(0.075, 0.875, body, fontsize=10.0, color=CREAM, va="top", linespacing=1.42)
    _footer(
        fig, region, color="#b8b09d",
        extra=f"representative tile: {patch_size} x {patch_size} cells; sampled trees: {tree_count}",
    )
    path = output_dir / "renders" / "biomes" / f"{index + 1:02d}_{biome_id}.png"
    _save_full(fig, path)
    return path


def render_biome_plates(region: dict, output_dir: str | Path) -> list[Path]:
    output_dir = Path(output_dir)
    paths = []
    for biome_id in BIOME_IDS:
        path = render_biome_plate(region, biome_id, output_dir)
        if path is not None:
            paths.append(path)
    if paths:
        _render_plate_contact_sheet(paths, output_dir / "renders" / "biome_contact_sheet.png")
    return paths


def _render_plate_contact_sheet(paths: list[Path], output_path: Path) -> None:
    columns = 5
    thumb_w, thumb_h = 640, 360
    gap = 16
    caption_h = 34
    header_h = 82
    rows = int(math.ceil(len(paths) / columns))
    width = columns * thumb_w + (columns + 1) * gap
    height = header_h + rows * (thumb_h + caption_h) + (rows + 1) * gap
    sheet = Image.new("RGB", (width, height), "#0b1115")
    draw = ImageDraw.Draw(sheet)
    draw.text((gap + 8, 18), "ANCIENT DARK — BIOME ATLAS", font=_font(34, True), fill="#f0eadc")
    draw.text(
        (gap + 10, 58),
        "REPRESENTATIVE 3D TILES FROM ONE FIXED-SEED REGION",
        font=_font(14), fill="#c7a96f",
    )
    for index, path in enumerate(paths):
        row, col = divmod(index, columns)
        x = gap + col * (thumb_w + gap)
        y = header_h + gap + row * (thumb_h + caption_h + gap)
        image = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(image, (x, y))
        name = path.stem.split("_", 1)[-1].replace("_", " ").title()
        draw.rectangle([x, y + thumb_h, x + thumb_w, y + thumb_h + caption_h], fill="#141d21")
        draw.text((x + 12, y + thumb_h + 7), name, font=_font(18), fill="#e9dfca")
        # tiny accent marker at the left edge
        draw.rectangle([x, y, x + 4, y + thumb_h], fill="#8b6d3f")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path)
