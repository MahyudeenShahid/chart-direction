# Project File Reference

A complete description of every file in the **chart-direction** repository — what it does, how it works, and how it relates to the rest of the project.

---

## Repository Layout

```
chart-direction/
│
├── chart_direction/            ← installable Python package (pip install)
│   ├── __init__.py             ← public API surface
│   ├── _types.py               ← ROI dataclass
│   └── detector.py             ← full CV pipeline as a class
│
├── docs/                       ← documentation
│   ├── API.md                  ← full API reference
│   ├── FILES.md                ← this file
│   └── QUICKSTART.md           ← 5-minute getting-started guide
│
├── app.py                      ← Flask web UI
├── graph_direction.py          ← original procedural CLI script (v14)
├── chart_direction_detector.py ← standalone OOP wrapper (single file)
│
├── pyproject.toml              ← build system & package metadata
├── requirements.txt            ← legacy dependency list
├── README.md                   ← GitHub / PyPI project homepage
├── LICENSE                     ← MIT license
├── CHANGELOG.md                ← version history
├── CONTRIBUTING.md             ← contributor guide
└── .gitignore                  ← ignored paths
```

---

## Source Files

### `graph_direction.py` — Original Procedural Script (v14)

**What it is:** The original algorithm — a single self-contained script you run from the command line.

**How to run:**
```bash
python graph_direction.py --image chart.png --outdir debug/
# prints: UP   or   DOWN
```

**How it works — 10 steps executed top to bottom:**

| Step | Function | What it does |
|------|----------|-------------|
| 1 | *(inline in `main()`)* | Crops the top & bottom margin (`full_y_margin_frac`) to remove chart title / footer UI |
| 2 | `canny_edges()` | Converts to grayscale → Gaussian blur → Canny edge detection |
| 3 | `remove_horizontal_artifacts_edges()` | Runs `HoughLinesP` and erases any nearly-horizontal line (grid lines, baselines) from the edge map |
| 4 | `bridge_gaps()` | Morphological vertical dilation + close to reconnect dotted / anti-aliased strokes |
| 5 | `pick_graph_component_from_edges()` | Connected-component analysis; scores each blob by x-span × right-edge proximity; rejects dense UI panels via the **density trick** |
| 6 | `trace_path_yx()` + `extend_end_using_edges()` | For each x column, takes the median y of lit pixels to build a 1-D curve `y(x)`; then extends rightward through edge pixels to find the true chart end |
| 7 | `build_roi_at_graph_end()` | Computes a bounding rectangle covering the last ~28% of the chart's x-span at 3× zoom |
| 8 | *(repeat 2–5 on zoom)* | Re-runs the full edge pipeline on the zoomed ROI for sub-pixel detail |
| 9 | `find_last_direction_change()` | Smooth `y(x)` → compute gradient `dy/dx` → walk backwards to find where the last non-flat direction begins |
| 10 | *(inline in `main()`)* | Prints `UP` or `DOWN` to stdout; writes 11 debug PNG images to `--outdir` |

**The density trick (v14 key fix):**

Previous versions rejected any component whose bounding box covered most of the image, which accidentally discarded the real chart line. v14 fixes this:

```python
density = area / (bbox_width × bbox_height)
# chart line:  density ≈ 0.01 – 0.05  (sparse)
# UI panel:    density ≈ 0.30 – 1.00  (filled)

reject only when:
  x_span > 95% W  AND  y_span > 80% H  AND  density > 0.18
```

**Debug outputs written to `--outdir`:**

| File | Contents |
|------|---------|
| `full_edges_raw.png` | Canny edges on the full (margin-cropped) image |
| `full_edges_clean.png` | After removing horizontal grid lines |
| `full_edges_bridged.png` | After gap-bridging morphology |
| `full_component.png` | The single selected chart-line component |
| `full_component_dilated.png` | Dilated version used for tracing |
| `full_traced.png` | Red trace overlay + END marker circle |
| `original_with_roi.png` | Original image with red ROI rectangle |
| `zoom.png` | 3× magnified right-end crop |
| `edges.png` | Edges in the zoomed ROI (horizontals removed) |
| `traced.png` | Final direction trace drawn on the zoom |
| `edges_traced.png` | Same trace drawn on the edge image |

---

### `app.py` — Flask Web UI

**What it is:** A browser-based interface for the analyzer. Users drag-and-drop a chart image; the result and all 11 debug images are shown in the browser.

**How to run:**
```bash
python app.py
# open http://127.0.0.1:5000
```

