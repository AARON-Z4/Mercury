"""
core/token_map.py — Maps ephemeral ByteTrack IDs to stable session tokens.

Key behaviors:
- Each unique person gets a UUID session token.
- If a ByteTrack ID is lost (occlusion/re-entry), the system tries to
  re-identify the person via cosine similarity on their Re-ID embedding.
- Tokens expire after TTL seconds of absence (configurable via env).
- Thread-safe: all mutations are protected by a threading.Lock.
"""
import uuid
import time
import logging
import threading
from typing import Dict, Optional
import numpy as np

log = logging.getLogger("token_map")

# Configurable via environment (loaded in settings.py)
DEFAULT_TTL_SECONDS = 30.0
DEFAULT_REID_THRESHOLD = 0.35


class _TokenRecord:
    __slots__ = ("token", "last_seen", "track_id")

    def __init__(self, token: str, track_id: int):
        self.token = token
        self.track_id = track_id
        self.last_seen = time.monotonic()

    def touch(self, track_id: int) -> None:
        self.track_id = track_id
        self.last_seen = time.monotonic()

    def is_expired(self, ttl: float) -> bool:
        return (time.monotonic() - self.last_seen) > ttl


class TrackIDMap:
    """
    Thread-safe bidirectional mapping:
        ByteTrack track_id (int, ephemeral) → session token (UUID str, stable)

    Re-identification Flow:
        1. If track_id is already mapped → return existing token.
        2. If track_id is new but a matching expired token exists (cosine sim >
           threshold) → reclaim that token (person re-entered).
        3. Otherwise → mint a new UUID token.

    TTL Expiry:
        Tokens with no activity for `ttl_seconds` are candidates for re-ID.
        If not reclaimed within `ttl_seconds * 2` they are purged.
    """

    def __init__(
        self,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        reid_threshold: float = DEFAULT_REID_THRESHOLD,
    ):
        self._ttl = ttl_seconds
        self._reid_threshold = reid_threshold
        self._lock = threading.Lock()

        # Active: track_id → _TokenRecord
        self._active: Dict[int, _TokenRecord] = {}
        # Expired awaiting reclaim: token → _TokenRecord
        self._expired: Dict[str, _TokenRecord] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_or_create(
        self,
        track_id: int,
        embedding: Optional[np.ndarray] = None,
        embedding_store=None,   # EmbeddingStore instance for Re-ID lookup
    ) -> str:
        """
        Return the session token for `track_id`, creating one if needed.
        Attempts Re-ID via embedding similarity if `embedding` is provided.
        """
        with self._lock:
            self._expire_stale()

            if track_id in self._active:
                self._active[track_id].touch(track_id)
                return self._active[track_id].token

            # Attempt Re-ID against expired pool
            token = self._try_reid(embedding, embedding_store)

            if token is None:
                token = str(uuid.uuid4())
                log.debug("NEW token=%s  track_id=%d", token[:8], track_id)
            else:
                log.debug("RECLAIMED token=%s  track_id=%d", token[:8], track_id)
                self._expired.pop(token, None)

            record = _TokenRecord(token=token, track_id=track_id)
            self._active[track_id] = record
            return token

    def touch(self, track_id: int) -> Optional[str]:
        """Refresh the last_seen timestamp for a track. Returns token or None."""
        with self._lock:
            if track_id in self._active:
                self._active[track_id].touch(track_id)
                return self._active[track_id].token
        return None

    def active_tokens(self) -> set:
        """Return the set of currently active (non-expired) session tokens."""
        with self._lock:
            self._expire_stale()
            return {r.token for r in self._active.values()}

    def all_tracked(self) -> Dict[int, str]:
        """Return snapshot: {track_id: token} for all currently active tracks."""
        with self._lock:
            return {tid: rec.token for tid, rec in self._active.items()}

    def remove_track_id(self, track_id: int) -> None:
        """Force-remove a track_id from the active map (e.g., camera stop)."""
        with self._lock:
            self._active.pop(track_id, None)

    def purge_all(self) -> None:
        """Clear all state — called on camera stop."""
        with self._lock:
            self._active.clear()
            self._expired.clear()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _expire_stale(self) -> None:
        """Move expired active tracks to the expired pool. Purge very old expired."""
        now = time.monotonic()
        newly_expired = [
            tid for tid, rec in self._active.items()
            if rec.is_expired(self._ttl)
        ]
        for tid in newly_expired:
            rec = self._active.pop(tid)
            self._expired[rec.token] = rec
            log.debug("Token expired: %s (track_id=%d)", rec.token[:8], tid)

        # Purge expired tokens that have been gone 2× TTL
        dead = [
            tok for tok, rec in self._expired.items()
            if (now - rec.last_seen) > self._ttl * 2
        ]
        for tok in dead:
            self._expired.pop(tok, None)
            log.debug("Token purged: %s", tok[:8])

    def _try_reid(
        self,
        embedding: Optional[np.ndarray],
        embedding_store,
    ) -> Optional[str]:
        """
        Try to match the incoming embedding against all expired tokens.
        Returns the best-matching token if similarity > threshold.
        """
        if embedding is None or embedding_store is None or not self._expired:
            return None

        best_token = None
        best_sim = self._reid_threshold

        for token in list(self._expired.keys()):
            sim = embedding_store.cosine_similarity(embedding, token)
            if sim > best_sim:
                best_sim = sim
                best_token = token

        return best_token
