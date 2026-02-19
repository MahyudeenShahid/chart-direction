# Changelog

All notable changes to **chart-direction** are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] — 2026-02-19

### Added
- `ChartDirectionDetector` class wrapping the full v14 pipeline.
- `ROI` public dataclass with `.width` / `.height` properties.
- `analyze_with_details()` returning a rich `dict` (success, direction, end_dir,
  trend_start_x, roi) instead of raw stdout.
- All 14 constructor parameters exposed and documented (Canny, Hough, density,
  ROI fraction, zoom factor, smoothing windows, …).
- `pyproject.toml` with PEP 517/518 build configuration.
- MIT License.
- Full documentation suite (README, QUICKSTART, API reference, CONTRIBUTING).

### Changed
- Refactored `graph_direction.py` procedural script into an importable package
  (`chart_direction/`).
- `_build_roi()` signature simplified — `comp_full` parameter removed (unused).
- Debug-image saving is now **optional** (pass `outdir=` only when needed).
- Error handling: failures return `{"success": False, "error": "..."}` instead
  of exiting with code 1.

### Fixed
- **v14 density fix**: huge-bbox components are no longer rejected unless they
  are also dense (`density > 0.18`), preventing legitimate chart lines from
  being discarded.

---

## [0.x] — Internal / pre-release

Early procedural versions (`graph_direction.py`) — not publicly released.
