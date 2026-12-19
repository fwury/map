export interface LayerSpec {
  id: string;
  name: string;
  kind: "imagery" | "single" | "terrain";
  url: string;
  maxZoom?: number;
  show?: boolean;
  alpha?: number;
  encoding?: string;
  /** browser-side detail synthesis above maxZoom ("relief" imagery) */
  refine?: string;
  detailMaxZoom?: number;
  /** equirect PNG with glacial lake-district weights (deep-zoom lakes) */
  lakes?: string;
  legend?: [string, string][];
  /** heading the layer is listed under */
  group?: string;
  /** one layer, several maps: a dropdown picks which (e.g. one people at a time) */
  choices?: { name: string; url: string; what?: string; pop?: number }[];
}

export interface GridSpec { url: string; width: number; height: number; type: string; labels?: string[]; label?: string; unit?: string; nodata?: number; log?: boolean }

export interface Manifest {
  build: string;
  generated: string;
  stage: number;
  stageName: string;
  planet: {
    radius_km: number;
    circumference_km: number;
    axial_tilt_deg: number;
    tropic_deg: number;
    polar_circle_deg: number;
    gravity_g: number;
    day_hours: number;
  };
  stats: Record<string, unknown>;
  tiles: { tileSize: number; maxZoom: number; scheme: string };
  layers: LayerSpec[];
  inspect: Record<string, GridSpec>;
  plates?: string;
  notes: string | null;
  /** 1-degree monthly climate: 12 x nlat x nlon temperature (0.1 C, sea level), then precipitation (mm) */
  /** Stage 6: lake-level/water-class tiles (z only) and river vector chunks */
  water?: { url: string; z: number; tiles: number[] } | null;
  /** Stage 7: vegetation tiles (z only), url has {name} = veg-a / veg-b / veg-c */
  veg?: { url: string; z: number; tiles: number[]; powers?: any } | null;
  rivers?: { url: string; chunkDeg: number; chunks: string[] } | null;
  features?: string | null;
  monthly?: { url: string; nlat: number; nlon: number; lapse_K_km: number } | null;
  /** Stage 11: per-region peoples, looked up through the region inspect grid */
  peoples?: { url: string; grid: string } | null;
  /** Stage 12: per-region language families, through the same region grid */
  languages?: { url: string; grid: string } | null;
  religions?: { url: string; grid: string } | null;
  polities?: { url: string; grid: string } | null;
}
