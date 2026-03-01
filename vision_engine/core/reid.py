"""
core/reid.py — OSNet Re-ID feature extractor + cosine similarity matching.
Falls back to mock random embeddings if torchreid is not installed.
"""
import logging
import numpy as np
from typing import Optional, Tuple, List
from dataclasses import dataclass, field

log = logging.getLogger("reid")

EMBEDDING_DIM = 512


def _l2_normalize(v: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(v)
    return v / norm if norm > 1e-6 else v


class ReIDExtractor:
    """
    Extracts appearance embeddings from person crops using OSNet.
    If torchreid is unavailable, returns deterministic mock embeddings for testing.
    """

    def __init__(self, model_name: str = "osnet_x0_25", use_gpu: bool = False):
        self._extractor = None
        self._active = False
        self._init(model_name, use_gpu)

    def _init(self, model_name: str, use_gpu: bool) -> None:
        try:
            import torchreid
            device = "cuda" if use_gpu else "cpu"
            self._extractor = torchreid.utils.FeatureExtractor(
                model_name=model_name, device=device
            )
            self._active = True
            log.info("OSNet Re-ID extractor loaded (%s).", model_name)
        except Exception as exc:
            log.warning("OSNet not available (%s). Using mock embeddings.", exc)

    def extract(self, frame: np.ndarray, bbox: Tuple[float, float, float, float]) -> Optional[np.ndarray]:
        """
        Extract a normalized embedding for the bounding box crop.
        bbox: (x1, y1, x2, y2)
        Returns: np.ndarray (EMBEDDING_DIM,) or None if crop invalid.
        """
        x1, y1, x2, y2 = map(int, bbox)
        h, w = frame.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)

        if (x2 - x1) < 10 or (y2 - y1) < 10:
            return None

        crop = frame[y1:y2, x1:x2]

        if self._active and self._extractor is not None:
            try:
                feats = self._extractor([crop])  # returns tensor (1, D)
                return _l2_normalize(feats[0].cpu().numpy())
            except Exception as exc:
                log.debug("Extraction failed: %s. Falling back to mock.", exc)

        # Deterministic mock: seeded by spatial position for consistency within a test
        seed = (x1 * 31 + y1 * 37 + x2 * 41 + y2 * 43) % (2**31)
        rng = np.random.default_rng(seed)
        return _l2_normalize(rng.standard_normal(EMBEDDING_DIM).astype(np.float32))


class EmbeddingStore:
    """
    Rolling store of embeddings per token.
    Computes average embedding for comparison.
    """

    def __init__(self, max_per_token: int = 20):
        self._store: dict[str, List[np.ndarray]] = {}
        self._max = max_per_token

    def update(self, token: str, embedding: np.ndarray) -> None:
        buf = self._store.setdefault(token, [])
        buf.append(embedding)
        if len(buf) > self._max:
            buf.pop(0)

    def mean_embedding(self, token: str) -> Optional[np.ndarray]:
        buf = self._store.get(token)
        if not buf:
            return None
        avg = np.mean(buf, axis=0)
        return _l2_normalize(avg)

    def cosine_similarity(self, embedding: np.ndarray, token: str) -> float:
        ref = self.mean_embedding(token)
        if ref is None:
            return 0.0
        return float(np.dot(embedding, ref))

    def remove(self, token: str) -> None:
        self._store.pop(token, None)
