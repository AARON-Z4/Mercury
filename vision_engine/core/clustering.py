"""
core/clustering.py — KMeans behavioral clustering on session features.

Design rules:
- Runs retraining in a background daemon thread (non-blocking).
- Requires minimum N sessions before first fit.
- Features: [duration_seconds, zones_visited_count, total_dwell_seconds, hour_of_day].
- Cluster labels are stable (sorted by mean total_dwell ascending).
- Thread-safe read of latest model.
"""
import time
import logging
import threading
import datetime
from typing import List, Dict, Optional, Tuple
import numpy as np

log = logging.getLogger("clustering")

FEATURE_NAMES = ["duration_seconds", "zones_visited_count", "total_dwell_seconds", "hour_of_day"]
BEHAVIORAL_LABELS = {
    0: "Quick Browser",
    1: "Engaged Shopper",
    2: "Deep Explorer",
}


class ClusterResult:
    __slots__ = ("session_token", "cluster_label", "centroid_distance", "confidence_score")

    def __init__(self, session_token: str, cluster_label: int, centroid_distance: float, confidence_score: float):
        self.session_token = session_token
        self.cluster_label = cluster_label
        self.centroid_distance = centroid_distance
        self.confidence_score = confidence_score


class ClusteringEngine:
    """
    Maintains a KMeans model retrained periodically in a background thread.
    `predict(session)` always returns a result immediately (uses last trained model).
    """

    def __init__(self, n_clusters: int = 3, min_sessions: int = 10, retrain_every: int = 20):
        self.n_clusters = n_clusters
        self.min_sessions = min_sessions
        self.retrain_every = retrain_every

        self._model = None          # sklearn KMeans
        self._scaler = None         # sklearn StandardScaler
        self._centroids: Optional[np.ndarray] = None
        self._model_lock = threading.RLock()

        self._session_features: List[np.ndarray] = []
        self._session_tokens: List[str] = []
        self._features_lock = threading.Lock()
        self._retrain_count = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_session(self, session) -> None:
        """
        Ingest a closed SessionState for future retraining.
        Triggers background retraining if threshold is met.
        """
        feats = self._extract_features(session)
        if feats is None:
            return
        with self._features_lock:
            self._session_features.append(feats)
            self._session_tokens.append(session.token)

        total = len(self._session_features)
        if total >= self.min_sessions and total % self.retrain_every == 0:
            t = threading.Thread(target=self._retrain_background, daemon=True)
            t.start()

    def predict(self, session) -> Optional[ClusterResult]:
        """
        Predict cluster for a closed session using the latest model.
        Returns None if model not yet trained.
        """
        with self._model_lock:
            if self._model is None:
                return None
            feats = self._extract_features(session)
            if feats is None:
                return None
            return self._classify(session.token, feats)

    def cluster_summary(self) -> List[Dict]:
        """Return cluster archetype descriptions for the API."""
        with self._model_lock:
            if self._centroids is None:
                return []
            result = []
            for i, centroid in enumerate(self._centroids):
                result.append({
                    "cluster_index": i,
                    "label": BEHAVIORAL_LABELS.get(i, f"Group {i}"),
                    "avg_duration_seconds": round(float(centroid[0]), 1),
                    "avg_zones_visited": round(float(centroid[1]), 1),
                    "avg_total_dwell": round(float(centroid[2]), 1),
                })
            return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _extract_features(self, session) -> Optional[np.ndarray]:
        try:
            duration = max(0.0, session.duration_seconds)
            zones_count = float(len(set(session.zones_visited)))
            total_dwell = max(0.0, session.total_dwell_seconds)
            # Approximate hour of day from first_seen (monotonic → wall clock estimate)
            hour = float(datetime.datetime.now().hour)
            return np.array([duration, zones_count, total_dwell, hour], dtype=np.float32)
        except Exception as exc:
            log.debug("Feature extraction failed: %s", exc)
            return None

    def _retrain_background(self) -> None:
        try:
            from sklearn.cluster import KMeans
            from sklearn.preprocessing import StandardScaler

            with self._features_lock:
                X = np.array(self._session_features, dtype=np.float32)

            if len(X) < self.min_sessions:
                return

            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)

            k = min(self.n_clusters, len(X))
            model = KMeans(n_clusters=k, random_state=42, n_init=10)
            model.fit(X_scaled)

            # Stabilize label ordering: sort by total_dwell centroid (index 2)
            centroids_orig = scaler.inverse_transform(model.cluster_centers_)
            order = np.argsort(centroids_orig[:, 2])     # ascending total_dwell
            remap = {old: new for new, old in enumerate(order)}
            stable_centroids = centroids_orig[order]

            with self._model_lock:
                self._model = model
                self._scaler = scaler
                self._centroids = stable_centroids
                self._remap = remap
                self._retrain_count += 1

            log.info("KMeans retrained on %d sessions (k=%d). Run #%d.", len(X), k, self._retrain_count)

        except Exception as exc:
            log.error("KMeans retraining failed: %s", exc)

    def _classify(self, token: str, feats: np.ndarray) -> ClusterResult:
        X = self._scaler.transform(feats.reshape(1, -1))
        raw_label = int(self._model.predict(X)[0])
        stable_label = self._remap.get(raw_label, raw_label)

        # Centroid distance in original feature space
        centroid = self._centroids[stable_label]
        dist = float(np.linalg.norm(feats - centroid))

        # Confidence: inverse normalized distance (0–1)
        max_dist = max(
            float(np.linalg.norm(feats - c)) for c in self._centroids
        ) or 1.0
        confidence = max(0.0, 1.0 - (dist / max_dist))

        return ClusterResult(
            session_token=token,
            cluster_label=stable_label,
            centroid_distance=round(dist, 4),
            confidence_score=round(confidence, 4),
        )
