"""Hand-made pins and overrides (world/pins.yaml) for the human-geography stages."""
from __future__ import annotations

import yaml

from .planet import WORLD

SECTIONS = {
    "regions": {"extra_seeds": []},
    "settlements": {"add": [], "forbid": []},
    "peoples": {"heartlands": {}},
    "languages": {"homelands": {}},
    "religions": {"centres": {}},
    "polities": {"fixed": []},
}


def load_pins() -> dict:
    """The pins file merged over empty defaults; unknown sections are refused so a typo
    doesn't silently do nothing."""
    path = WORLD / "pins.yaml"
    raw = yaml.safe_load(path.read_text()) if path.exists() else None
    raw = raw or {}
    unknown = set(raw) - set(SECTIONS)
    if unknown:
        raise ValueError(f"world/pins.yaml: unknown sections {sorted(unknown)}")
    out = {}
    for sec, defaults in SECTIONS.items():
        got = raw.get(sec) or {}
        bad = set(got) - set(defaults)
        if bad:
            raise ValueError(f"world/pins.yaml: unknown keys in {sec}: {sorted(bad)}")
        out[sec] = {k: (got.get(k) if got.get(k) is not None else v) for k, v in defaults.items()}
    return out
