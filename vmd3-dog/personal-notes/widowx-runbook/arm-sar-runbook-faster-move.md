# Dog SAR Session, 2026-12-02

`config.py`:

```python
SAR_CROSS_RANGE_M = 0.20
SAR_DOWNRANGE_HALF_M = 0.20
```

## Arm settings

Each scene runs the 6 mm/s rows first, then the rest, always in this order.

| Tag | Aperture | Sweep | Speed | Start to end time |
|---|---|---|---|---|
| `a10-s6` | 10 cm | ±5 cm | 6 mm/s | 16.7 s |
| `a20-s6` | 20 cm | ±10 cm | 6 mm/s | 33.3 s |
| `a30-s6` | 30 cm | ±15 cm | 6 mm/s | 50.0 s |
| `a45-s6` | 45 cm | ±22.5 cm | 6 mm/s | 75.0 s |
| `a10-s20` | 10 cm | ±5 cm | 20 mm/s | 5.0 s |
| `a10-s30` | 10 cm | ±5 cm | 30 mm/s | 3.3 s |
| `a20-s20` | 20 cm | ±10 cm | 20 mm/s | 10.0 s |
| `a20-s30` | 20 cm | ±10 cm | 30 mm/s | 6.7 s |
| `a30-s20` | 30 cm | ±15 cm | 20 mm/s | 15.0 s |
| `a30-s30` | 30 cm | ±15 cm | 30 mm/s | 10.0 s |
| `a45-s20` | 45 cm | ±22.5 cm | 20 mm/s | 22.5 s |
| `a45-s30` | 45 cm | ±22.5 cm | 30 mm/s | 15.0 s |

Hold 5 s at each end. Wrist orientation fixed. Dog lying down.

## Measure once

Arm at sweep center, sphere at C (where the radar points).

| | Value |
|---|---|
| S: radar face center to sphere near surface (m) | |
| H: radar face center straight down to sphere center (m) | |
| Level across radar housing, left to right | |

Positions below are (x, g) in cm from C to each target's center. x + toward the radar's right, g + away from the radar. Pipes lie flat, long axis parallel to the sweep.

## Recording

Session start, from `vmd3-dog` on the dog computer:

```
sudo recording/initradar.sh <interface>
```

Every sweep:

1. Arm to sweep start, holding
2. Run that sweep's record command
3. Start the arm sweep
4. After the end hold, Ctrl+C
5. Rename the arm log to `<name>_arm.csv`, put it in `data/2026-12-02/`
6. Retake if `Missed` went above 0

Checks run on the laptop from `~/Projects/vmd3/vmd3-dog`, after copying that scene's files into `data/2026-12-02/`. Replace S and H with the measured values. Close each plot window to move to the next.

### Scene 1: background, no targets

6 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a10-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a20-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a30-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a45-s6
```

Check:

```
for p in a10-s6 a20-s6 a30-s6 a45-s6; do python -m sar.arm_convert data/2026-12-02/bg-${p}_arm.csv data/2026-12-02/bg-${p}; done
```

20 and 30 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a10-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a10-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a20-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a20-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a30-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a30-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a45-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bg-a45-s30
```

### Scene 2: sphere at (0, 0)

6 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a10-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a20-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a30-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a45-s6
```

Check, range offset first. Expect about −7.6 cm, use the printed value as OFF if it differs by more than 1 cm:

```
for p in a10-s6 a20-s6 a30-s6 a45-s6; do python -m sar.arm_convert data/2026-12-02/sphere-c-${p}_arm.csv data/2026-12-02/sphere-c-${p}; done
python -m sar.sar_image data/2026-12-02/sphere-c-a30-s6 --targetRange S --height H --background data/2026-12-02/bg-a30-s6 --calibrate
for p in a10-s6 a20-s6 a30-s6 a45-s6; do echo "== sphere-c-${p}"; python -m sar.sar_image data/2026-12-02/sphere-c-${p} --targetRange S --height H --background data/2026-12-02/bg-${p} --bgImage --rangeOffset -0.076 --show; done
```

Expect one dot, ground range near √(S² − H²), getting thinner with aperture.

20 and 30 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a10-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a10-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a20-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a20-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a30-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a30-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a45-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName sphere-c-a45-s30
```

