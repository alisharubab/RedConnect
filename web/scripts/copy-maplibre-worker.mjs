// MapLibre's worker must be served as a plain static file (bundlers break its default loading).
import { cpSync, mkdirSync } from "node:fs";
const from = "node_modules/maplibre-gl/dist";
const to = "public/maplibre";
mkdirSync(to, { recursive: true });
for (const f of ["maplibre-gl-worker.mjs", "maplibre-gl-shared.mjs"]) cpSync(`${from}/${f}`, `${to}/${f}`);
