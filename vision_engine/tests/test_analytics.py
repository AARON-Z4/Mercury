"""
tests/test_analytics.py — Unit tests for AnalyticsEngine.
"""
import time
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.analytics import AnalyticsEngine, ZoneEntry


def test_dwell_never_negative():
    """Dwell time must always be >= 0."""
    ev = ZoneEntry(zone="A", entered_at=time.monotonic())
    # Force exited_at before entered_at (clock anomaly simulation)
    ev.exited_at = ev.entered_at - 5.0
    assert ev.dwell_seconds == 0.0


def test_zone_enter_creates_event():
    engine = AnalyticsEngine()
    engine.on_zone_enter("tok1", "Entrance")
    snap = engine.kpi_snapshot()
    assert snap["active_visitors"] == 1
    assert "Entrance" in snap["per_zone"]


def test_zone_enter_exit_flow():
    engine = AnalyticsEngine()
    engine.on_zone_enter("tok1", "Produce")
    time.sleep(0.05)
    closed = engine.on_zone_exit("tok1")
    assert closed is not None
    assert closed.zone == "Produce"
    assert closed.dwell_seconds >= 0.0


def test_peak_occupancy_tracked():
    engine = AnalyticsEngine()
    engine.on_zone_enter("a", "Z1")
    engine.on_zone_enter("b", "Z1")
    engine.on_zone_enter("c", "Z1")
    snap = engine.kpi_snapshot()
    assert snap["peak_occupancy"] == 3


def test_close_session_moves_to_queue():
    engine = AnalyticsEngine()
    engine.on_zone_enter("tok2", "Dairy")
    sess = engine.close_session("tok2")
    assert sess is not None
    snap = engine.kpi_snapshot()
    assert snap["active_visitors"] == 0
    assert snap["total_visitors"] == 1


def test_drain_closed_queue():
    engine = AnalyticsEngine()
    engine.on_zone_enter("tok3", "Checkout")
    engine.close_session("tok3")
    batch = engine.drain_closed_queue()
    assert len(batch) == 1
    assert batch[0].token == "tok3"
    assert engine.drain_closed_queue() == []


def test_session_duration_never_negative():
    engine = AnalyticsEngine()
    engine.on_zone_enter("tok4", "A")
    sess = engine._sessions["tok4"]
    # Manually force clock skew
    sess.last_seen = sess.first_seen - 10
    assert sess.duration_seconds == 0.0


def test_avg_dwell_in_kpi():
    engine = AnalyticsEngine()
    engine.on_zone_enter("t1", "A")
    time.sleep(0.05)
    engine.on_zone_exit("t1")
    snap = engine.kpi_snapshot()
    assert snap["avg_dwell_seconds"] >= 0.0


if __name__ == "__main__":
    test_dwell_never_negative()
    test_zone_enter_creates_event()
    test_zone_enter_exit_flow()
    test_peak_occupancy_tracked()
    test_close_session_moves_to_queue()
    test_drain_closed_queue()
    test_session_duration_never_negative()
    test_avg_dwell_in_kpi()
    print("✅ All analytics tests passed.")
