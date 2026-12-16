"""Planet constants loaded from world/planet.yaml, plus derived quantities."""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world"
BUILD = ROOT / "build"

EARTH_RADIUS_KM = 6371.0


@dataclass(frozen=True)
class Planet:
    radius_km: float
    gravity_g: float
    axial_tilt_deg: float
    day_hours: float
    lapse_rate_K_per_km: float
    target_land_fraction: float
    seed: int
    raw: dict

    @property
    def circumference_km(self) -> float:
        return 2 * math.pi * self.radius_km

    @property
    def surface_area_km2(self) -> float:
        return 4 * math.pi * self.radius_km**2

    @property
    def tropic_deg(self) -> float:
        return self.axial_tilt_deg

    @property
    def polar_circle_deg(self) -> float:
        return 90.0 - self.axial_tilt_deg

    def km_per_degree(self) -> float:
        return self.circumference_km / 360.0

    def summary(self) -> dict:
        return {
            "radius_km": self.radius_km,
            "circumference_km": round(self.circumference_km, 1),
            "surface_area_km2": round(self.surface_area_km2),
            "gravity_g": self.gravity_g,
            "axial_tilt_deg": self.axial_tilt_deg,
            "tropic_deg": self.tropic_deg,
            "polar_circle_deg": self.polar_circle_deg,
            "day_hours": self.day_hours,
            "lapse_rate_K_per_km": self.lapse_rate_K_per_km,
        }


def load_planet(path: Path | None = None) -> Planet:
    d = yaml.safe_load((path or WORLD / "planet.yaml").read_text())
    return Planet(
        radius_km=float(d["radius_km"]),
        gravity_g=float(d["gravity_g"]),
        axial_tilt_deg=float(d["axial_tilt_deg"]),
        day_hours=float(d["day_hours"]),
        lapse_rate_K_per_km=float(d["lapse_rate_K_per_km"]),
        target_land_fraction=float(d["target_land_fraction"]),
        seed=int(d["seed"]),
        raw=d,
    )
