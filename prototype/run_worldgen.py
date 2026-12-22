#!/usr/bin/env python3
"""Command-line entry point for the Ancient Dark procedural world prototype."""

from __future__ import annotations

import argparse
from pathlib import Path

from ancient_dark_worldgen.config import WorldConfig
from ancient_dark_worldgen.pipeline import run_region_pipeline, verify_determinism


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate one reproducible Ancient Dark region.")
    parser.add_argument("--seed", type=int, default=20261222, help="Fixed generation seed.")
    parser.add_argument("--size", type=int, default=640, help="Region size in cells (128-1024).")
    parser.add_argument("--output", type=Path, default=None, help="Output directory.")
    parser.add_argument("--no-render", action="store_true", help="Generate data only; skip maps and renders.")
    parser.add_argument("--verify-determinism", action="store_true",
                        help="Run two small generations and compare their fingerprints.")
    parser.add_argument("--smoke-size", type=int, default=160, help="Size used by the determinism check.")
    parser.add_argument("--mountain-strength", type=float, default=1.0)
    parser.add_argument("--hill-frequency", type=float, default=1.0)
    parser.add_argument("--forest-density", type=float, default=1.0)
    parser.add_argument("--humidity-bias", type=float, default=0.0)
    parser.add_argument("--temperature-bias", type=float, default=0.0)
    parser.add_argument("--biome-frequency", type=float, default=1.0)
    parser.add_argument("--water-amount", type=float, default=1.0)
    parser.add_argument("--wetland-fraction", type=float, default=0.080)
    parser.add_argument("--ancient-fraction", type=float, default=0.050)
    parser.add_argument("--corrupted-fraction", type=float, default=0.030)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config = WorldConfig(
        seed=args.seed,
        size=args.size,
        mountain_strength=args.mountain_strength,
        hill_frequency=args.hill_frequency,
        forest_density=args.forest_density,
        humidity_bias=args.humidity_bias,
        temperature_bias=args.temperature_bias,
        biome_frequency=args.biome_frequency,
        water_amount=args.water_amount,
        wetland_fraction=args.wetland_fraction,
        ancient_forest_fraction=args.ancient_fraction,
        corrupted_land_fraction=args.corrupted_fraction,
    ).validate()

    if args.verify_determinism:
        result = verify_determinism(config, smoke_size=args.smoke_size)
        print(result)
        if not result["identical"]:
            return 2

    output = args.output or (Path(__file__).resolve().parent / "output" / f"ancient_dark_region_{config.seed}")
    summary = run_region_pipeline(config, output, render=not args.no_render)
    print(f"seed={config.seed} fingerprint={summary['fingerprint'][:16]}")
    print(f"output={output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

