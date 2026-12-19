"""Stage 15: migration within states and colonisation (a light touch on Stages 11 and 12).

States move people. Officials, soldiers, settlers and traders from a state's core spread
through its provinces; provincials are drawn to the capital and the central cities; the
colonial empires settle their trading posts, colonies and colonial provinces. This stage
nudges the distributions of peoples (Stage 11) and language families (Stage 12) to match,
without large-scale change: each region keeps most of what it had.

For every region in a state, the shares of peoples and of language families are mixed
with the composition of the state's core (its regions within CORE_KM of the seat):

    new = (1 - m) * old + m * core

The rate m depends on the state's size, its age, and whether the region holds one of its
central cities. The capital also takes in the state's average composition (provincials
moving to court). Colonies mix with their overlord's core at much higher rates, and
protectorates take a little of it in their capital.

Stages 11 and 12 are left unchanged; the adjusted tables are written here and the map
export prefers them.

Outputs (build/stages/s15): shares.npy, regions_top.json (as Stage 11), region_langs.json,
families.json, dominant.npy, dominant_branch.npy (as Stage 12), stats.json.
"""
from __future__ import annotations

import json
import time

import numpy as np
from scipy.spatial import cKDTree

from .. import sphere
from ..planet import BUILD, load_planet

ST = BUILD / "stages"
OUT = ST / "s15"

CORE_KM = 250.0
M_STATE = {"great": 0.06, "mid": 0.04, "small": 0.025}     # spread through the provinces
M_CENTRAL = 0.06                                           # extra in each central city's region
M_CAPITAL_IN = 0.08                                        # provincials drawn to the capital
M_COLONY = {"trading post": 0.35, "colony": 0.25, "colonial province": 0.12}
M_COLONY_CITY = 0.15                                       # extra at the colony's port
M_PROTECT = 0.03                                           # overlord's people at a protectorate's capital


