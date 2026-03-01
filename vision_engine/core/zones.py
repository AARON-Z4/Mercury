"""
core/zones.py — Store zone polygon definitions, check point containment.
Uses cv2.pointPolygonTest for accurate ray-casting.
"""
import cv2
import logging
import numpy as np
from typing import Dict, List, Optional, Tuple

log = logging.getLogger("zones")

# (x, y) coordinate pair
Point = Tuple[int, int]


class ZoneManager:
    """
    Manages named zones defined as polygons.
    Provides point-in-polygon membership testing and drawing utilities.
    """

    def __init__(self):
        self._zones: Dict[str, np.ndarray] = {}  # name → (N,1,2) int32 array

    # ------------------------------------------------------------------
    # Zone definition
    # ------------------------------------------------------------------

    def add_zone(self, name: str, points: List[Point]) -> None:
        """Register a zone polygon by name. Points must be (x, y) pairs."""
        if len(points) < 3:
            raise ValueError(f"Zone '{name}' must have ≥ 3 points.")
        arr = np.array(points, dtype=np.int32).reshape((-1, 1, 2))
        self._zones[name] = arr
        log.info("Zone registered: '%s' (%d points)", name, len(points))

    def remove_zone(self, name: str) -> None:
        self._zones.pop(name, None)

    def zone_names(self) -> List[str]:
        return list(self._zones.keys())

    def load_from_dict(self, specs: List[Dict]) -> None:
        """
        Load zones from a list of dicts:
            [{"name": "Zone A", "points": [[x, y], ...]}, ...]
        """
        for spec in specs:
            self.add_zone(spec["name"], [tuple(p) for p in spec["points"]])

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def get_zone(self, cx: int, cy: int) -> Optional[str]:
        """
        Return the name of the first zone containing point (cx, cy).
        Returns None if no zone matches.
        Priority: order of registration.
        """
        pt = (float(cx), float(cy))
        for name, polygon in self._zones.items():
            dist = cv2.pointPolygonTest(polygon, pt, measureDist=False)
            if dist >= 0:  # 0 = on boundary, > 0 = inside
                return name
        return None

    def get_all_zones(self, cx: int, cy: int) -> List[str]:
        """Return ALL zones containing the point (for overlapping zones)."""
        pt = (float(cx), float(cy))
        return [
            name for name, poly in self._zones.items()
            if cv2.pointPolygonTest(poly, pt, measureDist=False) >= 0
        ]

    # ------------------------------------------------------------------
    # Visualization
    # ------------------------------------------------------------------

    def draw(self, frame: np.ndarray, alpha: float = 0.25) -> np.ndarray:
        """
        Draw all zones as semi-transparent overlays on frame.
        Returns the frame with overlays applied in-place.
        """
        overlay = frame.copy()
        COLORS = [
            (0, 200, 80), (0, 160, 230), (230, 160, 0),
            (200, 0, 80), (160, 0, 230),
        ]
        for idx, (name, polygon) in enumerate(self._zones.items()):
            color = COLORS[idx % len(COLORS)]
            cv2.fillPoly(overlay, [polygon], color)
            cv2.polylines(frame, [polygon], isClosed=True, color=color, thickness=2)

            M = cv2.moments(polygon)
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
                cv2.putText(frame, name, (cx - 30, cy),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2,
                            cv2.LINE_AA)

        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        return frame
