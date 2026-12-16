import { Cartesian2, Cartesian3, Color, CustomDataSource, HeightReference, LabelStyle, NearFarScalar, VerticalOrigin, type Viewer } from "cesium";

/** A located comment ("make this coast fjorded"). Exported as GeoJSON. */
export interface Note {
  id: string;
  lon: number;
  lat: number;
  text: string;
  created: string;
  committed?: boolean; // came from world/notes.geojson (read-only here)
}

const KEY = "worldmap.notes.v1";

export class Notes {
  local: Note[] = [];
  committed: Note[] = [];
  ds = new CustomDataSource("notes");
  onChange: () => void = () => {};

  constructor(private viewer: Viewer) {
    try { this.local = JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { this.local = []; }
    viewer.dataSources.add(this.ds);
  }

  async loadCommitted(url: string) {
    try {
      const gj = await (await fetch(url)).json();
      this.committed = (gj.features || []).map((f: any, i: number) => ({
        id: f.properties?.id ?? `c${i}`, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1],
        text: f.properties?.text ?? "", created: f.properties?.created ?? "", committed: true,
      }));
    } catch (e) { console.warn("notes", e); }
    this.render();
  }

  all() { return [...this.committed, ...this.local]; }

  add(lon: number, lat: number, text: string) {
    this.local.push({ id: crypto.randomUUID().slice(0, 8), lon, lat, text, created: new Date().toISOString() });
    this.save();
  }
  update(id: string, text: string) {
    const n = this.local.find((n) => n.id === id);
    if (n) { n.text = text; this.save(); }
  }
  remove(id: string) {
    this.local = this.local.filter((n) => n.id !== id);
    this.save();
  }
  private save() {
    localStorage.setItem(KEY, JSON.stringify(this.local));
    this.render();
  }

  render() {
    this.ds.entities.removeAll();
    for (const n of this.all()) {
      const color = n.committed ? Color.fromCssColorString("#b9a7ff") : Color.fromCssColorString("#ffcf4a");
      this.ds.entities.add({
        id: "note:" + n.id,
        position: Cartesian3.fromDegrees(n.lon, n.lat),
        point: { pixelSize: 10, color, outlineColor: Color.BLACK, outlineWidth: 2,
                 heightReference: HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY },
        label: {
          text: n.text.length > 40 ? n.text.slice(0, 38) + "…" : n.text,
          font: "13px system-ui, sans-serif", fillColor: Color.WHITE, outlineColor: Color.BLACK, outlineWidth: 3,
          style: LabelStyle.FILL_AND_OUTLINE, verticalOrigin: VerticalOrigin.BOTTOM, pixelOffset: new Cartesian2(0, -10),
          heightReference: HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance: Number.POSITIVE_INFINITY,
          translucencyByDistance: new NearFarScalar(5e5, 1, 2.5e7, 0.25),
        },
      });
    }
    this.onChange();
    this.viewer.scene.requestRender();
  }

  toGeoJSON(onlyLocal = true) {
    const list = onlyLocal ? this.local : this.all();
    return {
      type: "FeatureCollection",
      features: list.map((n) => ({
        type: "Feature",
        geometry: { type: "Point", coordinates: [+n.lon.toFixed(4), +n.lat.toFixed(4)] },
        properties: { id: n.id, text: n.text, created: n.created },
      })),
    };
  }
}