def run(n: int = 2048) -> dict:
    t0 = time.time()
    log = lambda m: print(f"    [{time.time() - t0:6.1f}s] {m}", flush=True)
    planet = load_planet()
    R_km = planet.radius_km
    OUT.mkdir(parents=True, exist_ok=True)
    regs = json.loads((ST / "s10" / "regions.json").read_text())
    NR = len(regs)
    lat = np.array([r["lat"] for r in regs]); lon = np.array([r["lon"] for r in regs])
    pop = np.array([r["pop"] for r in regs], np.float64)
    area = np.array([r["area_km2"] for r in regs], np.float64)
    xyz = sphere.latlon_to_xyz(lat, lon).reshape(-1, 3)
    kd = cKDTree(xyz)
    near = lambda la_, lo_: int(kd.query(sphere.latlon_to_xyz(la_, lo_).reshape(3))[1])
    chord = lambda km_: 2 * np.sin(km_ / R_km / 2)

    sh0 = np.load(ST / "s11" / "shares.npy").astype(np.float64)
    peo = json.loads((ST / "s11" / "peoples.json").read_text())
    names = [p["name"] for p in peo]
    rl = json.loads((ST / "s12" / "region_langs.json").read_text())
    fams = json.loads((ST / "s12" / "families.json").read_text())
    code_f = {fo["code"]: i for i, fo in enumerate(fams)}
    pid = np.load(ST / "s14" / "polity.npy")
    po = json.loads((ST / "s14" / "polities.json").read_text())
    by_code = {x["code"]: k for k, x in enumerate(po)}

    # language tables as dicts {(family, branch code): fraction}
    L0 = [{(fi, c): p_ / 100.0 for fi, c, p_ in ent} for ent in rl["regions"]]

    def lang_mix(ds, ws):
        out = {}
        for d, w in zip(ds, ws):
            for k_, v in d.items():
                out[k_] = out.get(k_, 0.0) + w * v
        s = sum(ws)
        return {k_: v / s for k_, v in out.items()} if s > 0 else {}

    # core composition of each state
    core_sh, core_L, avg_sh, avg_L = {}, {}, {}, {}
    for k, x in enumerate(po):
        mem = np.where(pid == k)[0]
        if not len(mem):
            continue
        seat = near(x["seat"]["lat"], x["seat"]["lon"])
        cr = [r for r in kd.query_ball_point(xyz[seat], chord(CORE_KM)) if pid[r] == k] or [seat]
        w = pop[cr]
        if w.sum() <= 0:
            continue
        core_sh[k] = (sh0[:, cr] * w).sum(1) / w.sum()
        core_L[k] = lang_mix([L0[r] for r in cr], list(w))
        wa = pop[mem]
        avg_sh[k] = (sh0[:, mem] * wa).sum(1) / max(wa.sum(), 1)
        avg_L[k] = lang_mix([L0[r] for r in mem], list(wa))

    # mixing plan: per region, a list of (weight, source composition)
    plan = [[] for _ in range(NR)]
    colonists = {}
    for k, x in enumerate(po):
        if k not in core_sh:
            continue
        mem = np.where((pid == k) & (pop > 0))[0]
        rel = x["relations"]
        age = float(np.clip(x.get("founded_years_ago", 400) / 500.0, 0.5, 1.5))
        cities = {near(c["lat"], c["lon"]) for c in x.get("central_cities", [])}
        cap = near(x["central_cities"][0]["lat"], x["central_cities"][0]["lon"]) if x.get("central_cities") else None
        if x["structure"] in M_COLONY and rel.get("colony_of") in by_code:
            o = by_code[rel["colony_of"]]
            if o not in core_sh:
                continue
            m = M_COLONY[x["structure"]]
            for r in mem:
                mm = m + (M_COLONY_CITY if r in cities else 0.0)
                plan[r].append((mm, ("core", o)))
                colonists[o] = colonists.get(o, 0.0) + mm * pop[r]
            continue
        m = M_STATE.get(x["tier"], 0.03) * age
        for r in mem:
            plan[r].append((m + (M_CENTRAL if r in cities else 0.0), ("core", k)))
        if cap is not None and pid[cap] == k:
            plan[cap].append((M_CAPITAL_IN, ("avg", k)))
        if rel.get("protectorate_of") in by_code and cap is not None:
            o = by_code[rel["protectorate_of"]]
            if o in core_sh:
                plan[cap].append((M_PROTECT, ("core", o)))
                colonists[o] = colonists.get(o, 0.0) + M_PROTECT * pop[cap]

    # apply
    sh = sh0.copy()
    L = [dict(d) for d in L0]
    moved_p = moved_l = 0.0
    for r in range(NR):
        if not plan[r]:
            continue
        tot = min(sum(w for w, _ in plan[r]), 0.6)
        scale = tot / sum(w for w, _ in plan[r])
        ws, srcs_sh, srcs_L = [1 - tot], [sh0[:, r]], [L0[r]]
        for w, (kind, k) in plan[r]:
            ws.append(w * scale)
            srcs_sh.append(core_sh[k] if kind == "core" else avg_sh[k])
            srcs_L.append(core_L[k] if kind == "core" else avg_L[k])
        sh[:, r] = sum(w * v for w, v in zip(ws, srcs_sh))
        sh[:, r] /= sh[:, r].sum()
        L[r] = lang_mix(srcs_L, ws)
        moved_p += 0.5 * np.abs(sh[:, r] - sh0[:, r]).sum() * pop[r]
        keys_ = set(L[r]) | set(L0[r])
        moved_l += 0.5 * sum(abs(L[r].get(q, 0) - L0[r].get(q, 0)) for q in keys_) * pop[r]
    log(f"{moved_p / 1e6:.1f}M people and {moved_l / 1e6:.1f}M speakers shifted "
        f"({moved_p / pop.sum():.1%} and {moved_l / pop.sum():.1%} of the world)")

    # ------------------------------------------------------------------ tables
    top_r = []
    for r in range(NR):
        o = np.argsort(-sh[:, r])[:4]
        top_r.append([[int(i), round(float(sh[i, r]) * 100, 1)] for i in o if sh[i, r] >= 0.01])
    out_r = []
    dominant = np.full(NR, -1, np.int32)
    dom_branch = np.zeros(NR, np.int16)
    for r in range(NR):
        d = L[r]
        if not d:
            out_r.append([]); continue
        tot = sum(d.values())
        top = sorted(d.items(), key=lambda kv: -kv[1])
        fam_tot = {}
        for (fi, c), v in top:
            fam_tot[fi] = fam_tot.get(fi, 0) + v
        best = max(fam_tot, key=fam_tot.get)
        dominant[r] = best
        c_best = next(c for (fi, c), v in top if fi == best)
        dom_branch[r] = int(c_best.split(".")[1]) if c_best.count(".") >= 2 else 0
        out_r.append([[fi, c, round(v / tot * 100, 1)] for (fi, c), v in top[:4] if v / tot >= 0.01])

    # families: update speakers, regions and area by the change
    fam_new = json.loads(json.dumps(fams))
    old_f = np.zeros(len(fams)); new_f = np.zeros(len(fams))
    old_n = np.zeros(len(fams)); new_n = np.zeros(len(fams))
    old_a = np.zeros(len(fams)); new_a = np.zeros(len(fams))
    for r in range(NR):
        for src, sp, nn, aa in ((rl["regions"][r], old_f, old_n, old_a), (out_r[r], new_f, new_n, new_a)):
            seen = set()
            for fi, c, p_ in src:
                sp[fi] += pop[r] * p_ / 100.0
                if fi not in seen:
                    seen.add(fi); nn[fi] += 1; aa[fi] += area[r]
    old_dom = np.load(ST / "s12" / "dominant.npy")
    for i, fo in enumerate(fam_new):
        fo["speakers"] = int(max(fo["speakers"] + new_f[i] - old_f[i], 0))
        fo["regions"] = int(max(fo["regions"] + new_n[i] - old_n[i], 0))
        fo["area_km2"] = int(max(fo["area_km2"] + new_a[i] - old_a[i], 0))
        fo["main_in_regions"] = int((dominant == i).sum())

    # ------------------------------------------------------------------ save
    changed_dom = int(((dominant != old_dom) & (pop > 0)).sum())
    gains = sorted(((fam_new[i]["label"], int(new_f[i] - old_f[i])) for i in range(len(fams))), key=lambda kv: -kv[1])
    sh_old_tot = (sh0 * pop).sum(1); sh_new_tot = (sh * pop).sum(1)
    pres_old = ((sh0 >= 0.01) & (pop > 0)).sum(1); pres_new = ((sh >= 0.01) & (pop > 0)).sum(1)
    stats = {"people_shifted": int(moved_p), "speakers_shifted": int(moved_l),
             "share_of_world_people": round(moved_p / pop.sum(), 4),
             "share_of_world_speakers": round(moved_l / pop.sum(), 4),
             "regions_with_new_main_family": changed_dom,
             "colonists_and_settlers_abroad": {po[o]["label"]: int(v) for o, v in
                                               sorted(colonists.items(), key=lambda kv: -kv[1])},
             "families_gaining_most": gains[:8], "families_losing_most": gains[-8:][::-1],
             "peoples_spread": {names[i]: [int(pres_old[i]), int(pres_new[i])] for i in range(len(names))
                                if pres_new[i] != pres_old[i]},
             "peoples_totals_unchanged_check": round(float(abs(sh_new_tot.sum() - sh_old_tot.sum()) / sh_old_tot.sum()), 6)}
    np.save(OUT / "shares.npy", sh.astype(np.float32))
    (OUT / "regions_top.json").write_text(json.dumps({"names": names, "regions": top_r}, separators=(",", ":")))
    np.save(OUT / "dominant.npy", dominant)
    np.save(OUT / "dominant_branch.npy", dom_branch)
    (OUT / "families.json").write_text(json.dumps(fam_new, ensure_ascii=False, indent=1))
    (OUT / "region_langs.json").write_text(json.dumps(
        {"families": rl["families"], "ids": rl["ids"], "regions": out_r}, ensure_ascii=False, separators=(",", ":")))
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    log(json.dumps({k: v for k, v in stats.items() if not isinstance(v, (dict, list))}))
    return stats


if __name__ == "__main__":
    run()
