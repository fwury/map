import { CustomHeightmapTerrainProvider, GeographicTilingScheme } from "cesium";
import type { DetailPool } from "./detail/pool";

/**
 * Terrain from baked T1 elevation tiles (rg16: h = R*256 + G - 32768 metres).
 * Above the baked zoom, heights come from the T2 detail workers (same
 * synthesis as the refined relief imagery, so mesh and shading agree).
 */
const SAMPLES = 65;

export function makeTerrain(base: string, urlTemplate: string, maxZoom: number,
                            tilingScheme: GeographicTilingScheme, pool?: DetailPool) {
  const cache = new Map<string, Promise<Int16Array>>();
  const TILE = 256;

  function load(z: number, x: number, y: number): Promise<Int16Array> {
    const key = `${z}/${x}/${y}`;
    let p = cache.get(key);
    if (!p) {
      const url = base + urlTemplate.replace("{z}", String(z)).replace("{x}", String(x)).replace("{y}", String(y));
      p = fetch(url)
        .then((r) => {
          if (!r.ok) throw new Error(`${r.status} ${url}`);
          return r.blob();
        })
        .then((b) => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }))
        .then((bmp) => {
          const c = new OffscreenCanvas(TILE, TILE);
          const ctx = c.getContext("2d", { willReadFrequently: true })!;
          ctx.drawImage(bmp, 0, 0);
          const px = ctx.getImageData(0, 0, TILE, TILE).data;
          const out = new Int16Array(TILE * TILE);
          for (let i = 0; i < out.length; i++) out[i] = px[i * 4] * 256 + px[i * 4 + 1] - 32768;
          return out;
        });
      cache.set(key, p);
      if (cache.size > 400) cache.delete(cache.keys().next().value!);
    }
    return p;
  }

  return new CustomHeightmapTerrainProvider({
    width: SAMPLES,
    height: SAMPLES,
    tilingScheme,
    callback: (x, y, level) => {
      if (pool && level > maxZoom) return pool.heights(level, x, y, SAMPLES);
      const z = Math.min(level, maxZoom);
      const shift = level - z;
      const px = x >> shift, py = y >> shift;
      const scale = 1 << shift;
      const ox = (x - px * scale) / scale, oy = (y - py * scale) / scale;
      return load(z, px, py).then((src) => {
        const out = new Float32Array(SAMPLES * SAMPLES);
        for (let j = 0; j < SAMPLES; j++) {
          const v = (oy + j / (SAMPLES - 1) / scale) * TILE - 0.5;
          const y0 = Math.max(0, Math.min(TILE - 2, Math.floor(v)));
          const fy = Math.max(0, Math.min(1, v - y0));
          for (let i = 0; i < SAMPLES; i++) {
            const u = (ox + i / (SAMPLES - 1) / scale) * TILE - 0.5;
            const x0 = Math.max(0, Math.min(TILE - 2, Math.floor(u)));
            const fx = Math.max(0, Math.min(1, u - x0));
            const a = src[y0 * TILE + x0], b = src[y0 * TILE + x0 + 1];
            const c = src[(y0 + 1) * TILE + x0], d = src[(y0 + 1) * TILE + x0 + 1];
            const h = (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy;
            out[j * SAMPLES + i] = Math.max(h, 0); // sea surface flat; bathymetry is shown in imagery
          }
        }
        return out;
      });
    },
  });
}