### Scene 3: small pipe at (0, 0)

6 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a10-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a20-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a30-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a45-s6
```

Check:

```
for p in a10-s6 a20-s6 a30-s6 a45-s6; do python -m sar.arm_convert data/2026-12-02/spipe-c-${p}_arm.csv data/2026-12-02/spipe-c-${p}; echo "== spipe-c-${p}"; python -m sar.sar_image data/2026-12-02/spipe-c-${p} --targetRange S --height H --background data/2026-12-02/bg-${p} --bgImage --rangeOffset -0.076 --show; done
```

Expect a line along cross range, about 10 cm long at 10 cm aperture, about 12 cm from 20 cm up.

20 and 30 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a10-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a10-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a20-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a20-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a30-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a30-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a45-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName spipe-c-a45-s30
```

### Scene 4: sphere at (−9, −6), small pipe at (+6, +6)

6 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a10-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a20-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a30-s6
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a45-s6
```

Check:

```
for p in a10-s6 a20-s6 a30-s6 a45-s6; do python -m sar.arm_convert data/2026-12-02/diag-${p}_arm.csv data/2026-12-02/diag-${p}; echo "== diag-${p}"; python -m sar.sar_image data/2026-12-02/diag-${p} --targetRange S --height H --background data/2026-12-02/bg-${p} --bgImage --rangeOffset -0.076 --show; done
```

Expect a dot front left and a line back right, about 4 cm apart edge to edge, both shifted right by the same amount as the sphere in scene 2.

20 and 30 mm/s:

```
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a10-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a10-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a20-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a20-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a30-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a30-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a45-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName diag-a45-s30
```

### Scene 5, if time: big pipe at (0, 0)

```
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a10-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a10-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a20-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a20-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a30-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a30-s30
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a45-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bpipe-c-a45-s30
```

### Scene 6, if time: background again, drift check

```
python3 -m recording.record --filePath data/2026-12-02 --fileName bg2-a30-s20
python3 -m recording.record --filePath data/2026-12-02 --fileName bg2-a30-s30
```

## Processing the 20 and 30 mm/s sweeps

From `~/Projects/vmd3/vmd3-dog`. Replace S and H, and −0.076 if scene 2 gave a different OFF.

Background:

```
for p in a10-s20 a10-s30 a20-s20 a20-s30 a30-s20 a30-s30 a45-s20 a45-s30; do python -m sar.arm_convert data/2026-12-02/bg-${p}_arm.csv data/2026-12-02/bg-${p}; done
```

Any target scene. Set `sc` to `sphere-c`, `spipe-c`, `diag` or `bpipe-c`:

```
sc=sphere-c; for p in a10-s20 a10-s30 a20-s20 a20-s30 a30-s20 a30-s30 a45-s20 a45-s30; do python -m sar.arm_convert data/2026-12-02/${sc}-${p}_arm.csv data/2026-12-02/${sc}-${p}; echo "== ${sc}-${p}"; python -m sar.sar_image data/2026-12-02/${sc}-${p} --targetRange S --height H --background data/2026-12-02/bg-${p} --bgImage --rangeOffset -0.076; done
```

Drift check:

```
for p in a30-s20 a30-s30; do python -m sar.arm_convert data/2026-12-02/bg2-${p}_arm.csv data/2026-12-02/bg2-${p}; python -m sar.sar_image data/2026-12-02/diag-${p} --targetRange S --height H --background data/2026-12-02/bg2-${p} --bgImage --rangeOffset -0.076; done
```

Images: `data/2026-12-02/plots/<name>_sar_ground_bgsubimg.png`

## Field log

| Scene | Arm log names | Actual positions | Notes |
|---|---|---|---|
| bg | | none | |
| sphere-c | | sphere (0, 0) | |
| spipe-c | | small pipe (0, 0) | |
| diag | | sphere (−9, −6), small pipe (+6, +6) | |
| bpipe-c | | big pipe (0, 0) | |
| bg2 | | none | |
