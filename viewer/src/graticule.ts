import { ArcType, Cartesian3, Color, CustomDataSource, LabelStyle, PolylineDashMaterialProperty, VerticalOrigin, Cartesian2, NearFarScalar } from "cesium";
import type { Manifest } from "./types";

export function makeGraticule(m: Manifest): CustomDataSource {
  const ds = new CustomDataSource("graticule");
  const tropic = m.planet.tropic_deg;
  const polar = m.planet.polar_circle_deg;
  const parallel = (lat: number, color: Color, width: number, dashed: boolean, label?: string) => {
    const pts: number[] = [];
    for (let lon = -180; lon <= 180; lon += 2) pts.push(lon, lat);
    ds.entities.add({
      polyline: {
        positions: Cartesian3.fromDegreesArray(pts),
        width,
        arcType: ArcType.RHUMB,
        material: dashed ? new PolylineDashMaterialProperty({ color, dashLength: 16 }) : color,
      },
    });
    if (label) {
      for (const lon of [-150, -30, 90]) {
        ds.entities.add({
          position: Cartesian3.fromDegrees(lon, lat),
          label: {
            text: label, font: "12px system-ui, sans-serif", fillColor: color,
            outlineColor: Color.BLACK.withAlpha(0.7), outlineWidth: 3, style: LabelStyle.FILL_AND_OUTLINE,
            verticalOrigin: VerticalOrigin.BOTTOM, pixelOffset: new Cartesian2(0, -4),
            translucencyByDistance: new NearFarScalar(2e6, 1, 6e7, 0.0),
          },
        });
      }
    }
  };
  const grid = Color.WHITE.withAlpha(0.18);
  for (let lat = -75; lat <= 75; lat += 15) if (lat !== 0) parallel(lat, grid, 1, false);
  for (let lon = -180; lon < 180; lon += 15) {
    const pts: number[] = [];
    for (let lat = -89; lat <= 89; lat += 2) pts.push(lon, lat);
    ds.entities.add({ polyline: { positions: Cartesian3.fromDegreesArray(pts), width: 1, material: grid } });
  }
  parallel(0, Color.fromCssColorString("#ffd75e").withAlpha(0.8), 2, false, "Equator");
  const tc = Color.fromCssColorString("#ff9d4d").withAlpha(0.85);
  parallel(tropic, tc, 2, true, `Tropic ${tropic}°N`);
  parallel(-tropic, tc, 2, true, `Tropic ${tropic}°S`);
  const pc = Color.fromCssColorString("#7fd3ff").withAlpha(0.85);
  parallel(polar, pc, 2, true, `Polar circle ${polar}°N`);
  parallel(-polar, pc, 2, true, `Polar circle ${polar}°S`);
  return ds;
}
