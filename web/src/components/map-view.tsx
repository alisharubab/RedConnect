"use client";

import { Map as MapLibreMap, Marker, NavigationControl, setWorkerUrl } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef } from "react";
import type { Group } from "@/lib/api";

export interface MapPoint {
  lat: number;
  lng: number;
  kind: "hospital" | "donor";
  group?: Group;
  label: string;
}

setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");

const STYLE = process.env.NEXT_PUBLIC_MAP_STYLE_URL || "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json";
const ABO_COLOR: Record<string, string> = { O: "#2F6FB5", A: "#E3A81C", B: "#C2456F", AB: "#46505F" };

function circle(lat: number, lng: number, km: number, steps = 64) {
  const coords: [number, number][] = [];
  for (let i = 0; i <= steps; i++) {
    const a = (i / steps) * 2 * Math.PI;
    const dLat = (km / 111) * Math.sin(a);
    const dLng = (km / (111 * Math.cos((lat * Math.PI) / 180))) * Math.cos(a);
    coords.push([lng + dLng, lat + dLat]);
  }
  return { type: "Feature" as const, properties: {}, geometry: { type: "Polygon" as const, coordinates: [coords] } };
}

/** Light basemap, hospital as a square, donors as dots in their ABO colour, dashed search ring (UI/UX 6.8). */
export function MapView({ center, points, radiusKm, height = 320 }: { center: [number, number]; points: MapPoint[]; radiusKm?: number; height?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const pointsKey = JSON.stringify(points);
  const [lat, lng] = center;

  useEffect(() => {
    if (!ref.current) return;
    const map = new MapLibreMap({
      container: ref.current,
      style: STYLE,
      center: [lng, lat],
      zoom: radiusKm && radiusKm > 12 ? 10 : 11,
      attributionControl: { compact: true },
      cooperativeGestures: true,
    });
    map.addControl(new NavigationControl({ showCompass: false }), "top-right");
    const markers: Marker[] = [];

    map.on("load", () => {
      if (radiusKm) {
        map.addSource("ring", { type: "geojson", data: circle(lat, lng, radiusKm) });
        map.addLayer({
          id: "ring",
          type: "line",
          source: "ring",
          paint: { "line-color": "#566070", "line-width": 1.5, "line-dasharray": [3, 3] },
        });
      }
      for (const p of JSON.parse(pointsKey) as MapPoint[]) {
        const el = document.createElement("div");
        if (p.kind === "hospital") {
          el.style.cssText = "width:16px;height:16px;background:#232A35;border:2px solid #fff;border-radius:3px";
        } else {
          const abo = (p.group ?? "O+").slice(0, -1);
          el.style.cssText = `width:11px;height:11px;border-radius:50%;background:${ABO_COLOR[abo] ?? "#566070"};opacity:.7;border:1px solid #fff`;
        }
        el.title = p.label;
        markers.push(new Marker({ element: el }).setLngLat([p.lng, p.lat]).addTo(map));
      }
    });
    return () => {
      markers.forEach((m) => m.remove());
      map.remove();
    };
  }, [lat, lng, pointsKey, radiusKm]);

  return <div ref={ref} style={{ height }} className="w-full overflow-hidden rounded-panel border border-line" role="img" aria-label="Map of the hospital and nearby donors. The list below has the same information." />;
}
