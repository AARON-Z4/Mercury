"""
tests/test_zones.py — Unit tests for ZoneManager.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
from core.zones import ZoneManager


RECT_ZONE = [(100, 100), (300, 100), (300, 300), (100, 300)]


def test_point_inside_zone():
    zm = ZoneManager()
    zm.add_zone("A", RECT_ZONE)
    assert zm.get_zone(200, 200) == "A"


def test_point_outside_zone():
    zm = ZoneManager()
    zm.add_zone("A", RECT_ZONE)
    assert zm.get_zone(50, 50) is None


def test_point_on_boundary():
    zm = ZoneManager()
    zm.add_zone("A", RECT_ZONE)
    # cv2.pointPolygonTest returns 0 for boundary — should count as inside
    result = zm.get_zone(100, 100)
    assert result == "A"


def test_multiple_zones_priority():
    zm = ZoneManager()
    zm.add_zone("First",  [(0, 0), (200, 0), (200, 200), (0, 200)])
    zm.add_zone("Second", [(100, 100), (300, 100), (300, 300), (100, 300)])
    # (150, 150) is inside both — should return first registered
    assert zm.get_zone(150, 150) == "First"


def test_get_all_zones_overlapping():
    zm = ZoneManager()
    zm.add_zone("A", [(0, 0), (200, 0), (200, 200), (0, 200)])
    zm.add_zone("B", [(100, 100), (300, 100), (300, 300), (100, 300)])
    zones = zm.get_all_zones(150, 150)
    assert "A" in zones
    assert "B" in zones


def test_zone_names():
    zm = ZoneManager()
    zm.add_zone("X", RECT_ZONE)
    zm.add_zone("Y", [(0, 0), (10, 0), (10, 10), (0, 10)])
    assert set(zm.zone_names()) == {"X", "Y"}


def test_load_from_dict():
    zm = ZoneManager()
    zm.load_from_dict([
        {"name": "Entrance", "points": [[0, 0], [100, 0], [100, 100], [0, 100]]},
    ])
    assert zm.get_zone(50, 50) == "Entrance"


if __name__ == "__main__":
    test_point_inside_zone()
    test_point_outside_zone()
    test_point_on_boundary()
    test_multiple_zones_priority()
    test_get_all_zones_overlapping()
    test_zone_names()
    test_load_from_dict()
    print("✅ All zone tests passed.")
