"""Language, people and context data for every state and zone, for choosing official languages
(asked for by the conlang work; plan: planning/conlang/state-languages-plan.md).

    python -m worldgen.polity_language_data    ->  planning/polities/state-languages-data.json

Reads Stages 10-15 from build/stages. Shares are after Stage 15 (migration and levelling).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from . import sphere
from . import species_politics as SPP
from .planet import load_planet

ROOT = Path(__file__).resolve().parents[2]
ST = ROOT / "build" / "stages"
OUT = ROOT / "planning" / "polities" / "state-languages-data.json"
CORE_KM = 250.0          # as in Stage 15
CUT = 0.97               # keep the largest sub-branches until this share is covered
PORTS = ("Seaport", "River-mouth port", "River port", "Lake port")
OVERLAND = ("Oasis", "Pass town", "Market town", "Confluence")


def fix(s):
    return s.replace("Vēsadō", "Bēsadō") if isinstance(s, str) else s


def main() -> None:
    R_km = load_planet().radius_km
    regs = json.loads((ST / "s10" / "regions.json").read_text())
    NR = len(regs)
    lat = np.array([r["lat"] for r in regs]); lon = np.array([r["lon"] for r in regs])
    pop = np.array([r["pop"] for r in regs], np.float64)
    coast = np.array([bool(r["coast"]) for r in regs])
    xyz = sphere.latlon_to_xyz(lat, lon).reshape(-1, 3)
    kd = cKDTree(xyz)
    near = lambda la_, lo_: int(kd.query(sphere.latlon_to_xyz(la_, lo_).reshape(3))[1])
    chord = 2 * np.sin(CORE_KM / R_km / 2)

    peo = json.loads((ST / "s11" / "peoples.json").read_text())
    names = [p["name"] for p in peo]
    keys = [p.get("key", "humans") for p in peo]
    sh = np.load(ST / "s15" / "shares.npy").astype(np.float64)
    sg = np.load(ST / "s14" / "subgroup.npy")
    rl = json.loads((ST / "s15" / "region_langs.json").read_text())
    fams = json.loads((ST / "s12" / "families.json").read_text())
    flab = {f["code"]: fix(f["label"]) for f in fams}
    po = json.loads((ST / "s14" / "polities.json").read_text())
    zs = json.loads((ST / "s14" / "zones.json").read_text())
    emp = json.loads((ST / "s14" / "empires.json").read_text())
    trads = json.loads((ST / "s15" / "traditions.json").read_text())
    tr_by_label = {fix(t["label"]): t for t in trads}
    setl = json.loads((ST / "s11" / "settlements.json").read_text())
    pid = np.load(ST / "s14" / "polity.npy")
    zone = np.load(ST / "s14" / "zone.npy")
    by_code = {x["code"]: k for k, x in enumerate(po)}

    # region languages as {sub-branch code: fraction}; the code starts with the family code
    RL = [{}] * NR
    for r, ent in enumerate(rl["regions"]):
        d = {}
        for fi, c, p_ in ent:
            d[str(c)] = d.get(str(c), 0.0) + p_ / 100.0
        RL[r] = d

    def langs(rs):
        rs = [r for r in rs if pop[r] > 0]
        tot, acc = sum(pop[r] for r in rs), {}
        for r in rs:
            for c, v in RL[r].items():
                acc[c] = acc.get(c, 0.0) + v * pop[r]
        if tot <= 0:
            return {"speakers": 0, "families": []}
        flat = sorted(((c, v / tot) for c, v in acc.items()), key=lambda kv: -kv[1])
        kept, cum = [], 0.0
        for c, v in flat:
            kept.append((c, v)); cum += v
            if cum >= CUT:
                break
        fam = {}
        for c, v in kept:
            parts = c.split(".")
            f = fam.setdefault(int(parts[0]), {"family": int(parts[0]), "label": flab.get(int(parts[0]), ""),
                                               "share": 0.0, "branches": {}})
            f["share"] += v
            if len(parts) > 1:
                b = f["branches"].setdefault(".".join(parts[:2]), {"branch": ".".join(parts[:2]), "share": 0.0, "subs": []})
                b["share"] += v
                if len(parts) > 2:
                    b["subs"].append({"sub": c, "share": round(v, 4)})
        out = []
        for f in sorted(fam.values(), key=lambda f: -f["share"]):
            f["share"] = round(f["share"], 4)
            f["branches"] = [dict(b, share=round(b["share"], 4)) for b in
                             sorted(f["branches"].values(), key=lambda b: -b["share"])]
            out.append(f)
        return {"speakers": int(tot), "covered": round(cum, 4), "families": out}

    def top_sub(rs):
        acc = {}
        for r in rs:
            for c, v in RL[r].items():
                acc[c] = acc.get(c, 0.0) + v * max(pop[r], 1.0)
        return max(acc, key=acc.get) if acc else None

    def peoples(rs):
        rs = np.array([r for r in rs if pop[r] > 0], int)
        if not len(rs):
            return []
        w = sh[:, rs] * pop[rs]
        tot = w.sum()
        out = []
        for i in np.argsort(-w.sum(1)):
            v = w[i].sum() / tot
            if v < 0.002:
                break
            row = {"people": names[i], "share": round(float(v), 4)}
            if keys[i] in SPP.SUBGROUPS:
                subs = SPP.SUBGROUPS[keys[i]]
                sgw = np.bincount(np.clip(sg[i, rs], 0, None), weights=w[i], minlength=len(subs))
                row["subgroups"] = [{"subgroup": subs[j][0], "share": round(float(sgw[j] / tot), 4)}
                                    for j in np.argsort(-sgw) if sgw[j] / tot >= 0.001]
            out.append(row)
        return out

    def core_of(seat, mem_mask):
        s0 = near(seat["lat"], seat["lon"])
        cr = [r for r in kd.query_ball_point(xyz[s0], chord) if mem_mask[r]]
        return cr or [s0]

    def trade(mem_mask):
        mine = [s for s in setl if mem_mask[s["region"]]]
        ports = sorted((s for s in mine if s["setting"] in PORTS), key=lambda s: -s["pop"])
        land = sorted((s for s in mine if s["setting"] in OVERLAND), key=lambda s: -s["pop"])
        return {"coastal": bool(coast[mem_mask].any()),
                "coast_share_of_people": round(float(pop[mem_mask & coast].sum() / max(pop[mem_mask].sum(), 1)), 3),
                "main_ports": [{"lat": s["lat"], "lon": s["lon"], "pop": s["pop"], "setting": s["setting"]}
                               for s in ports[:4]],
                "inland_trade_towns": [{"lat": s["lat"], "lon": s["lon"], "pop": s["pop"], "setting": s["setting"]}
                                       for s in land[:3]]}

    def empires(idx):
        out = []
        for e in idx:
            x = emp[e]
            cap = near(x["capital"]["lat"], x["capital"]["lon"])
            cr = [r for r in kd.query_ball_point(xyz[cap], chord)]
            out.append({"empire": fix(x["label"]), "court_language_family": fix(x["court_language"]),
                        "sub_branch_spoken_at_its_old_capital_today": top_sub(cr),
                        "rose_years_ago": x["rose_years_ago"], "fell_years_ago": x["fell_years_ago"]})
        return out

    # settlers from the overlord, as Stage 15 mixes them in (see s15_migration)
    from .stages.s15_migration import M_COLONY, M_COLONY_CITY, M_PROTECT

    states = []
    for k, x in enumerate(po):
        mem = pid == k
        rs = np.where(mem)[0]
        core = core_of(x["seat"], mem)
        cities = []
        for c in x.get("central_cities", []):
            r = near(c["lat"], c["lon"])
            cities.append({"lat": c["lat"], "lon": c["lon"], "pop": c["pop"], "tier": c["tier"],
                           "setting": c["setting"], "languages": langs([r])})
        e = {"code": x["code"], "label": fix(x["label"]), "tier": x["tier"], "structure": x["structure"],
             "population": x["population"], "where": fix(x["where"]), "state_language_family": fix(x["state_language"]),
             "subgroup": x.get("subgroup"),
             "languages": {"whole": langs(rs), "core": langs(core), "central_cities": cities},
             "peoples": {"whole": peoples(rs), "core": peoples(core)}}
        rel = x["relations"]
        for kind in ("colony_of", "protectorate_of", "vassal_of", "tributary_of"):
            if kind in rel and rel[kind] in by_code:
                o = by_code[rel[kind]]
                ocore = core_of(po[o]["seat"], pid == o)
                if kind == "colony_of" and x["structure"] in M_COLONY:
                    cset = {near(c["lat"], c["lon"]) for c in x.get("central_cities", [])}
                    st_ = sum((M_COLONY[x["structure"]] + (M_COLONY_CITY if r in cset else 0)) * pop[r] for r in rs)
                    settlers, note = round(float(st_ / max(pop[rs].sum(), 1)), 3), "Stage 15 mixing weight"
                elif kind == "protectorate_of" and x.get("central_cities"):
                    cap = near(x["central_cities"][0]["lat"], x["central_cities"][0]["lon"])
                    settlers = round(float(M_PROTECT * pop[cap] / max(pop[rs].sum(), 1)), 4)
                    note = "a small colony at the capital only"
                else:
                    settlers, note = 0.0, "no settlement modelled for vassals and tributaries"
                e["overlord"] = {"relation": kind.replace("_of", ""), "code": po[o]["code"], "label": fix(po[o]["label"]),
                                 "state_language_family": fix(po[o]["state_language"]),
                                 "overlord_core_main_sub_branch": top_sub(ocore),
                                 "settler_share": settlers, "settler_note": note}
        e["claimed_fallen_empires"] = empires(x.get("claims_empires", []))
        t = tr_by_label.get(fix(x["state_religion"]))
        if t and "homeland" not in t:
            e["state_religion"] = {"tradition": fix(t["label"]), "policy": x["religion_policy"],
                                   "note": f"the {t.get('people')}'s own ways: no single homeland, spoken in "
                                           "that people's own languages"}
        elif t:
            h = t["homeland"]
            hr = near(h["lat"], h["lon"])
            e["state_religion"] = {"tradition": fix(t["label"]), "policy": x["religion_policy"],
                                   "homeland": {"lat": h["lat"], "lon": h["lon"], "where": fix(h.get("where")),
                                                "place": h.get("place")},
                                   "homeland_family": fix(t.get("homeland_language")),
                                   "sub_branch_spoken_at_homeland_today": top_sub([hr]),
                                   "liturgical_language": t.get("liturgical_language")}
        else:
            e["state_religion"] = {"tradition": fix(x["state_religion"]), "policy": x["religion_policy"]}
        e["trade"] = dict(trade(mem), known_for=x.get("known_for", []))
        states.append(e)

    zones = []
    for k, z in enumerate(zs):
        mem = zone == k
        rs = np.where(mem)[0]
        core = core_of(z["seat"], mem)
        e = {"code": z["code"], "label": fix(z["label"]), "kind": z["kind"], "population": z["population"],
             "where": fix(z["where"]), "small_states": z.get("small_states"),
             "languages": {"whole": langs(rs), "core": langs(core),
                           "main_cities": [{"lat": c["lat"], "lon": c["lon"], "pop": c["pop"], "setting": c["setting"],
                                            "languages": langs([near(c["lat"], c["lon"])])}
                                           for c in z.get("main_cities", [])[:3]]},
             "peoples": {"whole": peoples(rs), "core": peoples(core)},
             "main_traditions": [fix(t) for t in z.get("main_traditions", [])],
             "claimed_fallen_empires": empires(z.get("claims_empires", [])),
             "trade": trade(mem)}
        zones.append(e)

    notes = {
        "shares": "All shares are after Stage 15 (migration and levelling). Before-levelling data is in "
                  "build/stages/s12 (languages) and s11 (peoples) if ever needed.",
        "languages": "Sub-branch codes as in planning/language-families/families.json; the first number is the "
                     "family code. The largest sub-branches are kept until 97 % of speakers is covered "
                     "('covered'), then grouped by family and branch. Families without branches show no branches.",
        "core": "Regions of the state within 250 km of its seat, as in Stage 15. For a zone, around its main town.",
        "central_cities": "The language mix of the city's region (cities have no separate language data).",
        "peoples": "Peoples above 0.2 %; non-human peoples split into subgroups (planning/polities/subgroups.json).",
        "overlord": "settler_share is the Stage 15 mixing weight from the overlord's core: the share of the "
                    "population that is settlers or their descendants (colonies). Vassals and tributaries have none.",
        "fallen_empires": "The pipeline only has the court language's family. 'sub_branch_spoken_at_its_old_capital_today' "
                          "is the main sub-branch around the old capital now: a proxy, not the court language itself.",
        "state_religion": "Homeland from Stage 13; 'sub_branch_spoken_at_homeland_today' is the main sub-branch there now.",
        "trade": "Missing from the pipeline: sea lanes, caravan routes and trade partners. Given instead: whether the "
                 "state is coastal, its largest ports and inland trade towns (oasis, pass, market and confluence "
                 "towns), and the goods it is known for.",
        "writing": "Decided: Retachiw is the written language of the academies, cartography and diplomacy on both "
                   "continents, with its own alphabet (encyclopedia/lore/languages/retari-chiw.md). Not decided: "
                   "other scripts, literacy, archives, and where the academies are. Propose them in round 2.",
    }
    OUT.write_text(json.dumps({"notes": notes, "states": states, "zones": zones}, ensure_ascii=False, indent=1))
    print(f"{OUT.relative_to(ROOT)}: {len(states)} states, {len(zones)} zones, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
