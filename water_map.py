"""Farm water mapper (early prototype).

Turns leaf temperatures from a drone's thermal camera into a map of which
parts of a field look short of water. Stressed plants run hotter.

    python water_map.py                               # simulated field
    python water_map.py readings.csv --air-temp 32    # your own readings
"""

import argparse
import csv

import matplotlib

matplotlib.use("Agg")  # save images without needing a screen
import matplotlib.pyplot as plt
import numpy as np


def simulate_field(rows=40, cols=60, air_temp=32.0, seed=1):
    """Make fake leaf temperatures (deg C) with two dry patches."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:rows, 0:cols]
    temps = air_temp - 4 + rng.normal(0, 0.4, (rows, cols))
    for center_y, center_x, heat in [(15, 15, 7.0), (25, 45, 5.0)]:
        distance_sq = (y - center_y) ** 2 + (x - center_x) ** 2
        temps += heat * np.exp(-distance_sq / (2 * 5**2))
    return temps


def water_stress(temps, air_temp):
    """Simplified Crop Water Stress Index: 0 = well watered, 1 = very dry."""
    wet = np.percentile(temps, 5)  # coolest leaves stand in for watered crop
    dry = air_temp + 5  # rough temperature of a leaf that has stopped cooling
    if dry <= wet:
        raise ValueError("Air temperature is too low for these readings.")
    return np.clip((temps - wet) / (dry - wet), 0, 1)


def zone_report(stress, zone_size, cell_m, daily_need_mm):
    """Average the stress in square zones and suggest water for each."""
    zones = []
    for row in range(0, stress.shape[0], zone_size):
        for col in range(0, stress.shape[1], zone_size):
            block = stress[row : row + zone_size, col : col + zone_size]
            score = float(block.mean())
            if score >= 0.5:
                status = "WATER NOW"
            elif score >= 0.3:
                status = "CHECK SOON"
            else:
                status = "OK"
            area_m2 = block.size * cell_m**2
            # 1 mm of water on 1 square meter is 1 liter
            liters = 0 if status == "OK" else score * daily_need_mm * area_m2
            zones.append(
                {
                    "zone_row": row // zone_size + 1,
                    "zone_col": col // zone_size + 1,
                    "stress": round(score, 2),
                    "status": status,
                    "suggested_liters": round(liters),
                }
            )
    return zones


def save_map(stress, path, title):
    plt.figure(figsize=(8, 5))
    plt.imshow(stress, cmap="RdYlBu_r", vmin=0, vmax=1)
    plt.colorbar(label="Water stress (0 = fine, 1 = very dry)", shrink=0.8)
    plt.title(title)
    plt.xlabel("Field position (cells)")
    plt.ylabel("Field position (cells)")
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    plt.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_file", nargs="?", help="grid of temperatures in deg C")
    parser.add_argument("--air-temp", type=float, help="air temperature in deg C")
    parser.add_argument("--zone-size", type=int, default=10, help="cells per zone side")
    parser.add_argument("--cell-m", type=float, default=1.0, help="cell width in meters")
    parser.add_argument("--daily-need-mm", type=float, default=6.0, help="crop water need")
    args = parser.parse_args()

    if args.csv_file:
        if args.air_temp is None:
            parser.error("--air-temp is required with your own readings")
        air_temp = args.air_temp
        temps = np.loadtxt(args.csv_file, delimiter=",", ndmin=2)
        title = "Crop water stress"
    else:
        air_temp = 32.0 if args.air_temp is None else args.air_temp
        temps = simulate_field(air_temp=air_temp)
        title = "Crop water stress (simulated data)"

    stress = water_stress(temps, air_temp)
    zones = zone_report(stress, args.zone_size, args.cell_m, args.daily_need_mm)

    save_map(stress, "water_map.png", title)
    with open("zones.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(zones[0]))
        writer.writeheader()
        writer.writerows(zones)

    needs_attention = [z for z in zones if z["status"] != "OK"]
    print(f"Checked {len(zones)} zones, {len(needs_attention)} need attention:")
    for z in sorted(needs_attention, key=lambda z: -z["stress"]):
        print(
            f"  row {z['zone_row']}, column {z['zone_col']}: {z['status']}"
            f" (stress {z['stress']}, about {z['suggested_liters']} L)"
        )
    print("Saved water_map.png and zones.csv")


if __name__ == "__main__":
    main()
