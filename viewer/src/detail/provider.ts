import { UrlTemplateImageryProvider } from "cesium";
import type { DetailPool } from "./pool";

/**
 * Baked tiles up to `bakedMax`; above it, relief synthesised in the browser
 * from the elevation tiles, so zooming in never shows source pixels.
 */
export class RefinedReliefProvider extends UrlTemplateImageryProvider {
  constructor(opts: UrlTemplateImageryProvider.ConstructorOptions, private bakedMax: number, private pool: DetailPool) {
    super(opts);
  }
  override requestImage(x: number, y: number, level: number, request?: any): any {
    if (level <= this.bakedMax) return super.requestImage(x, y, level, request);
    return this.pool.image(level, x, y);
  }
}
