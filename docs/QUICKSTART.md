# Quick Start

Get up and running with **chart-direction** in under 5 minutes.

> **See also:** [API Reference](API.md) &nbsp;|&nbsp; [File Reference](FILES.md) — every file explained

---

## Installation

```bash
pip install chart-direction
```

Or install from source:

```bash
git clone https://github.com/MahyudeenShahid/chart-direction.git
cd chart-direction
pip install -e .
```

---

## Minimal Example

```python
from chart_direction import ChartDirectionDetector

detector = ChartDirectionDetector()
direction = detector("screenshot.png")
print(direction)   # "UP" or "DOWN"
```

---

## Get Detailed Results

```python
result = detector.analyze_with_details("screenshot.png")

if result["success"]:
    print(result["direction"])     # "UP" or "DOWN"
    print(result["end_dir"])       # +1 (UP) or -1 (DOWN)
    print(result["trend_start_x"]) # x pixel where the last trend began
    print(result["roi"])           # ROI(x0=..., y0=..., x1=..., y1=...)
else:
    print("Failed:", result["error"])
```

---

## Save Debug Images

Pass an `outdir` and the detector writes 11 intermediate images for inspection:

```python
result = detector.analyze_with_details("screenshot.png", outdir="debug/")
```

| File | What you see |
|------|-------------|
| `full_edges_raw.png` | Raw Canny edges |
| `full_edges_clean.png` | After horizontal-line removal |
| `full_edges_bridged.png` | After gap bridging |
| `full_component.png` | Selected chart component |
| `full_component_dilated.png` | Dilated component |
| `full_traced.png` | Traced path + END marker |
| `original_with_roi.png` | Original image with red ROI box |
| `zoom.png` | 3× zoomed ROI |
| `edges.png` | Edges in zoomed ROI |
| `traced.png` | Final trace on zoom |
| `edges_traced.png` | Trace on edge image |

---

## Command-Line Interface

```bash
chart-direction --image screenshot.png --outdir debug/
# 📈  Direction: UP
#    Debug images → debug/
```

Options:
```
--image              Path to chart image        (required)
--outdir             Save debug images here     (optional)
--last-w-frac-graph  ROI width fraction         (default 0.28)
--slope-threshold    Flatness threshold         (default 0.15)
```

---

## Tune for Your Chart Style

```python
detector = ChartDirectionDetector(
    slope_threshold=0.08,   # more sensitive to shallow trends
    zoom_factor=4.0,        # higher zoom for tiny end-segments
    last_w_frac_graph=0.35, # analyse last 35% of chart width
)
```

See the [API Reference](API.md) for all parameters.
