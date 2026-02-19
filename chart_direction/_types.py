"""
chart_direction._types
~~~~~~~~~~~~~~~~~~~~~~
Public data structures shared across the package.
"""

from dataclasses import dataclass


@dataclass
class ROI:
    """
    A rectangular region of interest on the original image.

    Attributes
    ----------
    x0 : int  Left column  (inclusive)
    y0 : int  Top row      (inclusive)
    x1 : int  Right column (exclusive)
    y1 : int  Bottom row   (exclusive)
    """
    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def width(self) -> int:
        return self.x1 - self.x0

    @property
    def height(self) -> int:
        return self.y1 - self.y0

    def __repr__(self) -> str:
        return (
            f"ROI(x0={self.x0}, y0={self.y0}, x1={self.x1}, y1={self.y1}, "
            f"w={self.width}, h={self.height})"
        )
