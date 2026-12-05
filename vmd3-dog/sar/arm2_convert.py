"""Turn a position-only arm log (unix_time, x, y, z) into a SAR track CSV, for a sweep in any horizontal direction."""

import argparse
import csv
from pathlib import Path

import numpy as np

from config import WAVELENGTH_M
from lib.capture import read_log, to_stem

MOVED_M = 0.001   # how far from the start or end counts as moving
SLOW_LOG_HZ = 50   # below this the log may miss fast wobble

def load_log(path):
    """Return (unix_time, positions (n, 3)) sorted by time, from a log with unix_time, x, y, z in seconds and meters."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    t = np.array([float(r["unix_time"]) for r in rows])
    pos = np.array([[float(r[k]) for k in ("x", "y", "z")] for r in rows])
    order = np.argsort(t)
    return t[order], pos[order]

def radar_axes(pos, flip):
    """Arm-frame unit vectors of the radar's right, forward and up, with right along the sweep's horizontal direction."""
    horizontal = pos[:, :2] - pos[:, :2].mean(axis=0)
    direction = np.linalg.svd(horizontal, full_matrices=False)[2][0]   # straight line that best fits the path
    right = np.array([direction[0], direction[1], 0.0])
    if right @ (pos[0] - pos[-1]) < 0:   # sweeps start at the radar's right end
        right = -right
    if flip:
        right = -right
    up = np.array([0.0, 0.0, 1.0])
    return right, np.cross(up, right), up

def center_on_sweep(track):
    """Shift so x is 0 at the sweep middle and y, z are 0 where the radar passes it."""
    mid = (track[:, 0].min() + track[:, 0].max()) / 2
    near = np.abs(track[:, 0] - mid) < 0.005
    if not near.any():
        near = np.abs(track[:, 0] - mid) == np.abs(track[:, 0] - mid).min()
    return track - np.array([mid, np.median(track[near, 1]), np.median(track[near, 2])])

def motion_window(t, x):
    """Arm times when the sweep starts and stops moving."""
    start = t[np.argmax(np.abs(x - x[0]) > MOVED_M)]
    stop = t[len(t) - 1 - np.argmax(np.abs(x[::-1] - x[-1]) > MOVED_M)]
    return start, stop

def clean_angle(spacing):
    """Widest angle from broadside in deg that frames this far apart still sample without ghosts."""
    return np.degrees(np.arcsin(min(1.0, WAVELENGTH_M / (4 * spacing))))

def report(t, track, start, stop, stem, axes):
    """Print sweep checks, and frame coverage if the radar capture is already there."""
    moving = (t >= start) & (t <= stop)
    x, y, z = track[moving].T
    rate = 1 / np.median(np.diff(t))
    climb = np.polyfit(x, z, 1)
    print(f"Radar right = arm ({axes[0][0]:+.2f}, {axes[0][1]:+.2f}, 0), forward = arm ({axes[1][0]:+.2f}, {axes[1][1]:+.2f}, 0)")
    print(f"Arm log {rate:.0f} Hz, {len(t)} samples, {t[-1] - t[0]:.1f} s{'  [!] slow log, fast wobble will be missed' if rate < SLOW_LOG_HZ else ''}")
    print(f"Sweep x {x[0] * 100:+.1f} to {x[-1] * 100:+.1f} cm in {stop - start:.1f} s, {abs(x[-1] - x[0]) / (stop - start) * 1000:.1f} mm/s")
    print(f"Path climbs {(np.polyval(climb, x[-1]) - np.polyval(climb, x[0])) * 100:+.1f} cm over the sweep ({np.degrees(np.arctan(-climb[0])):+.1f} deg)")
    print(f"Wobble around a straight line: forward {np.ptp(y - np.polyval(np.polyfit(x, y, 1), x)) * 1000:.2f} mm, "
          f"up {np.ptp(z - np.polyval(climb, x)) * 1000:.2f} mm")

    # Radar frames inside the log and during the sweep, with their spacing
    if not Path(f"{stem}_frames.csv").exists():
        print("No radar capture at this stem yet, skipping frame checks")
        return
    ft = read_log(stem)["time_unix"]
    inside = (ft >= t[0]) & (ft <= t[-1])
    during = (ft >= start) & (ft <= stop)
    print(f"Radar frames: {len(ft)} total, {inside.sum()} inside the arm log, {during.sum()} during the sweep")
    if not inside.any():
        print("[!] No radar frames overlap the arm log, check both computers' clocks")
    elif during.sum() > 1:
        gaps = np.abs(np.diff(np.interp(ft[during], t, track[:, 0])))
        print(f"Frame spacing median {np.median(gaps) * 1000:.2f} mm, worst {gaps.max() * 1000:.2f} mm, "
              f"clean out to ±{clean_angle(np.median(gaps)):.0f}° (±{clean_angle(gaps.max()):.0f}° at the worst gap)")

def main(armLog, stem, flipX, force):
    stem = to_stem(stem)
    out = Path(f"{stem}_track.csv")
    if out.exists() and not force:
        raise SystemExit(f"{out} already exists, pass --force to replace it")
    t, pos = load_log(armLog)

    # Radar frame, centered on the sweep
    axes = radar_axes(pos, flipX)
    track = center_on_sweep(pos @ np.column_stack(axes))
    start, stop = motion_window(t, track[:, 0])

    # Same track format as the other converters
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["time_unix", "x_m", "y_m", "z_m"])
        writer.writerows([f"{ti:.4f}", f"{xi:.6f}", f"{yi:.6f}", f"{zi:.6f}"] for ti, (xi, yi, zi) in zip(t, track))

    report(t, track, start, stop, stem, axes)
    print(f"Saved {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert a position-only arm log to a SAR track CSV")
    parser.add_argument("armLog", help="Arm log CSV with unix_time, x, y, z in seconds and meters")
    parser.add_argument("stem", help="Radar capture stem the track belongs to, e.g. data/2026-12-05/bg")
    parser.add_argument("--flipX", action="store_true", help="Use if the image comes out mirrored, sweep taken as left to right")
    parser.add_argument("--force", action="store_true", help="Replace an existing track CSV")
    args = parser.parse_args()

    main(args.armLog, args.stem, args.flipX, args.force)