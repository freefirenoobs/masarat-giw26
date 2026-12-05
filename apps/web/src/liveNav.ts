/**
 * Live Google-Maps-Style Turn-by-Turn GPS Navigation Helpers
 *
 * Pure geometric utilities for:
 *  - Haversine ground distance (meters)
 *  - Compass bearing (0..360 deg) for 3D camera rotation
 *  - Perpendicular distance from live GPS fix to active route polyline (off-route detection)
 *  - Auto-advancing turn-by-turn steps & computing live remaining distance/ETA
 */

import type { TurnStep } from "./types";

const EARTH_R_M = 6371000;

export function haversineMeters(a: [number, number], b: [number, number]): number {
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(b[1] - a[1]);
  const dLon = toRad(b[0] - a[0]);
  const lat1 = toRad(a[1]);
  const lat2 = toRad(b[1]);
  const h =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
  return 2 * EARTH_R_M * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function bearingDeg(from: [number, number], to: [number, number]): number {
  const toRad = (d: number) => (d * Math.PI) / 180;
  const lon1 = toRad(from[0]);
  const lat1 = toRad(from[1]);
  const lon2 = toRad(to[0]);
  const lat2 = toRad(to[1]);
  const y = Math.sin(lon2 - lon1) * Math.cos(lat2);
  const x =
    Math.cos(lat1) * Math.sin(lat2) -
    Math.sin(lat1) * Math.cos(lat2) * Math.cos(lon2 - lon1);
  return ((Math.atan2(y, x) * 180) / Math.PI + 360) % 360;
}

/**
 * Shortest distance (meters) from point P to segment AB using local equirectangular projection.
 */
function pointToSegmentMeters(
  p: [number, number],
  a: [number, number],
  b: [number, number]
): number {
  const cosLat = Math.cos((p[1] * Math.PI) / 180);
  const mLat = 110850;
  const mLon = 111320 * cosLat;
  const ax = (a[0] - p[0]) * mLon;
  const ay = (a[1] - p[1]) * mLat;
  const bx = (b[0] - p[0]) * mLon;
  const by = (b[1] - p[1]) * mLat;
  const dx = bx - ax;
  const dy = by - ay;
  const lenSq = dx * dx + dy * dy;
  if (lenSq < 1e-6) return Math.hypot(ax, ay);
  const t = Math.max(0, Math.min(1, (-ax * dx - ay * dy) / lenSq));
  const cx = ax + t * dx;
  const cy = ay + t * dy;
  return Math.hypot(cx, cy);
}

/**
 * Computes minimum distance from a live GPS coordinate to the active route polyline.
 * Also returns the remaining distance along the polyline from the closest point to the end.
 */
export function evaluatePositionOnRoute(
  pos: [number, number],
  coords: Array<[number, number]>
): { offRouteMeters: number; remainingMeters: number; forwardBearing: number | null } {
  if (!coords || coords.length < 2) {
    return { offRouteMeters: 0, remainingMeters: 0, forwardBearing: null };
  }

  let bestDist = Infinity;
  let bestIdx = 0;

  for (let i = 0; i < coords.length - 1; i++) {
    const d = pointToSegmentMeters(pos, coords[i], coords[i + 1]);
    if (d < bestDist) {
      bestDist = d;
      bestIdx = i;
    }
  }

  // Remaining distance from closest segment end to destination
  let remaining = haversineMeters(pos, coords[bestIdx + 1]);
  for (let i = bestIdx + 1; i < coords.length - 1; i++) {
    remaining += haversineMeters(coords[i], coords[i + 1]);
  }

  const forwardBearing = bearingDeg(coords[bestIdx], coords[bestIdx + 1]);
  return {
    offRouteMeters: Math.round(bestDist),
    remainingMeters: Math.round(remaining),
    forwardBearing,
  };
}

/**
 * Given the user's current live GPS coordinate and current step index, determines
 * whether to advance to the next turn-by-turn instruction and returns the live
 * distance to the active maneuver waypoint.
 */
export function evaluateTurnStep(
  pos: [number, number],
  steps: TurnStep[],
  currentIdx: number
): { stepIdx: number; distToNextManeuverM: number; arrived: boolean } {
  if (!steps.length) {
    return { stepIdx: 0, distToNextManeuverM: 0, arrived: false };
  }
  const lastIdx = steps.length - 1;
  const distToDest = haversineMeters(pos, steps[lastIdx].coord);
  if (distToDest <= 25) {
    return { stepIdx: lastIdx, distToNextManeuverM: Math.round(distToDest), arrived: true };
  }

  let idx = Math.max(0, Math.min(currentIdx, lastIdx));
  // Auto-advance if user is within 25m of the next step's waypoint (or closer to a future step)
  while (idx < lastIdx) {
    const nextDist = haversineMeters(pos, steps[idx + 1].coord);
    if (nextDist <= 26) {
      idx += 1;
    } else {
      break;
    }
  }

  const targetCoord = idx < lastIdx ? steps[idx + 1].coord : steps[lastIdx].coord;
  const distToManeuver = Math.round(haversineMeters(pos, targetCoord));
  return {
    stepIdx: idx,
    distToNextManeuverM: distToManeuver,
    arrived: false,
  };
}

export function speakInstruction(text: string): void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = "en-US";
    utter.rate = 1.02;
    window.speechSynthesis.speak(utter);
  } catch {
    // Ignore speech synthesis failures on restricted browsers
  }
}
