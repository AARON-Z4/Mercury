"""
tests/test_api_smoke.py — API smoke tests (no camera needed).
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_health_returns_ok():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "pipeline" in data
    assert "db" in data


def test_analytics_summary_returns_dict():
    res = client.get("/analytics/summary")
    assert res.status_code == 200
    data = res.json()
    assert "active_visitors" in data
    assert "total_visitors" in data
    assert "avg_dwell_seconds" in data


def test_analytics_zones_returns_dict():
    res = client.get("/analytics/zones")
    assert res.status_code == 200
    data = res.json()
    assert "zones" in data


def test_ml_clusters_returns_list():
    res = client.get("/ml/clusters")
    assert res.status_code == 200
    data = res.json()
    assert "clusters" in data


def test_sessions_returns_data_key():
    res = client.get("/sessions")
    assert res.status_code == 200
    data = res.json()
    assert "data" in data


def test_vision_stop_when_not_running():
    res = client.post("/vision/stop")
    assert res.status_code == 200
    assert res.json()["status"] == "not_running"


if __name__ == "__main__":
    test_health_returns_ok()
    test_analytics_summary_returns_dict()
    test_analytics_zones_returns_dict()
    test_ml_clusters_returns_list()
    test_sessions_returns_data_key()
    test_vision_stop_when_not_running()
    print("✅ All API smoke tests passed.")
