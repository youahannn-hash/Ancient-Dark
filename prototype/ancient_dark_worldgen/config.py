from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path


@dataclass(frozen=True)
class WorldConfig:
    """Parameters for one reproducible regional generation run."""

    seed: int = 20261222
    size: int = 640
    cell_size_blocks: int = 4
    min_height_blocks: int = 63
    max_height_blocks: int = 224
    mountain_strength: float = 1.0
    hill_frequency: float = 1.0
    forest_density: float = 1.0
    humidity_bias: float = 0.0
    temperature_bias: float = 0.0
    biome_frequency: float = 1.0
    water_amount: float = 1.0
    river_threshold_fraction: float = 0.0070
    lake_min_area_fraction: float = 0.00060
    lake_min_depth: float = 0.040
    wetland_fraction: float = 0.080
    peat_bog_share: float = 0.550
    mountain_valley_share: float = 0.350
    ancient_forest_fraction: float = 0.050
    corrupted_land_fraction: float = 0.030
    geomorphology_seed_offset: int = 0

    def validate(self) -> "WorldConfig":
        if not 128 <= self.size <= 1024:
            raise ValueError("size must be between 128 and 1024")
        if self.cell_size_blocks < 1:
            raise ValueError("cell_size_blocks must be positive")
        if self.max_height_blocks <= self.min_height_blocks:
            raise ValueError("max_height_blocks must be greater than min_height_blocks")
        if not (0 <= self.ancient_forest_fraction < 0.4):
            raise ValueError("ancient_forest_fraction is outside the supported range")
        if not (0 <= self.corrupted_land_fraction < 0.2):
            raise ValueError("corrupted_land_fraction is outside the supported range")
        for name in ("wetland_fraction", "peat_bog_share", "mountain_valley_share"):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0 and 1")
        return self

    @property
    def region_width_blocks(self) -> int:
        return self.size * self.cell_size_blocks

    @property
    def height_scale_blocks(self) -> float:
        return float(self.max_height_blocks - self.min_height_blocks)

    def with_changes(self, **changes) -> "WorldConfig":
        return replace(self, **changes).validate()

    def to_dict(self) -> dict:
        return asdict(self)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def from_dict(cls, values: dict) -> "WorldConfig":
        allowed = {field for field in cls.__dataclass_fields__}
        return cls(**{key: value for key, value in values.items() if key in allowed}).validate()
