// Copies Cesium's static assets and the latest pipeline output into public/.
import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const viewer = resolve(here, "..");
const cesium = resolve(viewer, "node_modules/cesium/Build/Cesium");
const outCesium = resolve(viewer, "public/cesium");
if (!existsSync(outCesium)) {
  mkdirSync(outCesium, { recursive: true });
  for (const d of ["Workers", "ThirdParty", "Assets", "Widgets"]) {
    cpSync(resolve(cesium, d), resolve(outCesium, d), { recursive: true });
  }
  console.log("copied Cesium assets");
}
const data = process.env.WORLD_DATA || resolve(viewer, "../build/site-data");
const outData = resolve(viewer, "public/data");
if (existsSync(data)) {
  rmSync(outData, { recursive: true, force: true });
  cpSync(data, outData, { recursive: true });
  console.log("copied world data from", data);
} else if (!existsSync(outData)) {
  console.warn("no world data found at", data, "- run the pipeline first");
}
