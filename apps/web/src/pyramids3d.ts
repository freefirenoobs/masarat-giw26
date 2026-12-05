/**
 * Realistic 3D Giza Pyramids Plateau geometry for MapLibre GL JS.
 *
 * MapLibre's `fill-extrusion` extrudes any single polygon straight up as a
 * flat-topped prism, which makes raw Overture/OSM pyramid footprints render as
 * flat-topped cubes. This module builds high-resolution concentric stepped
 * limestone tiers for Khufu, Khafre, Menkaure, and the 6 Queen's Pyramids, plus
 * a tight exclusion mask polygon to hide the raw flat cube footprints beneath them.
 */

export const GIZA_PYRAMIDS_MASK: GeoJSON.Polygon = {
  type: "Polygon",
  coordinates: [
    [
      [31.1264, 29.9705],
      [31.1373, 29.9705],
      [31.1373, 29.9808],
      [31.1264, 29.9808],
      [31.1264, 29.9705],
    ],
  ],
};

interface PyramidSpec {
  id: string;
  name: string;
  center: [number, number]; // [lon, lat]
  baseMeters: number;
  heightMeters: number;
  tiers: number;
  hasLimestoneCap?: boolean;
}

const PYRAMID_SPECS: PyramidSpec[] = [
  // Great Pyramid of Khufu
  {
    id: "khufu",
    name: "Great Pyramid of Khufu",
    center: [31.134202, 29.979235],
    baseMeters: 230.3,
    heightMeters: 138.8,
    tiers: 28,
  },
  // Pyramid of Khafre (retains smooth limestone casing near apex)
  {
    id: "khafre",
    name: "Pyramid of Khafre",
    center: [31.130764, 29.976054],
    baseMeters: 215.2,
    heightMeters: 136.4,
    tiers: 26,
    hasLimestoneCap: true,
  },
  // Pyramid of Menkaure
  {
    id: "menkaure",
    name: "Pyramid of Menkaure",
    center: [31.128267, 29.972496],
    baseMeters: 105.0,
    heightMeters: 65.5,
    tiers: 18,
  },
  // Queen's Pyramids East of Khufu (G1-a, G1-b, G1-c)
  { id: "g1a", name: "Queen's Pyramid G1-a", center: [31.13619, 29.97882], baseMeters: 46, heightMeters: 29, tiers: 10 },
  { id: "g1b", name: "Queen's Pyramid G1-b", center: [31.13619, 29.97817], baseMeters: 46, heightMeters: 29, tiers: 10 },
  { id: "g1c", name: "Queen's Pyramid G1-c", center: [31.13619, 29.97751], baseMeters: 46, heightMeters: 29, tiers: 10 },
  // Queen's Pyramids South of Menkaure (G3-a, G3-b, G3-c)
  { id: "g3a", name: "Queen's Pyramid G3-a", center: [31.12827, 29.97118], baseMeters: 42, heightMeters: 24, tiers: 9 },
  { id: "g3b", name: "Queen's Pyramid G3-b", center: [31.1277, 29.97118], baseMeters: 31, heightMeters: 19, tiers: 8 },
  { id: "g3c", name: "Queen's Pyramid G3-c", center: [31.12722, 29.97118], baseMeters: 31, heightMeters: 19, tiers: 8 },
];

function lerpHex(hexA: string, hexB: string, t: number): string {
  const clamp = Math.max(0, Math.min(1, t));
  const a = parseInt(hexA.slice(1), 16);
  const b = parseInt(hexB.slice(1), 16);
  const r = Math.round(((a >> 16) & 255) + (((b >> 16) & 255) - ((a >> 16) & 255)) * clamp);
  const g = Math.round(((a >> 8) & 255) + (((b >> 8) & 255) - ((a >> 8) & 255)) * clamp);
  const bl = Math.round((a & 255) + ((b & 255) - (a & 255)) * clamp);
  return `#${((1 << 24) | (r << 16) | (g << 8) | bl).toString(16).slice(1)}`;
}

let cachedPyramidsFC: GeoJSON.FeatureCollection | null = null;

export function buildGizaPyramidsGeoJSON(): GeoJSON.FeatureCollection {
  if (cachedPyramidsFC) return cachedPyramidsFC;

  const features: GeoJSON.Feature[] = [];
  const metersPerDegLat = 110850;

  for (const p of PYRAMID_SPECS) {
    const [lon, lat] = p.center;
    const metersPerDegLon = 111320 * Math.cos((lat * Math.PI) / 180);

    for (let i = 0; i < p.tiers; i++) {
      const fracBottom = i / p.tiers;
      const fracTop = (i + 1) / p.tiers;
      // Linearly taper width from 100% at ground to ~4% at apex
      const scale = Math.max(0.035, 1 - fracBottom * 0.965);
      const halfM = (p.baseMeters * scale) / 2;
      const dLon = halfM / metersPerDegLon;
      const dLat = halfM / metersPerDegLat;

      const baseH = Number((fracBottom * p.heightMeters).toFixed(2));
      const topH = Number((fracTop * p.heightMeters + (i < p.tiers - 1 ? 0.15 : 0)).toFixed(2));

      let color: string;
      if (p.hasLimestoneCap && fracBottom >= 0.76) {
        // Khafre's surviving bright Tura limestone apex casing
        color = lerpHex("#ead7b0", "#f7edd4", (fracBottom - 0.76) / 0.24);
      } else {
        // Warm Giza sandstone/limestone courses darkening slightly toward base
        color = lerpHex("#b9925b", "#e3c48e", fracBottom);
      }

      features.push({
        type: "Feature",
        properties: {
          id: `${p.id}_t${i}`,
          name: p.name,
          base: baseH,
          height: topH,
          color,
        },
        geometry: {
          type: "Polygon",
          coordinates: [
            [
              [lon - dLon, lat - dLat],
              [lon + dLon, lat - dLat],
              [lon + dLon, lat + dLat],
              [lon - dLon, lat + dLat],
              [lon - dLon, lat - dLat],
            ],
          ],
        },
      });
    }
  }

  cachedPyramidsFC = { type: "FeatureCollection", features };
  return cachedPyramidsFC;
}
