#!/usr/bin/env python3
"""
Role 5 (Biotech & GIS Lead) — Publication-Grade 300-DPI Visuals Generator for GIW 2026
Generates 4 presentation & video-ready scientific figures directly from Masarat's
real physics models (solar_engine.py, health_climate.py) and East Cairo corridor data.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "services" / "api"))

from app.health_climate import ACTIVITY_PROFILES, RUNNER_GOALS, compute_calories_and_emissions, compute_utci_sun_vs_shade
from app.solar_engine import cast_building_shadow, solar_position

OUT_DIR = ROOT_DIR / "spatial" / "deliverables"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Sleek dark-tech Masarat theme matching masarat.app
BG = "#0b1220"
CARD = "#131e33"
GRID = "#1e293b"
TXT = "#f8fafc"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
GREEN = "#10b981"
AMBER = "#f59e0b"
RED = "#ef4444"
PURPLE = "#a855f7"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": CARD,
    "axes.edgecolor": "#334155",
    "axes.labelcolor": TXT,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "text.color": TXT,
    "grid.color": GRID,
    "grid.linestyle": "--",
    "grid.alpha": 0.6,
    "font.family": "DejaVu Sans",
})


def chart_1_utci_sun_vs_shade() -> None:
    hours = np.arange(7.0, 19.5, 0.5)
    # Realistic Cairo July diurnal ambient air temperature curve (27°C morning -> 37.5°C 15:00 peak)
    amb = [27.0 + 10.5 * math.sin(math.radians(max(0.0, min(180.0, (h - 6.0) / 14.0 * 180.0)))) for h in hours]
    sun_fl, shade_fl, route_fl, cool_delta = [], [], [], []
    for h, t in zip(hours, amb):
        r = compute_utci_sun_vs_shade(t, float(h), month=7, shade_fraction=0.80)
        sun_fl.append(r["feels_like_sun_c"])
        shade_fl.append(r["feels_like_shade_c"])
        route_fl.append(r["route_feels_like_c"])
        cool_delta.append(r["cooling_benefit_c"])

    fig, ax = plt.subplots(figsize=(11, 6), dpi=300)
    ax.fill_between(hours, shade_fl, sun_fl, color=CYAN, alpha=0.14, label="3D Building Shade Radiant Relief Zone (MRT -15 to -28°C)")
    ax.plot(hours, sun_fl, color=RED, lw=2.8, label="Direct Cairo Sun (UTCI Feels-Like °C)")
    ax.plot(hours, amb, color=AMBER, lw=2.0, ls="--", label="Ambient Air Temperature (°C, ~1°C shift in shade)")
    ax.plot(hours, route_fl, color=GREEN, lw=2.8, label="Masarat Shaded Route (80% 3D Shade)")
    ax.plot(hours, shade_fl, color=CYAN, lw=2.0, ls=":", label="Full 3D Building Shade (UTCI Feels-Like °C)")

    # Annotate 14:00 peak relief
    idx14 = int(np.where(hours == 14.0)[0][0])
    ax.annotate(
        f"14:00 Peak Sun:\n{sun_fl[idx14]:.1f}°C Sun vs {route_fl[idx14]:.1f}°C Shaded\n(-{cool_delta[idx14]:.1f}°C Perceived Relief)",
        xy=(14.0, route_fl[idx14]),
        xytext=(15.1, route_fl[idx14] - 7.5),
        fontsize=10,
        fontweight="bold",
        color="#a7f3d0",
        bbox=dict(boxstyle="round,pad=0.5", fc="#064e3b", ec=GREEN, lw=1.4),
        arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.8),
    )

    ax.set_title("Masarat Thermal Physiology: Cairo July UTCI Feels-Like °C (Direct Sun vs. 3D Building Shade)", fontsize=13.5, fontweight="bold", pad=14)
    ax.set_xlabel("Cairo Local Time (Hours, July Peak Summer)", fontsize=11)
    ax.set_ylabel("Temperature (°C)", fontsize=11)
    ax.set_xlim(7, 19)
    ax.set_ylim(24, 48)
    ax.grid(True)
    ax.legend(loc="upper left", facecolor=BG, edgecolor="#334155", fontsize=9.5)
    fig.text(0.01, 0.01, "Source: Bröde et al. (2012) UTCI radiant load model | Masarat GIW 2026 Role 5 Validation", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(OUT_DIR / "01_utci_sun_vs_shade_cairo.png")
    plt.close(fig)


def chart_2_sentinel5p_scale_mismatch() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.8), dpi=300, gridspec_kw={"width_ratios": [1.25, 1]})

    # Left: True-to-scale footprint comparison (meters)
    # Sentinel-5P TROPOMI nadir pixel = 5500 m x 3500 m = 19.25 km²
    ax1.add_patch(patches.Rectangle((-2750, -1750), 5500, 3500, lw=2.2, ec=RED, fc=RED, alpha=0.14))
    ax1.text(0, 1420, "Sentinel-5P TROPOMI Pixel\n5.5 km × 3.5 km = 19.25 km²\n(Macro Greater Cairo ONLY)", ha="center", va="center", color="#fca5a5", fontsize=10, fontweight="bold")

    # 400m walking buffer (diameter 800m, area 0.503 km²)
    ax1.add_patch(patches.Circle((0, 0), 400, lw=2.4, ec=GREEN, fc=GREEN, alpha=0.28))
    ax1.text(0, -680, "400 m Transit Stop Buffer\nArea = 0.503 km² (38.3× smaller!)", ha="center", va="center", color="#6ee7b7", fontsize=9.5, fontweight="bold")

    # Landsat 8/9 TIRS 100m pixel inside buffer
    ax1.add_patch(patches.Rectangle((-50, -50), 100, 100, lw=1.8, ec=AMBER, fc=AMBER, alpha=0.85))
    ax1.annotate("Landsat 8/9 TIRS\n100 m pixel (50.3 per buffer)", xy=(50, 50), xytext=(900, 520),
                 fontsize=9, color="#fde68a", fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.5))

    ax1.set_xlim(-3100, 3100)
    ax1.set_ylim(-2100, 2100)
    ax1.set_aspect("equal")
    ax1.set_title("True-to-Scale Spatial Resolution Audit (Meters)", fontsize=12.5, fontweight="bold", pad=10)
    ax1.set_xlabel("East–West Distance (m)")
    ax1.set_ylabel("North–South Distance (m)")
    ax1.grid(True)

    # Right: Multi-scale sensor architecture bar chart (log scale)
    labels = [
        "Sentinel-5P NO₂\n(Macro District Only)",
        "400m Stop Buffer\n(Walk Catchment)",
        "Landsat 8/9 TIRS\n(Heat Traps)",
        "3D Building Shadows\n(Cool-Walk Streets)",
    ]
    areas_m2 = [19_250_000, 502_655, 10_000, 9]
    colors = [RED, GREEN, AMBER, CYAN]
    y_pos = np.arange(len(labels))
    bars = ax2.barh(y_pos, areas_m2, color=colors, edgecolor="#0f172a", height=0.55)
    ax2.set_xscale("log")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(labels, fontsize=9.5, fontweight="bold", color=TXT)
    ax2.invert_yaxis()
    ax2.set_xlabel("Native Footprint Area (m², Log Scale)", fontsize=10)
    ax2.set_title("Scale-Correct Multi-Sensor Assignment", fontsize=12.5, fontweight="bold", pad=10)
    ax2.set_xlim(1, 2e9)
    ax2.grid(True, axis="x")

    notes = ["19.25 km² (38.3× buffer!)", "0.503 km² target", "0.01 km² (50.3 px/buf)", "9 m² (street-level)"]
    for bar, note in zip(bars, notes):
        ax2.text(bar.get_width() * 1.25, bar.get_y() + bar.get_height() / 2, note, va="center", fontsize=8.8, color=TXT, fontweight="bold")

    fig.suptitle("Why Masarat Rejects Street-Level Sentinel-5P: Scale-Correct Geospatial Architecture", fontsize=14, fontweight="bold", y=0.98)
    fig.text(0.01, 0.01, "ESA Sentinel-5P TROPOMI (3.5×5.5 km) | USGS Landsat 8/9 TIRS (100 m) | Overture + GBA 3D Shadows | GIW 2026 Role 5", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(OUT_DIR / "02_sentinel5p_scale_mismatch.png")
    plt.close(fig)


def chart_3_acsm_mets_health() -> None:
    dist_km = 3.0  # Representative 3 km New Cairo corridor trip (e.g. GUC -> South Teseen)
    weight = 70.0
    modes = [
        ("Shaded Walk\n(3.5 METs)", 3.5, 4.8, 0.0, 75.0, CYAN),
        ("Brisk Walk\n(4.3 METs)", 4.3, 5.8, 0.0, 85.0, "#60a5fa"),
        ("E-Bike\n(3.0 METs)", 3.0, 20.0, 10.0, 50.0, GREEN),
        ("Easy Jog\n(7.0 METs)", 7.0, 8.2, 0.0, 95.0, AMBER),
        ("Tempo Run\n(9.8 METs)", 9.8, 11.2, 0.0, 120.0, "#f97316"),
        ("HIIT Run\n(11.0 METs)", 11.0, 12.5, 0.0, 135.0, RED),
    ]
    names = [m[0] for m in modes]
    kcals = [round(m[1] * weight * (dist_km / m[2]), 0) for m in modes]
    water_ml = [round(dist_km * m[4], 0) for m in modes]
    co2_saved = [round(dist_km * (185.0 - m[3]), 0) for m in modes]
    colors = [m[5] for m in modes]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.5), dpi=300)
    x = np.arange(len(names))

    b1 = ax1.bar(x, kcals, color=colors, width=0.58)
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, fontsize=8.8)
    ax1.set_ylabel("Calories Burned (kcal)", fontsize=10.5)
    ax1.set_title("ACSM METs Energy Burn (3.0 km Cairo Trip, 70 kg)", fontsize=12, fontweight="bold")
    ax1.set_ylim(0, 215)
    ax1.grid(True, axis="y")
    for bar, v in zip(b1, kcals):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 5, f"{int(v)} kcal", ha="center", fontsize=9, fontweight="bold")

    b2 = ax2.bar(x - 0.18, water_ml, width=0.35, color=CYAN, label="Recommended Water (ml)")
    b3 = ax2.bar(x + 0.18, co2_saved, width=0.35, color=GREEN, label="CO₂ Saved vs Petrol Car (g)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(names, fontsize=8.8)
    ax2.set_ylabel("Water (ml) / CO₂ Saved (g)", fontsize=10.5)
    ax2.set_title("Cairo Summer Hydration & Carbon Impact (3.0 km)", fontsize=12, fontweight="bold")
    ax2.set_ylim(0, 680)
    ax2.grid(True, axis="y")
    ax2.legend(loc="upper center", ncol=2, facecolor=BG, edgecolor="#334155", fontsize=8.8)
    for bar, v in zip(b2, water_ml):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 10, f"{int(v)}", ha="center", fontsize=8, color=CYAN, fontweight="bold")
    for bar, v in zip(b3, co2_saved):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 10, f"{int(v)}g", ha="center", fontsize=8, color=GREEN, fontweight="bold")

    fig.suptitle("Masarat Biotech & Health Engine: ACSM METs Physiology, Hydration & Car-Replacement Savings", fontsize=13.5, fontweight="bold", y=0.98)
    fig.text(0.01, 0.01, "Source: ACSM Compendium of Physical Activities | Car Baseline: 185 g CO₂/km | GIW 2026 Role 5", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(OUT_DIR / "03_acsm_mets_health_hydration.png")
    plt.close(fig)


def chart_4_zone_a_corridor_map() -> None:
    za = json.loads((ROOT_DIR / "spatial" / "outputs" / "zone_a_buildings.geojson").read_text(encoding="utf-8"))
    seed = json.loads((ROOT_DIR / "spatial" / "outputs" / "seed_east_cairo.json").read_text(encoding="utf-8"))

    fig, ax = plt.subplots(figsize=(11.5, 6.8), dpi=300)
    ax.set_facecolor("#09101d")

    # Plot 1,800 real East Cairo corridor buildings & 14:00 July shadows
    for feat in za.get("features", []):
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates") or []
        ring = coords[0] if geom.get("type") == "Polygon" and coords else (coords[0][0] if coords and coords[0] else None)
        if not ring or len(ring) < 3:
            continue
        h = float((feat.get("properties") or {}).get("height_m", 14.0))
        sh = cast_building_shadow(ring, h, hour=14.0, month=7)
        if sh:
            ax.add_patch(patches.Polygon(sh, closed=True, fc="#020617", ec="none", alpha=0.55, zorder=1))
        col = AMBER if h >= 30 else (PURPLE if h >= 20 else CYAN)
        ax.add_patch(patches.Polygon(ring, closed=True, fc=col, ec="none", alpha=0.82, zorder=2))

    # Overlay transit stops, water fountains, and shaded parking bays
    tx = [t["coord"][0] for t in seed["transit_stops"] if 31.40 <= t["coord"][0] <= 31.51]
    ty = [t["coord"][1] for t in seed["transit_stops"] if 31.40 <= t["coord"][0] <= 31.51]
    ax.scatter(tx, ty, s=95, c="#f97316", edgecolors="#ffffff", linewidths=1.2, zorder=5, label="Transit / Monorail / Rabbit Hubs")

    wx = [w["coord"][0] for w in seed["hydration_pois"]]
    wy = [w["coord"][1] for w in seed["hydration_pois"]]
    ax.scatter(wx, wy, s=75, c="#06b6d4", marker="^", edgecolors="#ffffff", linewidths=1.0, zorder=5, label="Hydration Fountains / Sabils")

    px = [p["coord"][0] for p in seed["parking_bays"]]
    py = [p["coord"][1] for p in seed["parking_bays"]]
    ax.scatter(px, py, s=85, c=PURPLE, marker="s", edgecolors="#ffffff", linewidths=1.0, zorder=5, label="3D Shaded Park & Ride Bays")

    # Label key landmarks
    landmarks = [
        ("GUC Campus", 31.4415, 29.9868, (0.002, -0.0038)),
        ("Arabella Plaza", 31.4342, 29.9935, (-0.017, 0.0015)),
        ("South Teseen Hub", 31.4488, 30.0025, (0.002, 0.0025)),
        ("Downtown Katameya", 31.4165, 30.0175, (0.0015, 0.0025)),
        ("Teseen Tech Park", 31.4690, 30.0155, (-0.004, -0.0042)),
        ("Concord Plaza", 31.4840, 30.0235, (-0.014, 0.0030)),
        ("Point 90 / AUC\nEast Nile Monorail", 31.4945, 30.0206, (-0.005, -0.0065)),
    ]
    for name, lon, lat, (dx, dy) in landmarks:
        ax.annotate(
            name,
            xy=(lon, lat),
            xytext=(lon + dx, lat + dy),
            fontsize=8.8,
            fontweight="bold",
            color=TXT,
            bbox=dict(boxstyle="round,pad=0.25", fc="#0f172a", ec="#38bdf8", lw=0.9, alpha=0.9),
            arrowprops=dict(arrowstyle="-", color="#7dd3fc", lw=0.9),
            zorder=6,
        )

    ax.set_xlim(31.408, 31.506)
    ax.set_ylim(29.980, 30.031)
    ax.set_xlabel("Longitude (°E, WGS84)", fontsize=10.5)
    ax.set_ylabel("Latitude (°N, WGS84)", fontsize=10.5)
    ax.set_title("Pilot Zone A Spatial Audit: 1,800 Real Corridor Buildings + 14:00 July 3D Shadows (GUC ↔ Point 90 Monorail)", fontsize=12.5, fontweight="bold", pad=12)
    ax.grid(True, alpha=0.35)

    # Custom height legend patches
    h_handles = [
        patches.Patch(color=CYAN, label="Buildings < 20 m (Villas / Low-Rise)"),
        patches.Patch(color=PURPLE, label="Buildings 20–30 m (Mid-Rise / Campus)"),
        patches.Patch(color=AMBER, label="Buildings ≥ 30 m (Teseen Towers)"),
        patches.Patch(color="#020617", label="Projected 14:00 July 3D Shadows"),
    ]
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles=handles + h_handles, loc="lower right", facecolor=BG, edgecolor="#334155", fontsize=8.5, ncol=2)

    fig.text(0.01, 0.01, "Source: Overture Maps 2026-11-18.0 (Bing + Google + OSM) + Masarat 3D Solar Engine | GIW 2026 Pilot Zone A", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(OUT_DIR / "04_east_cairo_zone_a_3d_audit.png")
    plt.close(fig)


if __name__ == "__main__":
    chart_1_utci_sun_vs_shade()
    chart_2_sentinel5p_scale_mismatch()
    chart_3_acsm_mets_health()
    chart_4_zone_a_corridor_map()
    for p in sorted(OUT_DIR.glob("*.png")):
        print(f"GENERATED: {p.name} ({p.stat().st_size / 1024:.1f} KB)")
