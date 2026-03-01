"""
tests/test_token_map.py — Unit tests for TrackIDMap.
"""
import time
import numpy as np
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.token_map import TrackIDMap
from core.reid import EmbeddingStore


def make_embedding(seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(512).astype(np.float32)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------------

def test_new_track_creates_token():
    tm = TrackIDMap(ttl_seconds=10)
    token = tm.get_or_create(track_id=1)
    assert isinstance(token, str)
    assert len(token) == 36  # UUID4 format


def test_same_track_id_returns_same_token():
    tm = TrackIDMap(ttl_seconds=10)
    t1 = tm.get_or_create(1)
    t2 = tm.get_or_create(1)
    assert t1 == t2


def test_different_track_ids_different_tokens():
    tm = TrackIDMap(ttl_seconds=10)
    assert tm.get_or_create(1) != tm.get_or_create(2)


def test_active_tokens_contains_active():
    tm = TrackIDMap(ttl_seconds=10)
    tok = tm.get_or_create(5)
    assert tok in tm.active_tokens()


def test_ttl_expiry_removes_from_active():
    tm = TrackIDMap(ttl_seconds=0.05)  # 50ms TTL
    tok = tm.get_or_create(7)
    time.sleep(0.1)
    # Trigger expiry sweep
    _ = tm.active_tokens()
    assert tok not in tm.active_tokens()


def test_reid_reclaims_expired_token():
    store = EmbeddingStore()
    tm = TrackIDMap(ttl_seconds=0.05, reid_threshold=0.5)

    emb = make_embedding(seed=42)
    tok = tm.get_or_create(track_id=10, embedding=emb, embedding_store=store)
    store.update(tok, emb)

    time.sleep(0.1)                 # expire
    _ = tm.active_tokens()          # sweep

    # Same embedding, new track ID → should reclaim
    tok2 = tm.get_or_create(track_id=99, embedding=emb, embedding_store=store)
    assert tok2 == tok, f"Expected reclaim: {tok[:8]} got {tok2[:8]}"


def test_purge_all_clears_state():
    tm = TrackIDMap(ttl_seconds=10)
    tm.get_or_create(1)
    tm.get_or_create(2)
    tm.purge_all()
    assert tm.active_tokens() == set()


if __name__ == "__main__":
    test_new_track_creates_token()
    test_same_track_id_returns_same_token()
    test_different_track_ids_different_tokens()
    test_active_tokens_contains_active()
    test_ttl_expiry_removes_from_active()
    test_reid_reclaims_expired_token()
    test_purge_all_clears_state()
    print("✅ All token_map tests passed.")
