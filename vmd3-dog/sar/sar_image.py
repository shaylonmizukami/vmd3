"""Form a SAR image from a VMD3 sweep and its arm track, optionally background subtracted."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from config import FLOOR_DB, PLOTS_SUBDIR, RANGE_FFT_SIZE
from lib.capture import to_stem
from lib.dsp import range_axis, to_db
from lib.sar import (backproject, background_scale, expected_widths, fuse_power, image_grid, image_metrics,
                     interpolate_profiles, load_sweep, rx_phase_centers, subtract_background, estimate_range_offset,
                     phase_sign_check)


def keep_aperture(positions, profiles, aperture):
    """Only the frames within aperture / 2 of the sweep center, or all of them if aperture is None."""
    if aperture is None:
        return positions, profiles
    keep = np.abs(positions[:, 0]) <= aperture / 2
    return positions[keep], profiles[keep]

def main(stem, track, targetRange, height, clockOffset, autoClock, background, bgTrack, bgClockOffset, bgImage,
         rangeOffset, calibrate, keepAperture, groundLimits, crossHalf, floor, show):
    stem = to_stem(stem)
    positions, profiles, meta, clockOffset = load_sweep(stem, track, clockOffset, autoClock)
    positions, profiles = keep_aperture(positions, profiles, keepAperture)
    ranges = range_axis(meta, RANGE_FFT_SIZE)

    # Ground range of the target from its slant range and the radar's height above it
    if height >= targetRange:
        raise SystemExit("--height must be less than --targetRange")
    groundRange = float(np.sqrt(targetRange ** 2 - height ** 2))
    plane = "Ground" if height > 0 else "Slant"
    aperture = np.ptp(positions[:, 0])
    spacing = np.median(np.abs(np.diff(positions[:, 0])))
    if autoClock:
        print(f"Clock offset {clockOffset * 1000:+.0f} ms")

    # Background sweep: match its scale on profiles resampled to this sweep's positions, then subtract
    residual = profiles
    if background:
        bg_pos, bg_raw, _, bg_offset = load_sweep(background, bgTrack, bgClockOffset, autoClock)
        bg_pos, bg_raw = keep_aperture(bg_pos, bg_raw, keepAperture)
        bg_interp = interpolate_profiles(bg_raw, bg_pos[:, 0], positions[:, 0])
        alpha, _, _ = background_scale(profiles, bg_interp, ranges, targetRange)
        residual, rho, reduction = subtract_background(profiles, bg_interp, ranges, targetRange)
        if autoClock:
            print(f"Background clock offset {bg_offset * 1000:+.0f} ms")
        print(f"Background match per RX: {np.round(rho, 4)}")
        print(f"Clutter removed per RX: {np.round(reduction, 1)} dB")

    # Range calibration: shift the range axis so the target lands at the tape range
    if calibrate:
        offsets, measured = estimate_range_offset(residual, ranges, targetRange)
        rangeOffset = float(np.mean(offsets))
        print(f"Radar puts the target at {np.round(measured * 100, 1)} cm per RX, tape {targetRange * 100:.1f} cm")
        print(f"Range offset {rangeOffset * 100:+.1f} cm")

    # Focus each RX on the image grid, then add their powers
    bin_m = meta["vmd3_setting"]["max_range"] / RANGE_FFT_SIZE
    centers = rx_phase_centers(positions)
    cross, down = image_grid(groundRange, groundLimits, crossHalf)
    images = np.stack([backproject(profiles[:, :, rx], centers[:, rx], cross, down, bin_m, rangeOffset, height)
                       for rx in range(profiles.shape[2])])
    before = images

    # Background removed either on the profiles (default) or by imaging it at its own positions and subtracting
    if background and bgImage:
        bg_centers = rx_phase_centers(bg_pos)
        bg_images = np.stack([backproject(bg_raw[:, :, rx], bg_centers[:, rx], cross, down, bin_m, rangeOffset, height)
                              for rx in range(bg_raw.shape[2])])
        images = images - alpha[:, None, None] * bg_images
    elif background:
        images = np.stack([backproject(residual[:, :, rx], centers[:, rx], cross, down, bin_m, rangeOffset, height)
                           for rx in range(residual.shape[2])])
    power = fuse_power(images)
    db = to_db(power, floor)

    # Peak and -3 dB widths, against the ideal for this geometry
    m = image_metrics(power, cross, down)
    ideal_cross, ideal_range = expected_widths(targetRange, groundRange, aperture, meta)

    # Which phase sign focuses the peak better, per RX
    signs = phase_sign_check(residual, positions, m["x"], m["range"], bin_m, rangeOffset, height)

    # Image clutter removed by the background, away from the peak
    if background:
        X, Z = np.meshgrid(cross, down)
        away = np.hypot(X - m["x"], Z - m["range"]) > 0.05
        image_reduction = 10 * np.log10(np.sum(np.abs(before[:, away]) ** 2) / np.sum(np.abs(images[:, away]) ** 2))

    # Plot in cm, positive cross-range to the right
    fig, ax = plt.subplots(figsize=(7, 6), layout="constrained")
    extent = [cross[0] * 100, cross[-1] * 100, down[0] * 100, down[-1] * 100]
    mesh = ax.imshow(db, origin="lower", extent=extent, aspect="equal", cmap="inferno", vmin=floor, vmax=0)
    ax.plot(m["x"] * 100, m["range"] * 100, "c+", markersize=14, markeredgewidth=2)
    ax.set(xlabel="Cross-range (cm, + is right)", ylabel=f"{plane} range (cm)",
           title=f"{stem.name}{' minus background' if background else ''}{' (image)' if bgImage else ''} | {len(positions)} frames, "
                 f"{aperture * 100:.1f} cm aperture\npeak x {m['x'] * 100:+.1f} cm, {plane.lower()} range {m['range'] * 100:.1f} cm")
    fig.colorbar(mesh, ax=ax, label="dB")

    # Save to the plots folder and report
    tags = f"{f'_a{keepAperture * 100:.0f}' if keepAperture else ''}{'_bgsub' if background else ''}{'img' if background and bgImage else ''}"
    out = stem.parent / PLOTS_SUBDIR / f"{stem.name}_sar_{plane.lower()}{tags}.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=150)
    print(f"{len(positions)} frames, {aperture * 100:.1f} cm aperture, {spacing * 1000:.2f} mm spacing")
    print(f"Track wobble: forward {np.ptp(positions[:, 1]) * 1000:.2f} mm, up {np.ptp(positions[:, 2]) * 1000:.2f} mm")
    if background:
        print(f"Image clutter removed away from the peak: {image_reduction:.1f} dB")
    print(f"Peak x {m['x'] * 100:+.1f} cm, {plane.lower()} range {m['range'] * 100:.1f} cm")
    print(f"Cross-range width {m['cross_width'] * 100:.2f} cm (ideal {ideal_cross * 100:.2f})")
    print(f"{plane} range width {m['range_width'] * 100:.2f} cm (ideal {ideal_range * 100:.2f})")
    print(f"Phase sign check at the peak: +1 {np.round(signs[1], 3)}, -1 {np.round(signs[-1], 3)}")
    print(f"Saved {out}")
    if show:
        plt.show()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SAR image from a VMD3 sweep and arm track")
    parser.add_argument("stem", help="Capture path, e.g. data/2026-10-23/sim-point")
    parser.add_argument("--track", default=None, help="Track CSV. Default: <stem>_track.csv")
    parser.add_argument("--targetRange", type=float, required=True, help="Target slant range from the radar at sweep center in m")
    parser.add_argument("--height", type=float, default=0.0, help="Radar height above the target in m, for a ground-plane image. Default: 0 (slant plane)")
    parser.add_argument("--clockOffset", type=float, default=0.0, help="Arm clock minus radar clock in s. Default: 0")
    parser.add_argument("--autoClock", action="store_true", help="Estimate clock offsets from the data")
    parser.add_argument("--background", default=None, help="Background sweep to subtract, same setup without the target")
    parser.add_argument("--bgTrack", default=None, help="Background track CSV. Default: <background>_track.csv")
    parser.add_argument("--bgImage", action="store_true", help="Subtract the background as an image formed at its own positions")
    parser.add_argument("--bgClockOffset", type=float, default=0.0, help="Background arm clock minus radar clock in s. Default: 0")
    parser.add_argument("--rangeOffset", type=float, default=0.0, help="Range calibration offset in m. Default: 0")
    parser.add_argument("--calibrate", action="store_true", help="Estimate the range offset from the target and tape range")
    parser.add_argument("--aperture", type=float, default=None, help="Use only this much of the sweep around its center in m, e.g. 0.10. Default: all")
    parser.add_argument("--groundLimits", type=float, nargs=2, default=None, metavar=("MIN", "MAX"), help="Ground range shown in m, e.g. 0.25 0.80. Default: target ground range +/- SAR_DOWNRANGE_HALF_M")
    parser.add_argument("--crossHalf", type=float, default=None, help="Cross range shown, +/- this in m. Default: SAR_CROSS_RANGE_M")
    parser.add_argument("--floor", type=float, default=FLOOR_DB, help=f"Lowest dB shown. Default: {FLOOR_DB}")
    parser.add_argument("--show", action="store_true", help="Open the plot window as well as saving it")
    args = parser.parse_args()

    main(args.stem, args.track, args.targetRange, args.height, args.clockOffset, args.autoClock, args.background,
         args.bgTrack, args.bgClockOffset, args.bgImage, args.rangeOffset, args.calibrate, args.aperture, args.groundLimits, args.crossHalf, args.floor, args.show)