**How it works:**

```
Browser uploads image via POST /
    │
    ▼
app.py saves it to uploads/<uuid>.png
    │
    ▼
subprocess.run(["python", "graph_direction.py", "--image", ..., "--outdir", ...])
    │
    ▼
reads stdout → "UP" or "DOWN"
    │
    ▼
renders Jinja2 template with result + token
    │
    ▼
Browser fetches /out/<token>/<filename>.png for each debug image
```

**Key design decisions:**
- Runs `graph_direction.py` as a **subprocess** — keeps the web layer and CV logic fully separate
- Each analysis gets a unique UUID token → debug images are isolated per run in `runs/<uuid>/`
- The HTML template is embedded directly in the file as the `HTML` string (no separate template files needed)
- All debug images are served via the `/out/<token>/<filename>` route using `send_from_directory`

**UI features (current version):**
- Animated aurora background
- Glassmorphism drag-and-drop upload card with live thumbnail preview
- Animated UP / DOWN result badge with neon glow
- Collapsible debug image accordion (open by default)
- Lightbox on image click, `Esc` to close

---

### `chart_direction_detector.py` — Standalone OOP Wrapper

**What it is:** A single-file OOP rewrite of `graph_direction.py`. All the same logic wrapped in a class — importable but **not** a proper package.

**When to use this vs the package:**
- Use this if you just want to copy one file into your project without installing anything
- Use the `chart_direction/` package if you want `pip install`

**How it works:**
```python
from chart_direction_detector import ChartDirectionDetector

detector = ChartDirectionDetector(canny_low=25, zoom_factor=4.0)
direction = detector("chart.png")              # "UP" or "DOWN"
result    = detector.analyze_with_details("chart.png", outdir="debug/")
```

**Differences from `graph_direction.py`:**

| Feature | `graph_direction.py` | `chart_direction_detector.py` |
|---------|---------------------|-------------------------------|
| Style | Procedural (functions) | OOP (class) |
| Parameters | Hardcoded constants | 14 configurable `__init__` args |
| Return value | Prints to stdout | Returns `str` or `dict` |
| Error handling | `sys.exit(1)` | Returns `{"success": False, "error": ...}` |
| Debug images | Always saved | Only when `outdir=` is given |

---

## Package Files (`chart_direction/`)

### `chart_direction/__init__.py` — Public API

**What it is:** The entry point for `import chart_direction`. Controls what is exported as the public API.

**What it exports:**
```python
from chart_direction import ChartDirectionDetector   # main class
from chart_direction import ROI                       # dataclass
chart_direction.__version__                           # "1.0.0"
chart_direction.__author__                            # "Mahyudeen Shahid"
```

**Why it exists:** Python packages require an `__init__.py` in every directory. This one also provides a clean import path — users never need to know whether `ChartDirectionDetector` lives in `detector.py` or elsewhere.

---

### `chart_direction/_types.py` — ROI Dataclass

**What it is:** Single dataclass `ROI` representing the rectangular region of interest on the chart.

```python
@dataclass
class ROI:
    x0: int   # left  column (inclusive)
    y0: int   # top   row    (inclusive)
    x1: int   # right column (exclusive)
    y1: int   # bottom row   (exclusive)

    @property
    def width(self) -> int:  return self.x1 - self.x0
    @property
    def height(self) -> int: return self.y1 - self.y0
```

**Why it's separate:** Keeps the public data types in their own file so other code (and users) can import `ROI` without pulling in the heavy OpenCV pipeline.

---

### `chart_direction/detector.py` — Package Core Module

**What it is:** The fully refactored version of the algorithm as a proper class, used by the installable package.

**Key improvements over `chart_direction_detector.py`:**
- `ROI` imported from `_types.py` (public dataclass, not private `_ROI`)
- `_build_roi()` signature simplified (removed unused parameter)
- `main()` is a proper module-level function (required for the CLI entry point in `pyproject.toml`)
- All helper functions are private methods `self._xxx()`

**CLI entry point (defined in `pyproject.toml`):**
```
chart-direction = "chart_direction.detector:main"
```
This means after `pip install chart-direction`, running `chart-direction --image chart.png` calls `detector.main()`.

---

## Configuration & Build Files

### `pyproject.toml` — Build System & Package Metadata

**What it is:** The modern Python packaging configuration (PEP 517/518). Replaces the old `setup.py`.

**Key sections:**

