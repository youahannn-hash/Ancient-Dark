from __future__ import annotations

import zlib
from functools import lru_cache

import numpy as np


def make_coordinates(size: int) -> tuple[np.ndarray, np.ndarray]:
    axis = np.linspace(0.0, 1.0, size, dtype=np.float32)
    return np.meshgrid(axis, axis)


def smoothstep(edge0: float, edge1: float, value):
    width = edge1 - edge0
    if width == 0:
        return (np.asarray(value) >= edge1).astype(np.float32)
    t = np.clip((value - edge0) / width, 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def normalize_signed(values: np.ndarray, low: float = 0.01, high: float = 0.99) -> np.ndarray:
    lo, hi = np.quantile(values, [low, high])
    centered = (values - 0.5 * (lo + hi)) / max(0.5 * (hi - lo), 1e-6)
    return np.clip(centered, -1.0, 1.0).astype(np.float32)


def normalize01(values: np.ndarray, low: float = 0.01, high: float = 0.99) -> np.ndarray:
    lo, hi = np.quantile(values, [low, high])
    return np.clip((values - lo) / max(hi - lo, 1e-6), 0.0, 1.0).astype(np.float32)


class GradientNoise:
    """Periodic gradient noise with a closed hash table."""

    def __init__(self, seed_sequence, period: int = 256):
        self.period = period
        rng = np.random.default_rng(seed_sequence)
        angles = rng.uniform(0.0, 2.0 * np.pi, (period, period))
        self.gx = np.cos(angles).astype(np.float32)
        self.gy = np.sin(angles).astype(np.float32)
        self.ox, self.oy = rng.uniform(0.0, period, 2)

    def __call__(self, x, y) -> np.ndarray:
        x, y = np.broadcast_arrays(np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32))
        x = x + np.float32(self.ox)
        y = y + np.float32(self.oy)
        xi = np.floor(x).astype(np.int64)
        yi = np.floor(y).astype(np.int64)
        xf = (x - xi).astype(np.float32)
        yf = (y - yi).astype(np.float32)

        ix = xi % self.period
        iy = yi % self.period
        ix1 = (ix + 1) % self.period
        iy1 = (iy + 1) % self.period

        n00 = self.gx[iy, ix] * xf + self.gy[iy, ix] * yf
        n10 = self.gx[iy, ix1] * (xf - 1.0) + self.gy[iy, ix1] * yf
        n01 = self.gx[iy1, ix] * xf + self.gy[iy1, ix] * (yf - 1.0)
        n11 = self.gx[iy1, ix1] * (xf - 1.0) + self.gy[iy1, ix1] * (yf - 1.0)

        u = xf * xf * xf * (xf * (xf * 6.0 - 15.0) + 10.0)
        v = yf * yf * yf * (yf * (yf * 6.0 - 15.0) + 10.0)
        nx0 = n00 + u * (n10 - n00)
        nx1 = n01 + u * (n11 - n01)
        return (nx0 + v * (nx1 - nx0)).astype(np.float32, copy=False)


class NoiseBank:
    """Named noise fields derived from one master seed."""

    def __init__(self, seed: int):
        self.seed = int(seed) & 0xFFFFFFFF
        self._noise: dict[str, GradientNoise] = {}

    def _field_seed(self, name: str) -> np.random.SeedSequence:
        checksum = zlib.crc32(name.encode("utf-8")) & 0xFFFFFFFF
        return np.random.SeedSequence([self.seed, checksum])

    @lru_cache(maxsize=256)
    def _get(self, name: str) -> GradientNoise:
        return GradientNoise(self._field_seed(name))

    def field(self, name: str) -> GradientNoise:
        return self._get(name)

    def fbm(self, name: str, x, y, frequency: float, octaves: int = 4,
            persistence: float = 0.5, lacunarity: float = 2.0) -> np.ndarray:
        noise = self.field(name)
        total = 0.0
        amplitude = 1.0
        norm = 0.0
        f = float(frequency)
        for octave in range(octaves):
            sample = noise(x * f + octave * 19.19, y * f + octave * 37.31)
            total = total + sample * amplitude
            norm += amplitude
            amplitude *= persistence
            f *= lacunarity
        return (total / norm).astype(np.float32)

    def fbm01(self, name: str, x, y, frequency: float, octaves: int = 4,
              persistence: float = 0.5, lacunarity: float = 2.0) -> np.ndarray:
        return np.clip(0.5 * (self.fbm(name, x, y, frequency, octaves, persistence, lacunarity) + 1.0), 0.0, 1.0)

    def ridged(self, name: str, x, y, frequency: float, octaves: int = 4,
               persistence: float = 0.5, lacunarity: float = 2.0) -> np.ndarray:
        noise = self.field(name)
        total = 0.0
        amplitude = 1.0
        norm = 0.0
        f = float(frequency)
        for octave in range(octaves):
            sample = 1.0 - np.abs(noise(x * f + octave * 23.17, y * f + octave * 41.03))
            total = total + sample * amplitude
            norm += amplitude
            amplitude *= persistence
            f *= lacunarity
        return np.clip(total / norm, 0.0, 1.0).astype(np.float32)

    def warped_fbm(self, name: str, x, y, frequency: float, octaves: int = 4,
                   warp_amplitude: float = 0.06, warp_frequency: float = 2.0,
                   persistence: float = 0.5) -> np.ndarray:
        wx = x + warp_amplitude * self.fbm(name + ":wx", x, y, warp_frequency, 3)
        wy = y + warp_amplitude * self.fbm(name + ":wy", x, y, warp_frequency, 3)
        return self.fbm(name, wx, wy, frequency, octaves, persistence)

    def percentile_mask(self, values: np.ndarray, eligible: np.ndarray, fraction: float,
                        higher_is_more: bool = True) -> np.ndarray:
        selected = np.zeros(values.shape, dtype=bool)
        if fraction <= 0:
            return selected
        candidates = values[eligible]
        if candidates.size == 0:
            return selected
        fraction = min(1.0, max(0.0, float(fraction)))
        threshold = np.quantile(candidates, 1.0 - fraction if higher_is_more else fraction)
        if higher_is_more:
            selected[eligible] = values[eligible] >= threshold
        else:
            selected[eligible] = values[eligible] <= threshold
        return selected
