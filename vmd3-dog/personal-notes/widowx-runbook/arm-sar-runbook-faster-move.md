# Arm SAR Session, 2026-11-30

About one hour. 2D mode, RADC only. Record on the arm computer, process each sweep on the laptop right after it is taken.

## Laptop files, before leaving

Replace with the new versions:

- `lib/sar.py`
- `sar/sar_image.py`
- `sar/arm_convert.py`
- `sar/angle_track.py`

`config.py`: `SAR_CROSS_RANGE_M = 0.20`

## Fixed values

| | |
|---|---|
| Slant range S | 1.355 m |
| Height H | 1.005 m |
| Range offset | −0.076 m |
| Folder | `data/2026-11-30/arm/` |

Positions are (x, g) in cm from C. x is + toward the radar's right, g is + away from the radar. Pipes lie flat, long axis pointing at the radar.

## Arm settings

| Setting | Normal | Fast |
|---|---|---|
| Sweep | ±15 cm | ±15 cm |
| Sweep time | 25 s (12 mm/s) | 15 s (20 mm/s) |
| Hold at each end | 5 s | 5 s |

Same endpoints every sweep. Wrist orientation fixed.

## 1. Physical checks, sphere at C

| Check | Value |
|---|---|
| Level across radar housing, left to right (deg, which side low) | |
| Arm at +15 cm: radar face center height above floor | |
| Arm at −15 cm: radar face center height above floor | |
| Arm at +15 cm: laser radar face center to sphere | |
| Arm at −15 cm: laser radar face center to sphere | |

Same spot on the housing for both heights. Each value 3 times, averaged.

## 2. Recording, every sweep

1. Arm to sweep start, holding
2. `python3 -m recording.record --filePath data/2026-11-30/arm --fileName <name>`
3. Start the arm sweep
4. After the end hold, Ctrl+C
5. Rename the arm log to `<name>_arm.csv`, put it in `data/2026-11-30/arm/`
6. Retake if `Missed` went above 0

Session start on the arm computer: `sudo recording/initradar.sh <interface>`

## 3. Sweeps, in this order

Laptop, from `~/Projects/vmd3/vmd3-dog`, after copying the new files into `data/2026-11-30/arm/`.

### Sweep 1: `a30-bg`

Normal speed. No targets.

```
python -m sar.arm_convert data/2026-11-30/arm/a30-bg_arm.csv data/2026-11-30/arm/a30-bg
```

Check: about 190 frames during the sweep, clean out to about ±52°.

### Sweep 2: `a30fast-bg`

Fast speed. No targets.

```
python -m sar.arm_convert data/2026-11-30/arm/a30fast-bg_arm.csv data/2026-11-30/arm/a30fast-bg
```

Check: about 115 frames during the sweep, clean out to about ±28°.

### Sweep 3: `a30-sphere-c`

Normal speed. Sphere at (0, 0).

```
python -m sar.arm_convert data/2026-11-30/arm/a30-sphere-c_arm.csv data/2026-11-30/arm/a30-sphere-c
python -m sar.sar_image data/2026-11-30/arm/a30-sphere-c --targetRange 1.355 --height 1.005 --background data/2026-11-30/arm/a30-bg --rangeOffset -0.076 --show
```

Check: cross-range width near 1.5 cm, phase sign +1 higher than the 0.7 from the 6 mm/s runs.

### Sweep 4: `a30fast-sphere-c`

Fast speed. Sphere at (0, 0), not moved.

```
python -m sar.arm_convert data/2026-11-30/arm/a30fast-sphere-c_arm.csv data/2026-11-30/arm/a30fast-sphere-c
python -m sar.sar_image data/2026-11-30/arm/a30fast-sphere-c --targetRange 1.355 --height 1.005 --background data/2026-11-30/arm/a30fast-bg --rangeOffset -0.076 --show
```

Compare with sweep 3: wobble numbers from `arm_convert`, cross-range width, phase sign, ghosts near the image edges.

### Sweep 5: `a30-diag`

Normal speed. Sphere at (−3.5, −4), small pipe at (+3.5, +4).

```
python -m sar.arm_convert data/2026-11-30/arm/a30-diag_arm.csv data/2026-11-30/arm/a30-diag
python -m sar.sar_image data/2026-11-30/arm/a30-diag --targetRange 1.355 --height 1.005 --background data/2026-11-30/arm/a30-bg --rangeOffset -0.076 --show
python -m sar.sar_image data/2026-11-30/arm/a30-diag --targetRange 1.355 --height 1.005 --background data/2026-11-30/arm/a30-bg --rangeOffset -0.076 --aperture 0.20 --show
python -m sar.sar_image data/2026-11-30/arm/a30-diag --targetRange 1.355 --height 1.005 --background data/2026-11-30/arm/a30-bg --rangeOffset -0.076 --aperture 0.10 --show
```

Expect two separate spots at 30 cm, merging as the aperture shrinks to 10 cm. Everything sits about 6 cm right of where it was placed, same as before.

### Sweep 6: `a30-diag-big`

Normal speed. Sphere at (−4, −4), big pipe at (+4, +4).

```
python -m sar.arm_convert data/2026-11-30/arm/a30-diag-big_arm.csv data/2026-11-30/arm/a30-diag-big
python -m sar.sar_image data/2026-11-30/arm/a30-diag-big --targetRange 1.355 --height 1.005 --background data/2026-11-30/arm/a30-bg --rangeOffset -0.076 --show
python -m sar.sar_image data/2026-11-30/arm/a30-diag-big --targetRange 1.355 --height 1.005 --background data/2026-11-30/arm/a30-bg --rangeOffset -0.076 --aperture 0.10 --show
```

## Options for any sweep

| Add | Does |
|---|---|
| `--aperture 0.10` | Image from the middle 10 cm only |
| `--bgImage` | Background removed as an image instead of on the profiles |
| leave out `--background` | No background removal |

Images save to `data/2026-11-30/arm/plots/`, with `_a10`, `_a20` or `img` in the name for those options.

## Field log

| `<name>` | Original arm log | Sweep time (s) | Actual positions | Notes |
|---|---|---|---|---|
| `a30-bg` | | 25 | none | |
| `a30fast-bg` | | 15 | none | |
| `a30-sphere-c` | | 25 | sphere (0, 0) | |
| `a30fast-sphere-c` | | 15 | sphere (0, 0) | |
| `a30-diag` | | 25 | sphere (−3.5, −4), small pipe (+3.5, +4) | |
| `a30-diag-big` | | 25 | sphere (−4, −4), big pipe (+4, +4) | |
