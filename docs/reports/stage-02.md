# Stage 2 report: Elevation and bathymetry

**Status:** published overnight together with Stages 3, 4, 4b and 5. Review focus: **mountain placement and height, and the ocean floor.**

The structural relief that used to live inside Stage 1 is now its own stage (`pipeline/worldgen/stages/s02_relief.py`). Stage 1 stops at plates, boundaries, crust and the coastline guide. Land shapes and mountain belts are unchanged from what you approved, apart from the additions below.

## Ocean floor (new)
- **Sea-floor age.** Each ocean cell's age is its distance from its own plate's mid-ocean ridge divided by that ridge's spreading rate. A plate that has lost its ridge (like the Pacific's Farallon remnant) gets older crust that ages with distance from the nearest ridge anywhere. Mean age is 82 Myr (Earth: ~64), because several basins are wide and spread slowly, like the Atlantic. The age is a layer of its own: *Sea-floor age*, young = red, old = blue.
- **Depth from age.** Depth follows the GDH1 plate-cooling curve: ~2.6 km at the ridge, ~4.2 km at 20 Myr, flattening towards ~5.7 km. Thermal subsidence doesn't depend on gravity, so Earth's curve applies here too.
- **Ridge axes.** Slow ridges get a rift valley and rough, block-faulted flanks. Fast ridges get a smooth axial high.
- **Abyssal-hill fabric** runs parallel to the ridges. It is rougher on slow ridges and gets buried as sediment accumulates.
- **Fracture zones.** Troughs mark where the crust age steps across old transform offsets. Age steps at plate boundaries are smoothed, so they no longer show as sharp lines.
- **Sediment.**
  - Pelagic sediment builds up with age.
  - Big landmasses shed thick aprons that build continental rises.
  - Small volcanic islands shed almost none, so they no longer sit on circular plateaus.
- **Continental margins by type.**
  - Passive margins get wide shelves (70–240 km), a shelf break at 130–200 m, a slope, then the rise.
  - Active margins get narrow shelves.
  - Polar shelves are deeper and cut by glacial troughs.
  - Volcanic islands get only narrow insular shelves.
- **Five oceanic plateaus** (large igneous provinces, like Ontong Java or Kerguelen). They are elongated and lobate rather than round, with tops at ~1.5–2.5 km depth.
- **Trenches with outer rises.** Where the down-going plate flexes up before it bends into the trench, there is a ~450 m bulge ~170 km out.
- **Guyots.** 575 flat-topped seamounts: old volcanic islands whose summits were planed off by waves and then sank. Tropical ones become atolls instead, as before.
- **Microplates.** Small plates (< ~2 Mkm²) and plates wholly enclosed by one neighbour no longer get a ring of trenches and arcs around them. This removes the odd rectangle of islands in the western ocean.

## Land (new)
- **Stratovolcano chains.** 779 cones sit on the volcanic front of every cordillera and island arc, 45–90 km apart, as in the Cascades, Andes and Kurils. They rise 1–3 km above the range, with steeper profiles than the hotspot shields.
- **Foreland basins.** Broad low plains sit in front of collision belts on the down-going side (Ganges, Po and Persian Gulf type). Collision belts are now narrower on that side, and the plateau sits on the overriding side.
- **Intracratonic basins.** Broad, shallow sags in stable continental interiors (Michigan, Paris and Congo basins).
- **Gravity cap.** Peaks are capped at ~7.5 km for the 1.2 g gravity.

## Hypsometry vs Earth
| | This world | Earth | Comment |
|---|---|---|---|
| Land mean height | 603 m | 840 m | Lower is expected at 1.2 g. Stage 4 erosion lowers it further. |
| Land median | 302 m | 440 m | |
| Land above 2 km | 7.7 % | 11 % | Earth's 2.4 km is the 1.2 g equivalent of 2 km; Earth has ~8 % above it. |
| Ocean mean depth | 3,817 m | 3,700 m | |
| Shelf (0–200 m) share of ocean | 11 % | 7.5 % | Your many archipelagos and shelf seas |
| Ocean deeper than 6 km | 0.8 % | 1.5 % | Trenches only; abyssal plains sit at 5–5.7 km |

## New layers
- **Ocean depth zones**: banded bathymetric tint.
- **Sea-floor age.**
- *Inspect* shows the sea-floor age for ocean points.

## Questions for you
1. **Mountain heights:** are the big ranges about right? Peaks reach ~7.5 km. The tallest belts are on the overriding side of collisions, with the plateau behind them.
2. **Ocean floor:** do you want a particular ocean to look young and ridge-dominated (Pacific-like) or old and quiet (Atlantic margins)? I can add or move ridges in `world/tectonics/plates.yaml`.
3. **Volcanic arcs:** more volcanoes, fewer, or should any arc be removed?
