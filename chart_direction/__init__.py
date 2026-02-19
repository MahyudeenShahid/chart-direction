"""
chart_direction
===============
A Python library for detecting the trend direction (UP / DOWN) at the
right-hand end of a financial line-chart screenshot.

Quick start
-----------
>>> from chart_direction import ChartDirectionDetector
>>> detector = ChartDirectionDetector()
>>> print(detector("screenshot.png"))          # "UP" or "DOWN"

>>> result = detector.analyze_with_details("screenshot.png", outdir="debug")
>>> print(result["direction"], result["end_dir"])

Project: https://github.com/MahyudeenShahid/chart-direction
License: MIT
"""

from chart_direction.detector import ChartDirectionDetector
from chart_direction._types import ROI

__all__ = ["ChartDirectionDetector", "ROI"]
__version__ = "1.0.0"
__author__ = "Mahyudeen Shahid"
__license__ = "MIT"
