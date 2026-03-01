"""
core/__init__.py — Phase 1 exports. Analytics/Clustering added in Phase 2/3.
"""
from .ingestion import CameraIngestion
from .detector import PersonDetector, BBox
from .reid import ReIDExtractor, EmbeddingStore
from .token_map import TrackIDMap
from .zones import ZoneManager

__all__ = [
    "CameraIngestion",
    "PersonDetector", "BBox",
    "ReIDExtractor", "EmbeddingStore",
    "TrackIDMap",
    "ZoneManager",
]

