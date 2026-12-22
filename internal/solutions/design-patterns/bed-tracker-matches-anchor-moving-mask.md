---
title: The bed tracker matches the anchor's moving parts, not a frame-minus-average residual
module: bambu_cam.BedTracker
date: 2026-12-22
problem_type: design_pattern
component: service_layer
severity: medium
category: design-patterns
applies_when:
  - Changing how BedTracker finds the bed shift in a timelapse frame
  - Tuning MOVING, MOVING_PART, FOUND or TRACK_WIDTH
tags: [steady-bed, timelapse, bed-tracker, image-matching, a1]
---

# The bed tracker matches the anchor's moving parts, not a frame-minus-average residual

## Context

The Steady bed plan (`internal/plans/2026-12-22-1727-feat-steady-bed-timelapse-plan.md`, KTD2/KTD3) said to measure the bed from the residual "frame minus running average". The tracker reads a 64 px wide gray picture (`TRACK_WIDTH`, decoded by `small_gray`). The code does not use the residual. The plan text was not changed, so it can mislead.

## Guidance

`BedTracker.measure` in `bambu_cam.py` does this:

1. It keeps running averages of each pixel and of its change. A pixel whose mean change is at least `MOVING` gray levels is a moving part (the bed, the object, the head).
2. It takes an anchor picture only when the moving part is between the two limits of `MOVING_PART` (5 % and 60 % of the picture).
3. It matches the anchor's moving-pixel mask against the new gray picture (`mismatch`, masked SAD over the mask's runs). The match is a full search at quarter size, then refinement at half and full size, then a parabola for the sub-pixel step (`_match`).
4. A match counts only when its cost is less than `FOUND` × the median cost of all shifts (a ratio test).
5. The anchor refreshes only on a "moving" picture with a zero shift, after `ANCHOR_AGE`, and keeps that picture's position as the offset, so positions do not drift.

## Why This Matters

These alternatives failed when tested on the synthetic camera in `packaging/test_steady.py`:

- **Residual matching.** At 64 px the residual loses the bed's fine texture. The tracker found the bed in only 129 of 200 frames, and some shifts had the wrong sign.
- **Halving a 0/1 mask, then a threshold of `>= 2`.** `halved` averages 2×2 blocks, so the halved mask is never 2 or more and becomes all zeros. A coarse level marks a pixel as moving when any pixel of its block moves (`v > 0` after halving `4 × mask`).
- **No upper limit on the moving part.** After a dark period (the light was off), every pixel "moved", the anchor took a whole-picture mask, and later shifts read near zero. A change of light moves more than 60 % of the picture, so that picture cannot be an anchor.
- **A lower ratio limit.** A still bed at the far back gave a best/median ratio of about 0.625 and was lost. The any-of-4 coarse mask and `FOUND = 0.7` find it.

Matching only the anchor's mask also finds a bed that stands still, for example during a filament change, because the moving check gates only anchor creation and refresh.

## When to Apply

Read this before you change the tracker's method or constants. `test_tracker`, `test_anchor` and `test_hidden_bed` in `packaging/test_steady.py` guard the cases above. Real A1 footage was not tested.

## Examples

Coarse mask, as in `BedTracker.measure`:

```python
rows, mask = halved(rows), [[int(v > 0) for v in row] for row in halved([[4 * m for m in row] for row in mask])]
```
