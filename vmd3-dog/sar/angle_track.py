"""Target angle of arrival along a SAR sweep, and a range-angle heatmap at one position, with optional background removal."""

import argparse
import json

import matplotlib.pyplot as plt
import numpy as np

from config import (ANGLE_LIMIT_DEG, ANGLE_STEP_DEG, FLOOR_DB, LEAKAGE_CUTOFF_M, PLOTS_SUBDIR, RANGE_FFT_SIZE,
                    RX_SPACING_M, WAVELENGTH_M)
from lib.capture import to_stem
from lib.dsp import range_angle, range_axis, to_db
from lib.plots import range_angle_axes
from lib.sar import interpolate_profiles, load_sweep, subtract_background

SEARCH_M = 0.06   # look this far either side of the expected radar range
ANGLES_DEG = np.arange(-40, 40.01, 0.1)

def target_bin(profiles, ranges, radar_range):
    """Range bin with the most power near the expected radar range."""
    near = np.abs(ranges - radar_range) <= SEARCH_M
    power = np.abs(profiles[:, near, :]).sum(axis=(0, 2))
    return np.flatnonzero(near)[np.argmax(power)]

def beam_angle(phases):
    """Angle in deg that a set of per-RX phases points to."""
    beam = np.abs(range_angle(np.exp(1j * phases)[None, None, :], ANGLES_DEG)).ravel()
    return ANGLES_DEG[np.argmax(beam)]

def phase_step_slope(samples, x):
    """Change of the RX-to-RX phase step along the sweep, in deg per m."""
    step = np.angle(np.sum(samples[:, 1:] * np.conj(samples[:, :-1]), axis=1))
    return np.degrees(np.polyfit(x, np.unwrap(step), 1)[0])

def rx_phases_at_center(samples, x):
    """Phase of each RX relative to RX 0 at the sweep center, from a straight-line fit along the sweep, in rad."""
    rel = np.unwrap(np.angle(samples * np.conj(samples[:, :1])), axis=0)
    phases = np.array([np.polyval(np.polyfit(x, rel[:, k], 1), 0.0) for k in range(samples.shape[1])])
    return np.angle(np.exp(1j * phases))

def heatmap_near(profiles, x, at_x, window):
    """Range-angle power averaged over the frames within window of at_x, and how many frames that was."""
    near = np.abs(x - at_x) <= window
    angles = np.arange(-ANGLE_LIMIT_DEG, ANGLE_LIMIT_DEG + ANGLE_STEP_DEG / 2, ANGLE_STEP_DEG)
    power = (np.abs(range_angle(profiles[near], angles)) ** 2).mean(axis=0)
    return power, angles, int(near.sum())

