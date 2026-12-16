# Stage 0 report: Foundations

**Status:** done; waiting for your review.

## What exists now
- **Repo structure** as in `PLAN.md` §3.1: `world/` (source of truth), `pipeline/` (Python generator), `viewer/` (TypeScript + CesiumJS), `docs/`.
- **Planet constants** in `world/planet.yaml`: radius 7,645 km, 1.2 g, 28° tilt, 25 h day, 3 cells per hemisphere.
- **Cube-sphere grid** (`pipeline/worldgen/sphere.py`): equi-angular cube faces, lat/lon conversions, area-weighted cells, and resampling to and from equirectangular. All T1 data will live on this grid.
- **Sketch import** (`stages/s00_sketch.py`): your outlines are classified into land and sea, the sketch's colour ramp is read as a rough relief guess, and the ocean depth is a placeholder based on distance from the coast.
- **Export**: tile pyramids (zoom 0–4, ~5.9 km/px at the equator) for the shaded relief and for 16-bit elevation used as 3D terrain, plus a small grid for click-to-inspect.
- **Viewer**:
  - 3D globe and 2D map (the globe button, bottom right), on this planet's real ellipsoid
  - layer toggles and opacity, with your original sketch as an overlay
  - 3D terrain with an exaggeration slider; above the baked zoom levels the terrain is upsampled, which is where the browser-side detail (T2) will plug in
  - graticule with *this planet's* tropics (±28°) and polar circles (±62°)
  - live coordinates, elevation, scale and zoom factor
  - **Inspect** tool and **Add note** tool (comment pins, stored in your browser); **Export edits** downloads a JSON file to send back to me
- **Deploy**: a GitHub Actions workflow that regenerates the world, builds the viewer and publishes it to GitHub Pages on every push.

## Measurements
- Land fraction of the sketch as imported: **42.8 %** of the surface (the target is 35 %). Stage 1 trims this.
- Straight edges at the top right and bottom right come from the pasted image pieces in the sketch. Stage 1 removes them.

## Known limits (by design at this stage)
- The relief is a **guess from the sketch's colours**, not geology. Stage 2 replaces it.
- The sea surface is drawn flat in 3D; bathymetry only shows as colour.
- Beyond ~6 km/px the terrain is smoothly upsampled, with no new detail yet. That comes in Stage 4b.

## Questions for you
1. Open the map and leave **notes** anywhere you have intentions for Stage 1: "big inland sea here", "this should be one continent", "split this off", "a Himalaya here", "put the bridging archipelago here". Then click **Export edits** and send me the file.
2. Is there anything in the sketch you'd consider *sacred*, i.e. that must survive the redesign?