| Section | Purpose |
|---------|---------|
| `[build-system]` | Declares `setuptools` as the build backend |
| `[project]` | Name, version, description, author, Python requirement, runtime dependencies |
| `[project.optional-dependencies]` | `[dev]` = pytest/black/ruff/mypy; `[docs]` = mkdocs |
| `[project.urls]` | GitHub, PyPI, bug tracker links |
| `[project.scripts]` | Installs the `chart-direction` CLI command |
| `[tool.black]` | Code formatter config (line length 100, target py38+) |
| `[tool.ruff]` | Linter config (E, F, W, I rules) |
| `[tool.mypy]` | Static type checker config |

**Install modes:**
```bash
pip install chart-direction           # runtime only
pip install chart-direction[dev]      # + pytest, black, ruff, mypy
pip install chart-direction[docs]     # + mkdocs, mkdocs-material
```

---

### `requirements.txt` — Legacy Dependency List

**What it is:** A simple `pip install -r requirements.txt` file for the Flask web app environment. Predates `pyproject.toml`.

```
opencv-python
numpy
flask
```

Use this if you only want to run `app.py` without installing the package.

---

### `.gitignore` — Git Exclusions

Excludes:
- `uploads/` and `runs/` — user-uploaded images and per-run debug output
- `.venv/` — virtual environment
- `__pycache__/`, `*.pyc` — Python bytecode
- `dist/`, `build/`, `*.egg-info/` — package build artifacts
- `*.log` — log files
- `.DS_Store`, `Thumbs.db` — OS metadata files

---

## Documentation Files

### `README.md`

The GitHub / PyPI homepage. Contains:
- Badges (license, PyPI version, CI status)
- Live website preview screenshot (`image.jpg`)
- What the library does + challenge/solution table
- Installation instructions
- Quick Start code examples
- How It Works (10-stage pipeline)
- Configuration parameter table + tuning tips
- Links to docs
- Contributing guide
- License

### `docs/QUICKSTART.md`

5-minute guide: install → one-liner → full result dict → debug images table → CLI usage → tuning.

### `docs/API.md`

Complete API reference: constructor parameters table, `__call__()`, `analyze_with_details()` return keys, `ROI` class, full pipeline diagram, error codes table.

### `docs/FILES.md`

This file — describes every file in the repo.

### `CHANGELOG.md`

Version history in [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) format.

**v1.0.0:**
- Initial release with full 10-stage CV pipeline
- OOP class with 14 configurable parameters
- Flask web UI with debug image viewer
- CLI entry point `chart-direction`

### `CONTRIBUTING.md`

How to contribute: fork, clone, create branch, install `[dev]` extras, run tests, format with Black/Ruff, open a PR.

### `LICENSE`

MIT License — free to use, modify, distribute with attribution.

---

## Data Directories (git-ignored)

### `uploads/`

Temporary storage for images uploaded via the web UI. Each upload is saved as `uploads/<uuid>.png`. Contents are ignored by git.

### `runs/`

One subdirectory per analysis run: `runs/<uuid>/`. Each contains the 11 debug PNG images produced by `graph_direction.py`. Contents are ignored by git.

---

## How the Files Connect

```
                    ┌─────────────────────────────────────────────┐
                    │             User / Browser                   │
                    └─────────┬───────────────────────────────────┘
                              │  HTTP POST (image)
                              ▼
                         ┌─────────┐
                         │  app.py │  Flask web server
                         └────┬────┘
                              │  subprocess.run()
                              ▼
                    ┌──────────────────────┐
                    │  graph_direction.py  │  Procedural CLI (v14)
                    └──────────────────────┘
                              │  same algorithm
                              ▼
              ┌───────────────────────────────────────┐
              │         chart_direction/              │  pip package
              │  ┌────────────┐  ┌────────────────┐  │
              │  │ _types.py  │  │  detector.py   │  │
              │  │ (ROI)      │  │  (class + CLI) │  │
              │  └────────────┘  └────────────────┘  │
              │         __init__.py (exports)          │
              └───────────────────────────────────────┘
                              │  same algorithm (standalone)
                              ▼
              ┌────────────────────────────────────────┐
              │    chart_direction_detector.py          │  single-file OOP
              └────────────────────────────────────────┘
```

**Rule of thumb:**
- Running locally in a browser → `python app.py`
- Scripting / automation → `from chart_direction import ChartDirectionDetector`
- One-off command line → `chart-direction --image chart.png`
- Embedding in your own project without pip → copy `chart_direction_detector.py`
