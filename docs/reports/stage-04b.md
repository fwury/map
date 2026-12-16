# Stage 4b report: Deep-zoom prototype

**Status:** published overnight together with Stages 2–5. Review focus: **is the detail convincing?**

The planet is computed on a 5.9 km grid (T1). Below that scale the viewer synthesises detail on the fly in your browser (T2), down to the closest zoom (~10 m per pixel). This happens in web workers (`viewer/src/detail/worker.ts`), so nothing extra has to be downloaded. The same location always produces the same terrain.

## Test region
The range at **20° S, 59° W** on the south-western continent: a ~5 km high, partly glaciated cordillera with lowlands on both sides.
- Open the map.
- Pan there; the readout and *Inspect* show coordinates.
- Zoom from the globe down to the closest level.

It shows every part of the generator: snowfields, glaciated peaks, steep valley walls, foothills and plains.

| Zoom | What you should see |
|---|---|
| Globe to ~6 km/px | The baked T1 terrain: ranges, eroded valley networks from Stage 4 |
| ~1 km/px | T2 begins: spurs and side valleys appear between the T1 valleys |
| ~200 m/px | Individual ridges and gullies, snowline breaking up around peaks |
| ~50 m/px | Slopes scored by gullies running straight downhill; crests stay sharp, valley floors stay smooth |
| ~25 m/px and closer | Fine roughness, rock and snow patches |

## What changed in Stage 4b
- **Erosion-style noise.** Where the larger detail is already steep, finer detail is damped (derivative-damped fBm). Valley floors and lower slopes stay smooth, while crests and spurs keep their roughness. Real eroded terrain looks the same way.
- **Gullies follow the slope.** Each slope gets ridged noise stretched 4:1 along its downslope direction. This makes V-shaped gullies separated by spurs, as on any real mountainside.
  - Their strength grows with slope and relief.
  - Plains get none.
  - The noise uses 13 fixed directions blended by the local slope, so it has no seams or jumps.
- **A bug fixed on the way.** The first version drew east–west streaks at deep zoom; the gully noise had degenerated on the sphere.
- **Unchanged:** the snowline and the tundra/rock tint still follow temperature with the lapse rate applied to the added relief.

## Known issues
- **Seams between zoom levels.** While tiles load, a coarser tile can sit next to a finer one. The finer tile has more octaves of detail and a different hillshade exaggeration, so a faint straight edge can show along tile borders. It disappears once both tiles are at the same level, but not always.
- **Rivers and lakes.** At deep zoom, valley floors don't yet hold rivers or lakes, except the ice-scoured lake districts. Rivers come in Stage 6. They will be carved into the detail so water follows the valleys.
- **Cliffs and rock faces** are smoothed out. Coastal cliffs, scree and specific rock formations come with Stage 9's full deep zoom.

## Questions for you
1. **Detail:** at ~200 m/px and ~50 m/px in the test region, does it read as real mountains? Is it too busy, too smooth, or about right?
2. **Gullies:** more pronounced (badland-like, as in young ranges) or subtler (soil- and forest-covered, as in older ranges)?
3. Any area you'd like me to use as a second test region, for example a coast, a desert or the lake district?
