# API Reference

Full reference for all public classes and methods in **chart-direction**.

> **See also:** [Quick Start](QUICKSTART.md) &nbsp;|&nbsp; [File Reference](FILES.md) — every file explained

---

## `ChartDirectionDetector`

```python
from chart_direction import ChartDirectionDetector
```

### Constructor

```python
ChartDirectionDetector(
    canny_low            = 30,
    canny_high           = 120,
    hough_threshold      = 40,
    hough_max_gap        = 14,
    horizontal_slope_max = 0.08,
    min_component_area   = 160,
    density_threshold    = 0.18,
    band_half_height     = 22,
    max_end_gap          = 18,
    slope_threshold      = 0.15,
    last_w_frac_graph    = 0.28,
    full_y_margin_frac   = 0.02,
    zoom_factor          = 3.0,
    smooth_win_trace     = 9,
    smooth_win_grad      = 7,
)
```

#### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `canny_low` | `int` | `30` | Lower threshold for Canny edge detector |
| `canny_high` | `int` | `120` | Upper threshold for Canny edge detector |
| `hough_threshold` | `int` | `40` | Minimum Hough accumulator votes for line detection |
| `hough_max_gap` | `int` | `14` | Maximum pixel gap between Hough line segments |
| `horizontal_slope_max` | `float` | `0.08` | Lines with `\|dy/dx\| <` this are treated as horizontal and removed |
| `min_component_area` | `int` | `160` | Components smaller than this (pixels) are ignored |
| `density_threshold` | `float` | `0.18` | Max density for a huge-bbox component to be kept (chart lines are sparse) |
| `band_half_height` | `int` | `22` | Vertical half-height of the search band during end-extension |
| `max_end_gap` | `int` | `18` | Consecutive blank columns before end-extension stops |
| `slope_threshold` | `float` | `0.15` | Gradient magnitude below which motion is classified as flat |
| `last_w_frac_graph` | `float` | `0.28` | Fraction of total graph x-span used as ROI width |
| `full_y_margin_frac` | `float` | `0.02` | Fraction of image height to crop top & bottom |
| `zoom_factor` | `float` | `3.0` | Magnification applied to the right-end ROI |
| `smooth_win_trace` | `int` | `9` | Box-car window on trace before gradient |
| `smooth_win_grad` | `int` | `7` | Box-car window on the gradient |

---

### `__call__(image_path, outdir=None)`

Convenience method. Returns the direction as a plain string.

```python
direction = detector("screenshot.png")
# Returns: "UP", "DOWN", or "ERROR: <message>"
```

| Argument | Type | Description |
|----------|------|-------------|
| `image_path` | `str` | Path to the chart image |
| `outdir` | `str \| None` | Optional directory for debug images |

**Returns:** `str` — `"UP"`, `"DOWN"`, or `"ERROR: ..."` on failure.

---

### `analyze_with_details(image_path, outdir=None)`

Full analysis. Returns a dict with all intermediate data.

```python
result = detector.analyze_with_details("screenshot.png", outdir="debug/")
```

**Returns:** `dict`

| Key | Type | Present when | Description |
|-----|------|-------------|-------------|
| `success` | `bool` | always | Whether analysis succeeded |
| `direction` | `str` | success | `"UP"` or `"DOWN"` |
| `end_dir` | `int` | success | `+1` (UP) or `-1` (DOWN) |
| `trend_start_x` | `int` | success | x index where the final trend begins (zoom coords) |
| `roi` | `ROI` | success | The analysed rectangle on the original image |
| `error` | `str` | failure | Human-readable error message |

---

## `ROI`

```python
from chart_direction import ROI
```

A dataclass representing a rectangular region of interest.

```python
@dataclass
class ROI:
    x0: int   # left column  (inclusive)
    y0: int   # top row      (inclusive)
    x1: int   # right column (exclusive)
    y1: int   # bottom row   (exclusive)
```

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `.width` | `int` | `x1 - x0` |
| `.height` | `int` | `y1 - y0` |

---

## Pipeline Overview

```
Input image
    │
    ▼
1.  Crop vertical margins (full_y_margin_frac)
    │
    ▼
2.  Canny edge detection  ──────────→  full_edges_raw.png
    │
    ▼
3.  Remove horizontal artifacts  ───→  full_edges_clean.png
    │
    ▼
4.  Bridge gaps  ───────────────────→  full_edges_bridged.png
    │
    ▼
5.  Pick graph component  ──────────→  full_component.png
                                       full_component_dilated.png
    │
    ▼
6.  Trace y(x) + extend rightward  →  full_traced.png
    │
    ▼
7.  Build zoomed ROI  ──────────────→  original_with_roi.png
                                       zoom.png
    │
    ▼
8.  Repeat edge pipeline on zoom  ──→  edges.png
    │
    ▼
9.  Direction from gradient  ───────→  traced.png
                                       edges_traced.png
    │
    ▼
"UP" or "DOWN"
```

---

## Error Codes

| Error message | Cause |
|---------------|-------|
| `Cannot read image: <path>` | File not found or unreadable |
| `Couldn't find the graph line on the full screenshot.` | Component selection returned empty mask |
| `Too few column samples to trace the graph line.` | Less than 10% of columns had data |
| `Zoom trace failed: Too few column samples…` | Same issue in the zoomed ROI |
| `ROI became invalid after clamping.` | Image too small or extreme parameter values |