def main(stem, background, targetRange, rangeOffset, saveCal, cal, atX, window, floor, maxRange, show):
    stem = to_stem(stem)
    positions, profiles, meta, _ = load_sweep(stem)
    ranges = range_axis(meta, RANGE_FFT_SIZE)
    x = positions[:, 0]
    radar_range = targetRange - rangeOffset   # where the radar itself puts the target

    # Remove the background resampled to this sweep's positions, if given
    if background:
        bg_pos, bg_prof, _, _ = load_sweep(background)
        bg_prof = interpolate_profiles(bg_prof, bg_pos[:, 0], x)
        profiles, rho, _ = subtract_background(profiles, bg_prof, ranges, radar_range)
        print(f"Background match per RX: {np.round(rho, 4)}")

    # Undo the RX phase calibration if given, then pick out the target
    if cal:
        with open(cal) as f:
            profiles = profiles * np.exp(-1j * np.array(json.load(f)["rx_phase_rad"]))[None, None, :]
    k = target_bin(profiles, ranges, radar_range)
    samples = profiles[:, k, :]

    # Array direction: the RX-to-RX phase step only changes along the sweep if the array runs along it
    slope = phase_step_slope(samples, x) / 100
    expected = -np.degrees(2 * np.pi * RX_SPACING_M / WAVELENGTH_M / targetRange) / 100

    # Angle at sweep center from every frame's RX phases, fitted together
    phases = rx_phases_at_center(samples, x)
    center = beam_angle(phases)

    print(f"Target at {ranges[k]:.3f} m radar range, {len(x)} frames, x {x.max() * 100:+.1f} to {x.min() * 100:+.1f} cm")
    print(f"RX phase step along the sweep: {slope:+.2f} deg per cm (about {expected:+.2f} if the RX array runs along the sweep, 0 if vertical)")
    print(f"RX phases at center, relative to RX 0: {np.round(np.degrees(phases), 1)} deg")
    print(f"Angle at sweep center: {center:+.1f} deg, + is the radar's right{'' if cal else ', RX channels NOT calibrated'}")
    print(f"That is about {targetRange * np.tan(np.radians(center)) * 100:+.1f} cm sideways from where the radar points")

    # Save the RX phases at center as a calibration, assuming the target sits on boresight there
    if saveCal:
        with open(saveCal, "w") as f:
            json.dump({"source": str(stem), "rx_phase_rad": phases.round(4).tolist()}, f, indent=2)
        print(f"Saved RX calibration to {saveCal}")

    # Range-angle heatmap near one position, ranges shifted to tape values
    power, angles, n = heatmap_near(profiles, x, atX, window)
    if n == 0:
        raise SystemExit(f"No frames within {window * 1000:.0f} mm of x {atX * 100:+.1f} cm")
    shown = ranges + rangeOffset
    db = to_db(power, floor, power[shown >= LEAKAGE_CUTOFF_M].max())
    near = np.abs(shown - targetRange) <= SEARCH_M
    i, j = np.unravel_index(np.argmax(np.where(near[:, None], db, -np.inf)), db.shape)

    # Plot and save
    fig, ax, _ = range_angle_axes(db, shown, angles, floor, maxRange)
    ax.plot(angles[j], shown[i], "c+", markersize=14, markeredgewidth=2)
    ax.set_title(f"{stem.name}{' minus background' if background else ''} | arm x {atX * 100:+.1f} cm, {n} frames\n"
                 f"target peak {shown[i]:.2f} m, {angles[j]:+.1f} deg{'' if cal else ', RX not calibrated'}")
    fig.tight_layout()
    out = stem.parent / PLOTS_SUBDIR / f"{stem.name}_angle_x{atX * 100:+.0f}cm{'_bgsub' if background else ''}.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=150)
    print(f"Heatmap at x {atX * 100:+.1f} cm from {n} frames: target peak {shown[i]:.2f} m, {angles[j]:+.1f} deg")
    print(f"Saved {out}")
    if show:
        plt.show()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Target angle of arrival along a SAR sweep")
    parser.add_argument("stem", help="Sweep capture path, e.g. data/2026-11-27/arm/a10-sphere-c")
    parser.add_argument("--background", default=None, help="Background sweep to subtract, same setup without the target")
    parser.add_argument("--targetRange", type=float, required=True, help="Target slant range from the radar at sweep center in m, tape value")
    parser.add_argument("--rangeOffset", type=float, default=0.0, help="Range calibration offset in m, same as sar_image. Default: 0")
    parser.add_argument("--saveCal", default=None, help="Save the RX phases at sweep center to this JSON, for a target known to be on boresight")
    parser.add_argument("--cal", default=None, help="Apply an RX calibration JSON saved with --saveCal")
    parser.add_argument("--atX", type=float, default=0.0, help="Arm position for the heatmap in m, + is right. Default: 0 (sweep center)")
    parser.add_argument("--window", type=float, default=0.002, help="Heatmap averages frames within this distance of --atX in m. Default: 0.002")
    parser.add_argument("--floor", type=float, default=FLOOR_DB, help=f"Lowest dB shown. Default: {FLOOR_DB}")
    parser.add_argument("--maxRange", type=float, default=2.5, help="Top of the range axis in m. Default: 2.5")
    parser.add_argument("--show", action="store_true", help="Open the plot window as well as saving it")
    args = parser.parse_args()

    main(args.stem, args.background, args.targetRange, args.rangeOffset, args.saveCal, args.cal, args.atX,
         args.window, args.floor, args.maxRange, args.show)