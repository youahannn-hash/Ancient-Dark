from __future__ import annotations

import heapq
import math

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, generate_binary_structure, label

from .config import WorldConfig


def _priority_flood(dem: np.ndarray, epsilon: float = 1e-6) -> np.ndarray:
    rows, cols = dem.shape
    filled = dem.astype(np.float64, copy=True)
    closed = np.zeros(dem.shape, dtype=bool)
    heap: list[tuple[float, int, int]] = []

    def push(i: int, j: int) -> None:
        if not closed[i, j]:
            closed[i, j] = True
            heapq.heappush(heap, (float(filled[i, j]), i, j))

    for i in range(rows):
        push(i, 0)
        push(i, cols - 1)
    for j in range(1, cols - 1):
        push(0, j)
        push(rows - 1, j)

    neighbors = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while heap:
        elevation, i, j = heapq.heappop(heap)
        for di, dj in neighbors:
            ni, nj = i + di, j + dj
            if 0 <= ni < rows and 0 <= nj < cols and not closed[ni, nj]:
                closed[ni, nj] = True
                next_elevation = filled[ni, nj]
                if next_elevation <= elevation:
                    next_elevation = elevation + epsilon
                    filled[ni, nj] = next_elevation
                heapq.heappush(heap, (float(next_elevation), ni, nj))
    return filled


def _d8_receivers(filled: np.ndarray) -> np.ndarray:
    rows, cols = filled.shape
    receiver = -np.ones(rows * cols, dtype=np.int64)
    if rows < 3 or cols < 3:
        return receiver
    center = filled[1:-1, 1:-1]
    best_slope = np.zeros(center.shape, dtype=np.float64)
    best_flat = -np.ones(center.shape, dtype=np.int64)
    inner_cols = cols - 2
    inner_rows = rows - 2
    base_rows = np.arange(inner_rows)[:, None] + 1
    base_cols = np.arange(inner_cols)[None, :] + 1

    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di == 0 and dj == 0:
                continue
            neighbor = filled[1 + di : rows - 1 + di, 1 + dj : cols - 1 + dj]
            drop = center - neighbor
            distance = math.hypot(di, dj)
            slope = drop / distance
            better = (drop > 0.0) & (slope > best_slope)
            if not np.any(better):
                continue
            best_slope[better] = slope[better]
            neighbor_flat = ((base_rows + di) * cols + (base_cols + dj)).astype(np.int64)
            best_flat[better] = neighbor_flat[better]
    interior = (np.arange(rows)[:, None] * cols + np.arange(cols)[None, :])[1:-1, 1:-1]
    receiver[interior.ravel()] = best_flat.ravel()
    return receiver


def _flow_accumulation(filled: np.ndarray, receivers: np.ndarray) -> np.ndarray:
    accumulation = np.ones(filled.size, dtype=np.int64)
    order = np.argsort(filled.ravel(), kind="stable")[::-1]
    flat_receivers = receivers.ravel()
    for index in order:
        recipient = flat_receivers[index]
        if recipient >= 0:
            accumulation[recipient] += accumulation[index]
    return accumulation.reshape(filled.shape)


def generate_hydrology(terrain: dict, config: WorldConfig) -> dict[str, np.ndarray]:
    config.validate()
    height = terrain["height"].astype(np.float64)
    rows, cols = height.shape
    area = rows * cols
    water_factor = max(0.2, float(config.water_amount))

    filled = _priority_flood(height, epsilon=1e-6)
    receivers = _d8_receivers(filled)
    accumulation = _flow_accumulation(filled, receivers)

    depression_depth = filled - height
    depth_threshold = max(0.0025, config.lake_min_depth / water_factor)
    lake_candidates = depression_depth > depth_threshold
    min_lake_cells = max(8, int(area * config.lake_min_area_fraction / water_factor))
    lake_mask = np.zeros(height.shape, dtype=bool)
    lake_count = 0
    if np.any(lake_candidates):
        labels, count = label(lake_candidates, structure=generate_binary_structure(2, 2))
        sizes = np.bincount(labels.ravel())
        valid = sizes >= min_lake_cells
        valid[0] = False
        lake_mask = valid[labels]
        lake_count = int(np.count_nonzero(valid))

    base_threshold = max(30.0, area * config.river_threshold_fraction / water_factor)
    stream_order = np.zeros(height.shape, dtype=np.uint8)
    stream_order[accumulation >= base_threshold] = 1
    stream_order[accumulation >= 4.0 * base_threshold] = 2
    stream_order[accumulation >= 16.0 * base_threshold] = 3
    stream_order[lake_mask] = 0

    river_mask = stream_order >= 1
    wide2 = stream_order >= 2
    wide3 = stream_order >= 3
    if np.any(wide2):
        river_mask |= binary_dilation(wide2, iterations=1)
    if np.any(wide3):
        river_mask |= binary_dilation(wide3, iterations=2)

    slope_threshold = np.quantile(terrain["slope"], 0.45)
    height_threshold = np.quantile(height, 0.45)
    lowland_channels = river_mask & (terrain["slope"] <= slope_threshold) & (height <= height_threshold)
    if np.any(lowland_channels):
        river_mask |= binary_dilation(lowland_channels, iterations=1)
    river_mask &= ~lake_mask

    water_mask = lake_mask | river_mask
    distance_to_water = distance_transform_edt(~water_mask).astype(np.float32)
    scale = max(4.0, config.size * 0.050)
    water_proximity = np.exp(-distance_to_water / scale).astype(np.float32)
    water_proximity[water_mask] = 1.0
    lake_surface = np.where(lake_mask, filled, np.nan).astype(np.float32)

    return {
        "filled": filled.astype(np.float32),
        "flow_direction": receivers.reshape(height.shape).astype(np.int32),
        "flow_accumulation": accumulation,
        "river_mask": river_mask,
        "lake_mask": lake_mask,
        "water_mask": water_mask,
        "stream_order": stream_order,
        "lake_surface": lake_surface,
        "depression_depth": depression_depth.astype(np.float32),
        "distance_to_water": distance_to_water,
        "water_proximity": water_proximity,
        "lake_count": np.int32(lake_count),
        "river_base_threshold": np.float32(base_threshold),
        "lake_min_area_cells": np.int32(min_lake_cells),
        "stats": {
            "lake_cells": int(lake_mask.sum()),
            "river_cells": int(river_mask.sum()),
            "water_fraction": float(water_mask.mean()),
            "lake_count": lake_count,
            "max_flow_accumulation": int(accumulation.max()),
        },
    }

