"""A committed digest of the Stage 12 language families, for conlanging.

    python -m worldgen.languages_brief

Writes planning/language-families/families.json: every family with its branches and
sub-branches, each with speakers, centre, age, the peoples who speak it, and the land
it is spoken in (biomes, climate, height, coast, way of life), plus neighbours and relic
pockets. build/ is not committed, so this is what other sessions read.
"""
from __future__ import annotations

import json

import numpy as np

from .planet import BUILD, ROOT
from .stages.s07_biomes import BIOMES

S12 = BUILD / "stages" / "s12"
OUT = ROOT / "planning" / "language-families"
LIVE = ["rain-fed farming", "wet-rice farming", "irrigated farming", "herding", "foraging", "fishing", "niche"]


def main():
    fams = json.loads((S12 / "families.json").read_text())
    events = {e["id"]: e for e in json.loads((S12 / "events.json").read_text())}
    rl = json.loads((S12 / "region_langs.json").read_text())
    regs = json.loads((BUILD / "stages" / "s10" / "regions.json").read_text())
    pop = np.array([r["pop"] for r in regs], np.float64)
    # speakers of each family / branch / sub-branch in each region
    groups = {}
    for r, ent in enumerate(rl["regions"]):
        for fi, code, pct in ent:
            w = pop[r] * pct / 100
            parts = code.split(".")
            for k in (1, 2, 3):
                groups.setdefault(".".join(parts[:k]), []).append((r, w))

    def env(code):
        g = groups.get(code)
        if not g:
            return None
        rr = np.array([x[0] for x in g]); w = np.array([x[1] for x in g]) + 1e-9
        bio = {}
        for r, ww in zip(rr, w):
            nm = BIOMES[regs[r]["biome"]]
            bio[nm] = bio.get(nm, 0) + ww
        tot = w.sum()
        live = np.bincount([regs[r]["livelihood"] for r in rr], weights=w, minlength=7)
        avg = lambda k: float(np.average([regs[r][k] for r in rr], weights=w))
        return {"biomes": [[k, round(v / tot, 2)] for k, v in sorted(bio.items(), key=lambda kv: -kv[1])[:4]],
                "mean_temp_c": round(avg("t_c"), 1), "precip_mm": int(avg("precip_mm")),
                "elev_m": int(avg("elev_m")), "coastal": round(float(np.average([regs[r]["coast"] > 0 for r in rr],
                                                                               weights=w)), 2),
                "livelihood": [[LIVE[i], round(float(live[i] / tot), 2)] for i in np.argsort(-live)[:3] if live[i] > 0.05 * tot]}

    label = {f["id"]: f["label"] for f in fams}
    out = []
    for f in fams:
        ev = events.get(f["event"]) if f["event"] is not None else None
        rec = {
            "id": f["id"], "code": f["code"], "label": f["label"], "size": f["size"], "kind": f["kind"],
            "people": f["carrier_name"], "modality": f["modality"], "speakers": f["speakers"],
            "speakers_by_people": f["speakers_by_people"], "homeland": f["homeland"],
            "age_years": f["age_years"], "age_note": ("expansion began then; the proto-language is about this old"
                                                     if f["kind"] != "background" else
                                                     "survivor of the older mosaic: 9,000 years or more"),
            "area_km2": f["area_km2"], "isolate": f["isolate"], "env": env(str(f["code"])),
            "expansion": ({"start_years_ago": ev["start_years_ago"], "regions_reached": ev["regions_reached"],
                           "regions_kept": f["regions"]} if ev else None),
            "neighbours": [[label[j], w] for j, w in f["neighbours"] if j in label],
            "enclave_in": label.get(f["enclave_in"]),
            "relic_pockets_inside": [g["label"] for g in fams if g.get("enclave_in") == f["id"]],
            "branches": [],
        }
        for b in f["branches"]:
            rec["branches"].append({
                "code": b["code"], "speakers": b["speakers"], "centre": {"lat": b["lat"], "lon": b["lon"]},
                "area_km2": b["area_km2"], "env": env(b["code"]),
                "subs": [{"code": s["code"], "speakers": s["speakers"], "centre": {"lat": s["lat"], "lon": s["lon"]},
                          "env": env(s["code"])} for s in b["subs"]]})
        out.append(rec)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "families.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"{len(out)} families -> {OUT / 'families.json'}")


if __name__ == "__main__":
    main()
